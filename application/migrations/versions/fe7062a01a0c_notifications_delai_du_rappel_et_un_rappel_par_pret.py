"""Notifications : délai du rappel d'échéance et un rappel par prêt

Revision ID: fe7062a01a0c
Revises: e300b11682ac
Create Date: 2026-11-29 18:51:45.666128

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "fe7062a01a0c"
down_revision = "e300b11682ac"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("notification_preference", schema=None) as batch_op:
        batch_op.add_column(sa.Column("days_before", sa.SmallInteger(), nullable=True))
        batch_op.create_check_constraint(
            op.f("ck_notification_preference_days_before_allowed"), "days_before IN (0, 1, 2, 5)"
        )

    with op.batch_alter_table("outgoing_email", schema=None) as batch_op:
        batch_op.create_index(
            "uq_outgoing_email_loan_reminder",
            ["loan_id"],
            unique=True,
            postgresql_where=sa.text("kind = 'loan_reminder'"),
        )


def downgrade():
    with op.batch_alter_table("outgoing_email", schema=None) as batch_op:
        batch_op.drop_index(
            "uq_outgoing_email_loan_reminder", postgresql_where=sa.text("kind = 'loan_reminder'")
        )

    with op.batch_alter_table("notification_preference", schema=None) as batch_op:
        batch_op.drop_constraint(
            op.f("ck_notification_preference_days_before_allowed"), type_="check"
        )
        batch_op.drop_column("days_before")
