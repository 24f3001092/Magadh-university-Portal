import io
import json

import pytest

from conftest import DEV_PASSWORD, api, login, make_colleges, make_services


@pytest.fixture()
def env(app):
    ids = make_colleges(app)
    services = make_services(app)
    return ids, services


def _create(client, service, fields):
    resp = api(client, "post", "/api/v1/applications", json={"service": service, "fields": fields})
    return resp


def test_service_list_is_config_driven(client, env):
    resp = client.get("/api/v1/services")
    slugs = [s["slug"] for s in resp.get_json()["services"]]
    assert "migration-certificate" in slugs
    assert "duplicate-marksheet" in slugs


def test_student_cannot_see_others_application(client, env):
    ids, services = env
    login(client, "student1@example.edu.in")
    resp = _create(client, "migration-certificate", {"purpose": "Higher studies"})
    assert resp.status_code == 201
    app_id = resp.get_json()["application"]["id"]

    other = client
    login(client, "student2@example.edu.in")
    resp = api(client, "get", f"/api/v1/applications/{app_id}")
    assert resp.status_code == 403


def test_full_flow_with_payment(client, env):
    ids, services = env
    login(client, "student1@example.edu.in")
    resp = _create(client, "migration-certificate", {"purpose": "Higher studies"})
    app_id = resp.get_json()["application"]["id"]

    # document required before submit
    resp = api(client, "post", f"/api/v1/applications/{app_id}/submit")
    assert resp.status_code == 400
    assert "documents" in resp.get_json()["error"]

    # upload a PDF
    resp = api(client, "post", f"/api/v1/applications/{app_id}/documents",
               data={"file": (io.BytesIO(b"%PDF-1.4 fake", ), "marksheet.pdf")})
    assert resp.status_code == 201, resp.get_data(as_text=True)

    # submit -> Payment pending (fee > 0)
    resp = api(client, "post", f"/api/v1/applications/{app_id}/submit")
    assert resp.get_json()["application"]["state"] == "Payment pending"

    # invalid transition attempt is rejected
    login(client, "uni@example.edu.in")
    resp = api(client, "post", f"/api/v1/applications/{app_id}/review", json={"decision": "approve"})
    assert resp.status_code == 409

    # pay
    login(client, "student1@example.edu.in")
    resp = api(client, "post", f"/api/v1/applications/{app_id}/pay")
    assert resp.status_code == 201
    txn = resp.get_json()["payment"]["gateway_txn_id"]
    assert resp.get_json()["pay_url"].endswith(txn)

    # simulate gateway server-to-server confirmation
    resp = client.post(f"/api/v1/payments/mock/{txn}/complete")
    assert resp.status_code == 200
    receipt_no = resp.get_json()["receipt"]["number"]

    # idempotent: second confirmation does not create a new receipt
    resp2 = client.post(f"/api/v1/payments/mock/{txn}/complete")
    assert resp2.status_code == 200
    assert resp2.get_json()["status"] == "already_paid"
    assert resp2.get_json()["receipt"]["number"] == receipt_no

    detail = api(client, "get", f"/api/v1/applications/{app_id}").get_json()["application"]
    assert detail["state"] == "Paid"

    # college verification
    login(client, "admin.a@example.edu.in")
    resp = api(client, "post", f"/api/v1/applications/{app_id}/review", json={"decision": "verify"})
    assert resp.get_json()["application"]["state"] == "University review"

    # college B cannot verify
    resp = api(client, "get", "/api/v1/applications/pending/college")
    assert all(a["id"] != app_id for a in resp.get_json()["applications"])

    # university approves
    login(client, "uni@example.edu.in")
    resp = api(client, "post", f"/api/v1/applications/{app_id}/review", json={"decision": "approve"})
    assert resp.get_json()["application"]["state"] == "Ready"

    # events recorded
    detail = api(client, "get", f"/api/v1/applications/{app_id}").get_json()["application"]
    states = [e["to"] for e in detail["events"]]
    assert states == ["Submitted", "Payment pending", "Paid", "University review", "Approved", "Ready"]


def test_webhook_requires_valid_signature(client, env):
    ids, services = env
    login(client, "student1@example.edu.in")
    app_id = _create(client, "duplicate-marksheet", {"session": "2026", "contact_email": "a@b.example"}) \
        .get_json()["application"]["id"]
    api(client, "post", f"/api/v1/applications/{app_id}/submit")
    txn = api(client, "post", f"/api/v1/applications/{app_id}/pay").get_json()["payment"]["gateway_txn_id"]

    resp = client.post("/api/v1/payments/webhook", json={"txn_id": txn, "signature": "deadbeef"})
    assert resp.status_code == 400
    assert "Signature" in resp.get_json()["error"]


def test_webhook_valid_signature_and_receipt_page(client, env, app):
    ids, services = env
    login(client, "student1@example.edu.in")
    app_id = _create(client, "duplicate-marksheet", {"session": "2026", "contact_email": "a@b.example"}) \
        .get_json()["application"]["id"]
    api(client, "post", f"/api/v1/applications/{app_id}/submit")
    pay = api(client, "post", f"/api/v1/applications/{app_id}/pay").get_json()
    txn = pay["payment"]["gateway_txn_id"]

    from app.models.services import Payment
    from app.services.payments import MockGateway

    with app.app_context():
        payment = db_query_payment(txn)
        sig = MockGateway().sign(txn, payment.id, payment.amount_minor)
    resp = client.post("/api/v1/payments/webhook", json={"txn_id": txn, "signature": sig})
    assert resp.status_code == 200
    token = resp.get_json()["receipt"]["verify_token"]

    html = client.get(f"/verify/receipt/{token}").get_data(as_text=True)
    assert "genuine" in html
    assert "student1" not in html.lower()


def db_query_payment(txn):
    from app.extensions import db
    from app.models.services import Payment

    return db.session.query(Payment).filter(Payment.gateway_txn_id == txn).first()


def test_zero_fee_service_goes_straight_to_college_verification(client, env):
    ids, services = env
    login(client, "student1@example.edu.in")
    app_id = _create(client, "marksheet-correction-slip", {"correction_detail": "Name spelling"}) \
        .get_json()["application"]["id"]
    resp = api(client, "post", f"/api/v1/applications/{app_id}/submit")
    assert resp.get_json()["application"]["state"] == "College verification"

    login(client, "admin.a@example.edu.in")
    resp = api(client, "post", f"/api/v1/applications/{app_id}/review", json={"decision": "verify"})
    assert resp.get_json()["application"]["state"] == "University review"

    # return for correction then resubmit
    login(client, "uni@example.edu.in")
    resp = api(client, "post", f"/api/v1/applications/{app_id}/review",
               json={"decision": "return", "note": "Attach proof"})
    assert resp.get_json()["application"]["state"] == "Returned for correction"
    login(client, "student1@example.edu.in")
    resp = api(client, "post", f"/api/v1/applications/{app_id}/submit")
    assert resp.get_json()["application"]["state"] == "College verification"


def test_field_validation_email_phone(client, env):
    ids, services = env
    login(client, "student1@example.edu.in")
    resp = _create(client, "duplicate-marksheet", {"session": "2026", "contact_email": "not-an-email"})
    assert resp.status_code == 400


def test_institution_service_for_college_admin_only(client, env):
    ids, services = env
    login(client, "student1@example.edu.in")
    resp = _create(client, "college-noc-affiliation",
                   {"request_detail": "New course", "contact_email": "a@b.example", "contact_phone": "+91 9000000001"})
    assert resp.status_code == 403

    login(client, "admin.a@example.edu.in")
    resp = _create(client, "college-noc-affiliation",
                   {"request_detail": "New course", "contact_email": "a@b.example", "contact_phone": "+91 9000000001"})
    assert resp.status_code == 201
    assert resp.get_json()["application"]["college_id"] == ids["college_a"]
