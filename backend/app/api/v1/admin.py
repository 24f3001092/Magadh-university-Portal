import json

from flask import g, jsonify, request

from app.api.v1 import api_bp
from app.api.v1.colleges import college_to_dict
from app.extensions import db
from app.models.college import College
from app.models.importing import CsvImport
from app.services import audit
from app.services.csv_import import commit_import, rollback_import
from app.services.permissions import require_roles

UNIVERSITY_STAFF = ("super_admin", "university_admin", "exam_controller", "finance_officer")
COLLEGE_ROLES = ("college_admin", "college_staff")

EDITABLE_COLLEGE_FIELDS = (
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


@api_bp.get("/admin/colleges/mine")
@require_roles(*COLLEGE_ROLES)
def my_college():
    college = db.session.get(College, g.current_user.college_id)
    if college is None:
        return jsonify(error="No college linked to your account."), 404
    return jsonify(college=college_to_dict(college, detail=True))


@api_bp.put("/admin/colleges/<int:college_id>")
@require_roles(*UNIVERSITY_STAFF, *COLLEGE_ROLES)
def update_college(college_id):
    if not g.current_user.is_university_level() and g.current_user.college_id != college_id:
        return jsonify(error="You can only edit your own college."), 403
    college = db.session.get(College, college_id)
    if college is None:
        return jsonify(error="College not found."), 404

    data = request.get_json(silent=True) or {}
    changed = {}
    for field in EDITABLE_COLLEGE_FIELDS:
        if field in data:
            old = getattr(college, field)
            setattr(college, field, data[field])
            if old != data[field]:
                changed[field] = {"from": old, "to": data[field]}
    db.session.commit()
    audit.log("college.profile_updated", "college", college.id, {"changed": list(changed)})
    return jsonify(college=college_to_dict(college, detail=True))


@api_bp.post("/admin/imports/preview")
@require_roles(*UNIVERSITY_STAFF)
def imports_preview():
    file = request.files.get("file")
    if file is None or not file.filename:
        return jsonify(error="Attach a CSV file in the 'file' field."), 400
    if not file.filename.lower().endswith((".csv",)):
        return jsonify(error="Only .csv files are accepted."), 400
    import_obj = _preview(file.filename, file.stream)
    return jsonify(serialize_import(import_obj)), 201


def _preview(filename, stream):
    from app.services.csv_import import preview_import

    import_obj = preview_import(filename, stream, g.current_user.id)
    audit.log("import.previewed", "csv_import", import_obj.id,
              {"rows": import_obj.row_count, "errors": import_obj.error_count})
    return import_obj


@api_bp.get("/admin/imports/<int:import_id>")
@require_roles(*UNIVERSITY_STAFF)
def imports_get(import_id):
    import_obj = db.session.get(CsvImport, import_id)
    if import_obj is None:
        return jsonify(error="Import not found."), 404
    return jsonify(serialize_import(import_obj))


@api_bp.post("/admin/imports/<int:import_id>/commit")
@require_roles(*UNIVERSITY_STAFF)
def imports_commit(import_id):
    import_obj = db.session.get(CsvImport, import_id)
    if import_obj is None:
        return jsonify(error="Import not found."), 404
    try:
        created = commit_import(import_obj, g.current_user.id)
    except ValueError as exc:
        return jsonify(error=str(exc)), 409
    audit.log("import.committed", "csv_import", import_obj.id, {"created": created})
    return jsonify(**serialize_import(import_obj), created=created)


@api_bp.post("/admin/imports/<int:import_id>/rollback")
@require_roles(*UNIVERSITY_STAFF)
def imports_rollback(import_id):
    import_obj = db.session.get(CsvImport, import_id)
    if import_obj is None:
        return jsonify(error="Import not found."), 404
    try:
        removed = rollback_import(import_obj, g.current_user.id)
    except ValueError as exc:
        return jsonify(error=str(exc)), 409
    audit.log("import.rolled_back", "csv_import", import_obj.id, {"removed": removed})
    return jsonify(**serialize_import(import_obj), removed=removed)


def serialize_import(import_obj: CsvImport):
    return {
        "id": import_obj.id,
        "filename": import_obj.filename,
        "status": import_obj.status,
        "row_count": import_obj.row_count,
        "error_count": import_obj.error_count,
        "duplicate_count": import_obj.duplicate_count,
        "warning_count": import_obj.warning_count,
        "rows": [
            {
                "row_number": r.row_number,
                "status": r.status,
                "errors": json.loads(r.errors) if r.errors else [],
                "warnings": json.loads(r.warnings) if r.warnings else [],
                "payload": json.loads(r.payload),
            }
            for r in sorted(import_obj.rows, key=lambda x: x.row_number)
        ],
    }
