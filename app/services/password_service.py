"""Keep native Werkzeug password hashes compatible with Python Workers."""
import hashlib
import json

from flask import request
from werkzeug.exceptions import ServiceUnavailable
from werkzeug.security import check_password_hash, generate_password_hash


def _auth_call(payload):
    # Imported only in the Python Worker, not in the existing Flask/Docker app.
    from js import Object, Request as JSRequest
    from pyodide.ffi import run_sync, to_js

    try:
        worker_request = JSRequest.new("https://auth.internal/password", to_js({
            "method": "POST",
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps(payload),
        }, dict_converter=Object.fromEntries))
        response = run_sync(request.environ["workers.env"].AUTH.fetch(worker_request))
        if not response.ok:
            raise ServiceUnavailable("Password verification is temporarily unavailable.")
        return run_sync(response.json())
    except ServiceUnavailable:
        raise
    except Exception:
        raise ServiceUnavailable("Password verification is temporarily unavailable.") from None


def create_password_hash(password):
    if hasattr(hashlib, "scrypt"):
        return generate_password_hash(password)
    result = _auth_call({"action": "create", "password": password})
    return str(result["hash"])


def verify_password_hash(stored, password):
    if not stored:
        return False
    if stored.startswith("scrypt:") and not hasattr(hashlib, "scrypt"):
        result = _auth_call({"action": "verify", "stored": stored, "password": password})
        return result.get("ok") is True
    return check_password_hash(stored, password)
