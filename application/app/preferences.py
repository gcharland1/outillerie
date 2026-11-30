"""The user's preferences: the email notices they receive, and unsubscribing (ADR 0032)."""

from flask import (
    Blueprint,
    abort,
    flash,
    make_response,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required, logout_user
from sqlalchemy import update

from app import notifications
from app.contacts import lock_live_accounts
from app.extensions import csrf, db
from models.user import User

SAVED = "Vos préférences ont été enregistrées"
UNSUBSCRIBED = "Vous ne recevrez plus cet avis"
INVALID_LINK = "Ce lien n'est pas valide"
ONE_CLICK_BODY = ("List-Unsubscribe", "One-Click")

bp = Blueprint("preferences", __name__)


@bp.app_context_processor
def inject_preferences_to_see():
    """1 until the logged-in user first opens "Préférences", for the menu's badge"""
    to_see = current_user.is_authenticated and current_user.preferences_seen_at is None
    return {"preferences_to_see": 1 if to_see else 0}


@bp.route("/preferences", methods=["GET"])
@login_required
def show():
    db.session.execute(
        update(User)
        .where(User.id == current_user.id, User.preferences_seen_at.is_(None))
        .values(preferences_seen_at=db.func.now())
        .execution_options(synchronize_session=False)
    )
    db.session.commit()
    return _render_show()


@bp.route("/preferences", methods=["POST"])
@login_required
def save():
    if not lock_live_accounts(current_user.id):
        db.session.rollback()
        logout_user()
        return redirect(url_for("auth.login"))
    chosen = set(request.form.getlist("kind"))
    days_before = request.form.get("days_before", type=int)
    if days_before not in notifications.DAYS_BEFORE:
        days_before = None
    frequency = request.form.get("frequency")
    if frequency not in notifications.FREQUENCIES:
        frequency = None
    for kind in notifications.KINDS:
        delay = days_before if kind == notifications.REMINDER else None
        often = frequency if kind == notifications.DIGEST else None
        notifications.set_enabled(current_user.id, kind, kind in chosen, delay, often)
    db.session.commit()
    flash(SAVED, "success")
    return redirect(url_for("preferences.show"))


@bp.route("/desabonnement/<token>", methods=["GET"])
def unsubscribe_page(token):
    response = _render_unsubscribe(token)
    # Keeps the token out of other sites' Referer, yet lets Flask-WTF see this origin.
    response.headers["Referrer-Policy"] = "same-origin"
    return response


@bp.route("/desabonnement/<token>", methods=["POST"])
@csrf.exempt
def unsubscribe_one_click(token):
    """The one-click unsubscribe a mail client posts to the List-Unsubscribe address (RFC 8058);
    the signed token is the proof, so this is the only POST without a CSRF token (ADR 0033)"""
    if request.form.get(ONE_CLICK_BODY[0]) != ONE_CLICK_BODY[1]:
        abort(400)
    _turn_off(token)
    return "", 200


@bp.route("/desabonnement", methods=["POST"])
def unsubscribe():
    token = request.form.get("token", "")
    if _turn_off(token):
        flash(UNSUBSCRIBED, "success")
    response = _render_unsubscribe(token, done=True)
    response.headers["Referrer-Policy"] = "same-origin"
    return response


def _turn_off(token):
    """Turns off the link's notice for the link's account, never the session's; whether it did"""
    target = notifications.unsubscribe_target(token)
    if target is None:
        db.session.rollback()
        return False
    user, kind = target
    if not lock_live_accounts(user.id):
        db.session.rollback()
        return False
    notifications.set_enabled(user.id, kind.name, False)
    db.session.commit()
    return True


def _render_unsubscribe(token, done=False):
    target = notifications.unsubscribe_target(token)
    db.session.rollback()
    if target is None:
        return make_response(render_template("preferences/unsubscribe.html", invalid=INVALID_LINK))
    user, kind = target
    page = render_template(
        "preferences/unsubscribe.html", email=user.email, kind=kind, token=token, done=done
    )
    return make_response(page)


def _render_show():
    enabled = notifications.enabled_kinds(current_user.id)
    sections = [
        (section, [kind for kind in notifications.KINDS.values() if kind.section == section])
        for section in notifications.SECTIONS
    ]
    return render_template(
        "preferences/show.html",
        sections=sections,
        enabled=enabled,
        reminder=notifications.REMINDER,
        delays=notifications.DAYS_BEFORE,
        days_before=notifications.days_before_of(current_user.id),
        digest=notifications.DIGEST,
        frequencies=notifications.FREQUENCIES,
        frequency=notifications.frequency_of(current_user.id),
        weekday=notifications.digest_weekday(current_user.id),
    )
