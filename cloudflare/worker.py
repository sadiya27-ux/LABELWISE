"""Cloudflare Worker entrypoint for the existing Flask application."""
import asyncio
from urllib.parse import urlsplit

from sqlalchemy.engine import URL
from sqlalchemy.pool import NullPool
from sqlalchemy.orm import configure_mappers
from workers import WorkerEntrypoint, Response, wsgi

from app import create_app, worker_route_group, prepare_worker_templates

# Cloudflare snapshots top-level imports at deploy time. Do not move these
# imports into fetch: that shifts initialization CPU to every cold request.
from app import models
from app.routes import auth, analyzer, admin, products, user, assistant
import sqlalchemy.dialects.postgresql.pg8000
import pg8000

# Configure all model mappings in the deployment snapshot, without opening a
# database connection. Otherwise the first real query configures every mapping
# and can exhaust the HTTP CPU budget.
configure_mappers()

# The templates are compiled only, never rendered with user or binding data.
prepare_worker_templates()

_lock = asyncio.Lock()
_apps = {}


def build_app(env, group):
    secret = getattr(env, "SECRET_KEY", None)
    hd = getattr(env, "DATABASE", None)
    if not secret or len(str(secret)) < 32 or hd is None:
        raise RuntimeError("Database or session secret is not configured.")
    uri = URL.create(
        "postgresql+pg8000", username=str(hd.user),
        password=str(hd.password), host=str(hd.host),
        port=int(hd.port), database=str(hd.database)
    )
    settings = {
        "SECRET_KEY": str(secret),
        "SQLALCHEMY_DATABASE_URI": uri,
        "SQLALCHEMY_ENGINE_OPTIONS": {
            "poolclass": NullPool, "connect_args": {"ssl_context": False}
        },
        "SKIP_DB_MIGRATIONS": True,
        "WORKER_ROUTE_GROUP": group,
        "BROWSER_OCR": True,
        "WORKER_EMAIL": True,
        "PUBLIC_BASE_URL": str(getattr(env, "PUBLIC_BASE_URL", None) or ""),
        "REPORTS_KV": True,
        "REPORTS_PDF_WORKER": True,
        "REPORT_FOLDER": "/tmp/labelwise-reports",
        "SESSION_COOKIE_SECURE": True,
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
    }
    for key in ("MAIL_SERVER", "MAIL_USERNAME", "MAIL_PASSWORD", "MAIL_DEFAULT_SENDER"):
        value = getattr(env, key, None)
        if value:
            settings[key] = str(value)
    return create_app(settings)


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        path = urlsplit(str(request.url)).path
        if path.startswith("/static/"):
            return await self.env.ASSETS.fetch(request.js_object)
        group = worker_route_group(path)
        async with _lock:
            if group not in _apps:
                try:
                    _apps[group] = build_app(self.env, group)
                except Exception:
                    return Response("LabelWise configuration is incomplete.", status=503)
            return await wsgi.fetch(_apps[group], request, self.env)
