import logging
import re

import pytest
from sqlalchemy import func, select, text

from app import notifications
from app.extensions import db
from app.mail import mask_confirmation_tokens
from models import NotificationPreference, OutgoingEmail, User
from tests.conftest import USER_PASSWORD, login, token_in, user_id_in
from tests.factories import make_contact_request
from tests.test_session import page_text


def enabled(mock_app, email):
    with mock_app.app_context():
        return notifications.enabled_kinds(user_id_in(mock_app, email))


def enable(mock_app, email, *kinds):
    with mock_app.app_context():
        for kind in kinds:
            notifications.set_enabled(user_id_in(mock_app, email), kind, True)
        db.session.commit()


def never_seen(mock_app, email):
    with mock_app.app_context():
        db.session.execute(
            text('UPDATE "user" SET preferences_seen_at = NULL WHERE email = :email'),
            {"email": email},
        )
        db.session.commit()


def badges(text):
    return re.findall(r'<span class="badge">(\d+) ', text)


def link_token(mock_app, email, kind):
    with mock_app.app_context():
        account = db.session.get(User, user_id_in(mock_app, email))
        return notifications.unsubscribe_token(account, kind)


# The page


def test_visitor_is_sent_to_login_then_back(client, user):
    response = client.get("/preferences")
    assert response.headers["Location"].startswith("/login?next=")

    login_page = page_text(client.get(response.headers["Location"]))
    assert '<input type="hidden" name="next" value="/preferences">' in login_page
    response = client.post(
        "/login", data={"email": user, "password": USER_PASSWORD, "next": "/preferences"}
    )
    assert response.headers["Location"] == "/preferences"


def test_page_shows_both_sections_all_switches_off(logged_in_client):
    text = page_text(logged_in_client.get("/preferences"))

    assert "<h3>Notifications par courriel</h3>" in text
    assert "<legend>Prêts</legend>" in text and "<legend>Contacts</legend>" in text
    assert text.count('role="switch"') == 10
    assert "checked" not in text
    assert '<button type="submit" class="button primary">Enregistrer</button>' in text
    for kind in notifications.KINDS.values():
        assert kind.label in text


def test_save_enables_the_chosen_switches_only(mock_app, logged_in_client, user):
    response = logged_in_client.post(
        "/preferences",
        data={"kind": ["loan_requested", "contact_requested"]},
        follow_redirects=True,
    )

    assert "Vos préférences ont été enregistrées" in page_text(response)
    assert enabled(mock_app, user) == {"loan_requested", "contact_requested"}
    assert page_text(response).count("checked") == 2


def test_save_without_any_switch_turns_all_off(mock_app, logged_in_client, user):
    enable(mock_app, user, "loan_requested", "loan_accepted")

    logged_in_client.post("/preferences", data={})

    assert enabled(mock_app, user) == set()


def test_unknown_kind_is_ignored(mock_app, logged_in_client, user):
    logged_in_client.post("/preferences", data={"kind": ["loan_requested", "spam"]})

    assert enabled(mock_app, user) == {"loan_requested"}
    with mock_app.app_context():
        assert db.session.scalar(select(func.count()).select_from(NotificationPreference)) == 10


def test_second_tab_wins(mock_app, user):
    first = login(mock_app.test_client(), user)
    second = login(mock_app.test_client(), user)

    first.post("/preferences", data={"kind": ["loan_requested"]})
    second.post("/preferences", data={"kind": ["loan_accepted"]})

    assert enabled(mock_app, user) == {"loan_accepted"}


def test_deleted_account_is_not_changed(mock_app, logged_in_client, user):
    with mock_app.app_context():
        db.session.get(User, user_id_in(mock_app, user)).deleted_at = func.now()
        db.session.commit()

    response = logged_in_client.post("/preferences", data={"kind": ["loan_requested"]})

    assert response.headers["Location"].startswith("/login")
    assert enabled(mock_app, user) == set()


def test_unconfirmed_account_is_told_nothing_is_sent(mock_app, client, unconfirmed):
    text = page_text(login(client, unconfirmed).get("/preferences"))

    assert "Aucun courriel ne vous est envoyé tant que votre adresse n'est pas confirmée." in text


def test_menu_entry_is_a_link(logged_in_client):
    assert '<a href="/preferences">Préférences</a>' in page_text(logged_in_client.get("/"))


# The badge


def test_badge_until_the_first_visit(mock_app, client, user):
    never_seen(mock_app, user)
    as_alice = login(client, user)

    text = page_text(as_alice.get("/"))
    assert badges(text) == ["1", "1"]
    assert '<a href="/preferences">Préférences <span class="badge">1 ' in text
    assert "choix à faire" in text

    as_alice.get("/preferences")
    assert badges(page_text(as_alice.get("/"))) == []


def test_badge_counts_in_the_name_total(mock_app, client, unconfirmed):
    never_seen(mock_app, unconfirmed)

    assert badges(page_text(login(client, unconfirmed).get("/")))[0] == "2"


def test_visit_records_the_first_time_only(mock_app, client, user):
    never_seen(mock_app, user)
    as_alice = login(client, user)
    as_alice.get("/preferences")
    with mock_app.app_context():
        first = db.session.get(User, user_id_in(mock_app, user)).preferences_seen_at

    as_alice.get("/preferences")

    with mock_app.app_context():
        assert db.session.get(User, user_id_in(mock_app, user)).preferences_seen_at == first


# Unsubscribing


def test_link_page_changes_nothing(mock_app, client, bob):
    enable(mock_app, bob, "loan_requested")

    response = client.get(f"/desabonnement/{link_token(mock_app, bob, 'loan_requested')}")

    text = page_text(response)
    assert "Courriel : bob@example.com" in text
    assert "Avis : « Nouvelle demande de prêt »" in text
    assert '<button type="submit" class="button">Ne plus recevoir</button>' in text
    assert '<a class="button" href="/preferences">Gérer mes préférences</a>' in text
    assert response.headers["Referrer-Policy"] == "same-origin"
    assert enabled(mock_app, bob) == {"loan_requested"}


def test_button_turns_off_only_that_notice(mock_app, client, bob):
    enable(mock_app, bob, "loan_requested", "loan_accepted")
    token = link_token(mock_app, bob, "loan_requested")

    response = client.post("/desabonnement", data={"token": token})

    assert "Vous ne recevrez plus cet avis" in page_text(response)
    assert enabled(mock_app, bob) == {"loan_accepted"}


def test_link_acts_on_its_account_not_the_session(mock_app, client, bob, carole):
    enable(mock_app, bob, "loan_requested")
    enable(mock_app, carole, "loan_requested")
    as_carole = login(client, carole)

    as_carole.post("/desabonnement", data={"token": link_token(mock_app, bob, "loan_requested")})

    assert enabled(mock_app, bob) == set()
    assert enabled(mock_app, carole) == {"loan_requested"}


def test_deleted_account_link_is_invalid(mock_app, client, bob):
    token = link_token(mock_app, bob, "loan_requested")
    with mock_app.app_context():
        account = db.session.get(User, user_id_in(mock_app, bob))
        account.email, account.deleted_at = None, func.now()
        db.session.commit()

    text = page_text(client.get(f"/desabonnement/{token}"))

    assert "Ce lien n'est pas valide" in text and "Ne plus recevoir" not in text


@pytest.mark.parametrize("token", ["altere", "eyJpZCI6MX0.forged"])
def test_altered_link_is_invalid(client, token):
    assert "Ce lien n'est pas valide" in page_text(client.get(f"/desabonnement/{token}"))


def test_link_of_an_unknown_kind_is_invalid(mock_app, client, bob):
    token = link_token(mock_app, bob, "tools_digest")

    assert "Ce lien n'est pas valide" in page_text(client.get(f"/desabonnement/{token}"))


def test_one_click_post_turns_the_notice_off(mock_app, csrf_client, bob):
    enable(mock_app, bob, "loan_accepted")
    token = link_token(mock_app, bob, "loan_accepted")

    response = csrf_client.post(f"/desabonnement/{token}", data={"List-Unsubscribe": "One-Click"})

    assert response.status_code == 200
    assert enabled(mock_app, bob) == set()


def test_one_click_post_without_its_body_changes_nothing(mock_app, client, bob):
    enable(mock_app, bob, "loan_accepted")

    response = client.post(f"/desabonnement/{link_token(mock_app, bob, 'loan_accepted')}")

    assert response.status_code == 400
    assert enabled(mock_app, bob) == {"loan_accepted"}


def test_one_click_post_with_an_invalid_link_changes_nothing(mock_app, client, bob):
    enable(mock_app, bob, "loan_accepted")

    client.post("/desabonnement/altere", data={"List-Unsubscribe": "One-Click"})

    assert enabled(mock_app, bob) == {"loan_accepted"}


def test_button_without_csrf_token_is_refused(mock_app, csrf_client, bob):
    enable(mock_app, bob, "loan_accepted")

    response = csrf_client.post(
        "/desabonnement", data={"token": link_token(mock_app, bob, "loan_accepted")}
    )

    assert response.status_code == 400
    assert enabled(mock_app, bob) == {"loan_accepted"}


def test_button_over_https_passes_the_csrf_check(mock_app, csrf_client, bob):
    enable(mock_app, bob, "loan_accepted")
    https = {"X-Forwarded-Proto": "https"}
    token = link_token(mock_app, bob, "loan_accepted")
    page = csrf_client.get(f"/desabonnement/{token}", headers=https)

    response = csrf_client.post(
        "/desabonnement",
        data={"token": token, "csrf_token": token_in(page)},
        headers={**https, "Referer": f"https://localhost/desabonnement/{token}"},
    )

    assert response.status_code == 200
    assert enabled(mock_app, bob) == set()


def test_request_line_logged_without_the_unsubscribe_token(mock_app, caplog):
    mask_confirmation_tokens()
    logger = logging.getLogger("werkzeug")

    with caplog.at_level(logging.INFO, logger="werkzeug"):
        logger.info('"GET /desabonnement/abc.def HTTP/1.1" 200 -')
        logger.info('"GET /confirmer-courriel/ghi.jkl HTTP/1.1" 200 -')

    assert "abc.def" not in caplog.text and "ghi.jkl" not in caplog.text
    assert "/desabonnement/…" in caplog.text


# Account deletion


def test_deletion_erases_preferences_and_pending_notices(mock_app, logged_in_client, user, bob):
    enable(mock_app, user, "loan_requested")
    with mock_app.app_context():
        alice = user_id_in(mock_app, user)
        db.session.add(OutgoingEmail(kind="loan_requested", recipient_id=alice))
        db.session.commit()

    logged_in_client.post(
        "/profile/delete", data={"name": "Alice Tremblay", "password": USER_PASSWORD}
    )

    with mock_app.app_context():
        assert db.session.scalar(select(func.count()).select_from(NotificationPreference)) == 0
        assert db.session.scalar(select(func.count()).select_from(OutgoingEmail)) == 0


# Returning after login


@pytest.mark.parametrize(
    "next_page", ["https://x", "//x", "/\\x", "/\t/x", "/\n/x", "javascript:alert(1)"]
)
def test_login_refuses_another_site(client, user, next_page):
    response = client.post(
        "/login", data={"email": user, "password": USER_PASSWORD, "next": next_page}
    )

    assert response.headers["Location"] == "/"


def test_login_keeps_the_page_after_a_failure(client, user):
    failed = client.post("/login", data={"email": user, "password": "faux", "next": "/preferences"})
    assert '<input type="hidden" name="next" value="/preferences">' in page_text(failed)

    response = client.post(
        "/login", data={"email": user, "password": USER_PASSWORD, "next": "/preferences"}
    )
    assert response.headers["Location"] == "/preferences"


def test_badge_adds_to_a_pending_contact_request(mock_app, client, user, bob):
    never_seen(mock_app, bob)
    with mock_app.app_context():
        make_contact_request(user_id_in(mock_app, user), user_id_in(mock_app, bob))

    assert badges(page_text(login(client, bob).get("/")))[0] == "2"
