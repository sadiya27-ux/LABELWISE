from datetime import datetime, timedelta

from app.extensions import db
from app.models import User
from app.routes import auth


def register(client):
    return client.post("/register", data={
        "name": "Sample User",
        "email": "sample-user@example.com",
        "password": "ValidPassword123!",
        "confirm_password": "ValidPassword123!",
    })


def login(client):
    return client.post("/login", data={
        "email": "sample-user@example.com",
        "password": "ValidPassword123!",
    })


def test_worker_email_verification_lifecycle(app, client, monkeypatch):
    app.config.update(WORKER_EMAIL=True, PUBLIC_BASE_URL="https://labelwise.example.com")
    sent = []
    monkeypatch.setattr(auth, "send_worker_email", sent.append)
    assert register(client).status_code == 302
    user = User.query.filter_by(email="sample-user@example.com").one()
    assert not user.email_verified
    token = user.verification_token
    assert len(sent) == 1
    assert sent[0].recipients == [user.email]
    assert f"https://labelwise.example.com/verify-email/{token}" in sent[0].body
    assert login(client).status_code == 302
    assert len(sent) == 1  # immediate retry must not send another email
    user.verification_token_expiry = datetime.utcnow() + timedelta(minutes=58)
    db.session.commit()
    assert login(client).status_code == 302
    assert len(sent) == 2
    db.session.refresh(user)
    new_token = user.verification_token
    assert new_token != token
    assert client.get(f"/verify-email/{token}").status_code == 302
    assert not user.email_verified
    token = new_token
    with client.session_transaction() as session:
        assert "_user_id" not in session
    assert client.get(f"/verify-email/{token}").status_code == 302
    db.session.refresh(user)
    assert user.email_verified
    assert user.verification_token is None
    assert login(client).status_code == 302
    with client.session_transaction() as session:
        assert session["_user_id"] == str(user.user_id)


def test_failed_email_never_verifies_or_allows_login(app, client, monkeypatch):
    app.config["WORKER_EMAIL"] = True
    def unavailable(message):
        raise auth.VerificationDeliveryError("Email provider unavailable.")
    monkeypatch.setattr(auth, "send_worker_email", unavailable)
    assert register(client).status_code == 302
    user = User.query.filter_by(email="sample-user@example.com").one()
    assert not user.email_verified
    assert login(client).status_code == 302
    assert not user.email_verified
    with client.session_transaction() as session:
        assert "_user_id" not in session
    token = user.verification_token
    user.verification_token_expiry = datetime.utcnow() - timedelta(seconds=5)
    db.session.commit()
    assert client.get(f"/verify-email/{token}").status_code == 302
    assert not user.email_verified
    assert login(client).status_code == 302
    db.session.refresh(user)
    assert user.verification_token != token
    assert not user.email_verified


def test_malformed_verification_link_does_not_verify(app, client, monkeypatch):
    app.config["WORKER_EMAIL"] = True
    monkeypatch.setattr(auth, "send_worker_email", lambda message: None)
    assert register(client).status_code == 302
    assert client.get("/verify-email/invalid-token").status_code == 302
    assert not User.query.filter_by(email="sample-user@example.com").one().email_verified
