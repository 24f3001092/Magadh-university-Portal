import json

import pytest

from conftest import api, login, make_colleges


@pytest.fixture()
def ids(app):
    return make_colleges(app)


def test_tender_created_and_listed_publicly(client, ids):
    login(client, "uni@example.edu.in")
    resp = api(client, "post", "/api/v1/tenders", json={
        "title_en": "Cleaning services for campus",
        "title_hi": "परिसर हेतु सफ़ाई सेवाएँ",
        "description_en": "Sealed tenders invited. Prototype sample.",
        "closes_at": "2030-01-01T00:00:00",
    })
    assert resp.status_code == 201

    html = client.get("/tenders").get_data(as_text=True)
    assert "Cleaning services for campus" in html
    html = client.get("/tenders?lang=hi").get_data(as_text=True)
    assert "सफ़ाई सेवाएँ" in html


def test_alumni_optin_directory(client, ids):
    login(client, "student1@example.edu.in")
    resp = api(client, "put", "/api/v1/alumni/profile", json={
        "batch_year": 2020, "organisation": "Example Org", "is_public": True,
    })
    assert resp.status_code == 200

    login(client, "student2@example.edu.in")
    api(client, "put", "/api/v1/alumni/profile", json={
        "batch_year": 2021, "organisation": "Private Org", "is_public": False,
    })

    directory = client.get("/api/v1/alumni/directory").get_json()["alumni"]
    names = [a["name"] for a in directory]
    assert "Student One" in names
    assert "Student Two" not in names


def test_admin_reports_summary(client, ids):
    login(client, "uni@example.edu.in")
    resp = api(client, "get", "/api/v1/admin/reports/summary")
    assert resp.status_code == 200
    body = resp.get_json()
    assert "applications_by_state" in body
    assert "payments" in body
    assert "grievances_by_category" in body

    login(client, "student1@example.edu.in")
    resp = api(client, "get", "/api/v1/admin/reports/summary")
    assert resp.status_code == 403


def test_accessibility_basics(client, ids):
    html = client.get("/").get_data(as_text=True)
    assert "<html lang=" in html
    assert 'class="skip-link"' in html
    assert "Prototype. Not an official Magadh University website." in html
    colleges_html = client.get("/colleges").get_data(as_text=True)
    assert "<label" in colleges_html
    assert "aria-label" in colleges_html or "aria-current" in colleges_html


def test_error_states_present(client, ids):
    resp = client.get("/colleges?q=zzzznothing")
    assert "No colleges matched" in resp.get_data(as_text=True) or "महाविद्यालय नहीं मिला" in resp.get_data(as_text=True)
