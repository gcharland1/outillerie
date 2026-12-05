import re
from decimal import Decimal
from io import BytesIO

import pytest
from sqlalchemy import select, text

from app import geocoding
from app.extensions import db
from models import ContactDistance, ContactRelation, User
from tests.conftest import USER_PASSWORD, log_in_with_page_token, login
from tests.factories import make_contact_relation, make_contact_request
from tests.test_profile import (
    account,
    field_value,
    in_thread,
    page_text,
    set_account,
    waits_for_a_lock,
)

SAVED = "Votre adresse a été enregistrée"
REMOVED = "Votre adresse a été retirée"
NOT_FOUND = "Adresse introuvable. Vérifiez le numéro civique, la rue et la municipalité."
UNAVAILABLE = "La vérification de l'adresse est impossible pour le moment. Réessayez plus tard."
FORM = {
    "civic_number": "12",
    "unit": "",
    "street": "rue des Érables",
    "municipality": "Québec",
    "province": "QC",
    "postal_code": "G1A 1A1",
}
# Where the fake Nominatim finds every address unless a test says otherwise.
ERABLES = (Decimal("46.812"), Decimal("-71.208"))
LEVIS = {
    "civic_number": "8",
    "street": "avenue du Parc",
    "municipality": "Lévis",
    "province": "QC",
    "postal_code": "G6V 2B3",
    "latitude": Decimal("46.803"),
    "longitude": Decimal("-71.177"),
}


@pytest.fixture
def ids(mock_app, user, bob, carole):
    with mock_app.app_context():
        return {
            email.partition("@")[0]: db.session.scalar(select(User.id).where(User.email == email))
            for email in (user, bob, carole)
        }


@pytest.fixture
def as_alice(mock_app, ids):
    return login(mock_app.test_client(), "alice@example.com")


def send(client, **fields):
    return client.post("/profile/adresse", data={**FORM, **fields})


def place(mock_app, account_id):
    with mock_app.app_context():
        user = db.session.get(User, account_id)
        return {
            "civic_number": user.civic_number,
            "unit": user.unit,
            "street": user.street,
            "municipality": user.municipality,
            "province": user.province,
            "postal_code": user.postal_code,
            "coordinates": (user.latitude, user.longitude),
        }


def distance(mock_app, first_id, second_id):
    with mock_app.app_context():
        user_a_id, user_b_id = ContactRelation.pair(first_id, second_id)
        return db.session.scalar(
            select(ContactDistance.meters).where(
                ContactDistance.user_a_id == user_a_id, ContactDistance.user_b_id == user_b_id
            )
        )


def relate(mock_app, first_id, second_id):
    with mock_app.app_context():
        make_contact_relation(first_id, second_id)


def expected_meters(first, second):
    return geocoding.distance_meters(geocoding.Location(*first), geocoding.Location(*second))


LEVIS_POINT = (LEVIS["latitude"], LEVIS["longitude"])


# Profil réservé à un utilisateur connecté


@pytest.mark.parametrize("path", ["/profile/adresse", "/profile/adresse/retirer"])
def test_visitor_cannot_open_the_address_pages(client, path):
    response = client.get(path)

    assert response.status_code == 302
    assert response.headers["Location"].startswith("/login")


@pytest.mark.parametrize("path", ["/profile/adresse", "/profile/adresse/retirer"])
def test_visitor_posts_to_the_address_pages_change_nothing(mock_app, ids, csrf_client, path):
    set_account(mock_app, ids["alice"], address="12 rue des Érables")
    token = re.search(r'name="csrf_token" value="([^"]+)"', page_text(csrf_client.get("/login")))[1]

    response = csrf_client.post(path, data={**FORM, "csrf_token": token})

    assert response.headers["Location"].startswith("/login")
    assert account(mock_app, ids["alice"])["address"] == "12 rue des Érables"


def test_address_without_csrf_token_is_refused(mock_app, ids, csrf_client, nominatim):
    log_in_with_page_token(csrf_client, "alice@example.com", USER_PASSWORD)

    assert send(csrf_client).status_code == 400
    assert csrf_client.post("/profile/adresse/retirer").status_code == 400
    assert place(mock_app, ids["alice"])["civic_number"] is None


# Page de l'adresse, Attribution OpenStreetMap


def test_first_address_page(as_alice):
    text = page_text(as_alice.get("/profile/adresse"))

    for field in ("civic_number", "unit", "street", "municipality", "postal_code"):
        assert field_value(text, field) == ""
    assert '<option value="QC" selected>Québec</option>' in text
    assert text.count("<option") == 13
    assert 'method="post"' in text
    assert '<button type="submit" class="button primary">Enregistrer</button>' in text
    assert '<a class="button" href="/profile">Annuler</a>' in text
    assert (
        '© <a href="https://www.openstreetmap.org/copyright">contributeurs OpenStreetMap</a>'
        in text
    )


def test_page_holds_the_current_address(mock_app, ids, as_alice):
    set_account(mock_app, ids["alice"], **{**LEVIS, "unit": "3", "province": "ON"})

    text = page_text(as_alice.get("/profile/adresse"))

    assert field_value(text, "civic_number") == "8"
    assert field_value(text, "unit") == "3"
    assert field_value(text, "street") == "avenue du Parc"
    assert field_value(text, "municipality") == "Lévis"
    assert field_value(text, "postal_code") == "G6V 2B3"
    assert '<option value="ON" selected>Ontario</option>' in text


# Validation des champs de l'adresse, Code postal et province


def test_missing_civic_number_is_refused_without_a_search(mock_app, ids, as_alice, nominatim):
    text = page_text(send(as_alice, civic_number="  "))

    assert "Le numéro civique est obligatoire." in text
    assert field_value(text, "street") == "rue des Érables"
    assert nominatim.requests == []
    assert place(mock_app, ids["alice"])["civic_number"] is None


def test_empty_form_lists_every_error_and_removes_nothing(mock_app, ids, as_alice, nominatim):
    set_account(mock_app, ids["alice"], address="12 rue des Érables")
    empty = dict.fromkeys(FORM, "")

    text = page_text(as_alice.post("/profile/adresse", data=empty))

    for message in (
        "Le numéro civique est obligatoire.",
        "La rue est obligatoire.",
        "La municipalité est obligatoire.",
        "Le code postal doit avoir la forme A1A 1A1.",
    ):
        assert message in text
    assert account(mock_app, ids["alice"])["address"] == "12 rue des Érables"
    assert nominatim.requests == []


@pytest.mark.parametrize(
    ("field", "length", "message"),
    [
        ("civic_number", 11, "Le numéro civique ne doit pas dépasser 10 caractères."),
        ("unit", 11, "L'unité ne doit pas dépasser 10 caractères."),
        ("street", 121, "La rue ne doit pas dépasser 120 caractères."),
        ("municipality", 101, "La municipalité ne doit pas dépasser 100 caractères."),
    ],
)
def test_too_long_field_is_refused(mock_app, ids, as_alice, nominatim, field, length, message):
    text = page_text(send(as_alice, **{field: "1" * length}))

    assert message in text
    assert nominatim.requests == []


@pytest.mark.parametrize("postal_code", ["12345", "G\u0661A 1A1"])
def test_malformed_postal_code_is_refused(as_alice, nominatim, postal_code):
    text = page_text(send(as_alice, postal_code=postal_code))

    assert "Le code postal doit avoir la forme A1A 1A1." in text
    assert nominatim.requests == []


def test_postal_code_is_normalized(mock_app, ids, as_alice, nominatim):
    send(as_alice, postal_code=" g1a1a1 ")

    assert place(mock_app, ids["alice"])["postal_code"] == "G1A 1A1"


def test_unknown_province_is_refused(as_alice, nominatim):
    text = page_text(send(as_alice, province="XX"))

    assert "Choisissez une province ou un territoire de la liste." in text
    assert nominatim.requests == []


# Vérification de l'adresse par OpenStreetMap, Vérification impossible


def test_found_address_is_saved(mock_app, ids, as_alice, nominatim):
    response = send(as_alice, unit="3")

    assert response.headers["Location"] == "/profile"
    assert place(mock_app, ids["alice"]) == {
        "civic_number": "12",
        "unit": "3",
        "street": "rue des Érables",
        "municipality": "Québec",
        "province": "QC",
        "postal_code": "G1A 1A1",
        "coordinates": ERABLES,
    }


def test_address_not_found_keeps_the_previous_one(mock_app, ids, as_alice, nominatim):
    set_account(mock_app, ids["alice"], **LEVIS)
    nominatim.results = [{"lat": "46.8", "lon": "-71.2", "address": {"road": "rue des Érables"}}]

    text = page_text(send(as_alice))

    assert NOT_FOUND in text
    assert field_value(text, "street") == "rue des Érables"
    assert place(mock_app, ids["alice"])["street"] == "avenue du Parc"


@pytest.mark.parametrize("error", [TimeoutError("timed out"), OSError("unreachable")])
def test_unavailable_verification_keeps_the_previous_address(
    mock_app, ids, as_alice, nominatim, error
):
    set_account(mock_app, ids["alice"], **LEVIS)
    nominatim.error = error

    text = page_text(send(as_alice))

    assert UNAVAILABLE in text
    assert place(mock_app, ids["alice"])["street"] == "avenue du Parc"


def test_unreadable_answer_is_unavailable(mock_app, ids, as_alice, monkeypatch):
    monkeypatch.setattr(geocoding, "urlopen", lambda request, timeout: BytesIO(b"<html>"))

    assert UNAVAILABLE in page_text(send(as_alice))


def test_failed_verification_logs_no_address(as_alice, nominatim, caplog):
    nominatim.error = OSError("https://nominatim.openstreetmap.org/search?street=12+rue+des")

    send(as_alice)

    assert "OSError" in caplog.text
    assert "rue des" not in caplog.text and "Érables" not in caplog.text


# Enregistrement de l'adresse, Adresse inchangée sans vérification


def test_structured_address_replaces_the_text_one(mock_app, ids, as_alice, nominatim):
    set_account(mock_app, ids["alice"], address="12 rue des Érables")

    response = as_alice.post("/profile/adresse", data=FORM, follow_redirects=True)

    text = page_text(response)
    assert account(mock_app, ids["alice"])["address"] is None
    assert f'<div class="flash flash-success">{SAVED}</div>' in text
    assert '<p class="address-lines">12 rue des Érables<br>Québec QC  G1A 1A1</p>' in text
    assert "n'est pas vérifiée" not in text


def test_unit_or_postal_code_alone_is_saved_without_a_search(mock_app, ids, as_alice, nominatim):
    set_account(mock_app, ids["alice"], **LEVIS)
    levis = {field: LEVIS[field] for field in FORM if field != "unit"}

    send(as_alice, **{**levis, "unit": "3", "postal_code": "G6V 2B4"})

    stored = place(mock_app, ids["alice"])
    assert (stored["unit"], stored["postal_code"]) == ("3", "G6V 2B4")
    assert stored["coordinates"] == LEVIS_POINT
    assert nominatim.requests == []


def test_account_deleted_during_the_verification_saves_nothing(
    mock_app, ids, as_alice, nominatim, monkeypatch
):
    with mock_app.app_context():
        engine = db.engine
    answer = nominatim.urlopen

    def delete_meanwhile(request, timeout):
        with engine.begin() as connection:
            connection.execute(
                text('UPDATE "user" SET deleted_at = now() WHERE id = :id'), {"id": ids["alice"]}
            )
        return answer(request, timeout)

    monkeypatch.setattr(geocoding, "urlopen", delete_meanwhile)

    response = send(as_alice)

    assert response.headers["Location"].startswith("/login")
    assert place(mock_app, ids["alice"])["civic_number"] is None


def test_contact_accepted_while_saving_gets_a_distance(mock_app, ids, as_alice, nominatim):
    set_account(mock_app, ids["carole"], **LEVIS)
    with mock_app.app_context():
        engine = db.engine

    with engine.connect() as acceptance:
        # What an acceptance holds: the accounts' shared locks, then the new relation.
        acceptance.execute(
            text('SELECT id FROM "user" WHERE id IN (:a, :c) ORDER BY id FOR SHARE'),
            {"a": ids["alice"], "c": ids["carole"]},
        )
        a, b = ContactRelation.pair(ids["alice"], ids["carole"])
        acceptance.execute(
            text("INSERT INTO contact_relation (user_a_id, user_b_id) VALUES (:a, :b)"),
            {"a": a, "b": b},
        )
        thread, results = in_thread(lambda: send(as_alice))
        try:
            assert waits_for_a_lock(mock_app, thread)
            acceptance.commit()
        finally:
            acceptance.rollback()
            thread.join(10)

    assert results[0].headers["Location"] == "/profile"
    assert distance(mock_app, ids["alice"], ids["carole"]) == expected_meters(ERABLES, LEVIS_POINT)


# Confirmation du retrait de l'adresse, Retrait de l'adresse


def test_removal_confirmation_page(mock_app, ids, as_alice):
    set_account(mock_app, ids["alice"], address="12 rue des Érables")

    text = page_text(as_alice.get("/profile/adresse/retirer"))

    assert "Retirer votre adresse ?" in text
    assert "Votre adresse et les distances avec vos contacts seront effacées." in text
    assert '<button type="submit" class="button error">Retirer mon adresse</button>' in text
    assert '<a class="button" href="/profile">Annuler</a>' in text


def test_removal_confirmation_without_address_goes_back(as_alice):
    assert as_alice.get("/profile/adresse/retirer").headers["Location"] == "/profile"


def test_removal_erases_address_coordinates_and_distances(mock_app, ids, as_alice):
    set_account(mock_app, ids["alice"], **LEVIS, address="vieille adresse")
    set_account(mock_app, ids["bob"], **LEVIS)
    relate(mock_app, ids["alice"], ids["bob"])
    with mock_app.app_context():
        db.session.add(ContactDistance.between(ids["alice"], ids["bob"], 0))
        db.session.commit()

    response = as_alice.post("/profile/adresse/retirer", follow_redirects=True)

    text = page_text(response)
    stored = place(mock_app, ids["alice"])
    assert stored == {
        "civic_number": None,
        "unit": None,
        "street": None,
        "municipality": None,
        "province": None,
        "postal_code": None,
        "coordinates": (None, None),
    }
    assert account(mock_app, ids["alice"])["address"] is None
    assert distance(mock_app, ids["alice"], ids["bob"]) is None
    assert f'<div class="flash flash-success">{REMOVED}</div>' in text
    assert "<p>Aucune adresse</p>" in text


def test_removal_of_the_text_address(mock_app, ids, as_alice):
    set_account(mock_app, ids["alice"], address="12 rue des Érables")

    as_alice.post("/profile/adresse/retirer")

    assert account(mock_app, ids["alice"])["address"] is None


def test_second_removal_changes_nothing(as_alice):
    response = as_alice.post("/profile/adresse/retirer", follow_redirects=True)

    assert response.request.path == "/profile"
    assert REMOVED not in page_text(response)


# Distance entre deux contacts, Fin d'une distance


def test_saving_records_the_distance_to_contacts_with_an_address(
    mock_app, ids, as_alice, nominatim
):
    set_account(mock_app, ids["bob"], **LEVIS)
    relate(mock_app, ids["alice"], ids["bob"])
    relate(mock_app, ids["alice"], ids["carole"])

    send(as_alice)

    assert distance(mock_app, ids["alice"], ids["bob"]) == expected_meters(ERABLES, LEVIS_POINT)
    assert distance(mock_app, ids["alice"], ids["carole"]) is None


def test_new_address_replaces_the_distance(mock_app, ids, as_alice, nominatim):
    set_account(mock_app, ids["bob"], **LEVIS)
    relate(mock_app, ids["alice"], ids["bob"])
    send(as_alice)

    nominatim.found("46.803", "-71.177")
    send(as_alice, civic_number="8", street="avenue du Parc", municipality="Lévis")

    assert distance(mock_app, ids["alice"], ids["bob"]) == 0


def test_accepting_a_contact_records_the_distance_without_a_search(mock_app, ids, nominatim):
    set_account(mock_app, ids["alice"], **LEVIS)
    set_account(mock_app, ids["bob"], **{**LEVIS, "civic_number": "10"})
    with mock_app.app_context():
        request_id = make_contact_request(ids["alice"], ids["bob"]).id
    as_bob = login(mock_app.test_client(), "bob@example.com")

    as_bob.post(f"/contacts/requests/{request_id}/accept")

    assert distance(mock_app, ids["alice"], ids["bob"]) == 0
    assert nominatim.requests == []


def test_accepting_a_contact_without_address_records_nothing(mock_app, ids):
    set_account(mock_app, ids["alice"], **LEVIS)
    with mock_app.app_context():
        request_id = make_contact_request(ids["alice"], ids["bob"]).id
    as_bob = login(mock_app.test_client(), "bob@example.com")

    as_bob.post(f"/contacts/requests/{request_id}/accept")

    assert distance(mock_app, ids["alice"], ids["bob"]) is None


def test_removing_a_contact_removes_the_distance(mock_app, ids, as_alice):
    relate(mock_app, ids["alice"], ids["bob"])
    with mock_app.app_context():
        db.session.add(ContactDistance.between(ids["alice"], ids["bob"], 2500))
        db.session.commit()

    as_alice.post(f"/contacts/{ids['bob']}/remove")

    assert distance(mock_app, ids["alice"], ids["bob"]) is None


def test_contacts_saving_at_once_get_both_new_addresses(mock_app, ids, as_alice, nominatim):
    set_account(mock_app, ids["bob"], **{**LEVIS, "civic_number": "1"})
    relate(mock_app, ids["alice"], ids["bob"])
    with mock_app.app_context():
        engine = db.engine
    moved = (Decimal("46.900"), Decimal("-71.300"))

    with engine.connect() as bob_saving:
        bob_saving.execute(
            text('UPDATE "user" SET latitude = :lat, longitude = :lon WHERE id = :id'),
            {"lat": moved[0], "lon": moved[1], "id": ids["bob"]},
        )
        thread, results = in_thread(lambda: send(as_alice))
        try:
            assert waits_for_a_lock(mock_app, thread)
            bob_saving.commit()
        finally:
            bob_saving.rollback()
            thread.join(10)

    assert results[0].headers["Location"] == "/profile"
    assert distance(mock_app, ids["alice"], ids["bob"]) == expected_meters(ERABLES, moved)


def test_distance_and_address_are_never_shown_to_a_contact(mock_app, ids, nominatim):
    set_account(mock_app, ids["bob"], **LEVIS)
    relate(mock_app, ids["alice"], ids["bob"])
    with mock_app.app_context():
        db.session.add(ContactDistance.between(ids["alice"], ids["bob"], 2468))
        db.session.commit()
    as_alice = login(mock_app.test_client(), "alice@example.com")

    for path in (f"/contacts/{ids['bob']}", "/contacts"):
        text = page_text(as_alice.get(path))
        assert "avenue du Parc" not in text and "2468" not in text and "G6V" not in text


def test_saving_does_not_deadlock_with_a_contact_deletion(mock_app, ids, as_alice, nominatim):
    relate(mock_app, ids["alice"], ids["bob"])
    with mock_app.app_context():
        engine = db.engine

    with engine.connect() as deletion:
        # What Bob's deletion holds, then does: his account's lock, then an email to Alice.
        deletion.execute(
            text('SELECT id FROM "user" WHERE id = :id FOR UPDATE'), {"id": ids["bob"]}
        )
        thread, results = in_thread(lambda: send(as_alice))
        try:
            assert waits_for_a_lock(mock_app, thread)
            deletion.execute(
                text("INSERT INTO outgoing_email (kind, recipient_id) VALUES ('test', :id)"),
                {"id": ids["alice"]},
            )
            deletion.commit()
        finally:
            deletion.rollback()
            thread.join(10)

    assert results[0].headers["Location"] == "/profile"
