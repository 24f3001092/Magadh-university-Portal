import json

from flask import g, jsonify, request

from app.api.v1 import api_bp
from app.extensions import db
from app.models.services import (
    ApplicationDocument,
    Payment,
    Receipt,
    ServiceApplication,
    ServiceDef,
)
from app.services.applications import InvalidTransition, change_state, issue_receipt
from app.services.documents import save_document
from app.services.payments import MockGateway, new_txn_id
from app.services.permissions import require_login, require_roles
from app.services.validation import valid_email, valid_phone

FIELD_TYPES = {"text", "number", "date", "email", "phone"}


def application_to_dict(app_obj: ServiceApplication, detail=False):
    data = {
        "id": app_obj.id,
        "service": app_obj.service.slug,
        "service_name": app_obj.service.name_en,
        "state": app_obj.state,
        "college_id": app_obj.college_id,
        "created_at": app_obj.created_at.isoformat(),
        "return_note": app_obj.return_note,
    }
    if detail:
        data["fields"] = json.loads(app_obj.fields or "{}")
        data["documents"] = [
            {"id": d.id, "filename": d.original_filename, "size": d.size_bytes}
            for d in app_obj.documents
        ]
        data["events"] = [
            {"from": e.from_state, "to": e.to_state, "at": e.created_at.isoformat(), "note": e.note}
            for e in app_obj.events
        ]
        data["payments"] = [
            {"id": p.id, "amount_minor": p.amount_minor, "status": p.status}
            for p in db.session.query(Payment).filter(Payment.application_id == app_obj.id).all()
        ]
    return data


def _get_service(slug):
    service = db.session.query(ServiceDef).filter(ServiceDef.slug == slug, ServiceDef.is_active).first()
    if service is None:
        raise LookupError("Service not found.")
    return service


def _validate_fields(service, fields: dict) -> list[str]:
    errors = []
    for field in json.loads(service.fields or "[]"):
        key = field.get("key")
        value = fields.get(key)
        if field.get("required") and not (value or "").strip():
            errors.append(f"'{field.get('label_en', key)}' is required.")
            continue
        if value:
            if field.get("type") == "email" and not valid_email(value):
                errors.append(f"'{field.get('label_en', key)}' must be a valid email.")
            if field.get("type") == "phone" and not valid_phone(value):
                errors.append(f"'{field.get('label_en', key)}' must be a valid Indian phone number.")
    return errors


@api_bp.get("/services")
def list_services():
    services = db.session.query(ServiceDef).filter(ServiceDef.is_active).order_by(ServiceDef.name_en).all()
    return jsonify(services=[
        {
            "slug": s.slug,
            "name_en": s.name_en,
            "name_hi": s.name_hi,
            "category": s.category,
            "fee_minor": s.fee_minor,
            "processing_days": s.processing_days,
            "output_document": s.output_document,
            "fields": json.loads(s.fields or "[]"),
            "required_documents": json.loads(s.required_documents or "[]"),
        }
        for s in services
    ])


@api_bp.post("/applications")
@require_login
def create_application():
    data = request.get_json(silent=True) or {}
    try:
        service = _get_service(data.get("service") or "")
    except LookupError as exc:
        return jsonify(error=str(exc)), 404

    user = g.current_user
    application = ServiceApplication(
        service_id=service.id,
        state="Draft",
    )
    if service.category == "institution":
        if user.role not in ("college_admin", "college_staff", "super_admin", "university_admin"):
            return jsonify(error="This service is for institutions, not students."), 403
        application.institution_applicant_user_id = user.id
        application.college_id = user.college_id
    else:
        if user.role not in ("student", "alumnus"):
            return jsonify(error="Only students and alumni can apply for this service."), 403
        application.student_user_id = user.id
        record = None
        if user.registration_no:
            from app.models.importing import StudentRecord

            record = (
                db.session.query(StudentRecord)
                .filter(StudentRecord.registration_no == user.registration_no)
                .first()
            )
        application.college_id = record.college_id if record else user.college_id

    errors = _validate_fields(service, data.get("fields") or {})
    if errors:
        return jsonify(error=errors[0], errors=errors), 400
    application.fields = json.dumps(data.get("fields") or {}, ensure_ascii=False)
    db.session.add(application)
    db.session.commit()
    return jsonify(application=application_to_dict(application, detail=True)), 201


def _load_own_application(app_id):
    application = db.session.get(ServiceApplication, app_id)
    if application is None:
        return None, (jsonify(error="Application not found."), 404)
    user = g.current_user
    if user.role in ("student", "alumnus"):
        if application.student_user_id != user.id:
            return None, (jsonify(error="You can only view your own applications."), 403)
    elif user.is_college_scoped():
        if application.college_id != user.college_id:
            return None, (jsonify(error="You can only view applications for your own college."), 403)
    elif not user.is_university_level():
        return None, (jsonify(error="Not permitted."), 403)
    return application, None


@api_bp.get("/applications/<int:app_id>")
@require_login
def get_application(app_id):
    application, error = _load_own_application(app_id)
    if error:
        return error
    return jsonify(application=application_to_dict(application, detail=True))


@api_bp.get("/applications/mine")
@require_login
def my_applications():
    rows = (
        db.session.query(ServiceApplication)
        .filter(ServiceApplication.student_user_id == g.current_user.id)
        .order_by(ServiceApplication.id.desc())
        .all()
    )
    return jsonify(applications=[application_to_dict(a) for a in rows])


@api_bp.post("/applications/<int:app_id>/submit")
@require_login
def submit_application(app_id):
    application, error = _load_own_application(app_id)
    if error:
        return error
    application_obj = application
    if application_obj.student_user_id not in (None, g.current_user.id):
        return jsonify(error="You can only submit your own applications."), 403
    service = application_obj.service
    steps = json.loads(service.approval_steps or '["university"]')
    required_docs = json.loads(service.required_documents or "[]")
    if required_docs and len(application_obj.documents) < len(required_docs):
        return jsonify(error="Attach the required documents before submitting."), 400
    try:
        if service.fee_minor > 0:
            change_state(application_obj, "Submitted", g.current_user.id)
            change_state(application_obj, "Payment pending", g.current_user.id)
        elif "college" in steps:
            change_state(application_obj, "Submitted", g.current_user.id)
            change_state(application_obj, "College verification", g.current_user.id)
        else:
            change_state(application_obj, "Submitted", g.current_user.id)
            change_state(application_obj, "University review", g.current_user.id)
    except InvalidTransition as exc:
        return jsonify(error=str(exc)), 409
    return jsonify(application=application_to_dict(application_obj, detail=True))


@api_bp.post("/applications/<int:app_id>/documents")
@require_login
def upload_document(app_id):
    application, error = _load_own_application(app_id)
    if error:
        return error
    if application.student_user_id not in (None, g.current_user.id):
        return jsonify(error="You can only attach documents to your own applications."), 403
    file = request.files.get("file")
    if file is None or not file.filename:
        return jsonify(error="Attach a file in the 'file' field."), 400
    try:
        saved = save_document(file.stream, file.filename, file.mimetype or "")
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    doc = ApplicationDocument(
        application_id=application.id,
        original_filename=file.filename,
        **saved,
    )
    db.session.add(doc)
    db.session.commit()
    return jsonify(document={"id": doc.id, "filename": doc.original_filename}), 201


@api_bp.post("/applications/<int:app_id>/review")
@require_roles("college_admin", "college_staff", "university_admin", "exam_controller", "super_admin")
def review_application(app_id):
    application = db.session.get(ServiceApplication, app_id)
    if application is None:
        return jsonify(error="Application not found."), 404
    data = request.get_json(silent=True) or {}
    decision = data.get("decision")
    note = data.get("note")
    user = g.current_user

    try:
        if decision == "verify":
            if not user.is_college_scoped() and user.role not in ("super_admin",):
                return jsonify(error="Only the college can verify applications."), 403
            if user.is_college_scoped() and application.college_id != user.college_id:
                return jsonify(error="You can only verify applications for your own college."), 403
            change_state(application, "University review", user.id, note)
        elif decision == "return":
            application.return_note = note
            change_state(application, "Returned for correction", user.id, note)
        elif decision == "approve":
            if not user.is_university_level():
                return jsonify(error="Only university staff can approve."), 403
            steps = json.loads(application.service.approval_steps or '["university"]')
            change_state(application, "Approved", user.id, note)
            if application.service.fee_minor == 0 or application.state == "Approved":
                change_state(application, "Ready", user.id, note)
        elif decision == "reject":
            if not user.is_university_level():
                return jsonify(error="Only university staff can reject."), 403
            change_state(application, "Rejected", user.id, note)
        else:
            return jsonify(error="decision must be one of verify, return, approve, reject."), 400
    except InvalidTransition as exc:
        return jsonify(error=str(exc)), 409
    return jsonify(application=application_to_dict(application, detail=True))


@api_bp.get("/applications/pending/college")
@require_roles("college_admin", "college_staff")
def pending_college_verification():
    rows = (
        db.session.query(ServiceApplication)
        .filter(
            ServiceApplication.college_id == g.current_user.college_id,
            ServiceApplication.state == "College verification",
        )
        .order_by(ServiceApplication.id)
        .all()
    )
    return jsonify(applications=[application_to_dict(a) for a in rows])


@api_bp.get("/applications/<int:app_id>/documents/<int:doc_id>/download")
@require_login
def download_document(app_id, doc_id):
    application, error = _load_own_application(app_id)
    if error:
        return error
    doc = db.session.get(ApplicationDocument, doc_id)
    if doc is None or doc.application_id != application.id:
        return jsonify(error="Document not found."), 404
    from flask import send_file

    from app.services.storage import get_storage

    return send_file(
        get_storage().open(doc.stored_filename),
        as_attachment=True,
        download_name=doc.original_filename,
        mimetype=doc.content_type or "application/octet-stream",
    )


@api_bp.post("/applications/<int:app_id>/pay")
@require_login
def create_payment(app_id):
    application, error = _load_own_application(app_id)
    if error:
        return error
    if application.state != "Payment pending":
        return jsonify(error=f"Application is in state '{application.state}', no payment due."), 409
    service = application.service
    payment = Payment(
        application_id=application.id,
        fee_head=service.slug,
        receiving_account=service.fee_head or "university",
        amount_minor=service.fee_minor,
        gateway="mock",
        gateway_txn_id=new_txn_id(),
    )
    db.session.add(payment)
    db.session.commit()
    pay = MockGateway().create_payment(payment)
    return jsonify(payment={"id": payment.id, "gateway_txn_id": payment.gateway_txn_id,
                            "amount_minor": payment.amount_minor, "status": payment.status},
                   **pay), 201
