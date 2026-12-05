import flask_migrate
import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app import create_app
from app.extensions import db
from tests.conftest import app_config

EXPECTED_CONSTRAINT_NAMES = {
    "user": {
        "pk_user",
        "uq_user_email_lower",
        "ck_user_province_allowed",
        "ck_user_structured_address_complete",
    },
    "tool": {"pk_tool", "fk_tool_owner_id_user", "ix_tool_owner_id", "ck_tool_tool_condition"},
    "tool_photo": {"pk_tool_photo", "fk_tool_photo_tool_id_tool"},
    "loan": {
        "pk_loan",
        "fk_loan_tool_id_tool",
        "fk_loan_borrower_id_user",
        "ix_loan_tool_id",
        "ix_loan_borrower_id",
        "ck_loan_loan_status",
        "ck_loan_end_after_start",
        "excl_loan_tool_dates",
    },
    "contact_request": {
        "pk_contact_request",
        "fk_contact_request_requester_id_user",
        "fk_contact_request_recipient_id_user",
        "ix_contact_request_requester_id",
        "ix_contact_request_recipient_id",
        "ck_contact_request_not_self",
        "uq_contact_request_pair",
    },
    "contact_relation": {
        "pk_contact_relation",
        "fk_contact_relation_user_a_id_user",
        "fk_contact_relation_user_b_id_user",
        "ix_contact_relation_user_b_id",
        "ck_contact_relation_ordered_pair",
    },
    "contact_distance": {
        "pk_contact_distance",
        "fk_contact_distance_user_a_id_contact_relation",
        "ix_contact_distance_user_b_id",
        "ck_contact_distance_ordered_pair",
        "ck_contact_distance_meters_positive",
    },
    "notification_preference": {
        "pk_notification_preference",
        "fk_notification_preference_user_id_user",
        "ck_notification_preference_days_before_allowed",
        "ck_notification_preference_frequency_allowed",
    },
    "outgoing_email": {
        "pk_outgoing_email",
        "fk_outgoing_email_recipient_id_user",
        "fk_outgoing_email_actor_id_user",
        "fk_outgoing_email_loan_id_loan",
        "fk_outgoing_email_tool_id_tool",
        "ck_outgoing_email_outgoing_status",
        "ix_outgoing_email_recipient_id",
        "ix_outgoing_email_due",
        "ix_outgoing_email_finished",
        "ix_outgoing_email_repeat",
        "uq_outgoing_email_loan_reminder",
    },
    "email_quota": {"pk_email_quota"},
}


EXTENSIONS = ("btree_gist", "pg_trgm", "unaccent")


def drop_schema():
    db.drop_all()
    db.session.execute(text("DROP TABLE IF EXISTS alembic_version"))
    for extension in EXTENSIONS:
        db.session.execute(text(f"DROP EXTENSION IF EXISTS {extension}"))
    db.session.commit()


@pytest.fixture
def migrated_app():
    """An app whose database is built by the Alembic revisions, not by db.create_all()"""
    app = create_app(app_config())
    with app.app_context():
        drop_schema()
        flask_migrate.upgrade()
    yield app
    with app.app_context():
        db.session.remove()
        flask_migrate.downgrade(revision="base")
        drop_schema()


def constraint_names(table):
    """Names of every constraint and index Postgres holds for the table"""
    rows = db.session.execute(
        text(
            "SELECT conname FROM pg_constraint WHERE conrelid = CAST(:table AS regclass) "
            "UNION SELECT indexname FROM pg_indexes WHERE tablename = :name"
        ),
        {"table": f'"{table}"', "name": table},
    )
    return {row[0] for row in rows}


def test_revisions_create_exactly_the_expected_constraints(migrated_app):
    with migrated_app.app_context():
        assert {table: constraint_names(table) for table in EXPECTED_CONSTRAINT_NAMES} == (
            EXPECTED_CONSTRAINT_NAMES
        )


def user_columns():
    rows = db.session.execute(
        text("SELECT column_name FROM information_schema.columns WHERE table_name = 'user'")
    )
    return {row[0] for row in rows}


def test_username_column_is_gone(migrated_app):
    with migrated_app.app_context():
        assert "username" not in user_columns()


def test_username_column_round_trip(migrated_app):
    with migrated_app.app_context():
        db.session.execute(
            text(
                'INSERT INTO "user" (password, email, first_name, last_name, deleted_at) '
                "VALUES ('hash', 'alice@example.com', 'Alice', 'Tremblay', NULL), "
                "('hash', NULL, 'Bob', 'Gagnon', now())"
            )
        )
        db.session.commit()
        user_ids = db.session.scalars(text('SELECT id FROM "user" ORDER BY id')).all()
        db.session.remove()

        flask_migrate.downgrade(revision="916cc286d588")
        usernames = db.session.scalars(text('SELECT username FROM "user" ORDER BY id')).all()
        assert usernames == [f"user{user_id}" for user_id in user_ids]
        assert "uq_user_username" in constraint_names("user")
        db.session.remove()

        flask_migrate.upgrade()
        assert "username" not in user_columns()
        assert constraint_names("user") == EXPECTED_CONSTRAINT_NAMES["user"]


def test_account_deletion_columns_round_trip(migrated_app):
    with migrated_app.app_context():
        db.session.execute(
            text(
                'INSERT INTO "user" (password, email, first_name, last_name, deleted_at) '
                "VALUES ('hash', NULL, 'Alice', 'Tremblay', now()), "
                "('hash', NULL, 'Bob', 'Gagnon', now())"
            )
        )
        db.session.commit()
        user_ids = db.session.scalars(text('SELECT id FROM "user" ORDER BY id')).all()
        db.session.remove()

        flask_migrate.downgrade(revision="43880597035b")
        emails = db.session.scalars(text('SELECT email FROM "user" ORDER BY id')).all()
        assert emails == [f"supprime-{user_id}@invalid" for user_id in user_ids]
        assert "deleted_at" not in user_columns()
        db.session.remove()

        flask_migrate.upgrade()
        assert "deleted_at" in user_columns()
        db.session.execute(text('UPDATE "user" SET email = NULL, deleted_at = now()'))
        db.session.commit()


def test_email_confirmation_columns_round_trip(migrated_app):
    with migrated_app.app_context():
        flask_migrate.downgrade(revision="e7f59596b568")
        db.session.execute(
            text(
                'INSERT INTO "user" (password, email, first_name, last_name) '
                "VALUES ('hash', 'alice@example.com', 'Alice', 'Tremblay')"
            )
        )
        db.session.commit()
        db.session.remove()

        flask_migrate.upgrade()
        rows = db.session.execute(
            text('SELECT email_confirmed_at, email_confirmation_sent_at FROM "user"')
        ).all()
        assert rows == [(None, None)]
        db.session.remove()

        flask_migrate.downgrade(revision="e7f59596b568")
        assert not {"email_confirmed_at", "email_confirmation_sent_at"} & user_columns()
        db.session.remove()

        flask_migrate.upgrade()
        assert {"email_confirmed_at", "email_confirmation_sent_at"} <= user_columns()


def test_session_version_column_round_trip(migrated_app):
    with migrated_app.app_context():
        flask_migrate.downgrade(revision="8af64a316b37")
        db.session.execute(
            text(
                'INSERT INTO "user" (password, email, first_name, last_name) '
                "VALUES ('hash', 'alice@example.com', 'Alice', 'Tremblay')"
            )
        )
        db.session.commit()
        db.session.remove()

        flask_migrate.upgrade()
        versions = db.session.scalars(text('SELECT session_version FROM "user"')).all()
        assert versions == [0]
        db.session.remove()

        flask_migrate.downgrade(revision="8af64a316b37")
        assert "session_version" not in user_columns()
        db.session.remove()

        flask_migrate.upgrade()
        assert "session_version" in user_columns()


def test_revisions_create_the_extensions(migrated_app):
    with migrated_app.app_context():
        installed = {row[0] for row in db.session.execute(text("SELECT extname FROM pg_extension"))}
        assert set(EXTENSIONS) <= installed


def test_revisions_hold_the_dates_of_claimed_loans(migrated_app):
    with migrated_app.app_context():
        db.session.execute(
            text(
                'INSERT INTO "user" (password, email, first_name, last_name) '
                "VALUES ('hash', 'alice@example.com', 'Alice', 'Tremblay');"
                "INSERT INTO tool (owner_id, name, description) VALUES (1, 'Perceuse', 'Sans fil');"
                "INSERT INTO loan (tool_id, borrower_id, start_date, end_date, status) "
                "VALUES (1, 1, '2026-11-03', '2026-11-05', 'return_claimed')"
            )
        )
        with pytest.raises(IntegrityError, match="excl_loan_tool_dates"):
            db.session.execute(
                text(
                    "INSERT INTO loan (tool_id, borrower_id, start_date, end_date, status) "
                    "VALUES (1, 1, '2026-11-04', '2026-11-06', 'handover_claimed')"
                )
            )
        db.session.rollback()


ADDRESS_COLUMNS = {
    "civic_number",
    "unit",
    "street",
    "municipality",
    "postal_code",
    "province",
    "latitude",
    "longitude",
}


def test_structured_address_round_trip(migrated_app):
    with migrated_app.app_context():
        db.session.execute(
            text(
                'INSERT INTO "user" (password, email, first_name, last_name, civic_number, street, '
                "municipality, postal_code, province, latitude, longitude) VALUES "
                "('hash', 'alice@example.com', 'Alice', 'Tremblay', '12', 'rue des Érables', "
                "'Québec', 'G1A 1A1', 'QC', 46.812, -71.208), "
                "('hash', 'bob@example.com', 'Bob', 'Gagnon', '8', 'avenue du Parc', "
                "'Lévis', 'G6V 2B3', 'QC', 46.803, -71.177);"
                "INSERT INTO contact_relation (user_a_id, user_b_id) VALUES (1, 2);"
                "INSERT INTO contact_distance (user_a_id, user_b_id, meters) VALUES (1, 2, 2500)"
            )
        )
        db.session.commit()
        db.session.remove()

        flask_migrate.downgrade(revision="85ab0b7c0c5c")
        assert not ADDRESS_COLUMNS & user_columns()
        assert "contact_distance" not in db.inspect(db.engine).get_table_names()
        db.session.remove()

        flask_migrate.upgrade()
        assert user_columns() >= ADDRESS_COLUMNS
        assert constraint_names("user") == EXPECTED_CONSTRAINT_NAMES["user"]


def test_partial_structured_address_is_refused(migrated_app):
    with migrated_app.app_context():
        with pytest.raises(IntegrityError, match="ck_user_structured_address_complete"):
            db.session.execute(
                text(
                    'INSERT INTO "user" (password, email, first_name, last_name, civic_number) '
                    "VALUES ('hash', 'alice@example.com', 'Alice', 'Tremblay', '12')"
                )
            )
        db.session.rollback()


def test_distance_goes_with_its_relation(migrated_app):
    with migrated_app.app_context():
        db.session.execute(
            text(
                'INSERT INTO "user" (password, email, first_name, last_name) VALUES '
                "('hash', 'alice@example.com', 'Alice', 'Tremblay'), "
                "('hash', 'bob@example.com', 'Bob', 'Gagnon');"
                "INSERT INTO contact_relation (user_a_id, user_b_id) VALUES (1, 2);"
                "INSERT INTO contact_distance (user_a_id, user_b_id, meters) VALUES (1, 2, 0);"
                "DELETE FROM contact_relation"
            )
        )
        assert db.session.scalar(text("SELECT count(*) FROM contact_distance")) == 0
        db.session.rollback()
