import pytest
import pyotp

from conftest import DEV_PASSWORD, api, make_colleges


@pytest.fixture()
def ids(app):
    return make_colleges(app)


def signup(client, **overrides):
    data = {
        "name": "New Student",
        "registration_no": "MU-REG-0003",
        "email": "new.student@example.edu.in",
        "phone": "+91 9222200001",
        "password": "StrongPass123",
    }
    data.update(overrides)
    resp = api(client, "post", "/api/v1/auth/signup", json=data)
    return resp


def test_signup_requires_matching_registration_number(client, ids):
    resp = signup(client, registration_no="MU-REG-9999")
    assert resp.status_code == 400
    assert "Registration number" in resp.get_json()["error"]


def test_signup_rejects_weak_or_personal_password(client, ids):
    resp = signup(client, password="New Student1")
    assert resp.status_code == 400
    resp = signup(client, password="short")
    assert resp.status_code == 400


def test_full_signup_otp_login_flow(client, ids):
    resp = signup(client)
    assert resp.status_code == 201
    otp_id = resp.get_json()["otp_id"]
    code = resp.get_json()["debug_otp"]

    wrong = api(client, "post", "/api/v1/auth/verify-otp", json={"otp_id": otp_id, "code": "000000"})
    assert wrong.status_code == 400

    ok = api(client, "post", "/api/v1/auth/verify-otp", json={"otp_id": otp_id, "code": code})
    assert ok.status_code == 200

    me = api(client, "get", "/api/v1/auth/me")
    assert me.get_json()["user"]["role"] == "student"

    resp = api(client, "get", "/api/v1/students/me")
    assert resp.status_code == 200


def test_otp_single_use(client, ids):
    resp = signup(client)
    body = resp.get_json()
    api(client, "post", "/api/v1/auth/verify-otp", json={"otp_id": body["otp_id"], "code": body["debug_otp"]})
    again = api(client, "post", "/api/v1/auth/verify-otp", json={"otp_id": body["otp_id"], "code": body["debug_otp"]})
    assert again.status_code == 400


def test_login_rate_limit(client, ids):
    for _ in range(5):
        resp = api(client, "post", "/api/v1/auth/login", json={"identifier": "student1@example.edu.in", "password": "wrong"})
        assert resp.status_code == 401
    resp = api(client, "post", "/api/v1/auth/login", json={"identifier": "student1@example.edu.in", "password": DEV_PASSWORD})
    assert resp.status_code == 429


def test_staff_login_requires_2fa(client, app, ids):
    resp = api(client, "post", "/api/v1/auth/login", json={"identifier": "uni@example.edu.in", "password": DEV_PASSWORD})
    assert resp.status_code == 200
    assert resp.get_json()["two_fa_required"] is True

    bad = api(client, "post", "/api/v1/auth/verify-2fa", json={"code": "000000"})
    assert bad.status_code == 401

    user = ids["uni_admin"]
    from app.extensions import db
    from app.models.user import User

    with app.app_context():
        secret = db.session.get(User, user).twofa_secret
    code = pyotp.TOTP(secret).now()
    ok = api(client, "post", "/api/v1/auth/verify-2fa", json={"code": code})
    assert ok.status_code == 200
    assert ok.get_json()["user"]["role"] == "university_admin"


def test_csrf_required_for_state_changes(client, ids):
    resp = client.post("/api/v1/auth/login", json={"identifier": "student1@example.edu.in", "password": DEV_PASSWORD})
    assert resp.status_code == 400
