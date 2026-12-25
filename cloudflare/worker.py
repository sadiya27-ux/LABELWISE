"""Cloudflare Worker entrypoint for the existing Flask application."""
import asyncio
from urllib.parse import urlsplit

from sqlalchemy.engine import URL
from sqlalchemy.pool import NullPool
from workers import WorkerEntrypoint, Response, wsgi

from app import create_app

_lock = asyncio.Lock()
_app = None


def build_app(env):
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
        global _app
        path = urlsplit(str(request.url)).path
        if path.startswith("/static/"):
            return await self.env.ASSETS.fetch(request.js_object)
        async with _lock:
            if _app is None:
                try:
                    _app = build_app(self.env)
                except Exception:
                    return Response("LabelWise configuration is incomplete.", status=503)
            return await wsgi.fetch(_app, request, self.env)
