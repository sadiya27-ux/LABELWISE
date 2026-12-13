
import os
from datetime import timezone
from zoneinfo import ZoneInfo

from flask import Flask
from sqlalchemy import text, event
from sqlalchemy.engine import Engine

from config import Config
from app.extensions import db, login_manager, csrf, mail


# =====================================
# TIMEZONE CONFIGURATION
# =====================================

IST = ZoneInfo("Asia/Kolkata")


def format_ist_datetime(value):

    if value is None:
        return "N/A"

    # SQLite may return UTC timestamps without timezone information.
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)

    return value.astimezone(IST).strftime("%d-%m-%Y %H:%M")

# =====================================
# SQLITE FOREIGN KEY ENFORCEMENT
# =====================================

@event.listens_for(Engine, "connect")
def enable_sqlite_foreign_keys(dbapi_connection, connection_record):

    if dbapi_connection.__class__.__module__.startswith("sqlite3"):

        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


# =====================================
# DATABASE MIGRATION
# =====================================

def migrate_analysis_history():
    """
    Safely add missing analysis-history columns
    without deleting existing records.
    """

    inspector_columns = db.session.execute(
        text("PRAGMA table_info(analysis_history)")
    ).fetchall()

    existing_columns = {
        column[1] for column in inspector_columns
    }

    required_columns = {
        "declared_contains": "TEXT",
        "declared_may_contain": "TEXT",
        "pdf_filename": "VARCHAR(255)"
    }

    for column_name, column_type in required_columns.items():

        if column_name not in existing_columns:

            db.session.execute(
                text(
                    f"ALTER TABLE analysis_history "
                    f"ADD COLUMN {column_name} {column_type}"
                )
            )

    db.session.commit()


# =====================================
# EMAIL VERIFICATION MIGRATION
# =====================================

def migrate_email_verification():
    """
    Add email-verification columns safely.

    Existing accounts are marked as verified.
    Existing users and passwords are preserved.
    """

    inspector_columns = db.session.execute(
        text("PRAGMA table_info(users)")
    ).fetchall()

    existing_columns = {
        column[1] for column in inspector_columns
    }

    required_columns = {
        "email_verified": "BOOLEAN NOT NULL DEFAULT 1",
        "verification_token": "VARCHAR(255)",
        "verification_token_expiry": "DATETIME"
    }

    for column_name, column_type in required_columns.items():

        if column_name not in existing_columns:

            db.session.execute(
                text(
                    f"ALTER TABLE users "
                    f"ADD COLUMN {column_name} {column_type}"
                )
            )

    # Ensure verification tokens cannot be duplicated.
    db.session.execute(
        text(
            "CREATE UNIQUE INDEX IF NOT EXISTS "
            "ix_users_verification_token "
            "ON users (verification_token)"
        )
    )

    # Existing accounts remain verified.
    db.session.execute(
        text(
            "UPDATE users "
            "SET email_verified = 1 "
            "WHERE email_verified IS NULL"
        )
    )

    db.session.commit()


# =====================================
# APPLICATION FACTORY
# =====================================

def create_app():

    app = Flask(
        __name__,
        instance_relative_config=True
    )

    app.config.from_object(Config)

    # Register IST template filter.
    app.jinja_env.filters["ist_datetime"] = format_ist_datetime

    os.makedirs(app.instance_path, exist_ok=True)

    # Initialize extensions.
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    mail.init_app(app)


    # =================================
    # USER LOADER
    # =================================

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):

        return db.session.get(User, int(user_id))

    # =================================
    # IMPORT BLUEPRINTS
    # =================================

    from app.routes.auth import auth
    from app.routes.analyzer import analyzer
    from app.routes.admin import admin
    from app.routes.products import products
    from app.routes.user import user
    from app.routes.assistant import assistant

    # =================================
    # REGISTER BLUEPRINTS
    # =================================

    app.register_blueprint(auth)
    app.register_blueprint(analyzer)
    app.register_blueprint(admin)
    app.register_blueprint(products)
    app.register_blueprint(user)
    app.register_blueprint(assistant)

    # =================================
    # SAFE DATABASE MIGRATIONS
    # =================================

    with app.app_context():

        migrate_analysis_history()
        migrate_email_verification()

    return app
