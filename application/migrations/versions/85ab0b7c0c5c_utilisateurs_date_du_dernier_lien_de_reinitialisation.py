"""Utilisateurs : date du dernier lien de réinitialisation

Revision ID: 85ab0b7c0c5c
Revises: dfc0c6f93c3b
Create Date: 2026-11-30 13:47:46.066920

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "85ab0b7c0c5c"
down_revision = "dfc0c6f93c3b"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("user", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("password_reset_sent_at", sa.DateTime(timezone=True), nullable=True)
        )


def downgrade():
    with op.batch_alter_table("user", schema=None) as batch_op:
        batch_op.drop_column("password_reset_sent_at")
