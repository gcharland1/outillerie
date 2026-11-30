"""Sending emails over SMTP; in tests, kept in memory; in development, logged (ADR 0027)."""

import logging
import re
import smtplib
from email.message import EmailMessage
from email.utils import getaddresses

from flask import current_app

SMTP_SSL_PORT = 465
SMTP_TIMEOUT_SECONDS = 10


def send(to, subject, body, headers=None):
    """Sends an email to one address and tells whether the SMTP server accepted it; a failure is
    logged without its content and never raised (ADR 0031)"""
    config = current_app.config
    try:
        email = _message(to, subject, body, headers or {})
        if config.get("TESTING"):
            current_app.extensions.setdefault("mail_outbox", []).append(email)
            return True
        if not config.get("SMTP_HOST"):
            # Above the default WARNING level, so the link shows in the development log.
            current_app.logger.warning("Courriel non envoyé, SMTP non configuré :\n%s", email)
            return True
        smtp = _connection(config)
    except Exception as error:  # noqa: BLE001 - a failed send never fails the caller
        current_app.logger.error("Échec de l'envoi d'un courriel : %s", type(error).__name__)
        return False
    try:
        smtp.login(config["SMTP_USERNAME"], config["SMTP_PASSWORD"])
        smtp.send_message(email, to_addrs=[to])
    except Exception as error:  # noqa: BLE001
        current_app.logger.error("Échec de l'envoi d'un courriel : %s", type(error).__name__)
        smtp.close()
        return False
    try:
        smtp.quit()
    except Exception:  # noqa: BLE001 - the server already accepted the message
        smtp.close()
    return True


def _message(to, subject, body, headers):
    # A typed "a@x, b@y" would otherwise send the account's link to a second person.
    if [address for _, address in getaddresses([to])] != [to]:
        raise ValueError("not a single email address")
    email = EmailMessage()
    email["From"] = current_app.config["MAIL_SENDER"]
    email["To"] = to
    email["Subject"] = subject
    for name, value in headers.items():
        email[name] = value
    email.set_content(body)
    return email


def _connection(config):
    host, port = config["SMTP_HOST"], config["SMTP_PORT"]
    if port == SMTP_SSL_PORT:
        return smtplib.SMTP_SSL(host, port, timeout=SMTP_TIMEOUT_SECONDS)
    smtp = smtplib.SMTP(host, port, timeout=SMTP_TIMEOUT_SECONDS)
    try:
        smtp.starttls()
    except BaseException:
        smtp.close()
        raise
    return smtp


class ConfirmationTokenFilter(logging.Filter):
    """Masks the token of a confirmation, unsubscribe or reset link in the lines logged"""

    TOKEN = re.compile(
        r"(/confirmer-courriel/|/desabonnement/|/reinitialiser-mot-de-passe/)[^\s?\"]+"
    )

    def filter(self, record):
        masked = self.TOKEN.sub(r"\1…", record.getMessage())
        record.msg, record.args = masked, ()
        return True


class ErrorReportTokenFilter(ConfirmationTokenFilter):
    """Masks link tokens in the app's error reports, which name the request path, but not in
    an unsent email logged in development, whose link must stay usable"""

    def filter(self, record):
        if str(record.msg).startswith("Exception on "):
            return super().filter(record)
        return True


def mask_confirmation_tokens(app_logger=None):
    """Masks link tokens in Werkzeug's request lines and in the app's error reports"""
    werkzeug = logging.getLogger("werkzeug")
    if not any(isinstance(f, ConfirmationTokenFilter) for f in werkzeug.filters):
        werkzeug.addFilter(ConfirmationTokenFilter())
    if app_logger is not None and not any(
        isinstance(f, ErrorReportTokenFilter) for f in app_logger.filters
    ):
        app_logger.addFilter(ErrorReportTokenFilter())
