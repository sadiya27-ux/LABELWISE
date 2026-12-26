"""Cloudflare Worker entrypoint for the existing Flask application."""
import asyncio
from urllib.parse import urlsplit

from sqlalchemy.engine import URL
from sqlalchemy.pool import NullPool
from sqlalchemy.orm import configure_mappers
from workers import WorkerEntrypoint, DurableObject, Response, wsgi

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


async def handle_application(request, env):
    group = worker_route_group(urlsplit(str(request.url)).path)
    async with _lock:
        if group not in _apps:
            try:
                _apps[group] = build_app(env, group)
            except Exception:
                return Response("LabelWise configuration is incomplete.", status=503)
        return await wsgi.fetch(_apps[group], request, env)


class ApplicationCompute(DurableObject):
    """Use the existing database and session configuration, not DO storage."""
    async def fetch(self, request):
        return await handle_application(request, self.env)


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        path = urlsplit(str(request.url)).path
        if path.startswith("/static/"):
            return await self.env.ASSETS.fetch(request.js_object)
        # Disabled by default until the isolated compute rollout passes.
        if str(getattr(self.env, "COMPUTE_ENABLED", "")) != "1":
            return await handle_application(request, self.env)
        try:
            # Rate limiting is scoped to expensive anonymous authentication
            # operations. Cloudflare supplies the client IP on incoming requests.
            if request.method == "POST" and (
                path.rstrip("/") in ("/login", "/register", "/forgot-password", "/verify-email/confirm")
                or path.startswith("/reset-password")
            ):
                from pyodide.ffi import to_js
                from js import Object
                ip = request.headers.get("CF-Connecting-IP") or "unknown"
                decision = await self.env.AUTH_RATE.limit(to_js(
                    {"key": ip}, dict_converter=Object.fromEntries))
                if not decision.success:
                    return Response("Too many requests. Please wait a minute.",
                                    status=429, headers={"Retry-After": "60", "Cache-Control": "no-store"})
            from js import Request as JSRequest, Object
            from pyodide.ffi import to_js
            from secrets import randbelow
            # Fixed shards prevent an attacker from creating unbounded object IDs.
            # No user information is used to name or stored in an object.
            stub = self.env.APP_COMPUTE.getByName("app-" + str(randbelow(32)))
            forwarded = JSRequest.new(request.js_object, to_js(
                {"redirect": "manual"}, dict_converter=Object.fromEntries))
            return await stub.fetch(forwarded)
        except Exception:
            # Do not retry POST requests: the original action might have committed.
            return Response("LabelWise is temporarily busy. Please try again.",
                            status=503, headers={"Retry-After": "5", "Cache-Control": "no-store"})
