"""Notifications : préférences, file d'envoi et quota

Revision ID: e300b11682ac
Revises: 288e4fe47126
Create Date: 2026-11-29 16:10:23.312227

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "e300b11682ac"
down_revision = "288e4fe47126"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "email_quota",
        sa.Column("site_day", sa.Date(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("site_day", name=op.f("pk_email_quota")),
    )
    op.create_table(
        "notification_preference",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(length=40), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["user.id"], name=op.f("fk_notification_preference_user_id_user")
        ),
        sa.PrimaryKeyConstraint("user_id", "kind", name=op.f("pk_notification_preference")),
    )
    op.create_table(
        "outgoing_email",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(length=40), nullable=False),
        sa.Column("recipient_id", sa.Integer(), nullable=False),
        sa.Column("actor_id", sa.Integer(), nullable=True),
        sa.Column("loan_id", sa.Integer(), nullable=True),
        sa.Column("tool_id", sa.Integer(), nullable=True),
        sa.Column("contact_request_id", sa.Integer(), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "pending",
                "sent",
                "abandoned",
                "failed",
                name="outgoing_status",
                native_enum=False,
                create_constraint=False,
                length=20,
            ),
            server_default="pending",
            nullable=False,
        ),
        sa.Column("attempts", sa.SmallInteger(), server_default="0", nullable=False),
        sa.Column(
            "next_attempt_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('pending', 'sent', 'abandoned', 'failed')",
            name=op.f("ck_outgoing_email_outgoing_status"),
        ),
        sa.ForeignKeyConstraint(
            ["actor_id"], ["user.id"], name=op.f("fk_outgoing_email_actor_id_user")
        ),
        sa.ForeignKeyConstraint(
            ["loan_id"], ["loan.id"], name=op.f("fk_outgoing_email_loan_id_loan")
        ),
        sa.ForeignKeyConstraint(
            ["recipient_id"], ["user.id"], name=op.f("fk_outgoing_email_recipient_id_user")
        ),
        sa.ForeignKeyConstraint(
            ["tool_id"], ["tool.id"], name=op.f("fk_outgoing_email_tool_id_tool")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_outgoing_email")),
    )
    with op.batch_alter_table("outgoing_email", schema=None) as batch_op:
        batch_op.create_index(
            "ix_outgoing_email_due",
            ["next_attempt_at", "id"],
            unique=False,
            postgresql_where=sa.text("status = 'pending'"),
        )
        batch_op.create_index("ix_outgoing_email_finished", ["status", "finished_at"], unique=False)
        batch_op.create_index(
            batch_op.f("ix_outgoing_email_recipient_id"), ["recipient_id"], unique=False
        )
        batch_op.create_index(
            "ix_outgoing_email_repeat",
            ["kind", "actor_id", "recipient_id", "created_at"],
            unique=False,
        )

    with op.batch_alter_table("user", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("preferences_seen_at", sa.DateTime(timezone=True), nullable=True)
        )


def downgrade():
    with op.batch_alter_table("user", schema=None) as batch_op:
        batch_op.drop_column("preferences_seen_at")

    with op.batch_alter_table("outgoing_email", schema=None) as batch_op:
        batch_op.drop_index("ix_outgoing_email_repeat")
        batch_op.drop_index(batch_op.f("ix_outgoing_email_recipient_id"))
        batch_op.drop_index("ix_outgoing_email_finished")
        batch_op.drop_index("ix_outgoing_email_due", postgresql_where=sa.text("status = 'pending'"))

    op.drop_table("outgoing_email")
    op.drop_table("notification_preference")
    op.drop_table("email_quota")
