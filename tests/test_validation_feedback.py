import pytest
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
