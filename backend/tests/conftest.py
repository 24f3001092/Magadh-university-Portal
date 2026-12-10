import io

import pytest

from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models.college import College, CollegeCourse
from app.models.importing import StudentRecord
from app.models.user import User
from app.services.security import hash_password

DEV_PASSWORD = "ChangeMe#2024"


@pytest.fixture()
def app():
    app = create_app(TestConfig())
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def get_csrf(client):
    resp = client.get("/api/v1/csrf")
    token = resp.get_json()["csrf_token"]
    client._csrf = token
    return token


def api(client, method, path, **kwargs):
    token = getattr(client, "_csrf", None) or get_csrf(client)
    headers = kwargs.pop("headers", {})
    headers["X-CSRF-Token"] = token
    if method == "post" and "json" in kwargs:
        headers["Content-Type"] = "application/json"
    return getattr(client, method)(path, headers=headers, **kwargs)


def make_colleges(app):
    with app.app_context():
        college_a = College(
            slug="college-a", name_en="College A", code="A-100", type="affiliated",
            district="Gaya", verified=True, phone="+91 9000000101",
        )
        college_b = College(
            slug="college-b", name_en="College B", code="B-200", type="constituent",
            district="Nalanda", verified=False,
        )
        db.session.add_all([college_a, college_b])
        db.session.flush()
        db.session.add(CollegeCourse(college_id=college_a.id, name_en="B.A.", level="Undergraduate", seats=100, vacancies=2))
        db.session.add(StudentRecord(registration_no="MU-REG-0001", name_en="Student One", college_id=college_a.id, email="s1@example.edu.in", phone="+91 9111100001"))
        db.session.add(StudentRecord(registration_no="MU-REG-0002", name_en="Student Two", college_id=college_b.id, email="s2@example.edu.in", phone="+91 9111100002"))
        db.session.add(StudentRecord(registration_no="MU-REG-0003", name_en="Student Three", college_id=college_a.id, email="s3@example.edu.in", phone="+91 9111100003"))
        users = {
            "admin_a": User(name="Admin A", email="admin.a@example.edu.in", role="college_admin", college_id=college_a.id, password_hash=hash_password(DEV_PASSWORD), is_active=True),
            "admin_b": User(name="Admin B", email="admin.b@example.edu.in", role="college_admin", college_id=college_b.id, password_hash=hash_password(DEV_PASSWORD), is_active=True),
            "staff_a": User(name="Staff A", email="staff.a@example.edu.in", role="college_staff", college_id=college_a.id, password_hash=hash_password(DEV_PASSWORD), is_active=True),
            "uni_admin": User(name="Uni Admin", email="uni@example.edu.in", role="university_admin", password_hash=hash_password(DEV_PASSWORD), is_active=True, twofa_secret="KRSXG5CTMVRXEZLUKRSXG5CTMVRXEZLU", twofa_enabled=True),
            "student_1": User(name="Student One", email="student1@example.edu.in", role="student", registration_no="MU-REG-0001", password_hash=hash_password(DEV_PASSWORD), is_active=True),
            "student_2": User(name="Student Two", email="student2@example.edu.in", role="student", registration_no="MU-REG-0002", password_hash=hash_password(DEV_PASSWORD), is_active=True),
        }
        db.session.add_all(users.values())
        db.session.commit()
        ids = {k: v.id for k, v in users.items()}
        ids["college_a"] = college_a.id
        ids["college_b"] = college_b.id
        for record in db.session.query(StudentRecord).all():
            ids[f"record_{record.registration_no[-1]}"] = record.id
        return ids


def login(client, email, password=DEV_PASSWORD):
    resp = api(client, "post", "/api/v1/auth/login", json={"identifier": email, "password": password})
    body = resp.get_json(silent=True) or {}
    if body.get("two_fa_required"):
        import pyotp

        from app.models.user import User

        user = db.session.query(User).filter(User.email == email).first()
        code = pyotp.TOTP(user.twofa_secret).now()
        api(client, "post", "/api/v1/auth/verify-2fa", json={"code": code})
    return client


def csv_file(text: bytes):
    return {"file": (io.BytesIO(text), "colleges.csv")}


def make_services(app):
    import json

    from app.models.services import ServiceDef

    with app.app_context():
        migration = ServiceDef(
            slug="migration-certificate", name_en="Migration Certificate",
            fields=json.dumps([{"key": "purpose", "label_en": "Purpose", "type": "text", "required": True}]),
            required_documents=json.dumps(["Last marksheet copy"]),
            fee_minor=50000, fee_head="university",
            approval_steps=json.dumps(["college", "university"]),
            output_document="Migration certificate PDF", processing_days=15,
        )
        correction = ServiceDef(
            slug="marksheet-correction-slip", name_en="Marksheet Correction Slip",
            fields=json.dumps([{"key": "correction_detail", "label_en": "Detail", "type": "text", "required": True}]),
            fee_minor=0, fee_head="university",
            approval_steps=json.dumps(["college", "university"]),
            output_document="Correction slip", processing_days=20,
        )
        duplicate = ServiceDef(
            slug="duplicate-marksheet", name_en="Duplicate Marksheet",
            fields=json.dumps([{"key": "session", "label_en": "Session", "type": "text", "required": True},
                               {"key": "contact_email", "label_en": "Email", "type": "email", "required": True}]),
            fee_minor=50000, fee_head="university",
            approval_steps=json.dumps(["university"]),
            output_document="Duplicate marksheet PDF", processing_days=20,
        )
        noc = ServiceDef(
            slug="college-noc-affiliation", name_en="College NOC / affiliation application",
            category="institution",
            fields=json.dumps([{"key": "request_detail", "label_en": "Details", "type": "text", "required": True},
                               {"key": "contact_email", "label_en": "Email", "type": "email", "required": True},
                               {"key": "contact_phone", "label_en": "Phone", "type": "phone", "required": True}]),
            fee_minor=1000000, fee_head="university",
            approval_steps=json.dumps(["university"]),
            output_document="NOC letter", processing_days=45,
        )
        db.session.add_all([migration, correction, duplicate, noc])
        db.session.commit()
        return {s.slug: s.id for s in (migration, correction, duplicate, noc)}


def make_cell_officer(app):
    from app.models.user import User
    from app.services.security import hash_password

    with app.app_context():
        user = User(name="Cell Officer", email="cell@example.edu.in", role="cell_officer",
                    password_hash=hash_password(DEV_PASSWORD), is_active=True)
        db.session.add(user)
        db.session.commit()
        return user.id
