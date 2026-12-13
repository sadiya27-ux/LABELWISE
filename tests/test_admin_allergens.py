
from app.extensions import db
from app.models import Allergen, Ingredient, IngredientAllergen


def create_test_allergen(name):
    allergen = Allergen(
        allergen_name=name,
        description="Test allergen description",
    )

    db.session.add(allergen)
    db.session.commit()

    return allergen


def create_test_ingredient(name):
    ingredient = Ingredient(
        ingredient_name=name,
        description="Test ingredient",
        food_purpose="Testing",
        data_status="starter",
    )

    db.session.add(ingredient)
    db.session.commit()

    return ingredient


def test_admin_can_add_allergen(login_admin):
    response = login_admin.post(
        "/admin/allergens/add",
        data={
            "allergen_name": "Peanuts",
            "description": "Peanut-related allergen",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    allergen = Allergen.query.filter_by(
        allergen_name="Peanuts"
    ).first()

    assert allergen is not None
    assert allergen.description == "Peanut-related allergen"


def test_duplicate_allergen_is_rejected(login_admin):
    create_test_allergen("Milk")

    response = login_admin.post(
        "/admin/allergens/add",
        data={
            "allergen_name": "milk",
            "description": "Duplicate allergen",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    assert Allergen.query.filter(
        db.func.lower(Allergen.allergen_name) == "milk"
    ).count() == 1


def test_blank_allergen_name_is_rejected(login_admin):
    response = login_admin.post(
        "/admin/allergens/add",
        data={
            "allergen_name": "   ",
            "description": "Missing name",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert Allergen.query.count() == 0


def test_admin_can_edit_allergen(login_admin):
    allergen = create_test_allergen("Old Allergen")
    allergen_id = allergen.allergen_id

    response = login_admin.post(
        f"/admin/allergens/edit/{allergen_id}",
        data={
            "allergen_name": "Updated Allergen",
            "description": "Updated description",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    updated = db.session.get(Allergen, allergen_id)

    assert updated.allergen_name == "Updated Allergen"
    assert updated.description == "Updated description"


def test_duplicate_allergen_edit_is_rejected(login_admin):
    create_test_allergen("Milk")
    second = create_test_allergen("Egg")

    response = login_admin.post(
        f"/admin/allergens/edit/{second.allergen_id}",
        data={
            "allergen_name": "milk",
            "description": "Duplicate edit",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    unchanged = db.session.get(
        Allergen, second.allergen_id
    )

    assert unchanged.allergen_name == "Egg"


def test_admin_can_delete_allergen(login_admin):
    allergen = create_test_allergen("Temporary Allergen")
    allergen_id = allergen.allergen_id

    response = login_admin.post(
        f"/admin/allergens/delete/{allergen_id}",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert db.session.get(Allergen, allergen_id) is None


def test_deleting_allergen_deletes_ingredient_links(login_admin):
    allergen = create_test_allergen("Soy")
    ingredient = create_test_ingredient("Soy Lecithin")

    mapping = IngredientAllergen(
        allergen_id=allergen.allergen_id,
        ingredient_id=ingredient.ingredient_id,
    )

    db.session.add(mapping)
    db.session.commit()

    allergen_id = allergen.allergen_id

    response = login_admin.post(
        f"/admin/allergens/delete/{allergen_id}",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert db.session.get(Allergen, allergen_id) is None

    assert IngredientAllergen.query.filter_by(
        allergen_id=allergen_id
    ).count() == 0
