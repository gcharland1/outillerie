from enum import StrEnum

from sqlalchemy import func, text

from app.extensions import db
from models.tool import enum_values


class OutgoingStatus(StrEnum):
    PENDING = "pending"
    SENT = "sent"
    ABANDONED = "abandoned"
    FAILED = "failed"


class NotificationPreference(db.Model):
    # No CHECK on kind: later notices add kinds without a migration (ADR 0032).
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), primary_key=True)
    kind = db.Column(db.String(40), primary_key=True)
    enabled = db.Column(db.Boolean, nullable=False)
    # The reminder's delay in days; NULL for every other kind (ADR 0034).
    days_before = db.Column(db.SmallInteger, nullable=True)
    # The digest's frequency and the start of its next period; NULL for other kinds (ADR 0035).
    frequency = db.Column(db.String(10), nullable=True)
    digest_since = db.Column(db.DateTime(timezone=True), nullable=True)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        db.CheckConstraint("days_before IN (0, 1, 2, 5)", name="days_before_allowed"),
        db.CheckConstraint("frequency IN ('daily', 'weekly')", name="frequency_allowed"),
    )


class OutgoingEmail(db.Model):
    """One email to send or already sent: ids only, the text is rendered when sending (ADR 0029)"""

    id = db.Column(db.Integer, primary_key=True)
    kind = db.Column(db.String(40), nullable=False)
    recipient_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    actor_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    loan_id = db.Column(db.Integer, db.ForeignKey("loan.id"), nullable=True)
    tool_id = db.Column(db.Integer, db.ForeignKey("tool.id"), nullable=True)
    # No foreign key: a contact request is deleted once answered (ADR 0013).
    contact_request_id = db.Column(db.Integer, nullable=True)
    status = db.Column(
        db.Enum(
            OutgoingStatus,
            name="outgoing_status",
            native_enum=False,
            create_constraint=True,
            values_callable=enum_values,
            length=20,
        ),
        nullable=False,
        default=OutgoingStatus.PENDING,
        server_default=OutgoingStatus.PENDING.value,
    )
    attempts = db.Column(db.SmallInteger, nullable=False, default=0, server_default="0")
    next_attempt_at = db.Column(
        db.DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=func.now())
    finished_at = db.Column(db.DateTime(timezone=True), nullable=True)
    # A digest's period: the tools listed are rendered from it when sending (ADR 0035).
    period_start = db.Column(db.DateTime(timezone=True), nullable=True)
    period_end = db.Column(db.DateTime(timezone=True), nullable=True)

    __table_args__ = (
        db.Index(
            "ix_outgoing_email_due",
            "next_attempt_at",
            "id",
            postgresql_where=text("status = 'pending'"),
        ),
        db.Index("ix_outgoing_email_finished", "status", "finished_at"),
        db.Index("ix_outgoing_email_repeat", "kind", "actor_id", "recipient_id", "created_at"),
        # At most one reminder per loan, even between two concurrent passes (ADR 0034).
        db.Index(
            "uq_outgoing_email_loan_reminder",
            "loan_id",
            unique=True,
            postgresql_where=text("kind = 'loan_reminder'"),
        ),
    )


class EmailQuota(db.Model):
    """Send attempts of one site day, every email included (ADR 0029)"""

    site_day = db.Column(db.Date, primary_key=True)
    attempts = db.Column(db.Integer, nullable=False)
