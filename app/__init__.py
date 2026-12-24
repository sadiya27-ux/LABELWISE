
import os
from datetime import timezone, timedelta

from flask import Flask
from sqlalchemy import inspect, text

from config import Config
from app.extensions import db, login_manager, csrf, mail


# =====================================
# TIMEZONE CONFIGURATION
# =====================================

IST = timezone(timedelta(hours=5, minutes=30), "IST")


def format_ist_datetime(value):

    if value is None:
        return "N/A"

    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)

    return value.astimezone(IST).strftime("%d-%m-%Y %H:%M")


# =====================================
# DATABASE MIGRATION HELPERS
# =====================================

def add_missing_columns(table_name, required_columns):
    """
    Add missing columns while preserving existing records.
    Compatible with SQLite and PostgreSQL.
    """

    with db.engine.begin() as connection:

        inspector = inspect(connection)

        if not inspector.has_table(table_name):
            return

        existing_columns = {
            column["name"]
            for column in inspector.get_columns(table_name)
        }

        for column_name, column_type in required_columns.items():

            if column_name not in existing_columns:

                connection.execute(
                    text(
                        f'ALTER TABLE "{table_name}" '
                        f'ADD COLUMN "{column_name}" {column_type}'
                    )
                )


# =====================================
# ANALYSIS HISTORY MIGRATION
# =====================================

def migrate_analysis_history():

    required_columns = {
        "declared_contains": "TEXT",
        "declared_may_contain": "TEXT",
        "pdf_filename": "VARCHAR(255)"
    }

    add_missing_columns(
        "analysis_history",
        required_columns
    )


# =====================================
# EMAIL VERIFICATION MIGRATION
# =====================================

def migrate_email_verification():

    required_columns = {
        "email_verified": "BOOLEAN NOT NULL DEFAULT TRUE",
        "verification_token": "VARCHAR(255)",
        "verification_token_expiry": "TIMESTAMP"
    }

    add_missing_columns(
        "users",
        required_columns
    )

    with db.engine.begin() as connection:

        inspector = inspect(connection)

        if not inspector.has_table("users"):
            return

        connection.execute(
            text(
                "CREATE UNIQUE INDEX IF NOT EXISTS "
                "ix_users_verification_token "
                "ON users (verification_token)"
            )
        )

        connection.execute(
            text(
                "UPDATE users "
                "SET email_verified = TRUE "
                "WHERE email_verified IS NULL"
            )
        )


# =====================================
# APPLICATION FACTORY
# =====================================

def create_app(test_config=None):

    app = Flask(
        __name__,
        instance_relative_config=True
    )

    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    app.jinja_env.filters["ist_datetime"] = format_ist_datetime

    os.makedirs(app.instance_path, exist_ok=True)

    # Initialize extensions.
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    mail.init_app(app)

    login_manager.login_view = "auth.login"

    # =================================
    # USER LOADER
    # =================================

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):

        try:
            return db.session.get(User, int(user_id))
        except (ValueError, TypeError):
            return None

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
    # DATABASE INITIALIZATION
    # =================================

    if not app.config.get("SKIP_DB_MIGRATIONS", False):

        with app.app_context():

            # Import all model definitions before creating tables.
            from app import models

            # Create missing database tables.
            db.create_all()

            # Apply existing column migrations.
            migrate_analysis_history()
            migrate_email_verification()

    return app
