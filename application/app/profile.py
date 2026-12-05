"""The user's own account: address, phone, sessions, and deletion by anonymization (ADR 0023)."""

import math
import re
import secrets
from typing import NamedTuple

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_remembered, login_required, login_user, logout_user
from sqlalchemy import delete, exists, func, or_, select, update
from sqlalchemy.orm import joinedload
from werkzeug.security import check_password_hash, generate_password_hash

from app import (
    addresses,
    auth,
    catalog,
    email_confirmation,
    geocoding,
    loans,
    notifications,
    password_reset,
    passwords,
    photos,
    text_search,
)
from app.extensions import db
from models.contact import ContactRelation, ContactRequest
from models.loan import Loan
from models.notification import NotificationPreference, OutgoingEmail, OutgoingStatus
from models.tool import Tool
from models.user import User

PHONE_MAX_LENGTH = User.phone.type.length
PHONE_CHARACTERS = re.compile(r"[0-9 +\-().]*")

SAVED = "Votre profil a été enregistré"
PHONE_TOO_LONG = f"Le téléphone ne doit pas dépasser {PHONE_MAX_LENGTH} caractères"
PHONE_INVALID = (
    "Le téléphone ne peut contenir que des chiffres, des espaces et les caractères + - ( ) ."
)
ADDRESS_SAVED = "Votre adresse a été enregistrée"
ADDRESS_REMOVED = "Votre adresse a été retirée"
ADDRESS_NOT_FOUND = "Adresse introuvable. Vérifiez le numéro civique, la rue et la municipalité."
ADDRESS_UNAVAILABLE = (
    "La vérification de l'adresse est impossible pour le moment. Réessayez plus tard."
)
LOANS_IN_PROGRESS = "Tous vos prêts en cours doivent être complétés avant de supprimer votre compte"
MISMATCH = "Le nom ou le mot de passe ne correspond pas"
CURRENT_PASSWORD_INVALID = "Le mot de passe actuel est invalide"
SAME_PASSWORD = "Le nouveau mot de passe doit être différent de l'actuel."
PASSWORD_CHANGED = "Votre mot de passe a été changé"
LOGGED_OUT_SUBJECT = "Vos appareils ont été déconnectés"
LOGGED_OUT_BODY = (
    "Bonjour {name},\n\n"
    "Tous les appareils connectés à votre compte L'Outillerie viennent d'être déconnectés.\n\n"
    "Si vous n'êtes pas à l'origine de cette demande, quelqu'un a pu utiliser l'un de vos "
    "appareils connectés.\n"
)

bp = Blueprint("profile", __name__, url_prefix="/profile")


class LoanInProgress(NamedTuple):
    tool: Tool
    other: User
    status: str


@bp.app_context_processor
def inject_email_to_confirm():
    """1 while the logged-in user has not confirmed their email, for the menu's badge"""
    unconfirmed = current_user.is_authenticated and not current_user.email_confirmed
    return {"email_to_confirm": 1 if unconfirmed else 0}


@bp.route("")
@login_required
def show():
    return _render_show({"phone": current_user.phone or ""})


@bp.route("", methods=["POST"])
@login_required
def save():
    # Only this field: a submitted name, email or address is ignored.
    values = {"phone": request.form.get("phone", "").strip()}
    errors = _profile_errors(values)
    if errors:
        for error in errors:
            flash(error)
        return _render_show(values)
    # Not the object load_user read: a deletion holding the account's lock must win.
    result = db.session.execute(
        update(User)
        .where(User.id == current_user.id, User.deleted_at.is_(None))
        .values(phone=values["phone"] or None)
        .execution_options(synchronize_session=False)
    )
    db.session.commit()
    if result.rowcount == 0:
        logout_user()
        return redirect(url_for("auth.login"))
    flash(SAVED, "success")
    return redirect(url_for("profile.show"))


@bp.route("/adresse")
@login_required
def edit_address():
    values = {field: getattr(current_user, field) or "" for field in addresses.FIELDS}
    values["province"] = values["province"] or addresses.DEFAULT_PROVINCE
    return _render_address(values)


@bp.route("/adresse", methods=["POST"])
@login_required
def save_address():
    values = {field: request.form.get(field, "").strip() for field in addresses.FIELDS}
    errors = addresses.errors(values)
    if errors:
        for error in errors:
            flash(error)
        if values["province"] not in geocoding.PROVINCES:
            values["province"] = addresses.DEFAULT_PROVINCE
        return _render_address(values)
    values["postal_code"] = addresses.normalized_postal_code(values["postal_code"])
    if addresses.same_place(current_user, values):
        location = geocoding.Location(current_user.latitude, current_user.longitude)
    else:
        # Ends the transaction load_user began: nothing is held while Nominatim answers.
        db.session.rollback()
        location = geocoding.locate(*(values[field] for field in addresses.SEARCHED_FIELDS))
        if location in (geocoding.NOT_FOUND, geocoding.UNAVAILABLE):
            flash(ADDRESS_NOT_FOUND if location == geocoding.NOT_FOUND else ADDRESS_UNAVAILABLE)
            return _render_address(values)
    me = current_user.id
    # Exclusive on the contacts too: two contacts saving at once each read the other's new
    # position; sorted by id like lock_live_accounts, which takes the same rows. NO KEY UPDATE
    # lets a contact's deletion still insert the emails that refer to these accounts.
    accounts = db.session.scalars(
        select(User)
        .where(or_(User.id == me, User.id.in_(addresses.contacts_of(me))))
        .where(User.deleted_at.is_(None))
        .order_by(User.id)
        .with_for_update(key_share=True)
        .execution_options(populate_existing=True)
    ).all()
    account = next((account for account in accounts if account.id == me), None)
    if account is None:
        db.session.rollback()
        logout_user()
        return redirect(url_for("auth.login"))
    for field in addresses.FIELDS:
        setattr(account, field, values[field] or None)
    account.latitude = location.latitude
    account.longitude = location.longitude
    account.address = None
    addresses.replace_distances(account)
    db.session.commit()
    flash(ADDRESS_SAVED, "success")
    return redirect(url_for("profile.show"))


@bp.route("/adresse/retirer", methods=["GET"])
@login_required
def confirm_remove_address():
    if not addresses.has_address(current_user):
        return redirect(url_for("profile.show"))
    return render_template("profile/confirm_remove_address.html")


@bp.route("/adresse/retirer", methods=["POST"])
@login_required
def remove_address():
    account = db.session.scalar(
        select(User)
        .where(User.id == current_user.id, User.deleted_at.is_(None))
        .with_for_update(key_share=True)
        .execution_options(populate_existing=True)
    )
    if account is None:
        logout_user()
        return redirect(url_for("auth.login"))
    if not addresses.has_address(account):
        db.session.rollback()
        return redirect(url_for("profile.show"))
    addresses.clear(account)
    addresses.delete_distances(account.id)
    db.session.commit()
    flash(ADDRESS_REMOVED, "success")
    return redirect(url_for("profile.show"))


@bp.route("/courriel/renvoyer", methods=["POST"])
@login_required
def resend_confirmation():
    # Locked until commit: of two resends at once, only one sends.
    account = db.session.scalar(
        select(User)
        .where(User.id == current_user.id, User.deleted_at.is_(None))
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if account is None:
        logout_user()
        return redirect(url_for("auth.login"))
    if account.email_confirmed:
        db.session.rollback()
        flash(email_confirmation.ALREADY_CONFIRMED)
        return redirect(url_for("profile.show"))
    # Not now(), the transaction start: a concurrent resend may have committed since.
    now = db.session.scalar(select(func.clock_timestamp()))
    sent_at = account.email_confirmation_sent_at
    if sent_at is not None and now - sent_at < email_confirmation.RESEND_DELAY:
        db.session.rollback()
        remaining = email_confirmation.RESEND_DELAY - (now - sent_at)
        flash(email_confirmation.TOO_SOON.format(minutes=math.ceil(remaining.total_seconds() / 60)))
        return redirect(url_for("profile.show"))
    account.email_confirmation_sent_at = now
    db.session.commit()
    email_confirmation.send_link(account)
    flash(email_confirmation.SENT.format(email=account.email), "success")
    return redirect(url_for("profile.show"))


@bp.route("/password", methods=["POST"])
@login_required
def change_password():
    # Read before the version turns: the cookie still decodes to this device's choice.
    remember = login_remembered()
    account = db.session.scalar(
        select(User)
        .where(User.id == current_user.id, User.deleted_at.is_(None))
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if account is None:
        logout_user()
        return redirect(url_for("auth.login"))
    current = request.form.get("current_password", "")
    new = request.form.get("password", "")
    errors = []
    if not check_password_hash(account.password, current):
        errors.append(CURRENT_PASSWORD_INVALID)
    errors += passwords.errors(new, request.form.get("confirm_password", ""))
    if not errors and check_password_hash(account.password, new):
        errors.append(SAME_PASSWORD)
    if errors:
        db.session.rollback()
        for error in errors:
            flash(error)
        return _render_show({"phone": current_user.phone or ""})
    account.password = generate_password_hash(new, method="pbkdf2:sha256")
    # Refuses every other session and remember cookie of the account (ADR 0028).
    account.session_version += 1
    db.session.commit()
    # This device gets the new version; its session, and so its CSRF token, stays.
    login_user(account, remember=remember)
    if not remember:
        session["_remember"] = "clear"
    if account.email_confirmed:
        password_reset.send_changed_notice(account.id, account.email, account.first_name)
    flash(PASSWORD_CHANGED, "success")
    return redirect(url_for("profile.show"))


@bp.route("/logout-all", methods=["GET"])
@login_required
def confirm_logout_all():
    return render_template("profile/confirm_logout_all.html")


@bp.route("/logout-all", methods=["POST"])
@login_required
def logout_all():
    # Every session and remember cookie carries the version: changing it refuses them all.
    result = db.session.execute(
        update(User)
        .where(User.id == current_user.id, User.deleted_at.is_(None))
        .values(session_version=User.session_version + 1)
        .returning(User.id, User.email, User.first_name, User.email_confirmed_at)
        .execution_options(synchronize_session=False)
    )
    account = result.one_or_none()
    db.session.commit()
    if account is None:
        logout_user()
        return redirect(url_for("auth.login"))
    if account.email_confirmed_at is not None:
        body = LOGGED_OUT_BODY.format(name=account.first_name)
        notifications.send_now(
            notifications.LOGOUT_ALL_NOTICE, account.id, account.email, LOGGED_OUT_SUBJECT, body
        )
    auth.end_session()
    return redirect(url_for("auth.logged_out", reason="all-devices"))


@bp.route("/delete", methods=["GET"])
@login_required
def confirm_delete():
    if loans_in_progress(current_user.id):
        flash(LOANS_IN_PROGRESS)
        return redirect(url_for("profile.show"))
    return _render_confirm_delete(name="")


@bp.route("/delete", methods=["POST"])
@login_required
def delete_account():
    name = request.form.get("name", "")
    if not (
        _is_full_name(name)
        and check_password_hash(current_user.password, request.form.get("password", ""))
    ):
        flash(MISMATCH)
        return _render_confirm_delete(name)

    me = current_user.id
    # The account first, as every write linking two accounts does, then its tools and loans.
    deleted_at = db.session.scalar(select(User.deleted_at).where(User.id == me).with_for_update())
    if deleted_at is not None:
        # Sent twice: the first deletion is done, the account is not anonymized again.
        db.session.rollback()
        return _logged_out_after_deletion()
    db.session.execute(
        select(Tool.id).where(Tool.owner_id == me).order_by(Tool.id).with_for_update()
    )
    db.session.execute(select(Loan.id).where(_involving(me)).order_by(Loan.id).with_for_update())
    if db.session.scalar(select(exists().where(_involving(me), Loan.status.in_(catalog.OUT)))):
        db.session.rollback()
        flash(LOANS_IN_PROGRESS)
        return redirect(url_for("profile.show"))

    catalog.cancel_unstarted_loans(_involving(me), actor_id=me)
    db.session.execute(
        update(Loan)
        .where(Loan.borrower_id == me)
        .values(message=None)
        .execution_options(synchronize_session=False)
    )
    for tool in db.session.scalars(select(Tool).where(Tool.owner_id == me)).all():
        tool.is_active = False
        tool.description = ""
        tool.private_notes = None
        photos.remove_photo(tool)
    db.session.execute(
        delete(ContactRequest).where(
            or_(ContactRequest.requester_id == me, ContactRequest.recipient_id == me)
        )
    )
    db.session.execute(
        delete(ContactRelation).where(
            or_(ContactRelation.user_a_id == me, ContactRelation.user_b_id == me)
        )
    )
    db.session.execute(delete(NotificationPreference).where(NotificationPreference.user_id == me))
    # A row the sending service holds is skipped: it abandons it once this deletion commits.
    pending = (
        select(OutgoingEmail.id)
        .where(OutgoingEmail.recipient_id == me, OutgoingEmail.status == OutgoingStatus.PENDING)
        .with_for_update(skip_locked=True)
    )
    db.session.execute(delete(OutgoingEmail).where(OutgoingEmail.id.in_(pending)))
    account = db.session.get(User, me)
    account.email = None
    # Its distances went with its contact relations, by the database's cascade.
    addresses.clear(account)
    account.phone = None
    # A hash in the expected format of a secret thrown away: no password ever matches it.
    account.password = generate_password_hash(secrets.token_urlsafe(32))
    account.deleted_at = func.now()
    db.session.commit()
    return _logged_out_after_deletion()


def _logged_out_after_deletion():
    auth.end_session()
    return redirect(url_for("auth.logged_out", reason="account-deleted"))


def loans_in_progress(user_id):
    """The user's loans whose tool may be away, as borrower or lender: they block a deletion"""
    rows = db.session.execute(
        select(Loan, catalog.overdue_loan())
        .options(joinedload(Loan.tool).joinedload(Tool.owner), joinedload(Loan.borrower))
        .where(_involving(user_id), Loan.status.in_(catalog.OUT))
        .order_by(Loan.end_date, Loan.id)
    ).all()
    return [
        LoanInProgress(
            tool=loan.tool,
            other=loan.tool.owner if loan.borrower_id == user_id else loan.borrower,
            status=loans.OVERDUE if overdue else loans.STATUS_LABELS[loan.status],
        )
        for loan, overdue in rows
    ]


def _involving(user_id):
    """Loans where the user is the borrower or the lender"""
    return or_(
        Loan.borrower_id == user_id,
        Loan.tool_id.in_(select(Tool.id).where(Tool.owner_id == user_id)),
    )


def _profile_errors(values):
    errors = []
    if len(values["phone"]) > PHONE_MAX_LENGTH:
        errors.append(PHONE_TOO_LONG)
    if not PHONE_CHARACTERS.fullmatch(values["phone"]):
        errors.append(PHONE_INVALID)
    return errors


def _is_full_name(name):
    """Whether the name is the user's first then last name, as names are compared (ADR 0018)"""
    typed = text_search.sort_key(name)
    full_name = text_search.sort_key(User.first_name + " " + User.last_name)
    return db.session.scalar(
        select(exists().where(User.id == current_user.id, typed != "", typed == full_name))
    )


def _render_show(values):
    return render_template(
        "profile/show.html",
        values=values,
        address_lines=(
            addresses.lines(current_user)
            if addresses.has_structured_address(current_user)
            else None
        ),
        has_address=addresses.has_address(current_user),
        loans_in_progress=loans_in_progress(current_user.id),
        password_help=passwords.HELP,
    )


def _render_address(values):
    return render_template(
        "profile/address.html", values=values, provinces=geocoding.PROVINCES.items()
    )


def _render_confirm_delete(name):
    involving = _involving(current_user.id)
    return render_template(
        "profile/confirm_delete.html",
        name=name,
        cancel_notice=catalog.cancel_notice(
            catalog.count_pending_requests(involving),
            catalog.count_upcoming_acceptances(involving),
        ),
    )
