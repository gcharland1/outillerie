"""Resetting a forgotten password by a signed link, single use by the session version (ADR 0036)."""

from datetime import timedelta

from flask import current_app, url_for
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from sqlalchemy import func, select

from app import notifications
from app.extensions import db
from models.user import User

LINK_LIFETIME = timedelta(hours=1)
REQUEST_DELAY = timedelta(minutes=5)

REQUESTED = (
    "Si un compte correspond à ce courriel, un lien de réinitialisation vient d'y être envoyé."
)
RESET = "Votre mot de passe a été réinitialisé. Connectez-vous avec le nouveau."
EXPIRED = "Ce lien a expiré."
INVALID = "Ce lien n'est pas valide."
CHANGED_SUBJECT = "Votre mot de passe a changé"
CHANGED_BODY = (
    "Bonjour {name},\n\n"
    "Le mot de passe de votre compte L'Outillerie vient de changer.\n\n"
    "Si vous n'êtes pas à l'origine de ce changement, quelqu'un a pu accéder à votre courriel ou à "
    "l'un de vos appareils connectés.\n"
)


def _serializer():
    return URLSafeTimedSerializer(current_app.secret_key, salt="reinitialisation-mot-de-passe")


def send_link(user):
    """Emails the user a reset link; the caller has committed when it was requested"""
    token = _serializer().dumps(
        {"id": user.id, "email": user.email, "session_version": user.session_version}
    )
    # Never built from the request's Host header.
    link = current_app.config["SITE_URL"].rstrip("/") + url_for(
        "auth.reset_password_page", token=token
    )
    body = (
        f"Bonjour {user.first_name},\n\n"
        "Choisissez un nouveau mot de passe pour L'Outillerie en ouvrant ce lien :\n\n"
        f"{link}\n\n"
        "Ce lien est valide une heure et ne sert qu'une fois.\n\n"
        "Si vous n'avez rien demandé, ignorez ce courriel : votre mot de passe ne change pas.\n"
    )
    notifications.send_now(
        notifications.PASSWORD_RESET, user.id, user.email, "Réinitialiser votre mot de passe", body
    )


def claims_of(token):
    """The link's claims, and the message refusing the link, if any"""
    try:
        claims = _serializer().loads(token, max_age=int(LINK_LIFETIME.total_seconds()))
        claims["id"], claims["email"], claims["session_version"]
    except SignatureExpired:
        return None, EXPIRED
    except (BadSignature, KeyError, TypeError):
        return None, INVALID
    return claims, None


def account_of(token):
    """The live account a link still resets, and the message refusing the link, if any"""
    claims, error = claims_of(token)
    if claims is None:
        return None, error
    account = db.session.scalar(
        select(User).where(
            User.id == claims["id"],
            User.deleted_at.is_(None),
            func.lower(User.email) == func.lower(claims["email"]),
            User.session_version == claims["session_version"],
        )
    )
    return (account, None) if account is not None else (None, INVALID)


def send_changed_notice(account_id, email, first_name):
    """The notice that a password changed: no link, for a confirmed address only"""
    body = CHANGED_BODY.format(name=first_name)
    notifications.send_now(
        notifications.PASSWORD_CHANGED_NOTICE, account_id, email, CHANGED_SUBJECT, body
    )
