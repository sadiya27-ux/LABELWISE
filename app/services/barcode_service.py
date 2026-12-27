"""Read-only, bounded public Open Food Facts lookup; no account information leaves this app."""
import json
import re
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError

API = "https://world.openfoodfacts.org/api/v2/product/"
FIELDS = "code,product_name,brands,quantity,ingredients_text,allergens,allergens_tags,last_modified_t"
AGENT = "LabelWise/1.0 (https://github.com/sadiya27-ux/LABELWISE)"
MAX_BODY = 128 * 1024


def valid_gtin(value):
    value = (value or "").strip()
    if not re.fullmatch(r"(?:[0-9]{8}|[0-9]{12}|[0-9]{13}|[0-9]{14})", value):
        return False
    total = sum(int(digit) * (3 if idx % 2 == 0 else 1)
                for idx, digit in enumerate(reversed(value[:-1])))
    return (10 - total % 10) % 10 == int(value[-1])


class LookupUnavailable(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def lookup(code, worker=False):
    if not valid_gtin(code):
        raise ValueError("Invalid barcode")
    url = f"{API}{code}.json?fields={FIELDS}"
    try:
        if worker:
            from js import AbortSignal, Object, fetch
            from pyodide.ffi import run_sync, to_js
            result = run_sync(fetch(url, to_js({
                "method": "GET", "redirect": "error",
                "headers": {"User-Agent": AGENT, "Accept": "application/json"},
                "signal": AbortSignal.timeout(5000),
            }, dict_converter=Object.fromEntries)))
            status = int(result.status)
            if status == 404:
                return None
            if status != 200:
                raise LookupUnavailable()
            size = result.headers.get("Content-Length")
            if size and int(str(size)) > MAX_BODY:
                raise LookupUnavailable()
            # Bound the decoded stream even if Content-Length is absent.
            reader = result.body.getReader()
            buf = bytearray()
            try:
                while True:
                    chunk = run_sync(reader.read())
                    if chunk.done:
                        break
                    value = bytes(chunk.value.to_py())
                    if len(buf) + len(value) > MAX_BODY:
                        run_sync(reader.cancel())
                        raise LookupUnavailable()
                    buf.extend(value)
            finally:
                reader.releaseLock()
            raw = bytes(buf)
        else:
            op = build_opener(NoRedirect())
            with op.open(Request(url, headers={"User-Agent": AGENT, "Accept": "application/json"}), timeout=5) as response:
                raw = response.read(MAX_BODY + 1)
            if len(raw) > MAX_BODY:
                raise LookupUnavailable()
        payload = json.loads(raw)
        return sanitize(payload, code)
    except HTTPError as exc:
        if exc.code == 404:
            return None
        raise LookupUnavailable() from None
    except LookupUnavailable:
        raise
    except Exception:
        raise LookupUnavailable() from None


def sanitize(payload, code):
    if not isinstance(payload, dict):
        raise LookupUnavailable()
    if payload.get("status") == 0:
        return None
    if payload.get("status") != 1 or not isinstance(payload.get("product"), dict):
        raise LookupUnavailable()
    product = payload["product"]
    if str(product.get("code") or payload.get("code") or "").lstrip("0") != code.lstrip("0"):
        raise LookupUnavailable()
    def clean(key, size):
        v = product.get(key)
        return v.strip()[:size] if isinstance(v, str) else ""
    return {
        "name": clean("product_name", 200),
        "brands": clean("brands", 200),
        "quantity": clean("quantity", 80),
        "ingredients": clean("ingredients_text", 6000),
        "allergens": clean("allergens", 500),
    }
