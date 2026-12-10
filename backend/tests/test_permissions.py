import io

import pytest

from conftest import api, login, make_colleges


@pytest.fixture()
def ids(app):
    return make_colleges(app)


def test_college_admin_cannot_read_other_college(client, ids):
    login(client, "admin.b@example.edu.in")
    resp = api(
        client,
        "put",
        f"/api/v1/admin/colleges/{ids['college_a']}",
        json={"name_en": "Hacked A"},
    )
    assert resp.status_code == 403
    resp = api(client, "put", f"/api/v1/admin/colleges/{ids['college_b']}", json={"name_en": "College B Updated"})
    assert resp.status_code == 200
    assert resp.get_json()["college"]["name_en"] == "College B Updated"


def test_college_staff_cannot_edit_other_college(client, ids):
    login(client, "staff.a@example.edu.in")
    resp = api(client, "put", f"/api/v1/admin/colleges/{ids['college_b']}", json={"name_en": "X"})
    assert resp.status_code == 403


def test_university_admin_can_edit_any_college(client, ids):
    login(client, "uni@example.edu.in")
    resp = api(client, "put", f"/api/v1/admin/colleges/{ids['college_a']}", json={"name_en": "College A Renamed"})
    assert resp.status_code == 200


def test_student_cannot_open_other_students_record(client, ids):
    login(client, "student1@example.edu.in")
    other = ids["record_2"]
    resp = api(client, "get", f"/api/v1/students/{other}")
    assert resp.status_code == 403
    resp = api(client, "get", "/api/v1/students/me")
    assert resp.status_code == 200
    assert resp.get_json()["student"]["registration_no"] == "MU-REG-0001"


def test_college_admin_cannot_read_student_of_other_college(client, ids):
    login(client, "admin.a@example.edu.in")
    resp = api(client, "get", f"/api/v1/students/{ids['record_2']}")
    assert resp.status_code == 403


def test_anonymous_blocked_from_admin_api(client, ids):
    resp = api(client, "get", "/api/v1/admin/colleges/mine")
    assert resp.status_code == 401
    resp = api(client, "post", "/api/v1/admin/imports/preview")
    assert resp.status_code == 401


def test_import_requires_university_role(client, ids):
    login(client, "admin.a@example.edu.in")
    data = b"name_en,code,type,district,address\nX College,X-1,affiliated,Gaya,Some Road\n"
    resp = api(client, "post", "/api/v1/admin/imports/preview", data={"file": (io.BytesIO(data), "c.csv")}, content_type="multipart/form-data")
    assert resp.status_code == 403
