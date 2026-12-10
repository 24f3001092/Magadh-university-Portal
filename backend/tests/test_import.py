import io

import pytest

from conftest import api, login, make_colleges

BASE_CSV = b"""name_en,code,type,district,address,principal_name,principal_email,principal_phone,phone,email,website
Good College,GC-1,affiliated,Gaya,Main Road Gaya,Dr. A Kumar,a.k@example.edu.in,+91 9000011111,+91 9000011112,office@gc.example.edu.in,https://gc.example.edu.in
Bad Phone College,BP-1,affiliated,Gaya,Other Road,B. Sharma,b.s@example.edu.in,12345,,office@bp.example.edu.in,
Short Link College,SL-1,affiliated,Gaya,Third Road,C. Devi,,+91 9000011113,,office@sl.example.edu.in,https://bit.ly/xyz
Dup Code College,GC-1,constituent,Gaya,Fourth Road,D. Singh,,,,,
"""


@pytest.fixture()
def uni_client(client, app):
    make_colleges(app)
    login(client, "uni@example.edu.in")
    return client


def _preview(uni_client, data):
    resp = api(
        uni_client,
        "post",
        "/api/v1/admin/imports/preview",
        data={"file": (io.BytesIO(data), "colleges.csv")},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 201, resp.get_data(as_text=True)
    return resp.get_json()


def test_preview_flags_errors_and_duplicates(uni_client, app):
    result = _preview(uni_client, BASE_CSV)
    assert result["row_count"] == 4
    assert result["error_count"] == 2
    assert result["duplicate_count"] == 1
    statuses = {r["row_number"]: r["status"] for r in result["rows"]}
    assert statuses[3] == "error"  # invalid phone (line 3)
    assert statuses[4] == "error"  # shortened URL (line 4)
    assert statuses[5] == "duplicate"  # repeated code (line 5)
    assert statuses[2] == "ok"


def test_commit_and_rollback(uni_client, app):
    result = _preview(uni_client, BASE_CSV)
    import_id = result["id"]

    resp = api(uni_client, "post", f"/api/v1/admin/imports/{import_id}/commit")
    body = resp.get_json()
    assert body["created"] == 1
    assert body["status"] == "committed"

    with app.app_context():
        from app.extensions import db
        from app.models.college import College

        assert db.session.query(College).filter(College.slug == "good-college").first() is not None

    resp = api(uni_client, "post", f"/api/v1/admin/imports/{import_id}/commit")
    assert resp.status_code == 409

    resp = api(uni_client, "post", f"/api/v1/admin/imports/{import_id}/rollback")
    assert resp.get_json()["removed"] == 1
    assert resp.get_json()["status"] == "rolled_back"

    with app.app_context():
        from app.extensions import db
        from app.models.college import College

        assert db.session.query(College).filter(College.slug == "good-college").first() is None


def test_unverified_imported_college_hides_contacts(client, uni_client, app):
    csv_text = (
        b"name_en,code,type,district,address,phone,email\n"
        b"Hidden Contacts College,HC-1,affiliated,Gaya,Some Road,+91 9000022222,office@hc.example.edu.in\n"
    )
    result = _preview(uni_client, csv_text)
    api(uni_client, "post", f"/api/v1/admin/imports/{result['id']}/commit")

    resp = client.get("/api/v1/colleges/hidden-contacts-college")
    college = resp.get_json()["college"]
    assert college["verified"] is False
    assert "phone" not in college
    assert "email" not in college


def test_missing_required_field_rejected(uni_client, app):
    csv_text = b"name_en,code,type,district\nNo Address College,NA-1,affiliated,Gaya\n"
    result = _preview(uni_client, csv_text)
    row = result["rows"][0]
    assert row["status"] == "error"
    assert any("address" in e for e in row["errors"])
