from flask import g, jsonify

from app.api.v1 import api_bp
from app.extensions import db
from app.models.importing import StudentRecord
from app.services.permissions import require_login


def student_to_dict(record: StudentRecord):
    return {
        "id": record.id,
        "registration_no": record.registration_no,
        "name_en": record.name_en,
        "name_hi": record.name_hi,
        "college_id": record.college_id,
        "course": record.course,
    }


@api_bp.get("/students/me")
@require_login
def my_student_record():
    user = g.current_user
    if not user.registration_no:
        return jsonify(error="No student record linked to this account."), 404
    record = (
        db.session.query(StudentRecord)
        .filter(StudentRecord.registration_no == user.registration_no)
        .first()
    )
    if record is None:
        return jsonify(error="Student record not found."), 404
    return jsonify(student=student_to_dict(record))


@api_bp.get("/students/<int:record_id>")
@require_login
def get_student_record(record_id):
    user = g.current_user
    record = db.session.get(StudentRecord, record_id)
    if record is None:
        return jsonify(error="Student record not found."), 404

    if user.role == "student":
        if not user.registration_no or user.registration_no != record.registration_no:
            return jsonify(error="You can only view your own record."), 403
        return jsonify(student=student_to_dict(record))

    if user.is_university_level():
        return jsonify(student=student_to_dict(record))

    if user.is_college_scoped():
        if user.college_id != record.college_id:
            return jsonify(error="You can only view students of your own college."), 403
        return jsonify(student=student_to_dict(record))

    return jsonify(error="Not permitted."), 403
