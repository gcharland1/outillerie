"""Notifications : fréquence et période du résumé des nouveaux outils

Revision ID: dfc0c6f93c3b
Revises: fe7062a01a0c
Create Date: 2026-11-30 11:28:23.916660

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "dfc0c6f93c3b"
down_revision = "fe7062a01a0c"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("notification_preference", schema=None) as batch_op:
        batch_op.add_column(sa.Column("frequency", sa.String(length=10), nullable=True))
        batch_op.create_check_constraint(
            op.f("ck_notification_preference_frequency_allowed"), "frequency IN ('daily', 'weekly')"
        )
        batch_op.add_column(sa.Column("digest_since", sa.DateTime(timezone=True), nullable=True))

    with op.batch_alter_table("outgoing_email", schema=None) as batch_op:
        batch_op.add_column(sa.Column("period_start", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("period_end", sa.DateTime(timezone=True), nullable=True))


def downgrade():
    with op.batch_alter_table("outgoing_email", schema=None) as batch_op:
        batch_op.drop_column("period_end")
        batch_op.drop_column("period_start")

    with op.batch_alter_table("notification_preference", schema=None) as batch_op:
        batch_op.drop_column("digest_since")
        batch_op.drop_constraint(
            op.f("ck_notification_preference_frequency_allowed"), type_="check"
        )
        batch_op.drop_column("frequency")
