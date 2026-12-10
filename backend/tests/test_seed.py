from app.seed.seed import run as run_seed


def seed(client, app):
    run_seed(app)


def test_seed_covers_five_districts(client, app):
    seed(client, app)
    html = client.get("/colleges").get_data(as_text=True)
    for district in ("Gaya", "Nalanda", "Arwal", "Jehanabad"):
        assert district in html
    for district in ("Aurangabad", "Nawada"):
        assert district in html


def test_seed_includes_seven_new_gaya_colleges(client, app):
    seed(client, app)
    for slug in (
        "atri-degree-college",
        "banke-bazar-degree-college",
        "dumaria-degree-college",
        "konch-degree-college",
        "mohanpur-degree-college",
        "mohra-degree-college",
        "neemchak-bathani-degree-college",
    ):
        resp = client.get(f"/colleges/{slug}")
        assert resp.status_code == 200, slug
        assert "not yet verified" in resp.get_data(as_text=True)


def test_seed_college_types_represented(client, app):
    seed(client, app)
    html = client.get("/colleges").get_data(as_text=True)
    for type_label in ("constituent", "law", "minority", "vocational", "bed"):
        assert type_label in html
