import threading
from datetime import datetime, time, timedelta

import pytest
from sqlalchemy import select, text

from app import catalog, notifications
from app.extensions import db
from models import (
    EmailQuota,
    LoanStatus,
    NotificationPreference,
    OutgoingEmail,
    OutgoingStatus,
    User,
)
from tests.conftest import add_loan, add_tool, login
from tests.factories import make_contact_relation, user_id

TODAY = catalog.site_today()
REMINDER = notifications.REMINDER


def days(offset):
    return TODAY + timedelta(days=offset)


@pytest.fixture
def ids(mock_app, user, bob, carole, unconfirmed):
    with mock_app.app_context():
        found = {
            email.partition("@")[0]: user_id(email) for email in (user, bob, carole, unconfirmed)
        }
        make_contact_relation(found["alice"], found["bob"])
    return found


@pytest.fixture
def clock(monkeypatch):
    """Sets the site's day and hour: clock(offset, hour)"""

    def set_clock(offset=0, hour=9):
        day = days(offset)
        moment = datetime.combine(day, time(hour), tzinfo=catalog.SITE_TIMEZONE)
        monkeypatch.setattr(notifications, "site_now", lambda: moment)
        monkeypatch.setattr(catalog, "site_today", lambda: day)

    set_clock()
    return set_clock


def remind(mock_app, account_id, days_before=1):
    with mock_app.app_context():
        notifications.set_enabled(account_id, REMINDER, True, days_before)
        db.session.commit()


def drill_loan(mock_app, ids, start, end, status=LoanStatus.LENT, tool=None):
    tool = tool or add_tool(mock_app, ids["bob"])
    return add_loan(mock_app, tool, ids["alice"], days(start), days(end), status)


def reminders(mock_app):
    """(loan id, status) of each reminder row, oldest first"""
    with mock_app.app_context():
        rows = db.session.execute(
            select(OutgoingEmail.loan_id, OutgoingEmail.status)
            .where(OutgoingEmail.kind == REMINDER)
            .order_by(OutgoingEmail.id)
        ).all()
        return [tuple(row) for row in rows]


def queue(mock_app):
    with mock_app.app_context():
        notifications.queue_reminders()


def run_pass(mock_app):
    with mock_app.app_context():
        return notifications.run_pass()


# When a reminder is queued


def test_reminder_goes_out_the_day_before(mock_app, ids, clock, mail_outbox):
    remind(mock_app, ids["alice"], 1)
    loan = drill_loan(mock_app, ids, -3, 1)

    run_pass(mock_app)

    assert reminders(mock_app) == [(loan, OutgoingStatus.SENT)]
    email = mail_outbox[-1]
    body = email.get_content()
    assert email["To"] == "alice@example.com"
    assert email["Subject"] == "Rappel : un outil à rendre"
    assert "« Perceuse »" in body and "Bob Gagnon" in body
    assert catalog.french_date(days(1)) in body and "demain" in body
    assert "https://outillerie.example.com/loans" in body
    assert email["List-Unsubscribe"].startswith("<https://outillerie.example.com/desabonnement/")


def test_nothing_before_8_am(mock_app, ids, clock):
    remind(mock_app, ids["alice"], 1)
    loan = drill_loan(mock_app, ids, -3, 1)
    clock(0, 3)

    queue(mock_app)
    assert reminders(mock_app) == []

    clock(0, 8)
    queue(mock_app)
    assert reminders(mock_app) == [(loan, OutgoingStatus.PENDING)]


def test_only_one_reminder_per_loan(mock_app, ids, clock):
    remind(mock_app, ids["alice"], 1)
    drill_loan(mock_app, ids, -3, 1)
    run_pass(mock_app)
    remind(mock_app, ids["alice"], 5)

    run_pass(mock_app)
    clock(1)
    run_pass(mock_app)

    assert len(reminders(mock_app)) == 1


def test_outside_the_delay_nothing_is_queued(mock_app, ids, clock):
    remind(mock_app, ids["alice"], 1)
    drill_loan(mock_app, ids, -3, 2)

    queue(mock_app)

    assert reminders(mock_app) == []


@pytest.mark.parametrize("days_before", [0, 1, 2, 5])
def test_each_delay_opens_its_window(mock_app, ids, clock, days_before):
    remind(mock_app, ids["alice"], days_before)
    loan = drill_loan(mock_app, ids, -10, days_before)

    queue(mock_app)

    assert reminders(mock_app) == [(loan, OutgoingStatus.PENDING)]


def test_short_loan_skips_its_handover_day(mock_app, ids, clock):
    remind(mock_app, ids["alice"], 5)
    loan = drill_loan(mock_app, ids, 0, 2)

    queue(mock_app)
    assert reminders(mock_app) == []

    clock(1)
    queue(mock_app)
    assert reminders(mock_app) == [(loan, OutgoingStatus.PENDING)]


def test_one_day_loan_gets_no_reminder(mock_app, ids, clock):
    remind(mock_app, ids["alice"], 0)
    drill_loan(mock_app, ids, 0, 0)

    queue(mock_app)
    clock(1)
    queue(mock_app)

    assert reminders(mock_app) == []


def test_receipt_confirmed_today_skips_today(mock_app, ids, clock):
    remind(mock_app, ids["alice"], 2)
    loan = drill_loan(mock_app, ids, -2, 1)
    with mock_app.app_context():
        db.session.execute(text("UPDATE loan SET lent_at = now() WHERE id = :id"), {"id": loan})
        db.session.commit()
    with mock_app.app_context():
        lent_day = db.session.scalar(
            text("SELECT date(timezone(:tz, lent_at)) FROM loan WHERE id = :id"),
            {"tz": catalog.SITE_TIMEZONE.key, "id": loan},
        )
    clock((lent_day - TODAY).days)

    queue(mock_app)
    assert reminders(mock_app) == []

    clock((lent_day - TODAY).days + 1)
    queue(mock_app)
    assert reminders(mock_app) == [(loan, OutgoingStatus.PENDING)]


def test_missed_passes_catch_up_before_the_due_date(mock_app, ids, clock):
    remind(mock_app, ids["alice"], 2)
    loan = drill_loan(mock_app, ids, -5, 2)
    clock(1, 10)

    queue(mock_app)

    assert reminders(mock_app) == [(loan, OutgoingStatus.PENDING)]


def test_switching_on_within_the_delay_sends_it(mock_app, ids, clock):
    loan = drill_loan(mock_app, ids, -3, 1)
    queue(mock_app)
    assert reminders(mock_app) == []

    remind(mock_app, ids["alice"], 1)
    queue(mock_app)

    assert reminders(mock_app) == [(loan, OutgoingStatus.PENDING)]


@pytest.mark.parametrize(
    "status", [LoanStatus.RETURN_CLAIMED, LoanStatus.ACCEPTED, LoanStatus.RETURNED]
)
def test_loan_not_handed_over_gets_nothing(mock_app, ids, clock, status):
    remind(mock_app, ids["alice"], 1)
    drill_loan(mock_app, ids, -3, 1, status)

    queue(mock_app)

    assert reminders(mock_app) == []


def test_claimed_handover_gets_its_reminder(mock_app, ids, clock):
    remind(mock_app, ids["alice"], 1)
    loan = drill_loan(mock_app, ids, -3, 1, LoanStatus.HANDOVER_CLAIMED)

    queue(mock_app)

    assert reminders(mock_app) == [(loan, OutgoingStatus.PENDING)]


def test_unconfirmed_borrower_gets_nothing(mock_app, ids, clock):
    with mock_app.app_context():
        make_contact_relation(ids["denis"], ids["bob"])
    remind(mock_app, ids["denis"], 1)
    tool = add_tool(mock_app, ids["bob"])
    add_loan(mock_app, tool, ids["denis"], days(-3), days(1), LoanStatus.LENT)

    queue(mock_app)

    assert reminders(mock_app) == []


def test_two_loans_of_one_tool_get_two_reminders(mock_app, ids, clock):
    remind(mock_app, ids["alice"], 1)
    tool = add_tool(mock_app, ids["bob"])
    first = drill_loan(mock_app, ids, -5, 0, tool=tool)
    queue(mock_app)
    with mock_app.app_context():
        db.session.execute(
            text("UPDATE loan SET status = 'returned' WHERE id = :id"), {"id": first}
        )
        db.session.commit()
    second = drill_loan(mock_app, ids, 0, 2, tool=tool)

    clock(1)
    queue(mock_app)

    assert {loan for loan, _ in reminders(mock_app)} == {first, second}


def test_concurrent_passes_queue_one_reminder(mock_app, ids, clock):
    remind(mock_app, ids["alice"], 1)
    drill_loan(mock_app, ids, -3, 1)
    barrier = threading.Barrier(2)
    errors = []

    def one_queue():
        with mock_app.app_context():
            barrier.wait(5)
            try:
                notifications.queue_reminders()
            except Exception as error:  # noqa: BLE001
                errors.append(error)

    threads = [threading.Thread(target=one_queue) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(30)

    assert errors == []
    assert len(reminders(mock_app)) == 1


# At send time


def test_return_declared_before_sending_abandons(mock_app, ids, clock, mail_outbox):
    remind(mock_app, ids["alice"], 1)
    loan = drill_loan(mock_app, ids, -3, 1)
    queue(mock_app)
    with mock_app.app_context():
        db.session.execute(
            text("UPDATE loan SET status = 'return_claimed' WHERE id = :id"), {"id": loan}
        )
        db.session.commit()

    run_pass(mock_app)

    assert reminders(mock_app) == [(loan, OutgoingStatus.ABANDONED)]
    assert mail_outbox == []


def test_reminder_not_sent_by_the_due_date_is_abandoned(mock_app, ids, clock, mail_outbox):
    remind(mock_app, ids["alice"], 0)
    loan = drill_loan(mock_app, ids, -3, 0)
    queue(mock_app)

    clock(1)
    run_pass(mock_app)

    assert reminders(mock_app) == [(loan, OutgoingStatus.ABANDONED)]
    assert mail_outbox == []


def test_due_today_says_today(mock_app, ids, clock, mail_outbox):
    remind(mock_app, ids["alice"], 0)
    drill_loan(mock_app, ids, -3, 0)

    run_pass(mock_app)

    assert "aujourd'hui" in mail_outbox[-1].get_content()


def test_due_in_five_days(mock_app, ids, clock, mail_outbox):
    remind(mock_app, ids["alice"], 5)
    drill_loan(mock_app, ids, -3, 5)

    run_pass(mock_app)

    assert "dans 5 jours" in mail_outbox[-1].get_content()


def test_reminder_holds_no_address_nor_phone(mock_app, ids, clock, mail_outbox):
    with mock_app.app_context():
        bob = db.session.get(User, ids["bob"])
        bob.address, bob.phone = "8 avenue du Parc", "418 555-0123"
        db.session.commit()
    remind(mock_app, ids["alice"], 1)
    drill_loan(mock_app, ids, -3, 1)

    run_pass(mock_app)

    body = mail_outbox[-1].get_content()
    assert "avenue du Parc" not in body and "555-0123" not in body


def test_action_notice_goes_before_an_older_reminder(
    mock_app, ids, clock, mail_outbox, monkeypatch
):
    remind(mock_app, ids["alice"], 1)
    drill_loan(mock_app, ids, -3, 1)
    queue(mock_app)
    with mock_app.app_context():
        notifications.set_enabled(ids["alice"], "contact_requested", True)
        db.session.add(
            OutgoingEmail(
                kind="contact_requested",
                recipient_id=ids["alice"],
                actor_id=ids["carole"],
                contact_request_id=None,
            )
        )
        db.session.add(EmailQuota(site_day=catalog.site_today(), attempts=279))
        db.session.commit()
    real_deliverable = notifications._deliverable
    monkeypatch.setattr(
        notifications,
        "_deliverable",
        lambda row, recipient: row.kind == "contact_requested" or real_deliverable(row, recipient),
    )
    with mock_app.app_context():
        notifications._send_next()

    assert mail_outbox[-1]["Subject"] == "Nouvelle demande de contact"
    assert reminders(mock_app)[0][1] == OutgoingStatus.PENDING


def test_unsubscribe_link_turns_the_reminder_off_and_keeps_the_delay(mock_app, ids, client):
    remind(mock_app, ids["alice"], 5)
    with mock_app.app_context():
        alice = db.session.get(User, ids["alice"])
        token = notifications.unsubscribe_token(alice, REMINDER)

    client.post("/desabonnement", data={"token": token})

    with mock_app.app_context():
        assert REMINDER not in notifications.enabled_kinds(ids["alice"])
        assert notifications.days_before_of(ids["alice"]) == 5


# Preferences


def test_page_offers_the_delays_with_the_day_before_selected(mock_app, ids):
    text = (
        login(mock_app.test_client(), "alice@example.com")
        .get("/preferences")
        .get_data(as_text=True)
    )

    assert "Rappel d&#39;échéance" in text or "Rappel d'échéance" in text
    assert '<option value="1" selected>La veille</option>' in text
    for label in ("Le jour même", "2 jours avant", "5 jours avant"):
        assert label in text


def test_saving_a_delay(mock_app, ids):
    as_alice = login(mock_app.test_client(), "alice@example.com")

    response = as_alice.post(
        "/preferences", data={"kind": [REMINDER], "days_before": "2"}, follow_redirects=True
    )

    assert '<option value="2" selected>2 jours avant</option>' in response.get_data(as_text=True)
    with mock_app.app_context():
        assert REMINDER in notifications.enabled_kinds(ids["alice"])
        assert notifications.days_before_of(ids["alice"]) == 2


def test_delay_outside_the_list_is_ignored(mock_app, ids):
    remind(mock_app, ids["alice"], 5)
    as_alice = login(mock_app.test_client(), "alice@example.com")

    as_alice.post("/preferences", data={"kind": [REMINDER], "days_before": "3"})

    with mock_app.app_context():
        assert notifications.days_before_of(ids["alice"]) == 5
        assert REMINDER in notifications.enabled_kinds(ids["alice"])


def test_delay_is_kept_when_the_reminder_is_switched_off(mock_app, ids):
    remind(mock_app, ids["alice"], 5)
    as_alice = login(mock_app.test_client(), "alice@example.com")

    as_alice.post("/preferences", data={"days_before": "5"})

    with mock_app.app_context():
        assert REMINDER not in notifications.enabled_kinds(ids["alice"])
        assert notifications.days_before_of(ids["alice"]) == 5


def test_reminder_held_by_the_quota_waits_for_8_am(mock_app, ids, clock, mail_outbox):
    remind(mock_app, ids["alice"], 1)
    loan = drill_loan(mock_app, ids, -3, 1)
    queue(mock_app)
    clock(1, 3)

    run_pass(mock_app)
    assert reminders(mock_app) == [(loan, OutgoingStatus.PENDING)]
    assert mail_outbox == []

    clock(1, 8)
    run_pass(mock_app)
    assert reminders(mock_app) == [(loan, OutgoingStatus.SENT)]


def test_deleted_borrower_gets_nothing(mock_app, ids, clock):
    remind(mock_app, ids["alice"], 1)
    drill_loan(mock_app, ids, -3, 1)
    with mock_app.app_context():
        db.session.get(User, ids["alice"]).deleted_at = db.func.now()
        db.session.commit()

    queue(mock_app)

    assert reminders(mock_app) == []


def test_longest_delay_stays_shorter_than_the_rows_are_kept():
    assert max(notifications.DAYS_BEFORE) < notifications.KEEP_FINISHED.days


def test_delays_match_the_database_check():
    check = next(
        constraint
        for constraint in NotificationPreference.__table__.constraints
        if str(constraint.name).endswith("days_before_allowed")
    )

    assert str(check.sqltext) == (
        f"days_before IN ({', '.join(str(d) for d in notifications.DAYS_BEFORE)})"
    )
