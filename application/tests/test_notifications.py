import signal
import threading
from datetime import timedelta

import pytest
from sqlalchemy import select, text

from app import catalog, mail, notifications
from app.extensions import db
from models import ContactRequest, EmailQuota, LoanStatus, OutgoingEmail, OutgoingStatus, Tool
from tests.conftest import NEW_PASSWORD, USER_PASSWORD, add_loan, add_tool, login
from tests.factories import make_contact_relation, make_contact_request, user_id

TODAY = catalog.site_today()


def days(offset):
    return TODAY + timedelta(days=offset)


@pytest.fixture
def ids(mock_app, user, bob, carole, unconfirmed):
    with mock_app.app_context():
        return {
            email.partition("@")[0]: user_id(email) for email in (user, bob, carole, unconfirmed)
        }


@pytest.fixture
def contacts(mock_app, ids):
    """Alice and Bob are contacts, and so are Bob and Carole"""
    with mock_app.app_context():
        make_contact_relation(ids["alice"], ids["bob"])
        make_contact_relation(ids["bob"], ids["carole"])
    return ids


@pytest.fixture
def as_alice(mock_app, ids):
    return login(mock_app.test_client(), "alice@example.com")


@pytest.fixture
def as_bob(mock_app, ids):
    return login(mock_app.test_client(), "bob@example.com")


def enable(mock_app, account_id, *kinds):
    with mock_app.app_context():
        for kind in kinds:
            notifications.set_enabled(account_id, kind, True)
        db.session.commit()


def queued(mock_app, **filters):
    """(kind, recipient id, status) of each queued row, oldest first"""
    with mock_app.app_context():
        rows = db.session.scalars(
            select(OutgoingEmail).filter_by(**filters).order_by(OutgoingEmail.id)
        ).all()
        return [(row.kind, row.recipient_id, row.status) for row in rows]


def notices(mock_app):
    """Queued notices only, without the emails sent on the spot"""
    return [row for row in queued(mock_app) if row[0] in notifications.KINDS]


def run_pass(mock_app):
    with mock_app.app_context():
        return notifications.run_pass()


def age(mock_app, minutes, column="next_attempt_at"):
    with mock_app.app_context():
        db.session.execute(
            text(f"UPDATE outgoing_email SET {column} = {column} - make_interval(mins => :m)"),
            {"m": minutes},
        )
        db.session.commit()


def request_drill(mock_app, client, owner_id, name="Perceuse"):
    tool = add_tool(mock_app, owner_id, name)
    form = {"start": days(1).isoformat(), "end": days(3).isoformat(), "message": "Pour la terrasse"}
    client.post(f"/loans/new/{tool}", data=form)
    return tool


def loan_of(mock_app, tool):
    with mock_app.app_context():
        return db.session.scalar(select(OutgoingEmail.loan_id).where(OutgoingEmail.tool_id == tool))


# Who gets a notice


def test_disabled_notice_is_not_queued(mock_app, contacts, as_alice):
    request_drill(mock_app, as_alice, contacts["bob"])

    assert notices(mock_app) == []


def test_enabled_notice_is_queued_to_the_owner(mock_app, contacts, as_alice):
    enable(mock_app, contacts["bob"], "loan_requested")

    request_drill(mock_app, as_alice, contacts["bob"])

    assert notices(mock_app) == [("loan_requested", contacts["bob"], OutgoingStatus.PENDING)]


def test_unconfirmed_recipient_gets_nothing(mock_app, ids):
    enable(mock_app, ids["denis"], "loan_requested")
    with mock_app.app_context():
        make_contact_relation(ids["alice"], ids["denis"])
    as_alice = login(mock_app.test_client(), "alice@example.com")

    request_drill(mock_app, as_alice, ids["denis"])

    assert notices(mock_app) == []


def test_late_activation_sends_no_older_notice(mock_app, contacts, as_alice):
    request_drill(mock_app, as_alice, contacts["bob"])
    enable(mock_app, contacts["bob"], "loan_requested")

    run_pass(mock_app)

    assert notices(mock_app) == []


def test_same_notice_about_the_same_tool_is_queued_once_a_day(mock_app, contacts, as_alice):
    enable(mock_app, contacts["bob"], "loan_requested", "loan_canceled")
    tool = request_drill(mock_app, as_alice, contacts["bob"])
    as_alice.post(f"/loans/{loan_of(mock_app, tool)}/withdraw")
    form = {"start": days(4).isoformat(), "end": days(5).isoformat(), "message": ""}
    as_alice.post(f"/loans/new/{tool}", data=form)
    run_pass(mock_app)

    assert [row[0::2] for row in notices(mock_app)] == [
        ("loan_requested", OutgoingStatus.SENT),
        ("loan_canceled", OutgoingStatus.SENT),
    ]
    assert catalog.french_date(days(4)) in mock_app.extensions["mail_outbox"][0].get_content()


def test_two_tools_give_two_notices(mock_app, contacts, as_alice):
    enable(mock_app, contacts["bob"], "loan_requested")

    request_drill(mock_app, as_alice, contacts["bob"], "Perceuse")
    request_drill(mock_app, as_alice, contacts["bob"], "Scie")

    assert len(notices(mock_app)) == 2


def test_repeat_window_reopens_after_a_day(mock_app, contacts, as_alice):
    enable(mock_app, contacts["bob"], "contact_requested")
    with mock_app.app_context():
        db.session.execute(text("DELETE FROM contact_relation"))
        db.session.commit()
    as_alice.post("/contacts/requests", data={"recipient_id": contacts["bob"]})
    age(mock_app, 25 * 60, "created_at")
    with mock_app.app_context():
        db.session.execute(text("DELETE FROM contact_request"))
        db.session.commit()

    as_alice.post("/contacts/requests", data={"recipient_id": contacts["bob"]})

    assert [row[0] for row in notices(mock_app)] == ["contact_requested", "contact_requested"]


# Loan notices


@pytest.mark.parametrize(
    ("action", "status", "recipient", "kind"),
    [
        ("accept", LoanStatus.REQUESTED, "alice", "loan_accepted"),
        ("refuse", LoanStatus.REQUESTED, "alice", "loan_refused"),
        ("hand-over", LoanStatus.ACCEPTED, "alice", "loan_handed_over"),
        ("cancel", LoanStatus.ACCEPTED, "alice", "loan_canceled"),
    ],
)
def test_owner_action_notifies_the_borrower(
    mock_app, contacts, as_bob, action, status, recipient, kind
):
    enable(mock_app, contacts[recipient], kind)
    tool = add_tool(mock_app, contacts["bob"])
    loan = add_loan(mock_app, tool, contacts["alice"], days(1), days(3), status)

    as_bob.post(f"/loans/{loan}/{action}")

    assert notices(mock_app) == [(kind, contacts[recipient], OutgoingStatus.PENDING)]


@pytest.mark.parametrize(
    ("action", "status", "kind"),
    [
        ("withdraw", LoanStatus.REQUESTED, "loan_canceled"),
        ("give-back", LoanStatus.LENT, "loan_given_back"),
        ("not-received", LoanStatus.HANDOVER_CLAIMED, "loan_not_received"),
    ],
)
def test_borrower_action_notifies_the_owner(mock_app, contacts, as_alice, action, status, kind):
    enable(mock_app, contacts["bob"], kind)
    tool = add_tool(mock_app, contacts["bob"])
    loan = add_loan(mock_app, tool, contacts["alice"], days(0), days(3), status)

    as_alice.post(f"/loans/{loan}/{action}")

    assert notices(mock_app) == [(kind, contacts["bob"], OutgoingStatus.PENDING)]


def test_receiving_the_tool_sends_nothing(mock_app, contacts, as_alice):
    enable(mock_app, contacts["bob"], *notifications.KINDS)
    tool = add_tool(mock_app, contacts["bob"])
    loan = add_loan(
        mock_app, tool, contacts["alice"], days(0), days(3), LoanStatus.HANDOVER_CLAIMED
    )

    as_alice.post(f"/loans/{loan}/receive")

    assert notices(mock_app) == []


def test_resubmitted_acceptance_notifies_once(mock_app, contacts, as_bob):
    enable(mock_app, contacts["alice"], "loan_accepted")
    tool = add_tool(mock_app, contacts["bob"])
    loan = add_loan(mock_app, tool, contacts["alice"], days(1), days(3))

    as_bob.post(f"/loans/{loan}/accept")
    as_bob.post(f"/loans/{loan}/accept")

    assert len(notices(mock_app)) == 1


def test_refused_acceptance_of_taken_dates_notifies_nothing(mock_app, contacts, as_bob):
    enable(mock_app, contacts["alice"], "loan_accepted")
    tool = add_tool(mock_app, contacts["bob"])
    add_loan(mock_app, tool, contacts["carole"], days(1), days(4), LoanStatus.ACCEPTED)
    loan = add_loan(mock_app, tool, contacts["alice"], days(2), days(3))

    as_bob.post(f"/loans/{loan}/accept")

    assert notices(mock_app) == []


def test_not_received_that_cancels_sends_the_canceled_notice(mock_app, contacts, as_alice):
    enable(mock_app, contacts["bob"], "loan_not_received", "loan_canceled")
    tool = add_tool(mock_app, contacts["bob"])
    loan = add_loan(
        mock_app, tool, contacts["alice"], days(0), days(3), LoanStatus.HANDOVER_CLAIMED
    )
    with mock_app.app_context():
        db.session.get(Tool, tool).is_active = False
        db.session.commit()

    as_alice.post(f"/loans/{loan}/not-received")

    assert notices(mock_app) == [("loan_canceled", contacts["bob"], OutgoingStatus.PENDING)]


# Cascades


def test_retired_tool_cancels_with_a_notice_without_cause(mock_app, contacts, as_alice, as_bob):
    enable(mock_app, contacts["alice"], "loan_canceled")
    tool = add_tool(mock_app, contacts["bob"])
    add_loan(mock_app, tool, contacts["alice"], days(1), days(3))

    as_bob.post(f"/tools/{tool}/retire")
    run_pass(mock_app)

    body = mock_app.extensions["mail_outbox"][-1].get_content()
    assert notices(mock_app) == [("loan_canceled", contacts["alice"], OutgoingStatus.SENT)]
    assert "est annulé" in body and "retir" not in body


def test_removed_contact_cancels_with_a_notice_without_cause(mock_app, contacts, as_bob):
    enable(mock_app, contacts["alice"], "loan_canceled")
    tool = add_tool(mock_app, contacts["bob"])
    add_loan(mock_app, tool, contacts["alice"], days(1), days(3), LoanStatus.ACCEPTED)

    as_bob.post(f"/contacts/{contacts['alice']}/remove")
    run_pass(mock_app)

    body = mock_app.extensions["mail_outbox"][-1].get_content()
    assert notices(mock_app) == [("loan_canceled", contacts["alice"], OutgoingStatus.SENT)]
    assert "contact" not in body.split("—")[0]


def test_out_of_order_tool_cancels_with_a_notice(mock_app, contacts, as_bob):
    enable(mock_app, contacts["alice"], "loan_canceled")
    tool = add_tool(mock_app, contacts["bob"])
    add_loan(mock_app, tool, contacts["alice"], days(1), days(3))

    as_bob.post(
        f"/tools/{tool}/edit",
        data={"name": "Perceuse", "description": "Perceuse sans fil", "condition": "out_of_order"},
    )

    assert notices(mock_app) == [("loan_canceled", contacts["alice"], OutgoingStatus.PENDING)]


def test_deleted_account_cancels_with_a_notice(mock_app, contacts):
    enable(mock_app, contacts["alice"], "loan_canceled")
    tool = add_tool(mock_app, contacts["carole"])
    with mock_app.app_context():
        make_contact_relation(contacts["alice"], contacts["carole"])
    add_loan(mock_app, tool, contacts["alice"], days(1), days(3))
    as_carole = login(mock_app.test_client(), "carole@example.com")

    as_carole.post("/profile/delete", data={"name": "Carole Roy", "password": USER_PASSWORD})

    assert ("loan_canceled", contacts["alice"], OutgoingStatus.PENDING) in notices(mock_app)


# Contact notices


def test_contact_request_and_acceptance_notify(mock_app, ids, as_alice, as_bob):
    enable(mock_app, ids["bob"], "contact_requested")
    enable(mock_app, ids["alice"], "contact_accepted")

    as_alice.post("/contacts/requests", data={"recipient_id": ids["bob"]})
    with mock_app.app_context():
        request_id = db.session.scalar(select(ContactRequest.id))
    as_bob.post(f"/contacts/requests/{request_id}/accept")

    assert [row[:2] for row in notices(mock_app)] == [
        ("contact_requested", ids["bob"]),
        ("contact_accepted", ids["alice"]),
    ]


def test_refused_contact_request_notifies_nothing(mock_app, ids, as_bob):
    enable(mock_app, ids["alice"], *notifications.KINDS)
    with mock_app.app_context():
        request_id = make_contact_request(ids["alice"], ids["bob"]).id

    as_bob.post(f"/contacts/requests/{request_id}/refuse")

    assert notices(mock_app) == []


def test_repeated_contact_request_notifies_once(mock_app, ids, as_alice, as_bob):
    enable(mock_app, ids["bob"], "contact_requested")
    as_alice.post("/contacts/requests", data={"recipient_id": ids["bob"]})
    with mock_app.app_context():
        request_id = db.session.scalar(select(ContactRequest.id))
    as_bob.post(f"/contacts/requests/{request_id}/refuse")

    as_alice.post("/contacts/requests", data={"recipient_id": ids["bob"]})
    run_pass(mock_app)

    with mock_app.app_context():
        assert db.session.scalar(select(ContactRequest.id)) is not None
    assert notices(mock_app) == [("contact_requested", ids["bob"], OutgoingStatus.SENT)]


def test_notice_already_sent_holds_back_the_repeat(mock_app, ids, as_alice, as_bob):
    enable(mock_app, ids["bob"], "contact_requested")
    as_alice.post("/contacts/requests", data={"recipient_id": ids["bob"]})
    run_pass(mock_app)
    with mock_app.app_context():
        request_id = db.session.scalar(select(ContactRequest.id))
    as_bob.post(f"/contacts/requests/{request_id}/refuse")

    as_alice.post("/contacts/requests", data={"recipient_id": ids["bob"]})

    assert notices(mock_app) == [("contact_requested", ids["bob"], OutgoingStatus.SENT)]


# The scheduled send


def test_pass_sends_the_notice_with_its_content(mock_app, contacts, as_alice, mail_outbox):
    enable(mock_app, contacts["bob"], "loan_requested")
    request_drill(mock_app, as_alice, contacts["bob"])

    assert run_pass(mock_app) == 1

    email = mail_outbox[-1]
    body = email.get_content()
    assert email["To"] == "bob@example.com"
    assert email["Subject"] == "Nouvelle demande de prêt"
    assert body.startswith("Bonjour Bob,")
    assert "Alice Tremblay" in body and "« Perceuse »" in body
    assert catalog.french_date(days(1)) in body
    assert "https://outillerie.example.com/loans" in body
    assert "Pour la terrasse" not in body
    assert "https://outillerie.example.com/preferences" in body
    assert email["List-Unsubscribe"].startswith("<https://outillerie.example.com/desabonnement/")
    assert email["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    assert notices(mock_app) == [("loan_requested", contacts["bob"], OutgoingStatus.SENT)]


def test_switch_turned_off_before_the_pass_abandons(mock_app, contacts, as_alice, mail_outbox):
    enable(mock_app, contacts["bob"], "loan_requested")
    request_drill(mock_app, as_alice, contacts["bob"])
    with mock_app.app_context():
        notifications.set_enabled(contacts["bob"], "loan_requested", False)
        db.session.commit()

    run_pass(mock_app)

    assert notices(mock_app) == [("loan_requested", contacts["bob"], OutgoingStatus.ABANDONED)]
    assert mail_outbox == []


def test_withdrawn_request_abandons_its_call_to_act(mock_app, contacts, as_alice, mail_outbox):
    enable(mock_app, contacts["bob"], "loan_requested", "loan_canceled")
    tool = request_drill(mock_app, as_alice, contacts["bob"])
    as_alice.post(f"/loans/{loan_of(mock_app, tool)}/withdraw")

    run_pass(mock_app)

    assert [row[0::2] for row in notices(mock_app)] == [
        ("loan_requested", OutgoingStatus.ABANDONED),
        ("loan_canceled", OutgoingStatus.SENT),
    ]


def test_answered_contact_request_abandons_its_notice(mock_app, ids, as_alice, as_bob):
    enable(mock_app, ids["bob"], "contact_requested")
    as_alice.post("/contacts/requests", data={"recipient_id": ids["bob"]})
    with mock_app.app_context():
        request_id = db.session.scalar(select(ContactRequest.id))
    as_bob.post(f"/contacts/requests/{request_id}/refuse")

    run_pass(mock_app)

    assert notices(mock_app) == [("contact_requested", ids["bob"], OutgoingStatus.ABANDONED)]


def test_failed_send_is_retried_15_minutes_later(mock_app, contacts, as_alice, monkeypatch):
    enable(mock_app, contacts["bob"], "loan_requested")
    request_drill(mock_app, as_alice, contacts["bob"])
    monkeypatch.setattr(mail, "send", lambda *args: False)

    run_pass(mock_app)
    run_pass(mock_app)

    with mock_app.app_context():
        row = db.session.scalar(select(OutgoingEmail))
        waits = db.session.scalar(text("SELECT next_attempt_at - now() FROM outgoing_email"))
    assert (row.status, row.attempts) == (OutgoingStatus.PENDING, 1)
    assert timedelta(minutes=14) < waits <= timedelta(minutes=15)

    monkeypatch.undo()
    age(mock_app, 15)
    run_pass(mock_app)
    assert notices(mock_app) == [("loan_requested", contacts["bob"], OutgoingStatus.SENT)]


def test_third_failure_marks_the_notice_failed(mock_app, contacts, as_alice, monkeypatch):
    enable(mock_app, contacts["bob"], "loan_requested")
    request_drill(mock_app, as_alice, contacts["bob"])
    monkeypatch.setattr(mail, "send", lambda *args: False)

    for _ in range(4):
        run_pass(mock_app)
        age(mock_app, 15)

    with mock_app.app_context():
        row = db.session.scalar(select(OutgoingEmail))
    assert (row.status, row.attempts) == (OutgoingStatus.FAILED, 3)


def test_quota_holds_the_queue_until_the_next_site_day(mock_app, contacts, as_alice, monkeypatch):
    enable(mock_app, contacts["bob"], "loan_requested")
    request_drill(mock_app, as_alice, contacts["bob"])
    with mock_app.app_context():
        db.session.add(EmailQuota(site_day=catalog.site_today(), attempts=280))
        db.session.commit()

    assert run_pass(mock_app) == 0
    assert notices(mock_app)[0][2] == OutgoingStatus.PENDING

    monkeypatch.setattr(catalog, "site_today", lambda: TODAY + timedelta(days=1))
    assert run_pass(mock_app) == 1


def test_confirmation_beyond_the_quota_is_sent_and_counted(mock_app, client, mail_outbox):
    with mock_app.app_context():
        db.session.add(EmailQuota(site_day=catalog.site_today(), attempts=280))
        db.session.commit()

    client.post(
        "/register",
        data={
            "first_name": "Eve",
            "last_name": "Ouellet",
            "email": "eve@example.com",
            "password": NEW_PASSWORD,
            "confirm_password": NEW_PASSWORD,
        },
    )

    with mock_app.app_context():
        assert db.session.get(EmailQuota, catalog.site_today()).attempts == 281
    assert mail_outbox[-1]["To"] == "eve@example.com"
    assert "List-Unsubscribe" not in mail_outbox[-1]
    assert queued(mock_app)[-1][0::2] == ("email_confirmation", OutgoingStatus.SENT)


def test_finished_rows_are_purged_after_7_days(mock_app, contacts, as_alice):
    enable(mock_app, contacts["bob"], "loan_requested")
    request_drill(mock_app, as_alice, contacts["bob"])
    run_pass(mock_app)
    age(mock_app, 8 * 24 * 60, "finished_at")

    run_pass(mock_app)

    assert queued(mock_app) == []


def test_unknown_kind_is_left_pending(mock_app, ids):
    with mock_app.app_context():
        db.session.add(OutgoingEmail(kind="future_kind", recipient_id=ids["bob"]))
        db.session.commit()

    run_pass(mock_app)

    assert queued(mock_app) == [("future_kind", ids["bob"], OutgoingStatus.PENDING)]


def test_two_concurrent_passes_send_each_notice_once(mock_app, contacts, as_alice, mail_outbox):
    enable(mock_app, contacts["bob"], "loan_requested")
    request_drill(mock_app, as_alice, contacts["bob"], "Perceuse")
    request_drill(mock_app, as_alice, contacts["bob"], "Scie")
    barrier = threading.Barrier(2)

    def one_pass():
        with mock_app.app_context():
            barrier.wait(5)
            notifications.run_pass()

    threads = [threading.Thread(target=one_pass) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(30)

    assert len(mail_outbox) == 2
    assert {row[2] for row in notices(mock_app)} == {OutgoingStatus.SENT}


def test_loop_stops_between_two_rows(mock_app, contacts, as_alice):
    enable(mock_app, contacts["bob"], "loan_requested")
    request_drill(mock_app, as_alice, contacts["bob"], "Perceuse")
    request_drill(mock_app, as_alice, contacts["bob"], "Scie")
    stop = threading.Event()
    real_send = mail.send

    def send_then_stop(*args):
        stop.set()
        return real_send(*args)

    with mock_app.app_context():
        mail.send = send_then_stop
        try:
            notifications.loop(stop, wait=0)
        finally:
            mail.send = real_send

    assert [row[2] for row in notices(mock_app)] == [OutgoingStatus.SENT, OutgoingStatus.PENDING]


def test_sigterm_stops_the_loop_command(mock_app, monkeypatch):
    handlers = {}
    monkeypatch.setattr(
        signal, "signal", lambda number, handler: handlers.update({number: handler})
    )
    monkeypatch.setattr(
        notifications, "loop", lambda stop, wait=60: (handlers[signal.SIGTERM](), stop.is_set())
    )

    result = mock_app.test_cli_runner().invoke(args=["courriels", "boucle"])

    assert result.exit_code == 0
    assert signal.SIGTERM in handlers


def test_failed_send_now_is_recorded_and_counted(mock_app, ids, monkeypatch):
    monkeypatch.setattr(mail, "send", lambda *args: False)

    with mock_app.app_context():
        sent = notifications.send_now(
            notifications.EMAIL_CONFIRMATION, ids["alice"], "alice@example.com", "Sujet", "Corps"
        )
        attempts = db.session.get(EmailQuota, catalog.site_today()).attempts

    assert sent is False
    assert attempts == 1
    assert queued(mock_app) == [("email_confirmation", ids["alice"], OutgoingStatus.FAILED)]


def test_logout_all_notice_is_counted(mock_app, ids, mail_outbox):
    login(mock_app.test_client(), "alice@example.com").post("/profile/logout-all")

    with mock_app.app_context():
        assert db.session.get(EmailQuota, catalog.site_today()).attempts == 1
    assert queued(mock_app) == [("logout_all_notice", ids["alice"], OutgoingStatus.SENT)]
    assert "List-Unsubscribe" not in mail_outbox[-1]


def test_abandoned_notice_does_not_hold_back_the_next(mock_app, ids, as_alice, as_bob):
    enable(mock_app, ids["bob"], "contact_requested")
    as_alice.post("/contacts/requests", data={"recipient_id": ids["bob"]})
    with mock_app.app_context():
        request_id = db.session.scalar(select(ContactRequest.id))
    as_bob.post(f"/contacts/requests/{request_id}/refuse")
    run_pass(mock_app)

    as_alice.post("/contacts/requests", data={"recipient_id": ids["bob"]})

    assert [row[2] for row in notices(mock_app)] == [
        OutgoingStatus.ABANDONED,
        OutgoingStatus.PENDING,
    ]


def test_expired_request_abandons_its_notice(mock_app, contacts, as_alice, monkeypatch):
    enable(mock_app, contacts["bob"], "loan_requested")
    request_drill(mock_app, as_alice, contacts["bob"])
    monkeypatch.setattr(catalog, "site_today", lambda: TODAY + timedelta(days=2))

    run_pass(mock_app)

    assert notices(mock_app) == [("loan_requested", contacts["bob"], OutgoingStatus.ABANDONED)]


def test_broken_row_is_failed_and_the_queue_moves_on(mock_app, contacts, as_alice, monkeypatch):
    enable(mock_app, contacts["bob"], "loan_requested")
    request_drill(mock_app, as_alice, contacts["bob"], "Perceuse")
    request_drill(mock_app, as_alice, contacts["bob"], "Scie")
    real_render = notifications._render
    calls = []

    def break_first(row, recipient):
        calls.append(row.id)
        if len(calls) == 1:
            raise RuntimeError
        return real_render(row, recipient)

    monkeypatch.setattr(notifications, "_render", break_first)

    run_pass(mock_app)

    assert [row[2] for row in notices(mock_app)] == [OutgoingStatus.FAILED, OutgoingStatus.SENT]
