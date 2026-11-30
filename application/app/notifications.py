"""Email notices: the queue filled by actions, the quota and the scheduled send (ADR 0029)."""

import signal
import threading
import unicodedata
from datetime import datetime, time, timedelta
from typing import NamedTuple

import click
from flask import current_app, render_template, url_for
from flask.cli import AppGroup
from itsdangerous import BadSignature, URLSafeSerializer
from sqlalchemy import Date, and_, case, delete, exists, func, literal, or_, select, text, update
from sqlalchemy.dialects.postgresql import insert

from app import catalog, mail
from app.extensions import db
from models.contact import ContactRequest
from models.loan import Loan, LoanStatus
from models.notification import EmailQuota, NotificationPreference, OutgoingEmail, OutgoingStatus
from models.tool import Tool
from models.user import User

QUEUE_DAILY_LIMIT = 280
MAX_ATTEMPTS = 3
RETRY_DELAY = timedelta(minutes=15)
REPEAT_WINDOW = timedelta(hours=24)
KEEP_FINISHED = timedelta(days=7)
BATCH_SIZE = 50
LOOP_SECONDS = 60
UNSUBSCRIBE_SALT = "desabonnement-courriel"
REMINDER = "loan_reminder"
# The reminder never goes out before this hour, site time (ADR 0034).
REMINDER_HOUR = 8
# Kept below KEEP_FINISHED: a reminder's row is its trace until its loan is due (ADR 0034).
DAYS_BEFORE = {0: "Le jour même", 1: "La veille", 2: "2 jours avant", 5: "5 jours avant"}
DEFAULT_DAYS_BEFORE = 1
DIGEST = "tools_digest"
FREQUENCIES = {"daily": "Chaque jour", "weekly": "Chaque semaine"}
DEFAULT_FREQUENCY = "weekly"
WEEKDAYS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
DIGEST_LIMIT = 20
# Characters a user may type in a name that must not show as such in an email.
UNSEEN_CATEGORIES = {"Cc", "Zl", "Zp"}
JOINERS = {"\u200c", "\u200d"}


class Kind(NamedTuple):
    name: str
    section: str
    label: str
    subject: str
    # The loan status that keeps a call to act current; None for an informative notice.
    awaited_status: LoanStatus | None = None
    # Lower goes first: notices caused by an action, then reminders, then digests.
    priority: int = 0


LOANS, CONTACTS = "Prêts", "Contacts"
KINDS = {
    kind.name: kind
    for kind in (
        Kind(
            "loan_requested",
            LOANS,
            "Nouvelle demande de prêt",
            "Nouvelle demande de prêt",
            LoanStatus.REQUESTED,
        ),
        Kind("loan_accepted", LOANS, "Demande acceptée", "Demande de prêt acceptée"),
        Kind("loan_refused", LOANS, "Demande refusée", "Demande de prêt refusée"),
        Kind(
            "loan_handed_over",
            LOANS,
            "Remise déclarée",
            "Remise d'un outil à confirmer",
            LoanStatus.HANDOVER_CLAIMED,
        ),
        Kind(
            "loan_given_back",
            LOANS,
            "Retour déclaré",
            "Retour d'un outil à confirmer",
            LoanStatus.RETURN_CLAIMED,
        ),
        Kind("loan_not_received", LOANS, "Pas reçu", "Outil pas reçu"),
        Kind("loan_canceled", LOANS, "Demande ou prêt annulé", "Demande ou prêt annulé"),
        Kind(REMINDER, LOANS, "Rappel d'échéance", "Rappel : un outil à rendre", priority=1),
        Kind(
            "contact_requested",
            CONTACTS,
            "Nouvelle demande de contact",
            "Nouvelle demande de contact",
        ),
        Kind(
            "contact_accepted",
            CONTACTS,
            "Demande de contact acceptée",
            "Demande de contact acceptée",
        ),
        Kind(
            DIGEST,
            CONTACTS,
            "Nouveaux outils de mes contacts",
            "Nouveaux outils de vos contacts",
            priority=2,
        ),
    )
}
SECTIONS = (LOANS, CONTACTS)
# Emails sent on the spot: counted in the quota, never held back, no preference (ADR 0029).
EMAIL_CONFIRMATION = "email_confirmation"
LOGOUT_ALL_NOTICE = "logout_all_notice"
PASSWORD_RESET = "password_reset"
PASSWORD_CHANGED_NOTICE = "password_changed_notice"

cli = AppGroup("courriels", help="File d'envoi des courriels.")


def enabled_kinds(user_id):
    return set(
        db.session.scalars(
            select(NotificationPreference.kind).where(
                NotificationPreference.user_id == user_id, NotificationPreference.enabled
            )
        )
    )


def set_enabled(user_id, kind, enabled, days_before=None, frequency=None):
    """Records one switch, and the reminder's delay or the digest's frequency when given; the
    last write wins when two meet. Switching the digest on starts its period (ADR 0035)"""
    values = {"enabled": enabled}
    if days_before is not None:
        values["days_before"] = days_before
    if frequency is not None:
        values["frequency"] = frequency
    statement = insert(NotificationPreference).values(user_id=user_id, kind=kind, **values)
    updates = {**values, "updated_at": func.now()}
    if kind == DIGEST:
        statement = statement.values(digest_since=func.now() if enabled else None)
        switched_on = and_(NotificationPreference.enabled.is_(False), statement.excluded.enabled)
        updates["digest_since"] = case(
            (switched_on, func.now()), else_=NotificationPreference.digest_since
        )
    db.session.execute(
        statement.on_conflict_do_update(index_elements=["user_id", "kind"], set_=updates)
    )


def frequency_of(user_id):
    """The digest's frequency the user chose, or the one offered by default"""
    frequency = db.session.scalar(
        select(NotificationPreference.frequency).where(
            NotificationPreference.user_id == user_id, NotificationPreference.kind == DIGEST
        )
    )
    return frequency or DEFAULT_FREQUENCY


def digest_weekday(user_id):
    """The day of the week a weekly digest goes out: spread over the week by account"""
    return WEEKDAYS[user_id % 7]


def days_before_of(user_id):
    """The reminder's delay the user chose, or the one offered by default"""
    days = db.session.scalar(
        select(NotificationPreference.days_before).where(
            NotificationPreference.user_id == user_id, NotificationPreference.kind == REMINDER
        )
    )
    return DEFAULT_DAYS_BEFORE if days is None else days


def site_now():
    return datetime.now(catalog.SITE_TIMEZONE)


def queue_reminders():
    """Queues the due-date reminder of each handed-over loan whose due date falls within its
    borrower's delay, from REMINDER_HOUR on, never on the handover day; at most one per loan"""
    now = site_now()
    if now.hour < REMINDER_HOUR:
        return
    today = now.date()
    reminded = (
        select(literal(REMINDER), Loan.borrower_id, Loan.id, Loan.tool_id)
        .join(User, User.id == Loan.borrower_id)
        .join(
            NotificationPreference,
            and_(
                NotificationPreference.user_id == Loan.borrower_id,
                NotificationPreference.kind == REMINDER,
                NotificationPreference.enabled,
            ),
        )
        .where(
            Loan.status.in_(catalog.HANDED_OVER),
            Loan.end_date >= today,
            Loan.end_date
            <= literal(today, Date)
            + func.coalesce(NotificationPreference.days_before, DEFAULT_DAYS_BEFORE),
            # A loan's first day, or the day its receipt was confirmed, is the handover day.
            Loan.start_date < today,
            or_(
                Loan.lent_at.is_(None),
                func.date(func.timezone(catalog.SITE_TIMEZONE.key, Loan.lent_at)) != today,
            ),
            User.deleted_at.is_(None),
            User.email_confirmed_at.is_not(None),
        )
    )
    db.session.execute(
        insert(OutgoingEmail)
        .from_select(["kind", "recipient_id", "loan_id", "tool_id"], reminded)
        .on_conflict_do_nothing(
            index_elements=["loan_id"], index_where=text(f"kind = '{REMINDER}'")
        )
    )
    db.session.commit()


def enqueue(kind, recipient_id, actor_id, loan=None, contact_request_id=None):
    """Queues a notice in the action's transaction, unless the recipient would not receive it or
    the same actor already caused the same notice about the same thing within a day; a notice
    still waiting then points to the latest object"""
    recipient = db.session.get(User, recipient_id)
    if recipient is None or recipient.deleted_at is not None or not recipient.email_confirmed:
        return
    if kind not in enabled_kinds(recipient_id):
        return
    tool_id = loan.tool_id if loan is not None else None
    earlier = db.session.scalar(
        select(OutgoingEmail)
        .where(
            OutgoingEmail.kind == kind,
            OutgoingEmail.actor_id == actor_id,
            OutgoingEmail.recipient_id == recipient_id,
            OutgoingEmail.tool_id.is_not_distinct_from(tool_id),
            OutgoingEmail.status != OutgoingStatus.ABANDONED,
            OutgoingEmail.created_at > func.now() - REPEAT_WINDOW,
        )
        .order_by(OutgoingEmail.id.desc())
        .limit(1)
        # Waits for a pass holding the row: abandoned meanwhile, it no longer holds back.
        .with_for_update()
    )
    if earlier is not None:
        if earlier.status == OutgoingStatus.PENDING:
            # Still unsent: it now announces the latest object, so a withdrawn request
            # remade meanwhile is not left without its notice.
            earlier.loan_id = loan.id if loan is not None else None
            earlier.contact_request_id = contact_request_id
        return
    db.session.add(
        OutgoingEmail(
            kind=kind,
            recipient_id=recipient_id,
            actor_id=actor_id,
            loan_id=loan.id if loan is not None else None,
            tool_id=tool_id,
            contact_request_id=contact_request_id,
        )
    )


def send_now(kind, recipient_id, to, subject, body):
    """Sends an email on the spot, then records it and counts it in the quota, which never holds
    it back; the caller has already committed its action"""
    sent = mail.send(to, subject, body)
    db.session.add(
        OutgoingEmail(
            kind=kind,
            recipient_id=recipient_id,
            status=OutgoingStatus.SENT if sent else OutgoingStatus.FAILED,
            attempts=1,
            finished_at=func.now(),
        )
    )
    _count_attempt()
    db.session.commit()
    return sent


def unsubscribe_token(user, kind):
    return _serializer().dumps({"id": user.id, "email": user.email, "kind": kind})


def unsubscribe_target(token):
    """The live account and the notice kind a link turns off, or None for an invalid link"""
    try:
        claims = _serializer().loads(token)
        user_id, email, kind = claims["id"], claims["email"], claims["kind"]
    except (BadSignature, KeyError, TypeError):
        return None
    if kind not in KINDS:
        return None
    user = db.session.get(User, user_id)
    if user is None or user.deleted_at is not None or user.email != email:
        return None
    return user, KINDS[kind]


def unsubscribe_url(user, kind):
    token = unsubscribe_token(user, kind)
    return _site_url(url_for("preferences.unsubscribe_page", token=token))


def queue_digests():
    """Queues the digest of each account due, from REMINDER_HOUR on: its period runs from the
    last one (or the switch) to midnight today, site time; an empty period only moves on. A
    weekly digest is due once its day has passed since its last period, so a missed day catches
    up on the next pass"""
    now = site_now()
    if now.hour < REMINDER_HOUR:
        return
    today = now.date()
    end = _site_midnight(today)
    candidates = db.session.execute(
        select(
            NotificationPreference.user_id,
            NotificationPreference.frequency,
            NotificationPreference.digest_since,
        )
        .join(User, User.id == NotificationPreference.user_id)
        .where(
            NotificationPreference.kind == DIGEST,
            NotificationPreference.enabled,
            NotificationPreference.digest_since < end,
            User.deleted_at.is_(None),
            User.email_confirmed_at.is_not(None),
        )
    ).all()
    db.session.rollback()
    for user_id, frequency, since in candidates:
        if (frequency or DEFAULT_FREQUENCY) == "weekly":
            last_day = today - timedelta(days=(today.weekday() - user_id % 7) % 7)
            if since >= _site_midnight(last_day):
                continue
        _queue_digest(user_id, end)


def _site_midnight(day):
    return datetime.combine(day, time.min, tzinfo=catalog.SITE_TIMEZONE)


def _queue_digest(user_id, end):
    mine = and_(
        NotificationPreference.user_id == user_id,
        NotificationPreference.kind == DIGEST,
        NotificationPreference.enabled,
    )
    # Locked, then moved on: a concurrent pass waits, then finds the period already taken.
    start = db.session.scalar(
        select(NotificationPreference.digest_since)
        .where(mine, NotificationPreference.digest_since < end)
        .with_for_update()
    )
    if start is None:
        db.session.rollback()
        return
    db.session.execute(
        update(NotificationPreference)
        .where(mine)
        .values(digest_since=end)
        .execution_options(synchronize_session=False)
    )
    if catalog.tools_added(user_id, start, end):
        waiting = db.session.scalar(
            select(OutgoingEmail)
            .where(
                OutgoingEmail.kind == DIGEST,
                OutgoingEmail.recipient_id == user_id,
                OutgoingEmail.status == OutgoingStatus.PENDING,
                OutgoingEmail.period_end == start,
                # Not being sent nor waiting for a retry: its text is not rendered yet.
                OutgoingEmail.next_attempt_at <= func.now(),
            )
            .with_for_update()
        )
        if waiting is not None:
            # Held back by the quota: it now covers the next period too rather than a second email.
            waiting.period_end = end
        else:
            db.session.add(
                OutgoingEmail(kind=DIGEST, recipient_id=user_id, period_start=start, period_end=end)
            )
    db.session.commit()


def run_pass(stop=None):
    """Purges old rows, then sends due notices until the batch, the quota or a stop request ends
    the pass; returns how many were sent"""
    stop = stop or threading.Event()
    _purge()
    queue_reminders()
    queue_digests()
    sent = 0
    for _ in range(BATCH_SIZE):
        if stop.is_set():
            break
        outcome = _send_next()
        if outcome is None:
            break
        sent += outcome
    return sent


def _send_next():
    """Handles the oldest due notice: None once there is nothing to do, else 1 if it was sent"""
    row = db.session.scalar(
        select(OutgoingEmail)
        .where(
            OutgoingEmail.status == OutgoingStatus.PENDING,
            OutgoingEmail.next_attempt_at <= func.now(),
            OutgoingEmail.kind.in_(KINDS),
            # Held back by the quota or retried, a reminder or a digest never goes out at night.
            or_(
                OutgoingEmail.kind.not_in([REMINDER, DIGEST]),
                literal(site_now().hour >= REMINDER_HOUR),
            ),
        )
        .order_by(
            case({kind.name: kind.priority for kind in KINDS.values()}, value=OutgoingEmail.kind),
            OutgoingEmail.next_attempt_at,
            OutgoingEmail.id,
        )
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    if row is None:
        db.session.rollback()
        return None
    row_id = row.id
    try:
        recipient = db.session.scalar(
            select(User).where(User.id == row.recipient_id).with_for_update(read=True)
        )
        if not _deliverable(row, recipient):
            row.status, row.finished_at = OutgoingStatus.ABANDONED, func.now()
            db.session.commit()
            return 0
        if _count_attempt() > QUEUE_DAILY_LIMIT:
            db.session.rollback()
            return None
        row.attempts += 1
        row.next_attempt_at = func.now() + RETRY_DELAY
        message = _render(row, recipient)
        attempts = row.attempts
        db.session.commit()
    except Exception:  # noqa: BLE001 - one broken row must not block the queue behind it
        db.session.rollback()
        current_app.logger.exception("Avis %s impossible à préparer", row_id)
        _finish(row_id, OutgoingStatus.FAILED)
        return 0

    # No lock is held while talking to the SMTP server; the row waits RETRY_DELAY meanwhile.
    sent = mail.send(*message)
    if sent:
        status = OutgoingStatus.SENT
    elif attempts >= MAX_ATTEMPTS:
        status = OutgoingStatus.FAILED
    else:
        return 0
    _finish(row_id, status)
    return 1 if sent else 0


def _finish(row_id, status):
    db.session.execute(
        update(OutgoingEmail)
        .where(OutgoingEmail.id == row_id)
        .values(status=status, finished_at=func.now())
    )
    db.session.commit()


def _deliverable(row, recipient):
    if recipient is None or recipient.deleted_at is not None or not recipient.email_confirmed:
        return False
    if row.kind not in enabled_kinds(recipient.id):
        return False
    if row.kind == DIGEST:
        return bool(catalog.tools_added(recipient.id, row.period_start, row.period_end))
    if row.kind == REMINDER:
        loan = db.session.get(Loan, row.loan_id)
        return loan.status in catalog.HANDED_OVER and loan.end_date >= catalog.site_today()
    awaited = KINDS[row.kind].awaited_status
    if awaited == LoanStatus.REQUESTED:
        return db.session.scalar(
            select(exists().where(Loan.id == row.loan_id, catalog.pending_request()))
        )
    if awaited is not None:
        return db.session.get(Loan, row.loan_id).status == awaited
    if row.kind == "contact_requested":
        return db.session.get(ContactRequest, row.contact_request_id) is not None
    return True


def _count_attempt():
    """Counts one send attempt in today's quota, locking today's row; the new total"""
    return db.session.scalar(
        insert(EmailQuota)
        .values(site_day=catalog.site_today(), attempts=1)
        .on_conflict_do_update(
            index_elements=["site_day"], set_={"attempts": EmailQuota.attempts + 1}
        )
        .returning(EmailQuota.attempts)
    )


def _purge():
    db.session.execute(
        delete(OutgoingEmail).where(
            OutgoingEmail.status != OutgoingStatus.PENDING,
            OutgoingEmail.finished_at < func.now() - KEEP_FINISHED,
        )
    )
    db.session.commit()


def _render(row, recipient):
    """The recipient's address, the subject, the body and the unsubscribe headers of a notice"""
    kind = KINDS[row.kind]
    with current_app.test_request_context(base_url=_base_url()):
        context = {
            "recipient": recipient,
            "actor": db.session.get(User, row.actor_id) if row.actor_id else None,
            "kind": kind,
            "unsubscribe": unsubscribe_url(recipient, kind.name),
            "preferences": _site_url(url_for("preferences.show")),
            "my_loans": _site_url(url_for("loans.mine")),
            "my_contacts": _site_url(url_for("contacts.mine")),
        }
        if row.loan_id is not None:
            loan = db.session.get(Loan, row.loan_id)
            context.update(
                tool=db.session.get(Tool, loan.tool_id),
                other=loan.borrower if loan.lender.id == recipient.id else loan.lender,
                start=catalog.french_date(loan.start_date),
                end=catalog.french_date(loan.end_date),
                due_in=_due_in((loan.end_date - catalog.site_today()).days),
            )
        if row.kind == DIGEST:
            tools = catalog.tools_added(recipient.id, row.period_start, row.period_end)
            context.update(
                tools=[
                    (_plain(tool.name), _plain(f"{tool.owner.first_name} {tool.owner.last_name}"))
                    for tool in tools[:DIGEST_LIMIT]
                ],
                others=max(len(tools) - DIGEST_LIMIT, 0),
                find_tools=_site_url(url_for("tools.find", sort="added-desc")),
            )
        body = render_template(f"notifications/{kind.name}.txt", **context)
    headers = {
        "List-Unsubscribe": f"<{context['unsubscribe']}>",
        "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
    }
    return recipient.email, kind.subject, body, headers


def _plain(text):
    """The text on one line: control characters and runs of spaces become one space, format
    characters (bidirectional overrides) are dropped, but not the joiners of emoji and scripts"""
    kept = "".join(c for c in text if unicodedata.category(c) != "Cf" or c in JOINERS)
    shown = "".join(" " if unicodedata.category(c) in UNSEEN_CATEGORIES else c for c in kept)
    return " ".join(shown.split())


def _due_in(days):
    if days == 0:
        return "aujourd'hui"
    if days == 1:
        return "demain"
    return f"dans {days} jours"


def _base_url():
    return current_app.config["SITE_URL"].rstrip("/")


def _site_url(path):
    # Never built from a request's Host header.
    return _base_url() + path


def _serializer():
    # No timestamp: an unsubscribe link never expires (ADR 0033).
    return URLSafeSerializer(current_app.secret_key, salt=UNSUBSCRIBE_SALT)


@cli.command("passage")
def pass_command():
    """Fait un passage : purge et envoi des courriels dus."""
    click.echo(f"{run_pass()} courriel(s) envoyé(s)")


@cli.command("boucle")
def loop_command():
    """Fait un passage par minute jusqu'à SIGTERM."""
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    loop(stop)


def loop(stop, wait=LOOP_SECONDS):
    while not stop.is_set():
        try:
            run_pass(stop)
        except Exception:  # noqa: BLE001 - one bad pass must not stop the service
            db.session.rollback()
            current_app.logger.exception("Passage de la file d'envoi en échec")
        stop.wait(wait)
