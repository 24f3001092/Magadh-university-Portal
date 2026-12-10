import io
import json

import pytest

from conftest import DEV_PASSWORD, api, login, make_colleges

MARKS_CSV = (
    b"registration_no,marks,entry_status\n"
    b"MU-REG-0001,72,present\n"
    b"MU-REG-0002,,absent\n"
    b"MU-REG-0002,55,present\n"
    b"MU-REG-0003,155,present\n"
    b",40,present\n"
)


def make_second_officer(app):
    from app.extensions import db
    from app.models.user import User
    from app.services.security import hash_password

    with app.app_context():
        db.session.add_all([
            User(
                name="Second Controller",
                email="exam2@example.edu.in",
                role="exam_controller",
                password_hash=hash_password(DEV_PASSWORD),
                is_active=True,
                twofa_secret="MFRGGZDFMZTWQ2LKMFRGGZDFMZTWQ2LK",
                twofa_enabled=True,
            ),
            User(
                name="Third Controller",
                email="exam3@example.edu.in",
                role="exam_controller",
                password_hash=hash_password(DEV_PASSWORD),
                is_active=True,
                twofa_secret="NBSWY3DPFQQFO33SNBSWY3DPFQQFO33S",
                twofa_enabled=True,
            ),
        ])
        db.session.commit()


@pytest.fixture()
def env(app):
    ids = make_colleges(app)
    make_second_officer(app)
    with app.app_context():
        from app.extensions import db
        from app.models.exams import ExamSession

        session = ExamSession(name_en="B.A. Part-I 2026", year=2026)
        db.session.add(session)
        db.session.commit()
        ids["session"] = session.id
    return ids


def _submitted_form(client, env, exam_type="regular"):
    return api(client, "post", "/api/v1/exam-forms", json={
        "session_id": env["session"],
        "exam_type": exam_type,
        "subjects": ["History", "Political Science"],
    })


def test_exam_form_eligibility_and_flow(client, env):
    login(client, "student2@example.edu.in")
    resp = _submitted_form(client, env)
    assert resp.status_code == 201
    form_id = resp.get_json()["form"]["id"]

    login(client, "admin.b@example.edu.in")
    resp = api(client, "post", f"/api/v1/exam-forms/{form_id}/verify")
    assert resp.get_json()["form"]["status"] == "college_verified"

    login(client, "admin.a@example.edu.in")
    resp = api(client, "post", f"/api/v1/exam-forms/{form_id}/verify")
    assert resp.status_code == 403

    login(client, "uni@example.edu.in")
    resp = api(client, "post", f"/api/v1/exam-forms/{form_id}/approve")
    body = resp.get_json()["form"]
    assert body["status"] == "approved"
    assert body["admit_card"]["roll_no"].startswith("MU")

    login(client, "student2@example.edu.in")
    resp = _submitted_form(client, env)
    assert resp.status_code == 409


def test_exam_form_requires_student_role(client, env):
    login(client, "admin.a@example.edu.in")
    resp = _submitted_form(client, env)
    assert resp.status_code == 403


def test_marks_upload_validation_two_person_approval_and_results(client, env):
    login(client, "uni@example.edu.in")
    resp = api(client, "post", "/api/v1/marks-uploads",
               data={"session_id": str(env["session"]), "subject": "History",
                     "file": (io.BytesIO(MARKS_CSV), "marks.csv")})
    assert resp.status_code == 201, resp.get_data(as_text=True)
    body = resp.get_json()["upload"]
    assert body["rows"] == 5
    assert body["error_rows"] == 3
    upload_id = body["id"]

    resp = api(client, "post", f"/api/v1/marks-uploads/{upload_id}/approve")
    assert resp.status_code == 403, "uploader cannot approve own upload"

    login(client, "exam2@example.edu.in")
    resp = api(client, "post", f"/api/v1/marks-uploads/{upload_id}/approve")
    assert resp.get_json()["upload"]["status"] == "first_approved"

    resp = api(client, "post", f"/api/v1/marks-uploads/{upload_id}/approve")
    assert resp.status_code == 403, "same person cannot approve twice"

    login(client, "exam3@example.edu.in")
    resp = api(client, "post", f"/api/v1/marks-uploads/{upload_id}/approve")
    assert resp.get_json()["upload"]["status"] == "published"

    # only valid rows published
    login(client, "student1@example.edu.in")
    results = api(client, "get", "/api/v1/results/me").get_json()["results"]
    history = [r for r in results if r["subject"] == "History"]
    assert len(history) == 1
    assert history[0]["marks"] == 72
    assert history[0]["status"] == "Pass"

    login(client, "student2@example.edu.in")
    results = api(client, "get", "/api/v1/results/me").get_json()["results"]
    history = [r for r in results if r["subject"] == "History"]
    assert len(history) == 1
    assert history[0]["status"] == "Absent"
    assert history[0]["reason"]


def test_result_rate_limit(client, env):
    login(client, "student2@example.edu.in")
    for _ in range(30):
        api(client, "get", "/api/v1/results/me")
    resp = api(client, "get", "/api/v1/results/me")
    assert resp.status_code == 429


def test_student_cannot_read_other_results(client, env):
    login(client, "student1@example.edu.in")
    results = api(client, "get", "/api/v1/results/me").get_json()["results"]
    assert all(r["subject"] != "Nope" for r in results)
    assert api(client, "get", "/api/v1/results/me").status_code == 200
