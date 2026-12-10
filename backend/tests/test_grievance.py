import pytest

from conftest import api, login, make_cell_officer, make_colleges


@pytest.fixture()
def ids(app):
    ids = make_colleges(app)
    ids["cell_officer"] = make_cell_officer(app)
    return ids


def test_ticket_created_and_numbered(client, ids):
    login(client, "student1@example.edu.in")
    resp = api(client, "post", "/api/v1/grievances", json={
        "category": "examination", "subject": "Result not shown", "detail": "Semester 1 result missing",
    })
    assert resp.status_code == 201
    assert resp.get_json()["grievance"]["ticket_no"].startswith("GRV-")


def test_sensitive_category_hidden_from_general_queue(client, ids):
    login(client, "student1@example.edu.in")
    resp = api(client, "post", "/api/v1/grievances", json={
        "category": "anti_ragging", "subject": "Ragging incident",
    })
    assert resp.status_code == 201
    body = resp.get_json()["grievance"]
    assert "1800-180-5522" in body["note"]

    # university admin (general oversight) must NOT see it
    login(client, "uni@example.edu.in")
    listing = api(client, "get", "/api/v1/admin/grievances").get_json()["grievances"]
    assert all(g["category"] != "anti_ragging" for g in listing)

    # college admin must NOT see it either
    login(client, "admin.a@example.edu.in")
    listing = api(client, "get", "/api/v1/admin/grievances").get_json()["grievances"]
    assert all(g["category"] != "anti_ragging" for g in listing)

    # the designated committee officer sees it
    login(client, "cell@example.edu.in")
    listing = api(client, "get", "/api/v1/admin/grievances").get_json()["grievances"]
    assert any(g["category"] == "anti_ragging" for g in listing)


def test_sensitive_grievance_update_restricted(client, ids):
    login(client, "student1@example.edu.in")
    ticket = api(client, "post", "/api/v1/grievances", json={
        "category": "sexual_harassment", "subject": "Harassment complaint",
    }).get_json()["grievance"]["ticket_no"]
    grievance_id = 1
    login(client, "admin.a@example.edu.in")
    resp = api(client, "post", "/api/v1/admin/grievances/1", json={"status": "resolved"})
    assert resp.status_code == 403
    login(client, "cell@example.edu.in")
    resp = api(client, "post", "/api/v1/admin/grievances/1", json={"status": "in_progress", "escalate": True})
    assert resp.status_code == 200
    assert resp.get_json()["grievance"]["escalated"] is True


def test_student_sees_own_grievances_only(client, ids):
    login(client, "student1@example.edu.in")
    api(client, "post", "/api/v1/grievances", json={"category": "hostel", "subject": "Water issue"})
    login(client, "student2@example.edu.in")
    mine = api(client, "get", "/api/v1/grievances/mine").get_json()["grievances"]
    assert all(g["subject"] != "Water issue" for g in mine)
