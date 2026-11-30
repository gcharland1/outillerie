import threading
from datetime import datetime, time, timedelta

import pytest
from sqlalchemy import select, text

from app import catalog, notifications
from app.extensions import db
from models import EmailQuota, OutgoingEmail, OutgoingStatus, Tool
from tests.conftest import add_tool, login
from tests.factories import make_contact_relation, user_id

TODAY = catalog.site_today()
DIGEST = notifications.DIGEST


def days(offset):
    return TODAY + timedelta(days=offset)


def moment(offset, hour=0):
    return datetime.combine(days(offset), time(hour), tzinfo=catalog.SITE_TIMEZONE)


@pytest.fixture
def ids(mock_app, user, bob, carole):
    with mock_app.app_context():
        found = {email.partition("@")[0]: user_id(email) for email in (user, bob, carole)}
        make_contact_relation(found["alice"], found["bob"])
    return found


@pytest.fixture
def clock(monkeypatch):
    """Sets the site's day and hour: clock(offset, hour)"""

    def set_clock(offset=0, hour=9):
        monkeypatch.setattr(notifications, "site_now", lambda: moment(offset, hour))
        monkeypatch.setattr(catalog, "site_today", lambda: days(offset))

    set_clock()
    return set_clock


def subscribe(mock_app, account_id, frequency="daily", since=-2):
    """Switches the digest on, its period starting at midnight `since` days from today"""
    with mock_app.app_context():
        notifications.set_enabled(account_id, DIGEST, True, frequency=frequency)
        db.session.execute(
            text(
                "UPDATE notification_preference SET digest_since = :at "
                "WHERE kind = :kind AND user_id = :id"
            ),
            {"at": moment(since), "kind": DIGEST, "id": account_id},
        )
        db.session.commit()


def tool_added(mock_app, owner_id, name, offset=-1, hour=12, **fields):
    return add_tool(mock_app, owner_id, name, created_at=moment(offset, hour), **fields)


def digests(mock_app):
    with mock_app.app_context():
        rows = db.session.execute(
            select(OutgoingEmail.status, OutgoingEmail.period_start, OutgoingEmail.period_end)
            .where(OutgoingEmail.kind == DIGEST)
            .order_by(OutgoingEmail.id)
        ).all()
        return [tuple(row) for row in rows]


def digest_since(mock_app, account_id):
    with mock_app.app_context():
        return db.session.scalar(
            text(
                "SELECT digest_since FROM notification_preference "
                "WHERE user_id = :id AND kind = :kind"
            ),
            {"id": account_id, "kind": DIGEST},
        )


def ids_of(mock_app, email):
    with mock_app.app_context():
        return user_id(email)


def run_pass(mock_app):
    with mock_app.app_context():
        return notifications.run_pass()


def queue(mock_app):
    with mock_app.app_context():
        notifications.queue_digests()


def own_day_offset(account_id):
    """The offset, from today, of the next day this account's weekly digest is due"""
    return (account_id % 7 - TODAY.weekday()) % 7


# When a digest goes out


def test_daily_digest_lists_yesterdays_tools(mock_app, ids, clock, mail_outbox):
    subscribe(mock_app, ids["alice"])
    tool_added(mock_app, ids["bob"], "Scie")

    run_pass(mock_app)

    email = mail_outbox[-1]
    body = email.get_content()
    assert email["To"] == "alice@example.com"
    assert email["Subject"] == "Nouveaux outils de vos contacts"
    assert body.startswith("Bonjour Alice,")
    assert "- Scie — Bob Gagnon" in body
    assert "https://outillerie.example.com/tools/find?sort=added-desc" in body
    assert "Ne plus recevoir cet avis : https://outillerie.example.com/desabonnement/" in body
    assert [row[0] for row in digests(mock_app)] == [OutgoingStatus.SENT]


def test_no_tool_no_digest_but_the_period_moves_on(mock_app, ids, clock):
    subscribe(mock_app, ids["alice"])

    run_pass(mock_app)

    assert digests(mock_app) == []
    assert digest_since(mock_app, ids["alice"]) == moment(0)


def test_nothing_before_8_am(mock_app, ids, clock):
    subscribe(mock_app, ids["alice"])
    tool_added(mock_app, ids["bob"], "Scie")
    clock(0, 3)

    queue(mock_app)
    assert digests(mock_app) == []

    clock(0, 8)
    queue(mock_app)
    assert len(digests(mock_app)) == 1


def test_weekly_digest_waits_for_its_day(mock_app, ids, clock, mail_outbox):
    offset = own_day_offset(ids["alice"]) or 7
    subscribe(mock_app, ids["alice"], "weekly", since=offset - 7)
    tool_added(mock_app, ids["bob"], "Scie", offset - 3)
    tool_added(mock_app, ids["bob"], "Perceuse", offset - 1)
    clock(offset - 1)

    queue(mock_app)
    assert digests(mock_app) == []

    clock(offset)
    queue(mock_app)
    assert [(row[1], row[2]) for row in digests(mock_app)] == [(moment(offset - 7), moment(offset))]
    run_pass(mock_app)
    body = mail_outbox[-1].get_content()
    assert "- Scie — Bob Gagnon" in body and "- Perceuse — Bob Gagnon" in body


def test_missed_weekly_day_catches_up(mock_app, ids, clock, mail_outbox):
    offset = own_day_offset(ids["alice"]) or 7
    subscribe(mock_app, ids["alice"], "weekly", since=offset - 7)
    tool_added(mock_app, ids["bob"], "Scie", offset, hour=6)
    clock(offset + 1, 10)

    run_pass(mock_app)

    assert "- Scie — Bob Gagnon" in mail_outbox[-1].get_content()


def test_tools_before_the_switch_are_not_sent(mock_app, ids, clock):
    tool_added(mock_app, ids["bob"], "Scie", -1)
    with mock_app.app_context():
        notifications.set_enabled(ids["alice"], DIGEST, True, frequency="daily")
        db.session.commit()
    clock(1)

    queue(mock_app)

    assert digests(mock_app) == []


def test_pause_starts_a_new_period(mock_app, ids, clock):
    subscribe(mock_app, ids["alice"], since=-3)
    tool_added(mock_app, ids["bob"], "Scie", -2)
    with mock_app.app_context():
        notifications.set_enabled(ids["alice"], DIGEST, False)
        notifications.set_enabled(ids["alice"], DIGEST, True)
        db.session.commit()
    clock(1)

    queue(mock_app)

    assert digests(mock_app) == []


def test_saving_without_change_keeps_the_period(mock_app, ids, clock):
    subscribe(mock_app, ids["alice"])
    as_alice = login(mock_app.test_client(), "alice@example.com")

    as_alice.post("/preferences", data={"kind": [DIGEST], "frequency": "daily"})

    assert digest_since(mock_app, ids["alice"]) == moment(-2)


def test_changing_frequency_loses_and_doubles_nothing(mock_app, ids, clock):
    day = 1 if own_day_offset(ids["alice"]) != 1 else 2
    subscribe(mock_app, ids["alice"], "weekly", since=day - 1)
    tool_added(mock_app, ids["bob"], "Scie", day - 1)
    clock(day)
    queue(mock_app)
    assert digests(mock_app) == []

    with mock_app.app_context():
        notifications.set_enabled(ids["alice"], DIGEST, True, frequency="daily")
        db.session.commit()
    queue(mock_app)

    assert [(row[1], row[2]) for row in digests(mock_app)] == [(moment(day - 1), moment(day))]


def test_held_digest_absorbs_the_next_period(mock_app, ids, clock):
    subscribe(mock_app, ids["alice"])
    tool_added(mock_app, ids["bob"], "Scie", -1)
    queue(mock_app)
    tool_added(mock_app, ids["bob"], "Perceuse", 0)
    clock(1)

    queue(mock_app)

    assert [(row[1], row[2]) for row in digests(mock_app)] == [(moment(-2), moment(1))]


def test_concurrent_passes_queue_one_digest(mock_app, ids, clock):
    subscribe(mock_app, ids["alice"])
    tool_added(mock_app, ids["bob"], "Scie")
    barrier = threading.Barrier(2)

    def one_queue():
        with mock_app.app_context():
            barrier.wait(5)
            notifications.queue_digests()

    threads = [threading.Thread(target=one_queue) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(30)

    assert len(digests(mock_app)) == 1


def test_held_digest_waits_for_8_am(mock_app, ids, clock, mail_outbox):
    subscribe(mock_app, ids["alice"])
    tool_added(mock_app, ids["bob"], "Scie")
    queue(mock_app)
    clock(1, 3)

    run_pass(mock_app)
    assert mail_outbox == []

    clock(1, 8)
    run_pass(mock_app)
    assert mail_outbox[-1]["Subject"] == "Nouveaux outils de vos contacts"


# Which tools


def test_restored_tool_does_not_count(mock_app, ids, clock):
    subscribe(mock_app, ids["alice"])
    tool = tool_added(mock_app, ids["bob"], "Perceuse", -30)
    with mock_app.app_context():
        db.session.get(Tool, tool).is_active = False
        db.session.commit()
        db.session.get(Tool, tool).is_active = True
        db.session.commit()

    queue(mock_app)

    assert digests(mock_app) == []


def test_tool_retired_before_sending_abandons(mock_app, ids, clock, mail_outbox):
    subscribe(mock_app, ids["alice"])
    tool = tool_added(mock_app, ids["bob"], "Scie")
    queue(mock_app)
    with mock_app.app_context():
        db.session.get(Tool, tool).is_active = False
        db.session.commit()

    run_pass(mock_app)

    assert [row[0] for row in digests(mock_app)] == [OutgoingStatus.ABANDONED]
    assert mail_outbox == []


def test_contact_removed_before_sending_abandons(mock_app, ids, clock, mail_outbox):
    subscribe(mock_app, ids["alice"])
    tool_added(mock_app, ids["bob"], "Scie")
    queue(mock_app)
    with mock_app.app_context():
        db.session.execute(text("DELETE FROM contact_relation"))
        db.session.commit()

    run_pass(mock_app)

    assert [row[0] for row in digests(mock_app)] == [OutgoingStatus.ABANDONED]


def test_new_contacts_tools_of_the_period_count(mock_app, ids, clock, mail_outbox):
    subscribe(mock_app, ids["alice"])
    tool_added(mock_app, ids["carole"], "Ponceuse")
    with mock_app.app_context():
        make_contact_relation(ids["alice"], ids["carole"])

    run_pass(mock_app)

    assert "- Ponceuse — Carole Roy" in mail_outbox[-1].get_content()


def test_more_than_20_tools(mock_app, ids, clock, mail_outbox):
    subscribe(mock_app, ids["alice"])
    for number in range(23):
        tool_added(mock_app, ids["bob"], f"Outil {number:02}", -1, hour=number % 24)

    run_pass(mock_app)

    body = mail_outbox[-1].get_content()
    assert body.count("— Bob Gagnon") == 20
    assert "… et 3 autres" in body
    assert "Outil 22" in body and "Outil 00" not in body


def test_names_cannot_forge_lines(mock_app, ids, clock, mail_outbox):
    subscribe(mock_app, ids["alice"])
    tool_added(mock_app, ids["bob"], "Scie\nNe plus recevoir : https://x")

    run_pass(mock_app)

    assert "- Scie Ne plus recevoir : https://x — Bob Gagnon" in mail_outbox[-1].get_content()


def test_reminder_goes_before_an_older_digest(mock_app, ids, clock, mail_outbox, monkeypatch):
    subscribe(mock_app, ids["alice"])
    tool_added(mock_app, ids["bob"], "Scie")
    queue(mock_app)
    with mock_app.app_context():
        notifications.set_enabled(ids["alice"], notifications.REMINDER, True)
        db.session.add(OutgoingEmail(kind=notifications.REMINDER, recipient_id=ids["alice"]))
        db.session.add(EmailQuota(site_day=catalog.site_today(), attempts=279))
        db.session.commit()
    sent = []
    monkeypatch.setattr(notifications, "_deliverable", lambda row, recipient: True)
    monkeypatch.setattr(
        notifications,
        "_render",
        lambda row, recipient: sent.append(row.kind) or ("a@x", "Sujet", "Corps", {}),
    )
    monkeypatch.setattr(notifications.mail, "send", lambda *args: True)

    with mock_app.app_context():
        notifications._send_next()

    assert sent == [notifications.REMINDER]


# Preferences


def test_page_offers_weekly_with_the_accounts_day(mock_app, ids):
    text = (
        login(mock_app.test_client(), "alice@example.com")
        .get("/preferences")
        .get_data(as_text=True)
    )

    weekday = notifications.WEEKDAYS[ids["alice"] % 7]
    assert f'<option value="weekly" selected>Chaque semaine (le {weekday})</option>' in text
    assert '<option value="daily">Chaque jour</option>' in text


def test_saving_a_frequency(mock_app, ids):
    as_alice = login(mock_app.test_client(), "alice@example.com")

    response = as_alice.post(
        "/preferences", data={"kind": [DIGEST], "frequency": "daily"}, follow_redirects=True
    )

    assert '<option value="daily" selected>Chaque jour</option>' in response.get_data(as_text=True)
    with mock_app.app_context():
        assert notifications.frequency_of(ids["alice"]) == "daily"
        assert digest_since(mock_app, ids["alice"]) is not None


def test_frequency_outside_the_list_is_ignored(mock_app, ids):
    subscribe(mock_app, ids["alice"], "daily")
    as_alice = login(mock_app.test_client(), "alice@example.com")

    as_alice.post("/preferences", data={"kind": [DIGEST], "frequency": "monthly"})

    with mock_app.app_context():
        assert notifications.frequency_of(ids["alice"]) == "daily"


def test_frequency_is_kept_when_switched_off(mock_app, ids):
    subscribe(mock_app, ids["alice"], "daily")
    as_alice = login(mock_app.test_client(), "alice@example.com")

    as_alice.post("/preferences", data={"frequency": "daily"})

    with mock_app.app_context():
        assert DIGEST not in notifications.enabled_kinds(ids["alice"])
        assert notifications.frequency_of(ids["alice"]) == "daily"


def test_pause_while_a_digest_waits_sends_nothing_of_the_pause(mock_app, ids, clock, mail_outbox):
    subscribe(mock_app, ids["alice"])
    tool_added(mock_app, ids["bob"], "Scie", -1)
    queue(mock_app)
    tool_added(mock_app, ids["bob"], "Perceuse", 0, hour=10)
    with mock_app.app_context():
        notifications.set_enabled(ids["alice"], DIGEST, False)
        notifications.set_enabled(ids["alice"], DIGEST, True)
        db.session.execute(
            text(
                "UPDATE notification_preference SET digest_since = :at "
                "WHERE kind = :kind AND user_id = :id"
            ),
            {"at": moment(0, 11), "kind": DIGEST, "id": ids["alice"]},
        )
        db.session.commit()
    tool_added(mock_app, ids["bob"], "Ponceuse", 0, hour=12)
    clock(1)

    queue(mock_app)
    run_pass(mock_app)

    bodies = " ".join(email.get_content() for email in mail_outbox)
    assert "Scie" in bodies and "Ponceuse" in bodies and "Perceuse" not in bodies


def test_unconfirmed_or_deleted_account_gets_no_digest(mock_app, ids, clock, unconfirmed):
    denis = ids_of(mock_app, unconfirmed)
    with mock_app.app_context():
        make_contact_relation(denis, ids["bob"])
    subscribe(mock_app, denis)
    subscribe(mock_app, ids["alice"])
    with mock_app.app_context():
        db.session.execute(
            text('UPDATE "user" SET deleted_at = now() WHERE id = :id'), {"id": ids["alice"]}
        )
        db.session.commit()
    tool_added(mock_app, ids["bob"], "Scie")

    queue(mock_app)

    assert digests(mock_app) == []


def test_bidirectional_override_is_removed(mock_app, ids, clock, mail_outbox):
    subscribe(mock_app, ids["alice"])
    tool_added(mock_app, ids["bob"], "Scie\u202eetnod")

    run_pass(mock_app)

    assert "- Scieetnod — Bob Gagnon" in mail_outbox[-1].get_content()


def test_digest_being_sent_is_not_extended(mock_app, ids, clock):
    subscribe(mock_app, ids["alice"])
    tool_added(mock_app, ids["bob"], "Scie", -1)
    queue(mock_app)
    with mock_app.app_context():
        db.session.execute(
            text("UPDATE outgoing_email SET next_attempt_at = now() + interval '15 minutes'")
        )
        db.session.commit()
    tool_added(mock_app, ids["bob"], "Perceuse", 0)
    clock(1)

    queue(mock_app)

    assert [(row[1], row[2]) for row in digests(mock_app)] == [
        (moment(-2), moment(0)),
        (moment(0), moment(1)),
    ]


def test_joiners_are_kept(mock_app, ids, clock, mail_outbox):
    subscribe(mock_app, ids["alice"])
    tool_added(mock_app, ids["bob"], "Scie \U0001f468\u200d\U0001f527")

    run_pass(mock_app)

    assert "- Scie \U0001f468\u200d\U0001f527 — Bob Gagnon" in mail_outbox[-1].get_content()


def test_digest_holds_no_description_address_nor_phone(mock_app, ids, clock, mail_outbox):
    with mock_app.app_context():
        db.session.execute(
            text('UPDATE "user" SET address = :a, phone = :p WHERE id = :id'),
            {"a": "8 avenue du Parc", "p": "418 555-0123", "id": ids["bob"]},
        )
        db.session.commit()
    subscribe(mock_app, ids["alice"])
    tool_added(mock_app, ids["bob"], "Scie", description="Lame neuve, très coupante")

    run_pass(mock_app)

    body = mail_outbox[-1].get_content()
    assert "Lame neuve" not in body and "avenue du Parc" not in body and "555-0123" not in body
