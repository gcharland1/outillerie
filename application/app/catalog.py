"""The tools a user sees among their contacts' tools, and how each one stands for a loan."""

from datetime import datetime, time, timedelta
from typing import NamedTuple
from zoneinfo import ZoneInfo

from flask import url_for
from flask_login import current_user
from sqlalchemy import and_, case, exists, func, or_, select, update
from sqlalchemy.orm import joinedload

from app import photos, text_search
from app.extensions import db
from models.contact import ContactRelation
from models.loan import Loan, LoanStatus
from models.tool import Tool, ToolCondition

CONDITION_LABELS = {
    ToolCondition.FUNCTIONAL: "Fonctionnel",
    ToolCondition.NEEDS_REPAIR: "À réparer",
    ToolCondition.OUT_OF_ORDER: "Hors d'usage",
}
DESCRIPTION_MAX_LENGTH = 125
# How far back a tool or a contact is new on the home page.
RECENT_DAYS = 30
NEW_TOOLS = 6
# A word_similarity score from 0 to 1; tuned by the search scenarios of the spec (ADR 0018).
FUZZY_THRESHOLD = 0.5
# Below this normalized length, trigrams match too loosely: only substrings count.
FUZZY_MIN_LENGTH = 3
# The server runs in UTC; a loan's last day ends at midnight where its users live.
SITE_TIMEZONE = ZoneInfo("America/Toronto")
MONTHS = (
    "janvier",
    "février",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "août",
    "septembre",
    "octobre",
    "novembre",
    "décembre",
)

# A claimed handover counts as done until the borrower answers "Pas reçu".
HANDED_OVER = (LoanStatus.HANDOVER_CLAIMED, LoanStatus.LENT)
# The tool may be with the borrower: it stays out until its return is confirmed.
OUT = (*HANDED_OVER, LoanStatus.RETURN_CLAIMED)
BORROWED = (*OUT, LoanStatus.RETURNED)

RELEVANCE = "relevance"
SORT_LABELS = {
    RELEVANCE: "Pertinence",
    "added-desc": "Ajout : plus récents",
    "added-asc": "Ajout : plus anciens",
    "borrowed-desc": "Dernier emprunt : plus récents",
    "borrowed-asc": "Dernier emprunt : plus anciens",
}

AVAILABLE = "Disponible"
PENDING = "En attente de prêt"
NO_CONTACT = "Vous n'avez encore aucun contact"
NO_TOOL = "Vos contacts n'ont encore aucun outil à prêter"
NO_MATCH = "Aucun outil ne correspond à ces filtres"
NO_NEW_TOOL = f"Aucun nouvel outil depuis {RECENT_DAYS} jours"


class ToolCard(NamedTuple):
    tool: Tool
    has_photo: bool
    description: str
    condition: str
    status: str
    available: bool
    # Available and the viewer's email confirmed.
    borrowable: bool
    requested_by_viewer: bool
    borrow_url: str | None
    last_borrowed: str | None


def tool_list(user_id, args, owner=None):
    """What a page listing tools needs: the filters read from its URL, the cards, or why none"""
    filters = {
        "text": args.get("q", "").strip(),
        "available_only": args.get("available") == "1",
    }
    sort = read_sort(args)
    owner_id = owner.id if owner is not None else None
    origin = {
        "origin": "contact" if owner is not None else "find",
        "q": filters["text"] or None,
        "available": "1" if filters["available_only"] else None,
        "sort": sort if sort != RELEVANCE else None,
    }
    tools = visible_tools(user_id, owner_id=owner_id, sort=sort, **filters)
    cards = tool_cards(tools, viewer_id=user_id, origin=origin)
    empty_message = None
    if not cards:
        empty_message = _empty_message(user_id, owner, filtered=any(filters.values()))
    return {
        "filters": filters,
        "sort": sort,
        "sort_labels": SORT_LABELS,
        "cards": cards,
        "empty_message": empty_message,
        "suggest_search": empty_message == NO_CONTACT,
    }


def read_sort(params):
    """The tool order asked for, among SORT_LABELS; relevance for anything else"""
    sort = params.get("sort", RELEVANCE)
    return sort if sort in SORT_LABELS else RELEVANCE


def is_contact(user_id, other_id):
    """Whether two different users are in contact"""
    if user_id == other_id:
        return False
    return db.session.get(ContactRelation, ContactRelation.pair(user_id, other_id)) is not None


def contact_ids(user_id):
    """The ids of the user's contacts"""
    return set(db.session.scalars(contact_ids_query(user_id)))


def visible_tool(user_id, tool_id):
    """One of the contacts' tools the user may see, or None"""
    query = select(Tool).options(joinedload(Tool.owner)).where(Tool.id == tool_id)
    return db.session.scalars(query.where(_visible(user_id))).one_or_none()


def is_available(tool_id):
    """Whether no loan keeps the tool from being requested now"""
    return not db.session.scalar(select(exists().where(Loan.tool_id == tool_id, blocking_loan())))


def count_pending_requests(*conditions):
    """How many unexpired requests meet these conditions on Loan"""
    return _count(pending_request(), *conditions)


def count_upcoming_acceptances(*conditions):
    """How many accepted loans, not handed over nor expired, meet these conditions on Loan"""
    return _count(upcoming_acceptance(), *conditions)


def cancel_unstarted_loans(*conditions, actor_id):
    """Cancels unexpired requests and acceptances meeting these conditions, and queues their
    notice to whichever party did not cause it; the caller commits"""
    from app import notifications

    loans = db.session.scalars(
        select(Loan)
        .where(or_(pending_request(), upcoming_acceptance()), *conditions)
        .order_by(Loan.id)
        .with_for_update(of=Loan)
    ).all()
    if not loans:
        return
    db.session.execute(
        update(Loan)
        .where(Loan.id.in_([loan.id for loan in loans]))
        .values(status=LoanStatus.CANCELED)
        .execution_options(synchronize_session=False)
    )
    for loan in loans:
        lender_id = loan.tool.owner_id
        recipient_id = loan.borrower_id if lender_id == actor_id else lender_id
        notifications.enqueue("loan_canceled", recipient_id, actor_id, loan=loan)


def _count(*conditions):
    return db.session.scalar(select(func.count()).select_from(Loan).where(*conditions))


def requests_for_tool(tool_id):
    return Loan.tool_id == tool_id


def requests_between(user_id, other_id):
    """Requests of either user for a tool of the other"""

    def tools_of(owner_id):
        return select(Tool.id).where(Tool.owner_id == owner_id)

    return or_(
        and_(Loan.borrower_id == user_id, Loan.tool_id.in_(tools_of(other_id))),
        and_(Loan.borrower_id == other_id, Loan.tool_id.in_(tools_of(user_id))),
    )


def cancel_notice(requests, acceptances=0, between=False):
    """What a confirmation page says about the requests and loans its action will cancel"""

    def plural(count):
        return "s" if count > 1 else ""

    parts = []
    if requests:
        parts.append(f"{requests} demande{plural(requests)} d'emprunt en attente")
    if acceptances:
        parts.append(f"{acceptances} prêt{plural(acceptances)} accepté{plural(acceptances)}")
    if not parts:
        return None
    where = " entre vous" if between else ""
    if len(parts) == 2:
        return f"{parts[0]} et {parts[1]}{where} seront annulés"
    count = requests or acceptances
    verb = "seront" if count > 1 else "sera"
    return f"{parts[0]}{where} {verb} annulé{'e' if requests else ''}{plural(count)}"


def has_contacts(user_id):
    return db.session.scalar(select(exists().where(_relations_of(user_id))))


def visible_tools(user_id, owner_id=None, text="", available_only=False, sort=RELEVANCE):
    """The contacts' tools the user may see, filtered and ordered as the spec says"""
    query = select(Tool).options(joinedload(Tool.owner)).where(_visible(user_id))
    if owner_id is not None:
        query = query.where(Tool.owner_id == owner_id)
    if available_only:
        query = query.where(~exists().where(Loan.tool_id == Tool.id, blocking_loan()))
    if text:
        condition, ordering = _text_search(text)
        query = query.where(condition)
        if sort == RELEVANCE:
            query = query.order_by(*ordering)
    if sort == RELEVANCE:
        return db.session.scalars(query.order_by(func.lower(Tool.name), Tool.id)).all()
    if sort.startswith("borrowed"):
        last = _last_borrowed().subquery()
        query = query.outerjoin(last, last.c.tool_id == Tool.id)
        day = last.c.last_borrowed
        ordering = day.desc().nulls_last() if sort == "borrowed-desc" else day.asc().nulls_first()
    else:
        ordering = Tool.created_at.desc() if sort == "added-desc" else Tool.created_at.asc()
    tie = Tool.id.desc() if sort.endswith("desc") else Tool.id.asc()
    return db.session.scalars(query.order_by(ordering, tie)).all()


def recent_tools(user_id, since):
    """The home page's new tools: cards of the latest added since then, and whether more are"""
    tools = db.session.scalars(
        select(Tool)
        .options(joinedload(Tool.owner))
        .where(_visible(user_id), Tool.created_at >= since)
        .order_by(Tool.created_at.desc(), Tool.id.desc())
        .limit(NEW_TOOLS + 1)
    ).all()
    cards = tool_cards(tools[:NEW_TOOLS], viewer_id=user_id, origin={"origin": "home"})
    return cards, len(tools) > NEW_TOOLS


def tool_cards(tools, viewer_id=None, origin=None):
    """What each tool's card shows, with statuses and photos read in one query each"""
    tool_ids = [tool.id for tool in tools]
    statuses, requested_by_viewer = _loan_states(tool_ids, viewer_id)
    photo_ids = photos.tool_ids_with_photo(tool_ids)
    # The viewer is the logged-in user.
    viewer_confirmed = viewer_id is not None and current_user.email_confirmed
    last_borrowed = (
        dict(db.session.execute(_last_borrowed().where(Loan.tool_id.in_(tool_ids))).all())
        if tool_ids
        else {}
    )
    return [
        ToolCard(
            tool=tool,
            has_photo=tool.id in photo_ids,
            description=short_description(tool.description),
            condition=CONDITION_LABELS[tool.condition],
            status=statuses[tool.id],
            available=statuses[tool.id] == AVAILABLE,
            borrowable=statuses[tool.id] == AVAILABLE and viewer_confirmed,
            requested_by_viewer=tool.id in requested_by_viewer,
            borrow_url=url_for("loans.new", tool_id=tool.id, **origin) if origin else None,
            last_borrowed=french_date(last_borrowed[tool.id]) if tool.id in last_borrowed else None,
        )
        for tool in tools
    ]


def loan_statuses(tool_ids):
    """Each tool's loan status label: lent wins over a pending loan, which wins over available"""
    return _loan_states(tool_ids, viewer_id=None)[0]


def site_today():
    return datetime.now(SITE_TIMEZONE).date()


def recent_since():
    """Midnight, site time, of the first day still counted as recent"""
    first_day = site_today() - timedelta(days=RECENT_DAYS)
    return datetime.combine(first_day, time.min, tzinfo=SITE_TIMEZONE)


def tools_added(user_id, start, end):
    """The tools added in [start, end) that the user sees now, latest first, with their owner"""
    return db.session.scalars(
        select(Tool)
        .options(joinedload(Tool.owner))
        .where(_visible(user_id), Tool.created_at >= start, Tool.created_at < end)
        .order_by(Tool.created_at.desc(), Tool.id.desc())
    ).all()


def short_description(description):
    if len(description) <= DESCRIPTION_MAX_LENGTH:
        return description
    return description[:DESCRIPTION_MAX_LENGTH] + "…"


def french_date(day):
    """3 novembre 2026"""
    return f"{day.day} {MONTHS[day.month - 1]} {day.year}"


def _empty_message(user_id, owner, filtered):
    owner_id = owner.id if owner is not None else None
    if filtered and visible_tools(user_id, owner_id=owner_id):
        return NO_MATCH
    if owner is not None:
        return f"{owner.first_name} {owner.last_name} n'a encore aucun outil à prêter"
    if not has_contacts(user_id):
        return NO_CONTACT
    return NO_TOOL


def _relations_of(user_id):
    return or_(ContactRelation.user_a_id == user_id, ContactRelation.user_b_id == user_id)


def contact_ids_query(user_id):
    """A select of the ids of the user's contacts, to filter on in SQL"""
    other = case(
        (ContactRelation.user_a_id == user_id, ContactRelation.user_b_id),
        else_=ContactRelation.user_a_id,
    )
    return select(other).where(_relations_of(user_id))


def pending_request():
    """A request still awaiting an answer: it expires once its first day is over"""
    return and_(Loan.status == LoanStatus.REQUESTED, Loan.start_date >= site_today())


def upcoming_acceptance():
    """An accepted loan not handed over whose last day has not passed"""
    return and_(Loan.status == LoanStatus.ACCEPTED, Loan.end_date >= site_today())


def expired_acceptance():
    """An accepted loan whose last day passed without the tool being handed over"""
    return and_(Loan.status == LoanStatus.ACCEPTED, Loan.end_date < site_today())


def overdue_loan():
    """A loan whose tool is with the borrower past its last day, until a return is claimed"""
    return and_(Loan.status.in_(HANDED_OVER), Loan.end_date < site_today())


def blocking_loan():
    """A loan that keeps the tool from being requested now: out, accepted and not over, pending"""
    return or_(
        Loan.status.in_(OUT),
        upcoming_acceptance(),
        pending_request(),
    )


def _visible(user_id):
    return and_(
        Tool.is_active,
        Tool.condition != ToolCondition.OUT_OF_ORDER,
        Tool.owner_id.in_(contact_ids_query(user_id)),
    )


def _last_borrowed():
    """Each borrowed tool's first day of its latest loan handed over"""
    return (
        select(Loan.tool_id, func.max(Loan.start_date).label("last_borrowed"))
        .where(Loan.status.in_(BORROWED))
        .group_by(Loan.tool_id)
    )


def _loan_states(tool_ids, viewer_id):
    """Each tool's status label, and which tools the viewer has a pending request for"""
    statuses = dict.fromkeys(tool_ids, AVAILABLE)
    requested_by_viewer = set()
    if not tool_ids:
        return statuses, requested_by_viewer
    lent_until = {}
    rows = db.session.execute(
        select(Loan.tool_id, Loan.status, Loan.end_date, Loan.borrower_id).where(
            Loan.tool_id.in_(tool_ids), blocking_loan()
        )
    )
    for tool_id, status, end_date, borrower_id in rows:
        if status in OUT:
            lent_until[tool_id] = max(end_date, lent_until.get(tool_id, end_date))
            continue
        statuses[tool_id] = PENDING
        if status == LoanStatus.REQUESTED and borrower_id == viewer_id:
            requested_by_viewer.add(tool_id)
    for tool_id, end_date in lent_until.items():
        statuses[tool_id] = f"Prêté jusqu'au {french_date(end_date)}"
    return statuses, requested_by_viewer


def _text_search(text):
    """The condition a tool's name or description must meet, and the order of the matches"""
    name_contains = text_search.contains(Tool.name, text)
    description_contains = text_search.contains(Tool.description, text)
    if len(text_search.normalize(text)) < FUZZY_MIN_LENGTH:
        return or_(name_contains, description_contains), [name_contains.desc()]

    name_score = text_search.similarity(Tool.name, text)
    description_score = text_search.similarity(Tool.description, text)
    condition = or_(
        name_contains,
        description_contains,
        name_score >= FUZZY_THRESHOLD,
        description_score >= FUZZY_THRESHOLD,
    )
    return condition, [name_contains.desc(), name_score.desc(), description_score.desc()]
