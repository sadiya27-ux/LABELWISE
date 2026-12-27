"""The compute rollout must preserve the existing request and fail closed."""
import asyncio
import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest


class FakeResponse:
    def __init__(self, body, status=200, headers=None):
        self.body, self.status, self.headers = body, status, headers or {}


@pytest.fixture
def worker(monkeypatch):
    fake_workers = SimpleNamespace(WorkerEntrypoint=object, DurableObject=object,
                                   Response=FakeResponse, wsgi=SimpleNamespace())
    fake_js = SimpleNamespace(Request=SimpleNamespace(new=lambda req, opts: (req, opts)),
                              Object=SimpleNamespace(fromEntries=dict))
    monkeypatch.setitem(sys.modules, "workers", fake_workers)
    monkeypatch.setitem(sys.modules, "pg8000", SimpleNamespace())
    monkeypatch.setitem(sys.modules, "js", fake_js)
    monkeypatch.setitem(sys.modules, "pyodide.ffi",
                        SimpleNamespace(to_js=lambda obj, **kwargs: obj))
    worker_file = Path(__file__).resolve().parents[1] / "cloudflare" / "worker.py"
    spec = importlib.util.spec_from_file_location("compute_dispatch_fixture", worker_file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def invoke(worker, path="/login", method="POST", allowed=True, enable=True, broken=False):
    target = SimpleNamespace(fetch=AsyncMock(return_value="result"))
    if broken:
        target.fetch.side_effect = RuntimeError("unavailable")
    env = SimpleNamespace(
        COMPUTE_ENABLED="1" if enable else "",
        AUTH_RATE=SimpleNamespace(limit=AsyncMock(return_value=SimpleNamespace(success=allowed))),
        APP_COMPUTE=SimpleNamespace(getByName=lambda name: target),
        ASSETS=SimpleNamespace(fetch=AsyncMock(return_value="asset")),
    )
    instance = worker.Default()
    instance.env = env
    request = SimpleNamespace(url="https://example.invalid"+path, method=method,
                              headers={"CF-Connecting-IP": "192.0.2.1"}, js_object="fixture")
    worker.handle_application = AsyncMock(return_value="legacy")
    result = asyncio.run(instance.fetch(request))
    return result, env, target


def test_compute_flag_off_preserves_legacy(worker):
    result, env, target = invoke(worker, enable=False)
    assert result == "legacy"
    worker.handle_application.assert_awaited_once()
    target.fetch.assert_not_called()


def test_static_bypasses_compute(worker):
    result, env, target = invoke(worker, path="/static/style.css", method="GET")
    assert result == "asset"
    env.AUTH_RATE.limit.assert_not_called()
    target.fetch.assert_not_called()


def test_rate_limit_stops_expensive_auth(worker):
    result, env, target = invoke(worker, allowed=False)
    assert result.status == 429
    assert result.headers["Retry-After"] == "60"
    target.fetch.assert_not_called()


def test_forwarded_request_preserves_redirect(worker):
    result, env, target = invoke(worker)
    assert result == "result"
    target.fetch.assert_awaited_once_with(("fixture", {"redirect":"manual"}))


def test_failed_post_is_not_retried(worker):
    result, env, target = invoke(worker, broken=True)
    assert result.status == 503
    target.fetch.assert_awaited_once()
    worker.handle_application.assert_not_called()
