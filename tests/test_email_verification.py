from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import re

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
    assert f"https://labelwise.example.com/verify-email#{token}" in sent[0].body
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
    preview = client.get("/verify-email")
    assert preview.status_code == 200
    assert token.encode() not in preview.data
    assert b'name="verification_token" value=""' in preview.data
    assert b'class="btn" disabled' in preview.data
    assert b"Confirm email address" in preview.data
    assert preview.headers["Cache-Control"] == "private, no-store"
    assert preview.headers["Referrer-Policy"] == "same-origin"
    assert preview.headers["X-Robots-Tag"] == "noindex, nofollow, noarchive"
    assert b'action="/verify-email/confirm"' in preview.data
    db.session.refresh(user)
    assert not user.email_verified  # email scanner or browser prefetch cannot verify
    assert client.post("/verify-email/confirm", data={"verification_token": token}).status_code == 302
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
    response = client.post("/register", data={
        "name": "Sample User", "email": "sample-user@example.com",
        "password": "ValidPassword123!", "confirm_password": "ValidPassword123!",
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"verification email could not be sent" in response.data
    assert b"Your email is still unverified" in response.data
    assert b"Check your email, open the verification link" not in response.data
    user = User.query.filter_by(email="sample-user@example.com").one()
    assert not user.email_verified
    response = client.post("/login", data={"email": "sample-user@example.com", "password": "ValidPassword123!"}, follow_redirects=True)
    assert response.status_code == 200
    assert b"If a verification email arrived" in response.data
    assert b"A new verification link has been sent" not in response.data
    assert not user.email_verified
    with client.session_transaction() as session:
        assert "_user_id" not in session
    token = user.verification_token
    user.verification_token_expiry = datetime.utcnow() - timedelta(seconds=5)
    db.session.commit()
    assert client.get(f"/verify-email/{token}").status_code == 302
    assert client.post("/verify-email/confirm", data={"verification_token": token}).status_code == 302
    db.session.refresh(user)
    assert not user.email_verified
    response = client.post("/login", data={"email": "sample-user@example.com", "password": "ValidPassword123!"}, follow_redirects=True)
    assert b"a new verification email could not be sent" in response.data
    assert b"You are not logged in" in response.data
    assert b"A new verification link has been sent" not in response.data
    db.session.refresh(user)
    assert user.verification_token != token
    assert not user.email_verified


def test_malformed_verification_link_does_not_verify(app, client, monkeypatch):
    app.config["WORKER_EMAIL"] = True
    monkeypatch.setattr(auth, "send_worker_email", lambda message: None)
    assert register(client).status_code == 302
    assert client.get("/verify-email/invalid-token").status_code == 302
    assert not User.query.filter_by(email="sample-user@example.com").one().email_verified


def test_link_preview_then_resend_cannot_confirm_stale_token(app, client, monkeypatch):
    app.config["WORKER_EMAIL"] = True
    monkeypatch.setattr(auth, "send_worker_email", lambda message: None)
    assert register(client).status_code == 302
    user = User.query.filter_by(email="sample-user@example.com").one()
    old = user.verification_token
    assert client.get(f"/verify-email/{old}").status_code == 200
    assert not user.email_verified
    user.verification_token_expiry = datetime.utcnow() + timedelta(minutes=58)
    db.session.commit()
    assert login(client).status_code == 302
    db.session.refresh(user)
    new = user.verification_token
    assert new != old
    assert client.post("/verify-email/confirm", data={"verification_token": old}).status_code == 302
    db.session.refresh(user)
    assert not user.email_verified
    assert user.verification_token == new


def test_verification_post_requires_csrf_when_enabled(app, client, monkeypatch):
    app.config["WORKER_EMAIL"] = True
    monkeypatch.setattr(auth, "send_worker_email", lambda message: None)
    assert register(client).status_code == 302
    user = User.query.filter_by(email="sample-user@example.com").one()
    token = user.verification_token
    app.config["WTF_CSRF_ENABLED"] = True
    response = client.get("/verify-email")
    assert response.status_code == 200
    assert token.encode() not in response.data
    csrf_token = re.search(rb'name="csrf_token" value="([^"]+)"', response.data).group(1).decode()
    assert client.post("/verify-email/confirm", data={"verification_token": token}).status_code == 400
    db.session.refresh(user)
    assert not user.email_verified
    assert client.post("/verify-email/confirm", data={"csrf_token": csrf_token, "verification_token": token}).status_code == 302
    db.session.refresh(user)
    assert user.email_verified


def test_concurrent_confirmation_only_one_succeeds(app, client, monkeypatch):
    app.config["WORKER_EMAIL"] = True
    monkeypatch.setattr(auth, "send_worker_email", lambda message: None)
    assert register(client).status_code == 302
    account = User.query.filter_by(email="sample-user@example.com").one()
    token = account.verification_token
    barrier = Barrier(2)
    def confirm():
        with app.test_client() as browser:
            barrier.wait(timeout=10)
            response = browser.post("/verify-email/confirm", data={"verification_token": token}, follow_redirects=True)
            return response.status_code, b"Email verified successfully!" in response.data

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: confirm(), range(2)))
    assert [status for status, _ in results] == [200, 200]
    assert sum(confirmed for _, confirmed in results) == 1
    db.session.refresh(account)
    assert account.email_verified
    assert account.verification_token is None
    response = client.post("/verify-email/confirm", data={"verification_token": token}, follow_redirects=True)
    assert b"Email verified successfully!" not in response.data


def test_legacy_verification_link_still_supports_confirmation(app, client, monkeypatch):
    app.config["WORKER_EMAIL"] = True
    monkeypatch.setattr(auth, "send_worker_email", lambda message: None)
    assert register(client).status_code == 302
    user = User.query.filter_by(email="sample-user@example.com").one()
    token = user.verification_token
    # Still support links issued before fragment-based links were introduced.
    response = client.get(f"/verify-email/{token}")
    assert response.status_code == 200
    assert token.encode() in response.data
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert not user.email_verified
    assert client.post("/verify-email/confirm", data={"verification_token": token}).status_code == 302
    db.session.refresh(user)
    assert user.email_verified
