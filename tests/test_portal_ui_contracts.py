"""Regression checks for user-visible portal navigation and page hierarchy."""
from app.models import User
from app.extensions import db


def test_saved_products_has_one_heading_and_one_empty_action(login_user):
    page = login_user.get("/products/saved")
    assert page.status_code == 200
    assert page.data.count(b'id="products-title"') == 1
    assert page.data.count(b"No saved products yet.") == 1
    assert b"Scan your first product" in page.data
    assert b"My Saved Products</h2>" not in page.data
    assert b">Add product</a>" not in page.data


def test_public_policy_and_terms_have_no_admin_links(client):
    for path, title in (("/privacy", b"Privacy policy"), ("/terms", b"Terms of use")):
        page = client.get(path, base_url="https://labelwise.foodlabel-app.workers.dev")
        assert page.status_code == 200 and title in page.data
        assert b'id="policy-title"' in page.data
        assert b"/admin/" not in page.data
        assert page.headers["Cache-Control"] == "private, no-store"
    welcome = client.get("/", base_url="https://labelwise.foodlabel-app.workers.dev")
    assert b'href="/privacy"' in welcome.data and b'href="/terms"' in welcome.data


def test_settings_has_dedicated_policy_links_and_no_duplicate_email(login_user):
    page = login_user.get("/settings")
    assert page.status_code == 200
    assert b'href="/privacy"' in page.data and b'href="/terms"' in page.data
    assert page.data.count(b"user_test@example.com") == 1
    assert b"settings-privacy-detail" not in page.data


def test_admin_policy_pages_require_admin_session(app, client, admin_user):
    console = "https://labelwise-console.foodlabel-app.workers.dev"
    customer = "https://labelwise.foodlabel-app.workers.dev"
    for section in ("privacy", "terms"):
        assert client.get("/admin/settings?section="+section, base_url=console).status_code == 302
        assert client.get("/admin/settings?section="+section, base_url=customer).status_code == 404
    with app.app_context():
        r = client.post("/login", base_url=console,
                        data={"email": "admin_test@example.com", "password": "AdminTest123!"})
        assert r.status_code == 302
    for section in ("privacy", "terms"):
        with app.app_context():
            page = client.get("/admin/settings?section="+section, base_url=console)
            assert page.status_code == 200
            assert b'id="policy-title"' in page.data
            assert b"portal-dock" not in page.data
            assert b"Back to settings" in page.data


def test_mobile_swipe_only_bootstraps_for_personal_portal(login_user):
    page = login_user.get("/")
    assert page.status_code == 200
    assert b"touchstart" in page.data and b"touchend" in page.data
    assert b"window.innerWidth>=900" in page.data
    assert b"if(!dock||!main)return" in page.data


def test_customer_navigation_uses_route_shaped_skeletons(login_user):
    page = login_user.get("/analyzer/")
    assert page.status_code == 200
    assert b"Opening" not in page.data
    assert b"nav-request-status" not in page.data
    assert b"route-skeleton" in page.data and b"sk-scan" in page.data
    for key in (b"home", b"products", b"scan", b"history", b"settings"):
        assert b'data-route-skeleton="' + key + b'"' in page.data
    assert b"pageshow" in page.data and b"aria-busy" in page.data


def test_admin_navigation_uses_route_shaped_skeletons(login_admin):
    page = login_admin.get("/admin/")
    assert page.status_code == 200
    assert b"Opening" not in page.data
    assert b"route-skeleton" in page.data and b"route-pending" in page.data
