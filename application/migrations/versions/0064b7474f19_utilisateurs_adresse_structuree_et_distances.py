"""Utilisateurs : adresse structurée et distances entre contacts

Revision ID: 0064b7474f19
Revises: 85ab0b7c0c5c
Create Date: 2026-12-05 12:17:47.655636

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "0064b7474f19"
down_revision = "85ab0b7c0c5c"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("user", schema=None) as batch_op:
        batch_op.add_column(sa.Column("civic_number", sa.String(length=10), nullable=True))
        batch_op.add_column(sa.Column("unit", sa.String(length=10), nullable=True))
        batch_op.add_column(sa.Column("street", sa.String(length=120), nullable=True))
        batch_op.add_column(sa.Column("municipality", sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column("postal_code", sa.String(length=7), nullable=True))
        batch_op.add_column(sa.Column("province", sa.String(length=2), nullable=True))
        batch_op.add_column(sa.Column("latitude", sa.Numeric(precision=5, scale=3), nullable=True))
        batch_op.add_column(sa.Column("longitude", sa.Numeric(precision=6, scale=3), nullable=True))
        batch_op.create_check_constraint(
            op.f("ck_user_province_allowed"),
            "province IN ('AB', 'BC', 'MB', 'NB', 'NL', 'NS', 'NT', 'NU', 'ON', 'PE', 'QC', 'SK',"
            " 'YT')",
        )
        batch_op.create_check_constraint(
            op.f("ck_user_structured_address_complete"),
            "num_nulls(civic_number, street, municipality, postal_code, province, latitude,"
            " longitude) IN (0, 7)",
        )

    op.create_table(
        "contact_distance",
        sa.Column("user_a_id", sa.Integer(), nullable=False),
        sa.Column("user_b_id", sa.Integer(), nullable=False),
        sa.Column("meters", sa.Integer(), nullable=False),
        sa.CheckConstraint("meters >= 0", name=op.f("ck_contact_distance_meters_positive")),
        sa.CheckConstraint("user_a_id < user_b_id", name=op.f("ck_contact_distance_ordered_pair")),
        sa.ForeignKeyConstraint(
            ["user_a_id", "user_b_id"],
            ["contact_relation.user_a_id", "contact_relation.user_b_id"],
            name=op.f("fk_contact_distance_user_a_id_contact_relation"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_a_id", "user_b_id", name=op.f("pk_contact_distance")),
    )
    with op.batch_alter_table("contact_distance", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_contact_distance_user_b_id"), ["user_b_id"], unique=False
        )


def downgrade():
    with op.batch_alter_table("contact_distance", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_contact_distance_user_b_id"))

    op.drop_table("contact_distance")

    with op.batch_alter_table("user", schema=None) as batch_op:
        batch_op.drop_constraint(op.f("ck_user_structured_address_complete"), type_="check")
        batch_op.drop_constraint(op.f("ck_user_province_allowed"), type_="check")
        batch_op.drop_column("longitude")
        batch_op.drop_column("latitude")
        batch_op.drop_column("province")
        batch_op.drop_column("postal_code")
        batch_op.drop_column("municipality")
        batch_op.drop_column("street")
        batch_op.drop_column("unit")
        batch_op.drop_column("civic_number")
