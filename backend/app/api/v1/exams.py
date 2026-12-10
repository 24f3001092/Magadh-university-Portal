import csv
import io
import json

from flask import g, jsonify, request

from app.api.v1 import api_bp
from app.extensions import db
from app.models.exams import (
    AdmitCard,
    ExamForm,
    ExamSession,
    MarksRow,
    MarksUpload,
    Result,
    dumps,
)
from app.models.importing import StudentRecord
from app.services import audit
from app.services.permissions import (
    can_access_college,
    require_login,
    require_roles,
)
from app.services.security import rate_limit_hit

EXAM_ROLES = ("exam_controller", "super_admin", "university_admin")


def form_to_dict(form: ExamForm, detail=False):
    data = {
        "id": form.id,
        "session_id": form.session_id,
        "exam_type": form.exam_type,
        "status": form.status,
        "college_id": form.college_id,
    }
    if detail:
        data["subjects"] = json.loads(form.subjects or "[]")
        data["rejection_reason"] = form.rejection_reason
        if form.admit_card:
            data["admit_card"] = {
                "roll_no": form.admit_card.roll_no,
                "centre": form.admit_card.centre,
            }
    return data


@api_bp.post("/exam-sessions")
@require_roles(*EXAM_ROLES)
def create_exam_session():
    data = request.get_json(silent=True) or {}
    if not data.get("name_en") or not data.get("year"):
        return jsonify(error="name_en and year are required."), 400
    session = ExamSession(
        name_en=data["name_en"],
        year=int(data["year"]),
        semester=data.get("semester"),
        course_level=data.get("course_level", "undergraduate"),
    )
    db.session.add(session)
    db.session.commit()
    return jsonify(session={"id": session.id}), 201


@api_bp.get("/exam-sessions")
@require_login
def list_exam_sessions():
    rows = db.session.query(ExamSession).filter(ExamSession.is_active).all()
    return jsonify(sessions=[{"id": s.id, "name_en": s.name_en, "year": s.year,
                              "semester": s.semester} for s in rows])


@api_bp.post("/exam-forms")
@require_roles("student")
def submit_exam_form():
    data = request.get_json(silent=True) or {}
    session = db.session.get(ExamSession, data.get("session_id") or 0)
    if session is None or not session.is_active:
        return jsonify(error="Exam session not found or closed."), 404
    user = g.current_user
    record = (
        db.session.query(StudentRecord)
        .filter(StudentRecord.registration_no == user.registration_no)
        .first()
        if user.registration_no
        else None
    )
    if record is None or record.college_id is None:
        return jsonify(error="Eligibility check failed: no registration record with a college."), 403
    exam_type = data.get("exam_type") or "regular"
    if exam_type not in ("regular", "back", "ex_student"):
        return jsonify(error="exam_type must be regular, back or ex_student."), 400
    existing = (
        db.session.query(ExamForm)
        .filter(
            ExamForm.session_id == session.id,
            ExamForm.student_user_id == user.id,
            ExamForm.status != "rejected",
        )
        .first()
    )
    if existing is not None:
        return jsonify(error="You already have an exam form for this session."), 409
    form = ExamForm(
        session_id=session.id,
        student_user_id=user.id,
        college_id=record.college_id,
        registration_no=record.registration_no,
        exam_type=exam_type,
        subjects=dumps(data.get("subjects") or []),
        status="submitted",
    )
    db.session.add(form)
    db.session.commit()
    return jsonify(form=form_to_dict(form, detail=True)), 201


@api_bp.post("/exam-forms/<int:form_id>/verify")
@require_roles("college_admin", "college_staff")
def verify_exam_form(form_id):
    form = db.session.get(ExamForm, form_id)
    if form is None:
        return jsonify(error="Exam form not found."), 404
    if form.college_id != g.current_user.college_id:
        return jsonify(error="You can only verify forms for your own college."), 403
    if form.status != "submitted":
        return jsonify(error=f"Form is {form.status}, not submitted."), 409
    form.status = "college_verified"
    form.college_verified_by = g.current_user.id
    db.session.commit()
    return jsonify(form=form_to_dict(form))


@api_bp.post("/exam-forms/<int:form_id>/approve")
@require_roles(*EXAM_ROLES)
def approve_exam_form(form_id):
    form = db.session.get(ExamForm, form_id)
    if form is None:
        return jsonify(error="Exam form not found."), 404
    if form.status != "college_verified":
        return jsonify(error=f"Form is {form.status}; college verification required first."), 409
    form.status = "approved"
    form.approved_by = g.current_user.id
    card = AdmitCard(
        exam_form_id=form.id,
        roll_no=f"MU{form.session_id}-{form.id:05d}",
        centre=None,
    )
    db.session.add(card)
    db.session.commit()
    audit.log("exam_form.approved", "exam_form", form.id)
    return jsonify(form=form_to_dict(form, detail=True))


@api_bp.post("/marks-uploads")
@require_roles("exam_controller", "super_admin", "university_admin", "college_admin", "college_staff")
def upload_marks():
    file = request.files.get("file")
    if file is None or not file.filename:
        return jsonify(error="Attach a CSV file in the 'file' field."), 400
    data = request.form
    session = db.session.get(ExamSession, int(data.get("session_id") or 0))
    if session is None:
        return jsonify(error="Exam session not found."), 404
    subject = (data.get("subject") or "").strip()
    if not subject:
        return jsonify(error="subject is required."), 400
    college_id = g.current_user.college_id if g.current_user.is_college_scoped() else (
        int(data["college_id"]) if data.get("college_id") else None
    )

    upload = MarksUpload(
        session_id=session.id,
        subject=subject,
        college_id=college_id,
        uploaded_by_user_id=g.current_user.id,
    )
    db.session.add(upload)
    db.session.flush()

    text = file.stream.read().decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    errors_total = 0
    row_count = 0
    seen_regs = set()
    for raw in reader:
        row_count += 1
        reg = (raw.get("registration_no") or "").strip()
        entry_status = (raw.get("entry_status") or "present").strip().lower()
        marks_raw = (raw.get("marks") or "").strip()
        errors = []
        if not reg:
            errors.append("registration_no missing")
        elif reg in seen_regs:
            errors.append("duplicate registration_no in file")
        seen_regs.add(reg)
        marks = None
        if entry_status not in ("present", "absent"):
            errors.append("entry_status must be present or absent")
        if entry_status == "present":
            if marks_raw == "":
                errors.append("marks required for present students")
            else:
                try:
                    marks = int(marks_raw)
                    if not 0 <= marks <= 100:
                        errors.append("marks must be between 0 and 100")
                except ValueError:
                    errors.append("marks must be a number")
        if errors:
            errors_total += 1
        db.session.add(
            MarksRow(
                upload_id=upload.id,
                registration_no=reg,
                marks=marks,
                entry_status=entry_status,
                validation_errors=json.dumps(errors) if errors else None,
            )
        )
    db.session.commit()
    audit.log("marks.uploaded", "marks_upload", upload.id,
              {"rows": row_count, "errors": errors_total})
    return jsonify(upload={"id": upload.id, "status": upload.status,
                           "rows": row_count, "error_rows": errors_total}), 201


@api_bp.post("/marks-uploads/<int:upload_id>/approve")
@require_roles("exam_controller", "super_admin", "university_admin")
def approve_marks(upload_id):
    upload = db.session.get(MarksUpload, upload_id)
    if upload is None:
        return jsonify(error="Upload not found."), 404
    user = g.current_user
    if user.id == upload.uploaded_by_user_id:
        return jsonify(error="The uploader cannot approve their own upload."), 403
    if upload.status == "published":
        return jsonify(error="Upload already published."), 409
    if upload.status == "pending_review":
        upload.status = "first_approved"
        upload.first_approved_by = user.id
    elif upload.status == "first_approved":
        if user.id == upload.first_approved_by:
            return jsonify(error="Two different people must approve."), 403
        upload.status = "published"
        upload.second_approved_by = user.id
        valid_rows = (
            db.session.query(MarksRow)
            .filter(MarksRow.upload_id == upload.id, MarksRow.validation_errors.is_(None))
            .all()
        )
        for row in valid_rows:
            if row.entry_status == "absent":
                db.session.add(Result(
                    session_id=upload.session_id, registration_no=row.registration_no,
                    subject=upload.subject, marks=None, status="Absent",
                    reason="Absent for the examination", upload_id=upload.id))
            else:
                status = "Pass" if row.marks >= 33 else "Fail"
                db.session.add(Result(
                    session_id=upload.session_id, registration_no=row.registration_no,
                    subject=upload.subject, marks=row.marks, status=status,
                    reason=None if status == "Pass" else "Marks below the pass mark",
                    upload_id=upload.id))
    db.session.commit()
    audit.log("marks.approved", "marks_upload", upload.id, {"status": upload.status})
    return jsonify(upload={"id": upload.id, "status": upload.status})


@api_bp.get("/results/me")
@require_login
def my_results():
    key = f"results:{g.current_user.id}"
    limit = 30, 60
    if not rate_limit_hit(key, limit[0], limit[1]):
        return jsonify(error="Too many requests. Please wait a moment."), 429
    reg = g.current_user.registration_no
    if not reg:
        return jsonify(error="No registration number linked to this account."), 404
    rows = (
        db.session.query(Result)
        .filter(Result.registration_no == reg)
        .order_by(Result.session_id, Result.subject)
        .all()
    )
    return jsonify(results=[
        {"session_id": r.session_id, "subject": r.subject, "marks": r.marks,
         "status": r.status, "reason": r.reason}
        for r in rows
    ])


@api_bp.get("/exam-forms/mine")
@require_login
def my_exam_forms():
    rows = (
        db.session.query(ExamForm)
        .filter(ExamForm.student_user_id == g.current_user.id)
        .order_by(ExamForm.id.desc())
        .all()
    )
    return jsonify(forms=[form_to_dict(f, detail=True) for f in rows])
