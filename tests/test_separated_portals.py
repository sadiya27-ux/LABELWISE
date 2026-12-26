from flask import g
from app.models import User

CUSTOMER = "https://labelwise.foodlabel-app.workers.dev"
CONSOLE = "https://labelwise-console.foodlabel-app.workers.dev"

def run(app, client, method, path, base, **kwargs):
    # The shared fixture has an outer app context; every HTTP request must
    # independently resolve its session, just like the production WSGI server.
    with app.app_context():
        return getattr(client, method)(path, base_url=base, **kwargs)

def test_public_customer_cannot_discover_admin(app, client, admin_user):
    assert run(app,client,"get","/admin/",CUSTOMER).status_code==404
    assert run(app,client,"get","/admin/settings",CUSTOMER).status_code==404
    result=run(app,client,"post","/login",CUSTOMER,data={"email":"admin_test@example.com","password":"AdminTest123!"})
    assert result.status_code==302 and result.location=="/"
    for path in ("/","/settings","/analyzer/"):
        result=run(app,client,"get",path,CUSTOMER)
        assert result.status_code==200
        assert b'href="/admin' not in result.data and b'Admin workspace' not in result.data
    assert run(app,client,"get","/admin/",CUSTOMER).status_code==404
    assert run(app,client,"get","/admin/",CONSOLE).status_code==302

def test_console_only_admin_can_login(app, client, normal_user, admin_user):
    bad=run(app,client,"post","/login",CONSOLE,data={"email":"user_test@example.com","password":"UserTest123!"})
    assert bad.status_code==403
    assert run(app,client,"get","/admin/",CONSOLE).status_code==302
    assert run(app,client,"get","/register",CONSOLE).status_code==404
    good=run(app,client,"post","/login",CONSOLE,data={"email":"admin_test@example.com","password":"AdminTest123!"})
    assert good.status_code==302 and good.location=="/admin/"
    assert "Domain=" not in good.headers.get("Set-Cookie","")
    dashboard=run(app,client,"get","/admin/",CONSOLE)
    assert dashboard.status_code==200 and b'admin-workspace-nav' in dashboard.data
    assert b'User portal' not in dashboard.data
    settings=run(app,client,"get","/admin/settings",CONSOLE)
    assert settings.status_code==200 and b'Privacy notice' in settings.data
    assert b'portal-dock' not in settings.data and b'Dietary profile' not in settings.data
    for path in ("/settings","/profile","/products/","/analyzer/","/register"):
        assert run(app,client,"get",path,CONSOLE).status_code==404
    assert run(app,client,"get","/settings",CUSTOMER).status_code==302

def test_console_rejects_wrong_session_audience(app, client, admin_user):
    with client.session_transaction(base_url=CONSOLE) as session:
        session["_user_id"]=str(admin_user)
        session["_fresh"]=True
        session["portal"]="customer"
    assert run(app,client,"get","/admin/",CONSOLE).status_code==302

def test_admin_signin_has_no_registration_link(app, client):
    page=run(app,client,"get","/login",CONSOLE)
    assert page.status_code==200
    assert b'ADMIN WORKSPACE' in page.data and b'href="/register"' not in page.data
    page=run(app,client,"get","/login?next=/admin/",CUSTOMER)
    assert page.status_code==200 and b'ADMIN WORKSPACE' not in page.data
