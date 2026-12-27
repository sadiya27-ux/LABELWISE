from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from werkzeug.exceptions import ServiceUnavailable

from app.models import User
from app.services.login_lookup import LoginAccount, lookup_worker_login


def test_read_only_exact_parameterized_login_lookup():
    cursor = Mock()
    cursor.fetchone.return_value = (7, "stored-hash", True, "Synthetic", "synthetic@example.test", "user")
    conn = Mock()
    conn.cursor.return_value = cursor
    connect = Mock(return_value=conn)
    env = SimpleNamespace(DATABASE=SimpleNamespace(
        user="test", password="not-real", host="test", port=5432, database="test"))
    email = "quoted'@example.test"
    found = lookup_worker_login(email, env, connect)
    assert isinstance(found, LoginAccount)
    assert found.get_id() == "7" and found.email_verified
    assert cursor.execute.call_args_list[0].args == ("SET TRANSACTION READ ONLY",)
    assert cursor.execute.call_args_list[1].args == (
        "SELECT user_id,password_hash,email_verified,name,email,role FROM users WHERE email=%s", (email,))
    conn.rollback.assert_called_once()
    conn.close.assert_called_once()


def test_lookup_failure_is_generic_and_closes():
    cursor = Mock()
    cursor.execute.side_effect = RuntimeError("private database error")
    conn = Mock()
    conn.cursor.return_value = cursor
    env = SimpleNamespace(DATABASE=SimpleNamespace(
        user="test", password="not-real", host="test", port=5432, database="test"))
    with pytest.raises(ServiceUnavailable, match="temporarily unavailable") as exc:
        lookup_worker_login("synthetic@example.test", env, Mock(return_value=conn))
    assert "private database error" not in str(exc.value)
    conn.close.assert_called_once()


def test_worker_verified_login_session_compatible(app, normal_user, monkeypatch):
    from app.routes import auth as auth_module
    from app.extensions import db
    with app.app_context():
        user = db.session.get(User, normal_user)
        account = LoginAccount(user.user_id, user.password_hash, True, user.name, user.email, user.role)
    app.config.update(WORKER_ROUTE_GROUP="auth")
    monkeypatch.setattr(auth_module, "lookup_worker_login", lambda email, env: account)
    client=app.test_client()
    response=client.post("/login", data={"email":"user_test@example.com","password":"UserTest123!"},
        environ_overrides={"workers.env": object()})
    assert response.status_code == 302 and response.location.endswith("/")
    with client.session_transaction() as session:
        assert session["_user_id"] == str(normal_user) and session.get("password_stamp")
    assert client.get("/").status_code == 200


def test_worker_wrong_password_denied(app, normal_user, monkeypatch):
    from app.routes import auth as auth_module
    from app.extensions import db
    with app.app_context():
        user = db.session.get(User, normal_user)
        account = LoginAccount(user.user_id, user.password_hash, True, user.name, user.email, user.role)
    app.config.update(WORKER_ROUTE_GROUP="auth")
    monkeypatch.setattr(auth_module, "lookup_worker_login", lambda email, env: account)
    client=app.test_client()
    response=client.post("/login", data={"email":"user_test@example.com","password":"wrong"},
        environ_overrides={"workers.env": object()})
    assert response.status_code == 200
    with client.session_transaction() as session:
        assert "_user_id" not in session


def test_worker_login_database_unavailable_returns_friendly_status(app, monkeypatch):
    from app.routes import auth as auth_module
    app.config.update(WORKER_ROUTE_GROUP="auth")
    def unavailable(email, env):
        raise ServiceUnavailable("internal details")
    monkeypatch.setattr(auth_module, "lookup_worker_login", unavailable)
    client=app.test_client()
    response=client.post("/login", data={"email":"user_test@example.com","password":"TestPassword!"},
        environ_overrides={"workers.env": object()})
    assert response.status_code == 503
    assert b"temporarily unavailable" in response.data
    assert b"internal details" not in response.data
    with client.session_transaction() as session:
        assert "_user_id" not in session
