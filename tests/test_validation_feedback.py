import pytest
import re
from app.models import User, Ingredient, Allergen, IngredientAlias, FoodProduct
from app.extensions import db

VALID_REGISTRATION = {
    "name": "Test Student",
    "email": "validation@example.com",
    "password": "ValidPassword123!",
    "confirm_password": "ValidPassword123!",
}

@pytest.mark.parametrize("field,value,message", [
    ("name", "  A  ", "Enter a name between 2 and 100 characters."),
    ("email", "not-an-email", "Enter a valid email address"),
    ("email", "a"*60+"@"+"b"*63+"."+"c"*30+".com", "Email must be 150 characters or fewer."),
    ("password", "weakpassword", "Password must contain at least 8 characters"),
    ("confirm_password", "Different123!", "Passwords do not match."),
])
def test_invalid_registration_never_creates_account(client, field, value, message):
    data = {**VALID_REGISTRATION, field:value}
    response = client.post("/register", data=data)
    assert response.status_code == 200
    assert message in response.get_data(as_text=True)
    assert User.query.count() == 0

@pytest.mark.parametrize("data,message", [
    ({"email":"not-an-email", "password":"ValidPassword123!"}, "Enter a valid email address"),
    ({"email":"user@example.com", "password":""}, "Please enter your password."),
    ({"email":"", "password":"ValidPassword123!"}, "Please enter your email."),
])
def test_login_feedback(client, data, message):
    response = client.post("/login", data=data)
    assert response.status_code == 200
    assert message in response.get_data(as_text=True)

@pytest.mark.parametrize("route, data, message", [
    ("/admin/ingredients/add", {"ingredient_name":"X"*151}, "Ingredient name must be 150 characters or fewer."),
    ("/admin/ingredients/add", {"ingredient_name":"Test", "additive_code":"X"*31}, "Additive code must be 30 characters or fewer."),
    ("/admin/ingredients/add", {"ingredient_name":"Test", "category_id":"999999"}, "Invalid category or risk classification."),
    ("/admin/aliases/add", {"alias_name":"X"*151, "ingredient_id":"1"}, "Alias name must be 150 characters or fewer."),
    ("/admin/allergens/add", {"allergen_name":"X"*101}, "Allergen name must be 100 characters or fewer."),
])
def test_admin_validation_feedback(login_admin, route, data, message):
    response = login_admin.post(route, data=data, follow_redirects=True)
    assert response.status_code == 200
    assert message in response.get_data(as_text=True)
    assert Ingredient.query.count() == Allergen.query.count() == IngredientAlias.query.count() == 0

@pytest.mark.parametrize("data,message", [
    ({"product_name": "X"*201}, "Product name must be 200 characters or fewer."),
    ({"product_name": "Test", "manufacturer":"X"*151}, "Manufacturer must be 150 characters or fewer."),
    ({"product_name": "Test", "barcode":"X"*101}, "Barcode must be 100 characters or fewer."),
])
def test_product_validation_feedback(login_user, data, message):
    response = login_user.post("/products/upload", data=data, follow_redirects=True)
    assert response.status_code == 200
    assert message in response.get_data(as_text=True)
    assert FoodProduct.query.count() == 0


def test_blank_registration_has_associated_field_errors_and_no_account(client):
    response = client.post("/register", data={})
    assert response.status_code == 200
    page = response.get_data(as_text=True)
    for field in ("name", "email", "password", "confirm_password"):
        assert f'id="{field}-errors"' in page
    assert len(re.findall(r'<input\b[^>]*aria-invalid="true"', page)) == 4
    assert 'for="register-password"' in page
    assert 'for="register-confirm-password"' in page
    assert User.query.count() == 0


def test_blank_login_has_two_accessible_errors(client):
    response = client.post("/login", data={})
    page = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'novalidate' in page and 'id="email-errors"' in page and 'id="password-errors"' in page
    assert len(re.findall(r'<input\b[^>]*aria-invalid="true"', page)) == 2
    assert 'for="login_password"' in page
    assert response.headers["Cache-Control"] == "private, no-store"


def test_expired_form_has_friendly_error_and_no_registration(app, client):
    app.config["WTF_CSRF_ENABLED"] = True
    response = client.post("/register", data=VALID_REGISTRATION)
    assert response.status_code == 400
    assert b"Form expired" in response.data and b"No changes were saved" in response.data
    assert User.query.count() == 0


def test_oversized_form_has_friendly_error(app, client):
    app.config["MAX_CONTENT_LENGTH"] = 128
    response = client.post("/register", data={"name": "x" * 512})
    assert response.status_code == 413
    assert b"Upload too large" in response.data
    assert User.query.count() == 0


def test_analyzer_hides_internal_exception(app, login_user, monkeypatch, caplog):
    from app.services.ocr_service import OCRService
    def broken(self, value):
        raise RuntimeError("private-contact@example.invalid")
    monkeypatch.setattr(OCRService, "analyze_text", broken)
    app.config["BROWSER_OCR"] = True
    response = login_user.post("/analyzer/", data={"label_filename":"label.png", "label_ocr_text":"Ingredients: Sugar."}, follow_redirects=True)
    assert response.status_code == 200
    assert b"Analysis could not be completed" in response.data
    assert b"private-contact@example.invalid" not in response.data
    assert "private-contact@example.invalid" not in caplog.text


def test_dietary_profile_rejects_oversized_field(login_user):
    from app.models import DietaryProfile
    response = login_user.post("/profile", data={"food_preferences": "x" * 2001, "consent_given": "on"})
    assert response.status_code == 200
    assert b"2,000 characters" in response.data
    assert DietaryProfile.query.count() == 0


def test_https_csrf_form_keeps_same_origin_referrer(app, client):
    app.config["WTF_CSRF_ENABLED"] = True
    origin = "https://labelwise.example.com"
    page = client.get("/login", base_url=origin)
    assert page.headers["Referrer-Policy"] == "same-origin"
    csrf = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page.get_data(as_text=True)).group(1)
    response = client.post("/login", base_url=origin, headers={"Referer": origin + "/login"}, data={"csrf_token":csrf,"email":"","password":""})
    assert response.status_code == 200
    assert b"Please enter your email." in response.data
    assert b"Please enter your password." in response.data
    verify = client.get("/verify-email/invalid-token", base_url=origin)
    assert verify.headers["Referrer-Policy"] == "no-referrer"


def test_guest_forms_keep_server_validation_and_link_client_feedback(client):
    from html.parser import HTMLParser

    class FormControls(HTMLParser):
        def __init__(self):
            super().__init__()
            self.inputs = {}
            self.labels = set()
            self.toggles = []
            self.form_mode = None
            self.scripts = []

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if tag == "input" and a.get("name"):
                self.inputs[a["name"]] = a
            if tag == "label" and a.get("for"):
                self.labels.add(a["for"])
            if tag == "button" and a.get("aria-controls"):
                self.toggles.append(a)
            if tag == "form" and a.get("data-auth-form"):
                self.form_mode = a["data-auth-form"]
            if tag == "script" and a.get("src"):
                self.scripts.append(a["src"])

    for route, mode, fields in [
        ("/login", "login", ("email", "password")),
        ("/register", "register", ("name", "email", "password", "confirm_password")),
    ]:
        response = client.get(route)
        assert response.status_code == 200
        parser = FormControls()
        parser.feed(response.get_data(as_text=True))
        assert parser.form_mode == mode
        assert any(src.endswith("/static/js/auth-form.js") for src in parser.scripts)
        for name in fields:
            assert "required" in parser.inputs[name]
            assert parser.inputs[name]["id"] in parser.labels
        assert all(toggle["type"] == "button" for toggle in parser.toggles)
        labels = [toggle.get("aria-label") for toggle in parser.toggles]
        assert len(labels) == len(set(labels))
        assert "Show password" in labels
        if mode == "register":
            assert "Show confirmation password" in labels


def test_account_submit_controls_cannot_be_autofilled_as_inputs(client):
    from html.parser import HTMLParser
    class Inputs(HTMLParser):
        def __init__(self):
            super().__init__()
            self.input_submit=[]
            self.buttons=[]
        def handle_starttag(self, tag, attrs):
            a=dict(attrs)
            if tag=="input" and a.get("type")=="submit":
                self.input_submit.append(a)
            if tag=="button" and a.get("type")=="submit":
                self.buttons.append(a)
    for path in ("/login","/register","/forgot-password","/reset-password"):
        parser=Inputs()
        response=client.get(path)
        assert response.status_code==200
        parser.feed(response.get_data(as_text=True))
        assert not parser.input_submit,path
        assert len(parser.buttons)==1,path
        assert "name" not in parser.buttons[0] and "value" not in parser.buttons[0]
