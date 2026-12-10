import json

import pytest

from conftest import api, login, make_colleges


@pytest.fixture()
def ids(app):
    return make_colleges(app)


def test_college_admin_submits_university_admin_approves(client, ids):
    login(client, "admin.a@example.edu.in")
    resp = api(client, "post", "/api/v1/admin/college-profile/drafts", json={
        "payload": {"website": "https://college-a.example.edu.in", "phone": "+91 9000000109"},
    })
    assert resp.status_code == 201
    draft_id = resp.get_json()["draft"]["id"]
    assert resp.get_json()["draft"]["status"] == "submitted"

    login(client, "uni@example.edu.in")
    resp2 = api(client, "post", f"/api/v1/admin/college-profile/drafts/{draft_id}/review",
                json={"decision": "approve", "note": "ok"})
    assert resp2.status_code == 200, resp2.get_data(as_text=True)
    assert resp2.get_json()["draft"]["status"] == "approved"

    detail = api(client, "get", "/api/v1/colleges/college-a").get_json()["college"]
    assert detail["website"] == "https://college-a.example.edu.in"
    assert detail["phone"] == "+91 9000000109"

    versions = api(client, "get", "/api/v1/admin/colleges/1/profile-versions").get_json()["versions"]
    assert len(versions) == 1
    assert versions[0]["payload"]["phone"] == "+91 9000000109"


def test_return_for_correction_path(client, ids):
    login(client, "admin.a@example.edu.in")
    draft_id = api(client, "post", "/api/v1/admin/college-profile/drafts", json={
        "payload": {"email": "office.a@example.edu.in"},
    }).get_json()["draft"]["id"]
    login(client, "uni@example.edu.in")
    resp = api(client, "post", f"/api/v1/admin/college-profile/drafts/{draft_id}/review",
               json={"decision": "return", "note": "Use the official domain"})
    assert resp.status_code == 200
    assert resp.get_json()["draft"]["status"] == "returned"
    detail = api(client, "get", "/api/v1/colleges/college-a").get_json()["college"]
    assert detail.get("email") is None


def test_college_b_cannot_draft_for_college_a(client, ids):
    login(client, "admin.b@example.edu.in")
    resp = api(client, "post", "/api/v1/admin/college-profile/drafts", json={
        "college_id": ids["college_a"], "payload": {"name_en": "Hijacked"},
    })
    assert resp.status_code == 403


def test_college_admin_cannot_review_own_draft(client, ids):
    login(client, "admin.a@example.edu.in")
    draft_id = api(client, "post", "/api/v1/admin/college-profile/drafts", json={
        "payload": {"email": "x@example.edu.in"},
    }).get_json()["draft"]["id"]
    resp = api(client, "post", f"/api/v1/admin/college-profile/drafts/{draft_id}/review",
               json={"decision": "approve"})
    assert resp.status_code == 403


def test_setup_checklist(client, ids):
    login(client, "admin.a@example.edu.in")
    resp = api(client, "get", f"/api/v1/admin/colleges/{ids['college_a']}/checklist")
    items = {i["item"]: i["done"] for i in resp.get_json()["checklist"]}
    assert items["profile_verified"] is True   # college A is verified
    assert items["courses"] is True
    assert items["website"] is False
    login(client, "admin.b@example.edu.in")
    resp = api(client, "get", f"/api/v1/admin/colleges/{ids['college_a']}/checklist")
    assert resp.status_code == 403


def test_college_dashboard_and_notice(client, ids):
    login(client, "admin.a@example.edu.in")
    resp = api(client, "get", "/api/v1/college/dashboard")
    assert resp.status_code == 200
    assert "checklist" in resp.get_json()

    resp = api(client, "post", "/api/v1/admin/notices", json={
        "title_en": "College A library hours extended", "title_hi": "पुस्तकालय समय वृद्धि",
    })
    assert resp.status_code == 201
    resp = api(client, "post", "/api/v1/admin/notices", json={
        "title_en": "For college B", "college_id": ids["college_b"],
    })
    assert resp.status_code == 403

    # public college page shows the notice
    html = client.get("/colleges/college-a").get_data(as_text=True)
    assert "library hours extended" in html
