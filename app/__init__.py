
import os
import hmac
from datetime import timezone, timedelta

from flask import Flask, render_template_string, request, url_for, session, abort
from flask_wtf.csrf import CSRFError
from werkzeug.exceptions import RequestEntityTooLarge
from sqlalchemy import inspect, text
from jinja2 import BytecodeCache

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

# Worker requests initialize only their own route group. Local and Docker
# deployments continue to register every blueprint.
def worker_route_group(path):
    for name in ("admin", "analyzer", "products"):
        prefix = "/" + name
        if path == prefix or path.startswith(prefix + "/"):
            return name
    if path in ("/profile", "/profile/delete"):
        return "user"
    if path == "/assistant":
        return "assistant"
    return "auth"


NAVIGATION_RULES = {
    "admin.dashboard": "/admin/",
    "admin.settings": "/admin/settings",
    "analyzer.upload": "/analyzer/",
    "analyzer.barcode_lookup": "/analyzer/barcode",
    "analyzer.history": "/analyzer/history",
    "products.index": "/products/",
    "products.saved_products": "/products/saved",
    "assistant.chat": "/assistant",
    "user.dietary_profile": "/profile",
}


class WorkerTemplateCache(BytecodeCache):
    """Keep compiled templates in the deployment snapshot, not in request data."""
    def __init__(self):
        self.codes = {}

    def load_bytecode(self, bucket):
        code = self.codes.get((bucket.key, bucket.checksum))
        if code is not None:
            bucket.code = code

    def dump_bytecode(self, bucket):
        self.codes[(bucket.key, bucket.checksum)] = bucket.code


_worker_template_cache = None


def prepare_worker_templates():
    """Compile templates at deployment time without secrets, DB, or a request."""
    global _worker_template_cache
    shell = Flask(__name__, instance_relative_config=True)
    shell.jinja_env.filters["ist_datetime"] = format_ist_datetime
    cache = WorkerTemplateCache()
    shell.jinja_env.bytecode_cache = cache
    for name in shell.jinja_env.list_templates():
        shell.jinja_env.get_template(name)
    _worker_template_cache = cache


def create_app(test_config=None):

    app = Flask(
        __name__,
        instance_relative_config=True
    )

    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    app.jinja_env.filters["ist_datetime"] = format_ist_datetime
    if app.config.get("WORKER_ROUTE_GROUP") is not None and _worker_template_cache is not None:
        app.jinja_env.bytecode_cache = _worker_template_cache

    os.makedirs(app.instance_path, exist_ok=True)

    @app.before_request
    def separate_portals():
        host = (request.host or "").split(":", 1)[0].lower()
        if host == app.config["CUSTOMER_HOST"] and request.blueprint == "admin":
            abort(404)
        if host == app.config["ADMIN_HOST"]:
            allowed_auth = {"auth.home", "auth.login", "auth.logout",
                            "auth.forgot_password", "auth.reset_password"}
            if request.blueprint != "admin" and request.endpoint not in allowed_auth and request.endpoint != "static":
                abort(404)

    # Initialize extensions.
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    mail.init_app(app)

    login_manager.login_view = "auth.login"

    # Keep dynamic pages and form tokens out of shared caches.
    @app.after_request
    def private_dynamic_response(response):
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "private, no-store"
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["Referrer-Policy"] = (
                "no-referrer" if request.endpoint in {"auth.verify_email", "auth.confirm_email"} else "same-origin"
            )
            if request.endpoint != "auth.home" or request.host.split(":",1)[0].lower() != app.config["CUSTOMER_HOST"]:
                response.headers["X-Robots-Tag"] = "noindex, nofollow, noarchive"
        return response

    def form_error_page(title, message, status):
        destinations = {
            "auth.register": "auth.register", "auth.login": "auth.login",
            "auth.verify_email": "auth.login", "auth.confirm_email": "auth.login",
            "auth.forgot_password": "auth.forgot_password", "auth.reset_password": "auth.forgot_password",
            "products.upload": "products.index", "analyzer.upload": "analyzer.upload",
            "user.dietary_profile": "user.dietary_profile",
        }
        destination = destinations.get(request.endpoint, "auth.home")
        return render_template_string(
            """{% extends 'base.html' %}{% block title %}{{ title }} | LabelWise{% endblock %}
            {% block content %}<div class="card"><h1>{{ title }}</h1>
            <p role="alert">{{ message }}</p><a class="btn" href="{{ retry_url }}">Return and try again</a>
            </div>{% endblock %}""",
            title=title, message=message, retry_url=url_for(destination),
        ), status

    @app.errorhandler(CSRFError)
    def expired_form(error):
        return form_error_page("Form expired", "Reload the form and try again. No changes were saved from this request.", 400)

    @app.errorhandler(RequestEntityTooLarge)
    def oversize_form(error):
        return form_error_page("Upload too large", "Choose smaller images. The total upload must be 10 MB or less.", 413)


    # =================================
    # USER LOADER
    # =================================

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):

        try:
            host = (request.host or "").split(":", 1)[0].lower()
            if host == app.config["ADMIN_HOST"] and session.get("portal") != "admin":
                return None
            if host == app.config["CUSTOMER_HOST"] and session.get("portal") == "admin":
                return None
            user = db.session.get(User, int(user_id))
            if not user or (host == app.config["ADMIN_HOST"] and user.role != "admin"):
                return None
            from app.routes.auth import password_stamp
            stamp = session.get("password_stamp")
            reset_before = (user.verification_token or "").startswith(("reset-used:", "reset-after:"))
            if stamp is not None and (not isinstance(stamp, str) or
                                      not hmac.compare_digest(stamp, password_stamp(user))):
                return None
            if reset_before and not stamp:
                return None
            return user
        except (ValueError, TypeError):
            return None

    # =================================
    # IMPORT BLUEPRINTS
    # =================================

    from app.routes.auth import auth
    app.register_blueprint(auth)

    group = app.config.get("WORKER_ROUTE_GROUP")
    if group is None or group == "analyzer":
        from app.routes.analyzer import analyzer
        app.register_blueprint(analyzer)
    if group is None or group == "admin":
        from app.routes.admin import admin
        app.register_blueprint(admin)
    if group is None or group == "products":
        from app.routes.products import products
        app.register_blueprint(products)
    if group is None or group == "user":
        from app.routes.user import user
        app.register_blueprint(user)
    if group is None or group == "assistant":
        from app.routes.assistant import assistant
        app.register_blueprint(assistant)

    if group is not None:
        # Build-only navigation rules cannot dispatch requests.
        for endpoint, path in NAVIGATION_RULES.items():
            if endpoint not in app.view_functions:
                app.add_url_rule(path, endpoint=endpoint, build_only=True)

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
