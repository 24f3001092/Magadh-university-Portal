import json

from flask import g, jsonify, request

from app.api.v1 import api_bp
from app.extensions import db
from app.models.college import College, CollegeCourse
from app.models.services import (
    GRIEVANCE_STATUSES,
    RESTRICTED_GRIEVANCE_CATEGORIES,
    Grievance,
)
from app.models.workflow import CollegeProfileDraft, CollegeProfileVersion
from app.models.content import Notice
from app.services import audit
from app.services.permissions import (
    can_access_college,
    require_login,
    require_roles,
)

EDITABLE_FIELDS = (
    "name_en",
    "name_hi",
    "district",
    "block",
    "address",
    "campus_address",
    "principal_name",
    "principal_email",
    "principal_phone",
    "phone",
    "email",
    "website",
    "temporary_campus",
)

CHECKLIST_ITEMS = (
    ("profile_verified", "College record verified by university"),
    ("website", "Official website listed"),
    ("email", "College email listed"),
    ("phone", "College phone listed"),
    ("principal_email", "Principal email listed"),
    ("courses", "At least one course with seats"),
    ("notices", "At least one published notice"),
)


def _checklist(college: College) -> list:
    has_courses = (
        db.session.query(CollegeCourse.id).filter(CollegeCourse.college_id == college.id).count() > 0
    )
    has_notices = (
        db.session.query(Notice.id)
        .filter(Notice.college_id == college.id, Notice.status == "published")
        .count()
        > 0
    )
    values = {
        "profile_verified": college.verified,
        "website": bool(college.website),
        "email": bool(college.email),
        "phone": bool(college.phone),
        "principal_email": bool(college.principal_email),
        "courses": has_courses,
        "notices": has_notices,
    }
    return [{"item": key, "label_en": label, "done": values[key]} for key, label in CHECKLIST_ITEMS]


@api_bp.get("/college/dashboard")
@require_roles("college_admin", "college_staff")
def college_dashboard():
    college = db.session.get(College, g.current_user.college_id)
    if college is None:
        return jsonify(error="No college linked to your account."), 404
    from app.models.services import ServiceApplication

    pending = (
        db.session.query(ServiceApplication)
        .filter(ServiceApplication.college_id == college.id,
                ServiceApplication.state == "College verification")
        .count()
    )
    return jsonify(
        college={"id": college.id, "name_en": college.name_en, "verified": college.verified},
        checklist=_checklist(college),
        pending_verifications=pending,
    )


@api_bp.get("/admin/colleges/<int:college_id>/checklist")
@require_roles("college_admin", "college_staff", "super_admin", "university_admin")
def college_checklist(college_id):
    if not can_access_college(g.current_user, college_id):
        return jsonify(error="You can only view your own college's checklist."), 403
    college = db.session.get(College, college_id)
    if college is None:
        return jsonify(error="College not found."), 404
    return jsonify(checklist=_checklist(college))


@api_bp.post("/admin/college-profile/drafts")
@require_roles("college_admin", "college_staff", "super_admin", "university_admin")
def create_profile_draft():
    data = request.get_json(silent=True) or {}
    college_id = data.get("college_id") or (g.current_user.college_id if g.current_user.is_college_scoped() else None)
    if college_id is None or not can_access_college(g.current_user, college_id):
        return jsonify(error="You can only draft changes for your own college."), 403
    college = db.session.get(College, college_id)
    if college is None:
        return jsonify(error="College not found."), 404
    payload = data.get("payload") or {}
    unknown = [k for k in payload if k not in EDITABLE_FIELDS]
    if unknown:
        return jsonify(error=f"Fields not editable here: {', '.join(unknown)}"), 400
    last_version = (
        db.session.query(db.func.max(CollegeProfileDraft.version))
        .filter(CollegeProfileDraft.college_id == college_id)
        .scalar()
        or 0
    )
    draft = CollegeProfileDraft(
        college_id=college_id,
        payload=json.dumps(payload, ensure_ascii=False),
        status="submitted",
        version=last_version + 1,
        submitted_by_user_id=g.current_user.id,
    )
    db.session.add(draft)
    db.session.commit()
    audit.log("college.profile_draft_submitted", "college", college_id, {"draft_id": draft.id})
    return jsonify(draft={"id": draft.id, "status": draft.status, "version": draft.version}), 201


@api_bp.post("/admin/college-profile/drafts/<int:draft_id>/review")
@require_roles("university_admin", "super_admin")
def review_profile_draft(draft_id):
    draft = db.session.get(CollegeProfileDraft, draft_id)
    if draft is None:
        return jsonify(error="Draft not found."), 404
    data = request.get_json(silent=True) or {}
    decision = data.get("decision")
    if draft.status != "submitted":
        return jsonify(error=f"Draft is {draft.status}, not submitted."), 409
    if decision == "return":
        draft.status = "returned"
        draft.reviewed_by_user_id = g.current_user.id
        draft.review_note = data.get("note")
        db.session.commit()
        audit.log("college.profile_draft_returned", "college", draft.college_id, {"draft_id": draft.id})
        return jsonify(draft={"id": draft.id, "status": draft.status})
    if decision != "approve":
        return jsonify(error="decision must be 'approve' or 'return'."), 400

    payload = json.loads(draft.payload or "{}")
    college = db.session.get(College, draft.college_id)
    for field in EDITABLE_FIELDS:
        if field in payload:
            setattr(college, field, payload[field])
    db.session.add(
        CollegeProfileVersion(
            college_id=college.id,
            version=draft.version,
            payload=draft.payload,
            source_draft_id=draft.id,
            published_by_user_id=g.current_user.id,
        )
    )
    draft.status = "approved"
    draft.reviewed_by_user_id = g.current_user.id
    draft.review_note = data.get("note")
    db.session.commit()
    audit.log("college.profile_published", "college", college.id,
              {"draft_id": draft.id, "version": draft.version})
    return jsonify(draft={"id": draft.id, "status": draft.status, "version": draft.version})


@api_bp.get("/admin/colleges/<int:college_id>/profile-versions")
@require_roles("university_admin", "super_admin", "college_admin", "college_staff")
def profile_versions(college_id):
    if not can_access_college(g.current_user, college_id):
        return jsonify(error="You can only view your own college's history."), 403
    rows = (
        db.session.query(CollegeProfileVersion)
        .filter(CollegeProfileVersion.college_id == college_id)
        .order_by(CollegeProfileVersion.version.desc())
        .all()
    )
    return jsonify(versions=[
        {"id": v.id, "version": v.version, "published_at": v.created_at.isoformat(),
         "payload": json.loads(v.payload or "{}")}
        for v in rows
    ])


@api_bp.post("/admin/notices")
@require_roles("college_admin", "college_staff", "university_admin", "super_admin")
def create_notice():
    data = request.get_json(silent=True) or {}
    user = g.current_user
    college_id = data.get("college_id") or (user.college_id if user.is_college_scoped() else None)
    if user.is_college_scoped() and college_id != user.college_id:
        return jsonify(error="You can only publish notices for your own college."), 403
    if not data.get("title_en"):
        return jsonify(error="title_en is required."), 400
    notice = Notice(
        college_id=college_id,
        title_en=data["title_en"],
        title_hi=data.get("title_hi"),
        body_en=data.get("body_en"),
        body_hi=data.get("body_hi"),
        category=data.get("category", "general"),
        status="published",
        created_by_user_id=user.id,
    )
    db.session.add(notice)
    db.session.commit()
    audit.log("notice.published", "notice", notice.id)
    return jsonify(notice={"id": notice.id}), 201


@api_bp.post("/grievances")
@require_login
def create_grievance():
    data = request.get_json(silent=True) or {}
    category = (data.get("category") or "").strip()
    subject = (data.get("subject") or "").strip()
    if not category or not subject:
        return jsonify(error="category and subject are required."), 400
    restricted = category in RESTRICTED_GRIEVANCE_CATEGORIES
    grievance = Grievance(
        ticket_no=f"GRV-{db.session.query(Grievance.id).count() + 1:06d}",
        category=category,
        college_id=data.get("college_id") or (g.current_user.college_id if g.current_user.is_college_scoped() else None),
        created_by_user_id=g.current_user.id,
        subject=subject,
        detail=data.get("detail"),
        deadline=data.get("deadline"),
        restricted=restricted,
    )
    db.session.add(grievance)
    db.session.commit()
    audit.log("grievance.created", "grievance", grievance.id, {"category": category})
    response = {"ticket_no": grievance.ticket_no, "status": grievance.status}
    if restricted:
        response["note"] = (
            "This complaint is visible only to the designated committee. "
            "National anti-ragging helpline: 1800-180-5522."
        )
    return jsonify(grievance=response), 201


@api_bp.get("/grievances/mine")
@require_login
def my_grievances():
    rows = (
        db.session.query(Grievance)
        .filter(Grievance.created_by_user_id == g.current_user.id)
        .order_by(Grievance.id.desc())
        .all()
    )
    return jsonify(grievances=[_grievance_dict(gr) for gr in rows])


@api_bp.get("/admin/grievances")
@require_roles("cell_officer", "super_admin", "university_admin", "college_admin", "college_staff")
def list_grievances():
    user = g.current_user
    query = db.session.query(Grievance)
    if user.role == "cell_officer" or user.role == "super_admin":
        pass
    elif user.is_college_scoped():
        query = query.filter(Grievance.college_id == user.college_id, Grievance.restricted.is_(False))
    else:
        query = query.filter(Grievance.restricted.is_(False))
    rows = query.order_by(Grievance.id.desc()).limit(200).all()
    return jsonify(grievances=[_grievance_dict(gr) for gr in rows])


@api_bp.post("/admin/grievances/<int:grievance_id>")
@require_roles("cell_officer", "super_admin", "university_admin", "college_admin", "college_staff")
def update_grievance(grievance_id):
    grievance = db.session.get(Grievance, grievance_id)
    if grievance is None:
        return jsonify(error="Grievance not found."), 404
    user = g.current_user
    if grievance.restricted and user.role not in ("cell_officer", "super_admin") and grievance.created_by_user_id != user.id:
        return jsonify(error="This complaint is restricted to the designated committee."), 403
    if user.is_college_scoped() and grievance.college_id != user.college_id:
        return jsonify(error="You can only handle grievances for your own college."), 403
    data = request.get_json(silent=True) or {}
    if data.get("status"):
        if data["status"] not in GRIEVANCE_STATUSES:
            return jsonify(error="Unknown status."), 400
        grievance.status = data["status"]
    if "assignee_user_id" in data:
        grievance.assignee_user_id = data["assignee_user_id"]
    if data.get("escalate"):
        grievance.escalated = True
    db.session.commit()
    audit.log("grievance.updated", "grievance", grievance.id, {"status": grievance.status})
    return jsonify(grievance=_grievance_dict(grievance))


def _grievance_dict(gr: Grievance):
    return {
        "id": gr.id,
        "ticket_no": gr.ticket_no,
        "category": gr.category,
        "subject": gr.subject,
        "status": gr.status,
        "college_id": gr.college_id,
        "escalated": gr.escalated,
        "restricted": gr.restricted,
        "created_at": gr.created_at.isoformat(),
    }
