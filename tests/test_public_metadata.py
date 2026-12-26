import pytest

PRODUCTION = "https://labelwise.foodlabel-app.workers.dev"
NOINDEX = 'noindex, nofollow, noarchive'


def test_anonymous_production_home_has_truthful_metadata(client):
    response = client.get("/", base_url=PRODUCTION)
    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "LabelWise | Food Label &amp; Ingredient Analyzer" in page
    assert '<meta name="description"' in page
    assert f'<link rel="canonical" href="{PRODUCTION}/">' in page
    assert f'<meta property="og:image" content="{PRODUCTION}/static/images/logo-web.png">' in page
    assert NOINDEX not in page
    assert response.headers["Cache-Control"] == "private, no-store"


@pytest.mark.parametrize("origin", [
    "https://preview-labelwise.workers.dev",
    "https://labelwise-5s2p.onrender.com",
    "http://labelwise.foodlabel-app.workers.dev",
])
def test_nonproduction_home_is_not_indexed(client, origin):
    page = client.get("/", base_url=origin).get_data(as_text=True)
    assert f'<meta name="robots" content="{NOINDEX}">' in page
    assert 'rel="canonical"' not in page


def test_authenticated_home_not_indexed(client, normal_user):
    with client.session_transaction(base_url=PRODUCTION) as session:
        session["_user_id"] = str(normal_user)
        session["_fresh"] = True
    response = client.get("/", base_url=PRODUCTION)
    page = response.get_data(as_text=True)
    assert "Welcome, Test." in page\n    assert "Customer" in page
    assert f'<meta name="robots" content="{NOINDEX}">' in page
    assert 'rel="canonical"' not in page
    assert response.headers["Cache-Control"] == "private, no-store"


@pytest.mark.parametrize("path", ["/login", "/register", "/verify-email", "/verify-email/not-a-token", "/admin/"])
def test_nonpublic_responses_cannot_be_indexed(client, path):
    response = client.get(path, base_url=PRODUCTION)
    assert response.headers["X-Robots-Tag"] == NOINDEX
    assert response.headers["Cache-Control"] == "private, no-store"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    if response.status_code == 200:
        assert f'<meta name="robots" content="{NOINDEX}">' in response.get_data(as_text=True)


def test_optimized_brand_asset_is_public_and_smaller(client):
    from io import BytesIO
    from PIL import Image
    original = client.get("/static/images/logo.png")
    optimized = client.get("/static/images/logo-web.png")
    assert optimized.status_code == 200
    assert optimized.mimetype == "image/png"
    assert len(optimized.data) < len(original.data) / 5
    with Image.open(BytesIO(optimized.data)) as image:
        assert image.width == 640 and image.mode == "RGBA"
