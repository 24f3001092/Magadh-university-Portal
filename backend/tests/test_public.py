import pytest

from conftest import make_colleges


def test_home_renders_with_banner(client):
    resp = client.get("/")
    html = resp.get_data(as_text=True)
    assert resp.status_code == 200
    assert "Prototype. Not an official Magadh University website." in html


def test_college_directory_lists_and_searches(client, app):
    make_colleges(app)
    resp = client.get("/colleges")
    html = resp.get_data(as_text=True)
    assert "College A" in html
    assert "College B" in html

    resp = client.get("/colleges?q=College+B")
    html = resp.get_data(as_text=True)
    assert "College B" in html
    assert "College A" not in html


def test_college_directory_filter_by_district(client, app):
    make_colleges(app)
    resp = client.get("/colleges?district=Nalanda")
    html = resp.get_data(as_text=True)
    assert "College B" in html
    assert "College A" not in html


def test_college_directory_empty_state(client, app):
    resp = client.get("/colleges?q=zzzz")
    html = resp.get_data(as_text=True)
    assert "No colleges matched" in html or "महाविद्यालय नहीं मिला" in html


def test_unverified_college_hides_contacts_on_public_page(client, app):
    make_colleges(app)
    resp = client.get("/colleges/college-a")
    html = resp.get_data(as_text=True)
    assert "+91 9000000101" in html  # verified: contacts shown

    resp = client.get("/colleges/college-b")
    html = resp.get_data(as_text=True)
    assert "not yet verified" in html


def test_language_switch_hindi(client, app):
    make_colleges(app)
    resp = client.get("/colleges?lang=hi")
    html = resp.get_data(as_text=True)
    assert 'lang="hi"' in html
    assert "महाविद्यालय" in html


def test_static_pages_render(client):
    for slug in ("about", "administration", "academics", "admission-examination",
                 "student-cells", "iqac", "nirf", "nep", "alumni", "tenders",
                 "gallery", "feedback", "contact", "privacy", "terms", "refund-policy"):
        resp = client.get(f"/{slug}")
        assert resp.status_code == 200, slug


def test_samarth_link_present_not_recollected(client):
    html = client.get("/admission-examination").get_data(as_text=True)
    assert "magadhuniversityadm.samarth.edu.in" in html
    assert "sportal.magadhuniversity.ac.in" in html
    assert "does not collect admission applications" in html


def test_contact_page_shows_official_emails(client):
    html = client.get("/contact").get_data(as_text=True)
    for email in (
        "contact@magadhuniversity.ac.in",
        "info@magadhuniversity.ac.in",
        "registrar-mu-bih@nic.in",
        "muexambodhgaya@gmail.com",
    ):
        assert email in html


def test_404_page(client):
    resp = client.get("/no-such-page")
    assert resp.status_code == 404
    assert "Prototype. Not an official Magadh University website." in resp.get_data(as_text=True)


def test_public_api_colleges(client, app):
    make_colleges(app)
    resp = client.get("/api/v1/colleges")
    body = resp.get_json()
    assert body["count"] == 2
    resp = client.get("/api/v1/colleges/college-a")
    college = resp.get_json()["college"]
    assert college["phone"] == "+91 9000000101"
    resp = client.get("/api/v1/colleges/college-b")
    college = resp.get_json()["college"]
    assert "phone" not in college
