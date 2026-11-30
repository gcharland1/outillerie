import logging
import re
import threading
from datetime import timedelta

import pytest
from sqlalchemy import select, text
from werkzeug.security import check_password_hash

from app import catalog, password_reset, passwords
from app.extensions import db
from models import Loan, OutgoingEmail, User
from tests.conftest import (
    MINUTE,
    NEW_PASSWORD,
    USER_PASSWORD,
    add_tool,
    login,
    token_in,
    user_id_in,
)
from tests.factories import make_contact_relation
from tests.test_logout_all import is_recognized, session_version
from tests.test_remember import login_remembered, remember_cookie
from tests.test_session import page_text

RULE = passwords.RULE
NEUTRAL = (
    "Si un compte correspond à ce courriel, un lien de réinitialisation vient d'y être envoyé."
)
INVALID = "Ce lien n'est pas valide."
EXPIRED = "Ce lien a expiré."


def stored_hash(mock_app, email):
    with mock_app.app_context():
        return db.session.get(User, user_id_in(mock_app, email)).password


def can_log_in(mock_app, email, password):
    return check_password_hash(stored_hash(mock_app, email), password)


def request_link(client, email):
    return client.post("/mot-de-passe-oublie", data={"email": email})


def link_token(mail_outbox):
    return re.search(r"/reinitialiser-mot-de-passe/(\S+)", mail_outbox[-1].get_content())[1]


def reset(client, token, password=NEW_PASSWORD, confirmation=None, **fields):
    data = {
        "token": token,
        "password": password,
        "confirm_password": password if confirmation is None else confirmation,
        **fields,
    }
    return client.post("/reinitialiser-mot-de-passe", data=data)


def made_token(mock_app, email):
    """A reset link's token, made without the request form (which needs a CSRF token here)"""
    with mock_app.app_context():
        account = db.session.get(User, user_id_in(mock_app, email))
        claims = {"id": account.id, "email": account.email, "session_version": 0}
        return password_reset._serializer().dumps(claims)


def kinds_sent(mock_app):
    with mock_app.app_context():
        return list(db.session.scalars(select(OutgoingEmail.kind).order_by(OutgoingEmail.id)))


# The rule


@pytest.mark.parametrize("password", ["Outil-2026", "Égal à 7 !", "A1-" + "x" * 125])
def test_rule_accepts(password):
    assert passwords.errors(password, password) == []


@pytest.mark.parametrize(
    "password", ["", "Ab1-", "outil-2026", "Outil-deux", "Outil2026", "OUTIL 2026"]
)
def test_rule_refuses(password):
    assert passwords.errors(password, password) == [RULE]


def test_rule_refuses_more_than_128_characters():
    password = "A1-" + "x" * 126

    assert passwords.errors(password, password) == [passwords.TOO_LONG]


def test_rule_reports_a_mismatch_too():
    assert passwords.errors("outil", "autre") == [RULE, passwords.MISMATCH]


def test_rule_never_trims():
    assert passwords.errors(" Outil-2026 ", " Outil-2026 ") == []
    assert passwords.errors("Outil-2026 ", "Outil-2026") == [passwords.MISMATCH]


# Registering


SIGN_UP = {"email": "eve@example.com", "first_name": "Ève", "last_name": "Lavoie"}


def test_register_refuses_a_weak_password_and_keeps_the_fields(mock_app, client):
    response = client.post(
        "/register", data={**SIGN_UP, "password": "motdepasse", "confirm_password": "motdepasse"}
    )

    text = page_text(response)
    assert RULE in text
    assert 'value="eve@example.com"' in text and 'value="Ève"' in text and 'value="Lavoie"' in text
    assert "motdepasse" not in text
    with mock_app.app_context():
        assert User.query.filter_by(email="eve@example.com").first() is None


def test_register_refuses_a_mismatch(client):
    response = client.post(
        "/register", data={**SIGN_UP, "password": NEW_PASSWORD, "confirm_password": "Outil-2025"}
    )

    assert passwords.MISMATCH in page_text(response)


def test_register_shows_every_error_together(client, user):
    response = client.post(
        "/register",
        data={**SIGN_UP, "email": user, "password": "court", "confirm_password": "court"},
    )

    text = page_text(response)
    assert "Le courriel est déjà utilisé" in text and RULE in text


def test_register_without_password_fields_is_refused(client):
    response = client.post("/register", data=SIGN_UP)

    assert RULE in page_text(response)


def test_register_shows_the_rule_as_help(client):
    text = page_text(client.get("/register"))

    assert passwords.HELP in text
    assert 'id="confirm_password" autocomplete="new-password"' in text
    assert "TODO" not in text


def test_existing_weak_password_still_logs_in(client, user):
    assert is_recognized(login(client, user))


# Asking for a link


def test_login_offers_the_forgot_button(client):
    assert '<a class="button" href="/mot-de-passe-oublie">Mot de passe oublié ?</a>' in page_text(
        client.get("/login")
    )


def test_request_sends_a_link_to_the_stored_address(mock_app, client, user, mail_outbox):
    response = request_link(client, "  Alice@Example.COM ")

    assert response.headers["Location"] == "/login"
    assert NEUTRAL in page_text(client.get("/login"))
    email = mail_outbox[-1]
    assert email["To"] == "alice@example.com"
    assert "https://outillerie.example.com/reinitialiser-mot-de-passe/" in email.get_content()
    assert "List-Unsubscribe" not in email
    assert kinds_sent(mock_app) == ["password_reset"]


def test_unknown_email_gets_the_same_answer(client, mail_outbox):
    response = request_link(client, "inconnu@example.com")

    assert response.headers["Location"] == "/login"
    assert NEUTRAL in page_text(client.get("/login"))
    assert mail_outbox == []


def test_second_request_within_5_minutes_sends_nothing(mock_app, client, user, mail_outbox):
    request_link(client, user)
    request_link(client, user)

    assert len(mail_outbox) == 1
    assert NEUTRAL in page_text(client.get("/login"))


def test_request_after_5_minutes_sends_again(mock_app, client, user, mail_outbox):
    request_link(client, user)
    with mock_app.app_context():
        db.session.execute(
            text("UPDATE \"user\" SET password_reset_sent_at = now() - interval '6 minutes'")
        )
        db.session.commit()

    request_link(client, user)

    assert len(mail_outbox) == 2


def test_two_requests_at_once_send_one_email(mock_app, user, mail_outbox):
    barrier = threading.Barrier(2)

    def one_request():
        client = mock_app.test_client()
        barrier.wait(5)
        request_link(client, user)

    threads = [threading.Thread(target=one_request) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(30)

    assert len(mail_outbox) == 1


def test_unconfirmed_account_gets_the_link(client, unconfirmed, mail_outbox):
    request_link(client, unconfirmed)

    assert mail_outbox[-1]["To"] == unconfirmed


def test_deleted_account_gets_nothing(mock_app, client, user, mail_outbox):
    with mock_app.app_context():
        account = db.session.get(User, user_id_in(mock_app, user))
        account.deleted_at = db.func.now()
        db.session.commit()

    request_link(client, user)

    assert mail_outbox == []


# The link


def test_link_page_changes_nothing(mock_app, client, user, mail_outbox):
    request_link(client, user)

    response = client.get(f"/reinitialiser-mot-de-passe/{link_token(mail_outbox)}")

    text = page_text(response)
    assert 'name="password" id="password" autocomplete="new-password"' in text
    assert response.headers["Referrer-Policy"] == "same-origin"
    assert response.headers["Cache-Control"] == "no-store"
    assert can_log_in(mock_app, user, USER_PASSWORD)


def test_expired_link_offers_a_new_one(client, user, mail_outbox, clock):
    request_link(client, user)
    clock.advance(61 * MINUTE)

    text = page_text(client.get(f"/reinitialiser-mot-de-passe/{link_token(mail_outbox)}"))

    assert EXPIRED in text
    assert (
        '<a class="button primary" href="/mot-de-passe-oublie">Demander un nouveau lien</a>' in text
    )


@pytest.mark.parametrize("token", ["altere", "eyJpZCI6MX0.forged.sig"])
def test_altered_link_is_invalid(client, token):
    assert INVALID in page_text(client.get(f"/reinitialiser-mot-de-passe/{token}"))


def test_logout_all_invalidates_the_link(mock_app, client, user, mail_outbox):
    request_link(client, user)
    token = link_token(mail_outbox)
    login(mock_app.test_client(), user).post("/profile/logout-all")

    assert INVALID in page_text(client.get(f"/reinitialiser-mot-de-passe/{token}"))


# Resetting


def test_reset_changes_the_password_and_leads_to_login(mock_app, client, user, mail_outbox):
    request_link(client, user)

    response = reset(client, link_token(mail_outbox))

    assert response.headers["Location"] == "/login"
    assert "Votre mot de passe a été réinitialisé." in page_text(client.get("/login"))
    assert can_log_in(mock_app, user, NEW_PASSWORD)
    assert not can_log_in(mock_app, user, USER_PASSWORD)
    assert mail_outbox[-1]["Subject"] == "Votre mot de passe a changé"
    assert "http" not in mail_outbox[-1].get_content()


def test_reset_logs_out_open_sessions(mock_app, client, user, mail_outbox):
    phone = login(mock_app.test_client(), user)
    request_link(client, user)

    reset(client, link_token(mail_outbox))

    assert not is_recognized(phone)
    assert session_version(mock_app, user) == 1


def test_reset_revokes_remember_cookies(mock_app, client, user, mail_outbox, clock):
    phone = mock_app.test_client()
    login_remembered(phone, user)
    request_link(client, user)

    reset(client, link_token(mail_outbox))
    clock.advance(31 * MINUTE)

    assert not is_recognized(phone)


def test_link_works_once(mock_app, client, user, mail_outbox):
    request_link(client, user)
    token = link_token(mail_outbox)
    reset(client, token)

    response = reset(client, token, "Autre-2027")

    assert INVALID in page_text(response)
    assert can_log_in(mock_app, user, NEW_PASSWORD)


def test_weak_password_changes_nothing(mock_app, client, user, mail_outbox):
    request_link(client, user)

    response = reset(client, link_token(mail_outbox), "outil")

    text = page_text(response)
    assert RULE in text and 'name="token"' in text
    assert can_log_in(mock_app, user, USER_PASSWORD)


def test_expired_link_wins_over_a_weak_password(mock_app, client, user, mail_outbox, clock):
    request_link(client, user)
    clock.advance(62 * MINUTE)

    response = reset(client, link_token(mail_outbox), "outil")

    text = page_text(response)
    assert EXPIRED in text and RULE not in text
    assert can_log_in(mock_app, user, USER_PASSWORD)


def test_reset_acts_on_the_links_account_and_closes_the_session(
    mock_app, client, user, carole, mail_outbox
):
    request_link(mock_app.test_client(), user)
    login(client, carole)

    reset(client, link_token(mail_outbox))

    assert can_log_in(mock_app, user, NEW_PASSWORD)
    assert can_log_in(mock_app, carole, USER_PASSWORD)
    assert not is_recognized(client)


def test_deleted_account_link_is_invalid(mock_app, client, user, mail_outbox):
    request_link(client, user)
    token = link_token(mail_outbox)
    with mock_app.app_context():
        account = db.session.get(User, user_id_in(mock_app, user))
        account.deleted_at = db.func.now()
        db.session.commit()

    assert INVALID in page_text(reset(client, token))


def test_reset_confirms_an_unconfirmed_account(mock_app, client, unconfirmed, bob, mail_outbox):
    denis, owner = user_id_in(mock_app, unconfirmed), user_id_in(mock_app, bob)
    with mock_app.app_context():
        make_contact_relation(denis, owner)
    drill = add_tool(mock_app, owner)
    request_link(client, unconfirmed)

    reset(client, link_token(mail_outbox))

    assert mail_outbox[-1]["Subject"] == "Votre mot de passe a changé"
    client.post("/login", data={"email": unconfirmed, "password": NEW_PASSWORD})
    first_day = catalog.site_today() + timedelta(days=1)
    form = {"start": first_day.isoformat(), "end": first_day.isoformat(), "message": ""}
    client.post(f"/loans/new/{drill}", data=form)
    with mock_app.app_context():
        assert db.session.scalar(select(Loan.id).where(Loan.borrower_id == denis)) is not None


def test_reset_over_https_passes_the_csrf_check(mock_app, csrf_client, user):
    token = made_token(mock_app, user)
    https = {"X-Forwarded-Proto": "https"}
    page = csrf_client.get(f"/reinitialiser-mot-de-passe/{token}", headers=https)

    response = csrf_client.post(
        "/reinitialiser-mot-de-passe",
        data={
            "token": token,
            "password": NEW_PASSWORD,
            "confirm_password": NEW_PASSWORD,
            "csrf_token": token_in(page),
        },
        headers={**https, "Referer": f"https://localhost/reinitialiser-mot-de-passe/{token}"},
    )

    assert response.status_code == 302
    assert can_log_in(mock_app, user, NEW_PASSWORD)


def test_reset_requires_the_csrf_token(mock_app, csrf_client, user):
    response = reset(csrf_client, made_token(mock_app, user))

    assert response.status_code == 400
    assert can_log_in(mock_app, user, USER_PASSWORD)


# Logs


def test_link_token_is_masked_in_request_lines(mock_app, caplog):
    with caplog.at_level(logging.INFO):
        logging.getLogger("werkzeug").info(
            '"GET /reinitialiser-mot-de-passe/abc.def HTTP/1.1" 200 -'
        )

    assert "abc.def" not in caplog.text
    assert "/reinitialiser-mot-de-passe/…" in caplog.text


@pytest.mark.parametrize(
    ("module", "path"),
    [
        ("password_reset", "/reinitialiser-mot-de-passe/abc.def"),
        ("email_confirmation", "/confirmer-courriel/abc.def"),
        ("notifications", "/desabonnement/abc.def"),
    ],
)
def test_link_token_is_masked_in_an_error_report(
    mock_app, client, caplog, monkeypatch, module, path
):
    def fail(token):
        raise RuntimeError

    target = {"notifications": "unsubscribe_target"}.get(module, "account_of")
    monkeypatch.setattr(f"app.{module}.{target}", fail)
    mock_app.config["PROPAGATE_EXCEPTIONS"] = False

    with caplog.at_level(logging.ERROR):
        response = client.get(path)

    assert response.status_code == 500
    assert "Exception on" in caplog.text and "abc.def" not in caplog.text


def test_unsent_email_keeps_its_link_in_the_development_log(mock_app, client, user, caplog):
    mock_app.config.update(TESTING=False, SMTP_HOST=None)

    with caplog.at_level(logging.WARNING):
        request_link(client, user)

    # The body is logged quoted-printable: long lines wrap, but the token is never masked.
    assert "/reinitialiser-mot-de-passe/" in caplog.text
    assert "/reinitialiser-mot-de-passe/…" not in caplog.text


# Changing it from the profile


def change(client, current=USER_PASSWORD, new=NEW_PASSWORD, confirmation=None):
    return client.post(
        "/profile/password",
        data={
            "current_password": current,
            "password": new,
            "confirm_password": new if confirmation is None else confirmation,
        },
    )


def test_card_precedes_logout_all(logged_in_client):
    text = page_text(logged_in_client.get("/profile"))

    assert text.index("<h3>Changer mon mot de passe</h3>") < text.index(
        "<h3>Déconnecter tous mes appareils</h3>"
    )
    assert '<button type="submit" class="button primary">Changer mon mot de passe</button>' in text


def test_card_is_shown_to_an_unconfirmed_account(client, unconfirmed):
    assert "Changer mon mot de passe" in page_text(login(client, unconfirmed).get("/profile"))


def test_change_keeps_this_device_and_logs_out_the_others(mock_app, client, user, mail_outbox):
    phone = login(mock_app.test_client(), user)
    login(client, user)

    response = change(client)

    assert response.headers["Location"] == "/profile"
    assert "Votre mot de passe a été changé" in page_text(client.get("/profile"))
    assert is_recognized(client)
    assert not is_recognized(phone)
    assert can_log_in(mock_app, user, NEW_PASSWORD)
    assert mail_outbox[-1]["Subject"] == "Votre mot de passe a changé"


def test_change_keeps_stay_logged_in(mock_app, client, user, clock):
    login_remembered(client, user)

    change(client)
    clock.advance(31 * MINUTE)
    client.delete_cookie("session")

    assert remember_cookie(client) is not None
    assert is_recognized(client)


def test_change_without_stay_logged_in_sets_no_cookie(mock_app, client, user):
    login(client, user)

    change(client)

    assert remember_cookie(client) is None
    assert is_recognized(client)


def test_wrong_current_password_changes_nothing(mock_app, client, user):
    login(client, user)

    response = change(client, current="faux")

    assert "Le mot de passe actuel est invalide" in page_text(response)
    assert can_log_in(mock_app, user, USER_PASSWORD)


def test_new_password_must_differ(mock_app, client, user):
    login(client, user)
    change(client)

    response = change(client, current=NEW_PASSWORD, new=NEW_PASSWORD)

    assert "Le nouveau mot de passe doit être différent de l'actuel." in page_text(response)


def test_change_shows_every_error_together(mock_app, client, user):
    login(client, user)

    text = page_text(change(client, current="faux", new="court", confirmation="autre"))

    assert "Le mot de passe actuel est invalide" in text
    assert RULE in text and passwords.MISMATCH in text


def test_unconfirmed_change_sends_no_notice(mock_app, client, unconfirmed, mail_outbox):
    login(client, unconfirmed)

    change(client)

    assert mail_outbox == []


def test_account_deleted_during_the_change_is_not_changed(mock_app, client, user, monkeypatch):
    login(client, user)

    def delete_then_read():
        # After the session was loaded, before the account's row is locked.
        db.session.execute(text('UPDATE "user" SET deleted_at = now()'))
        db.session.commit()
        return False

    monkeypatch.setattr("app.profile.login_remembered", delete_then_read)

    response = change(client)

    assert response.headers["Location"].startswith("/login")
    assert can_log_in(mock_app, user, USER_PASSWORD)
    assert not is_recognized(client)


def test_failed_notice_still_changes_the_password(mock_app, client, user, monkeypatch):
    login(client, user)
    monkeypatch.setattr("app.mail.send", lambda *args: False)

    response = change(client)

    assert response.headers["Location"] == "/profile"
    assert can_log_in(mock_app, user, NEW_PASSWORD)


def test_notice_greets_by_first_name_without_unsubscribe(client, user, mail_outbox):
    login(client, user)

    change(client)

    email = mail_outbox[-1]
    assert email.get_content().startswith("Bonjour Alice,")
    assert "List-Unsubscribe" not in email


def test_failed_link_email_gets_the_same_answer(client, user, monkeypatch):
    monkeypatch.setattr("app.mail.send", lambda *args: False)

    response = request_link(client, user)

    assert response.headers["Location"] == "/login"
    assert NEUTRAL in page_text(client.get("/login"))


def test_visitor_cannot_change(client, user):
    response = change(client)

    assert response.headers["Location"].startswith("/login")
