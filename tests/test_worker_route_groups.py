import os
import subprocess
import sys
from flask import url_for
from app import create_app, worker_route_group, NAVIGATION_RULES


def test_route_group_covers_all_existing_routes(app):
    for rule in app.url_map.iter_rules():
        name=rule.endpoint.split(".")[0]
        if name=="static":
            continue
        assert worker_route_group(rule.rule)==name, rule


def test_group_keeps_navigation_and_protects_real_routes(app):
    paths={"auth":"/forgot-password","admin":"/admin/","analyzer":"/analyzer/","products":"/products/","user":"/profile","assistant":"/assistant"}
    for group,path in paths.items():
        partial=create_app({"TESTING":True,"SECRET_KEY":"test-secret-key","SQLALCHEMY_DATABASE_URI":app.config["SQLALCHEMY_DATABASE_URI"],"SKIP_DB_MIGRATIONS":True,"WORKER_ROUTE_GROUP":group})
        with partial.test_request_context():
            for endpoint,route in NAVIGATION_RULES.items():
                assert url_for(endpoint)==route
        client=partial.test_client()
        response=client.get(path)
        assert response.status_code==(200 if group=="auth" else 302)
        if group!="auth": assert "/login" in response.location
        assert client.get("/not-a-real-page").status_code==404


def test_auth_startup_does_not_import_other_blueprints_or_ocr():
    code="""
import sys
from app import create_app
app=create_app({"TESTING":True,"SECRET_KEY":"test-secret-key","SQLALCHEMY_DATABASE_URI":"sqlite:///:memory:","SKIP_DB_MIGRATIONS":True,"WORKER_ROUTE_GROUP":"auth"})
assert app.test_client().get("/forgot-password").status_code==200
for name in ("app.routes.products","app.routes.analyzer","app.routes.admin","app.services.ocr_service","app.services.nutrition_service","app.services.nutrition_ocr_service"):
    assert name not in sys.modules,name
"""
    subprocess.run([sys.executable,"-c",code],check=True,env=os.environ.copy())


def test_worker_snapshot_template_cache_avoids_source_compilation(app, monkeypatch):
    from app import prepare_worker_templates
    prepare_worker_templates()
    partial=create_app({"TESTING":True,"SECRET_KEY":"test-secret-key","SQLALCHEMY_DATABASE_URI":app.config["SQLALCHEMY_DATABASE_URI"],"SKIP_DB_MIGRATIONS":True,"WORKER_ROUTE_GROUP":"auth"})
    def fail_compile(*args,**kwargs):
        raise AssertionError("Template compiled during request")
    monkeypatch.setattr(partial.jinja_env,"compile",fail_compile)
    for path in ("/","/login","/register","/forgot-password","/reset-password","/verify-email"):
        assert partial.test_client().get(path).status_code==200
