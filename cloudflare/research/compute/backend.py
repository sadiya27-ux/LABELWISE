"""Private Flask compute Worker; no public fetch entry."""
import hashlib
from types import SimpleNamespace
from secrets import randbelow
from workers import WorkerEntrypoint, DurableObject, Response, wsgi
from urllib.parse import urlsplit
from worker import build_app, _lock, _apps
from app import worker_route_group

# The public gateway retains its encrypted secret bindings. The private,
# same-account DO binding is the only caller; credentials never appear in URLs,
# request headers, source, DO storage, or application logs.
_config_fingerprint = None


class PrivateApplication(DurableObject):
    async def dispatch(self, request, private_config):
        global _config_fingerprint
        try:
            session_key = private_config["session_key"]
            mail_key = private_config["mail_key"]
            if not isinstance(session_key, str) or len(session_key) < 32 or not isinstance(mail_key, str) or not mail_key:
                return Response("Service temporarily unavailable.", status=503)
            # Only explicitly required configuration crosses the RPC boundary.
            env = SimpleNamespace(
                SECRET_KEY=session_key, BREVO_API_KEY=mail_key,
                DATABASE=self.env.DATABASE, AUTH=self.env.AUTH,
                PDF=self.env.PDF_COMPUTE.getByName("pdf-"+str(randbelow(8))),
                REPORTS=self.env.REPORTS, PUBLIC_BASE_URL=self.env.PUBLIC_BASE_URL,
                MAIL_DEFAULT_SENDER=self.env.MAIL_DEFAULT_SENDER,
            )
            path = urlsplit(str(request.url)).path
            if path.startswith("/static/"):
                return Response("Not found", status=404)
            group = worker_route_group(path)
            fingerprint = hashlib.sha256((session_key+"\0"+mail_key).encode()).digest()
            async with _lock:
                if _config_fingerprint != fingerprint:
                    _apps.clear()
                    _config_fingerprint = fingerprint
                if group not in _apps:
                    _apps[group] = build_app(env, group)
                return await wsgi.fetch(_apps[group], request, env)
        except Exception:
            return Response("Service temporarily unavailable.", status=503, headers={"Cache-Control":"no-store"})

    async def fetch(self, request):
        return Response("Not found",status=404)


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        return Response("Not found",status=404)
