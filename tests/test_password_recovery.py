from datetime import datetime,timedelta
import re
from app.extensions import db
from app.models import User
from app.routes import auth


def setup_user(app, verified=True):
    u=User(name="Recovery test",email="recovery@example.com",role="user",email_verified=verified)
    u.set_password("OldPassword123!")
    db.session.add(u)
    db.session.commit()
    return u


def request_link(client, sent):
    response=client.post("/forgot-password",data={"email":"recovery@example.com"},follow_redirects=True)
    assert response.status_code==200
    assert b"If this email is registered" in response.data
    return re.search(r"/reset-password#([A-Za-z0-9_-]{43})",sent[-1].body).group(1)


def submit(client,token,password="NewPassword123!",confirm=None):
    return client.post("/reset-password",data={"reset_token":token,"password":password,"confirm_password":confirm or password},follow_redirects=True)


def test_reset_complete_unverified(app,client,monkeypatch):
    u=setup_user(app,False)
    sent=[]
    app.config.update(WORKER_EMAIL=True,PUBLIC_BASE_URL="https://labelwise.example.com")
    monkeypatch.setattr(auth,"send_worker_email",sent.append)
    assert b"Forgot password?" in client.get("/login").data
    token=request_link(client,sent)
    db.session.refresh(u)
    assert u.verification_token=="reset:"+auth.reset_digest(token)
    assert token not in u.verification_token
    assert not u.email_verified and u.check_password("OldPassword123!")
    preview=client.get("/reset-password")
    assert preview.status_code==200 and preview.headers["Referrer-Policy"]=="same-origin"
    assert preview.headers["Cache-Control"]=="private, no-store"
    assert b"Passwords do not match" in submit(client,token,confirm="Different123!").data
    assert b"Password updated and email confirmed" in submit(client,token).data
    db.session.refresh(u)
    assert u.email_verified and u.check_password("NewPassword123!") and not u.check_password("OldPassword123!")
    assert u.role=="user"
    assert b"invalid, expired or already used" in submit(client,token).data
    assert b"Login successful" in client.post("/login",data={"email":u.email,"password":"NewPassword123!"},follow_redirects=True).data


def test_rate_limit_and_generic_unknown(app,client,monkeypatch):
    u=setup_user(app)
    sent=[]
    app.config.update(WORKER_EMAIL=True,PUBLIC_BASE_URL="https://labelwise.example.com")
    monkeypatch.setattr(auth,"send_worker_email",sent.append)
    token=request_link(client,sent)
    assert token==request_link(client,sent)
    assert len(sent)==1
    r=client.post("/forgot-password",data={"email":"unknown@example.com"},follow_redirects=True)
    assert b"If this email is registered" in r.data and len(sent)==1
    u.verification_token_expiry=datetime.utcnow()-timedelta(seconds=1)
    db.session.commit()
    assert b"invalid, expired or already used" in submit(client,token).data
    new=request_link(client,sent)
    assert new!=token and len(sent)==2
    assert b"invalid, expired or already used" in submit(client,token).data


def test_session_revocation_and_other_account_unchanged(app,client,monkeypatch,normal_user):
    u=setup_user(app)
    other=db.session.get(User,normal_user)
    old_other_hash=other.password_hash
    sent=[]
    app.config.update(WORKER_EMAIL=True,PUBLIC_BASE_URL="https://labelwise.example.com")
    monkeypatch.setattr(auth,"send_worker_email",sent.append)
    old=app.test_client()
    old.post("/login",data={"email":u.email,"password":"OldPassword123!"})
    with old.session_transaction() as s:
        assert s["password_stamp"]
    legacy=app.test_client()
    with legacy.session_transaction() as s:
        s["_user_id"]=str(u.user_id)
        s["_fresh"]=True
    token=request_link(client,sent)
    assert b"Password updated" in submit(client,token).data
    for c in (old,legacy):
        response=c.get("/profile",follow_redirects=False)
        assert response.status_code==302 and "/login" in response.location
    db.session.refresh(other)
    assert other.password_hash==old_other_hash
    token2=request_link(client,sent)
    db.session.refresh(u)
    assert u.verification_token.startswith("reset-after:")
    assert token2!=token


def test_csrf_and_failed_delivery(app,client,monkeypatch):
    u=setup_user(app,False)
    app.config.update(WORKER_EMAIL=True,PUBLIC_BASE_URL="https://labelwise.example.com",WTF_CSRF_ENABLED=True)
    def unavailable(_): raise auth.VerificationDeliveryError("Unavailable")
    monkeypatch.setattr(auth,"send_worker_email",unavailable)
    assert client.post("/forgot-password",data={"email":u.email}).status_code==400
    assert client.post("/reset-password",data={"reset_token":"A"*43,"password":"NewPassword123!","confirm_password":"NewPassword123!"}).status_code==400
    html=client.get("/forgot-password").data.decode()
    csrf=re.search(r'name="csrf_token"[^>]*value="([^"]+)"',html).group(1)
    response=client.post("/forgot-password",data={"email":u.email,"csrf_token":csrf},follow_redirects=True)
    assert b"If this email is registered" in response.data
    db.session.refresh(u)
    assert not u.email_verified and u.check_password("OldPassword123!")


def test_https_forms_allow_same_origin_csrf(app, client, monkeypatch):
    setup_user(app)
    sent=[]
    monkeypatch.setattr(auth,"send_worker_email",sent.append)
    app.config.update(WORKER_EMAIL=True,PUBLIC_BASE_URL="https://labelwise.example.com",WTF_CSRF_ENABLED=True)
    base="https://labelwise.example.com"
    page=client.get("/forgot-password",base_url=base)
    assert page.headers["Referrer-Policy"]=="same-origin"
    csrf=re.search(r'name="csrf_token"[^>]*value="([^"]+)"',page.data.decode()).group(1)
    response=client.post("/forgot-password",base_url=base,headers={"Referer":base+"/forgot-password"},data={"email":"recovery@example.com","csrf_token":csrf})
    assert response.status_code==302 and len(sent)==1
    token=re.search(r"/reset-password#([A-Za-z0-9_-]{43})",sent[0].body).group(1)
    page=client.get("/reset-password",base_url=base)
    assert page.headers["Referrer-Policy"]=="same-origin"
    csrf=re.search(r'name="csrf_token"[^>]*value="([^"]+)"',page.data.decode()).group(1)
    response=client.post("/reset-password",base_url=base,headers={"Referer":base+"/reset-password"},data={"reset_token":token,"csrf_token":csrf,"password":"NewPassword123!","confirm_password":"NewPassword123!"})
    assert response.status_code==302 and response.location=="/login"
