import datetime as dt

from flask import g, jsonify, request

from app.api.v1 import api_bp
from app.extensions import db
from app.models.exams import AlumniProfile, Result, Tender
from app.models.services import Grievance, Payment, ServiceApplication
from app.services import audit
from app.services.permissions import require_roles


def _parse_dt(value):
    if not value:
        return None
    try:
        return dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


@api_bp.post("/tenders")
@require_roles("university_admin", "super_admin")
def create_tender():
    data = request.get_json(silent=True) or {}
    if not data.get("title_en"):
        return jsonify(error="title_en is required."), 400
    tender = Tender(
        title_en=data["title_en"],
        title_hi=data.get("title_hi"),
        description_en=data.get("description_en"),
        description_hi=data.get("description_hi"),
        document_url=data.get("document_url"),
        opens_at=_parse_dt(data.get("opens_at")) or dt.datetime.now(dt.timezone.utc),
        closes_at=_parse_dt(data.get("closes_at")),
        created_by_user_id=g.current_user.id,
    )
    db.session.add(tender)
    db.session.commit()
    audit.log("tender.created", "tender", tender.id)
    return jsonify(tender={"id": tender.id}), 201


@api_bp.get("/alumni/profile")
@require_roles("student", "alumnus")
def get_alumni_profile():
    profile = (
        db.session.query(AlumniProfile)
        .filter(AlumniProfile.user_id == g.current_user.id)
        .first()
    )
    if profile is None:
        return jsonify(profile=None)
    return jsonify(profile={
        "batch_year": profile.batch_year,
        "organisation": profile.organisation,
        "designation": profile.designation,
        "is_public": profile.is_public,
    })


@api_bp.put("/alumni/profile")
@require_roles("student", "alumnus")
def update_alumni_profile():
    data = request.get_json(silent=True) or {}
    profile = (
        db.session.query(AlumniProfile)
        .filter(AlumniProfile.user_id == g.current_user.id)
        .first()
    )
    if profile is None:
        profile = AlumniProfile(user_id=g.current_user.id)
        db.session.add(profile)
    if "batch_year" in data:
        profile.batch_year = int(data["batch_year"]) if data["batch_year"] else None
    profile.organisation = data.get("organisation")
    profile.designation = data.get("designation")
    profile.is_public = bool(data.get("is_public"))
    db.session.commit()
    return jsonify(profile={"is_public": profile.is_public})


@api_bp.get("/alumni/directory")
def alumni_directory():
    rows = (
        db.session.query(AlumniProfile)
        .filter(AlumniProfile.is_public.is_(True))
        .order_by(AlumniProfile.batch_year.desc())
        .limit(200)
        .all()
    )
    out = []
    for p in rows:
        from app.models.user import User

        name = db.session.get(User, p.user_id).name
        out.append({"name": name, "batch_year": p.batch_year, "organisation": p.organisation})
    return jsonify(alumni=out)


@api_bp.get("/admin/reports/summary")
@require_roles("university_admin", "super_admin", "exam_controller", "finance_officer")
def reports_summary():
    from app.extensions import db as _db
    from app.models.services import APPLICATION_STATES, ServiceApplication

    by_state = {}
    for state in APPLICATION_STATES:
        by_state[state] = (
            _db.session.query(ServiceApplication)
            .filter(ServiceApplication.state == state)
            .count()
        )
    payments = _db.session.query(Payment).all()
    paid_minor = sum(p.amount_minor for p in payments if p.status == "paid")
    grievance_rows = _db.session.query(Grievance.category, _db.func.count(Grievance.id)).group_by(
        Grievance.category
    ).all()
    results_published = _db.session.query(Result.id).count()
    return jsonify(
        applications_by_state=by_state,
        payments={"count": len(payments), "paid_minor": paid_minor},
        grievances_by_category={k: v for k, v in grievance_rows},
        results_published=results_published,
        generated_at=dt.datetime.now(dt.timezone.utc).isoformat(),
    )
