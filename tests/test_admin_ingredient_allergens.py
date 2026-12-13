from app.extensions import db
from app.models import Ingredient, Allergen, IngredientAllergen


def create_ingredient(name):
    ingredient = Ingredient(
        ingredient_name=name,
        description="Test ingredient",
        food_purpose="Testing",
        data_status="starter",
    )
    db.session.add(ingredient)
    db.session.commit()
    return ingredient


def create_allergen(name):
    allergen = Allergen(
        allergen_name=name,
        description="Test allergen",
    )
    db.session.add(allergen)
    db.session.commit()
    return allergen


def test_admin_can_add_direct_mapping(login_admin):
    ingredient = create_ingredient("Test Ingredient")
    allergen = create_allergen("Test Allergen")

    response = login_admin.post(
        "/admin/ingredient-allergens/add",
        data={
            "ingredient_id": str(ingredient.ingredient_id),
            "allergen_id": str(allergen.allergen_id),
            "relationship_type": "direct",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    mapping = IngredientAllergen.query.filter_by(
        ingredient_id=ingredient.ingredient_id,
        allergen_id=allergen.allergen_id,
    ).first()

    assert mapping is not None
    assert mapping.relationship_type == "direct"


def test_admin_can_add_cross_mapping(login_admin):
    ingredient = create_ingredient("Cross Test Ingredient")
    allergen = create_allergen("Cross Test Allergen")

    response = login_admin.post(
        "/admin/ingredient-allergens/add",
        data={
            "ingredient_id": str(ingredient.ingredient_id),
            "allergen_id": str(allergen.allergen_id),
            "relationship_type": "cross",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    mapping = IngredientAllergen.query.filter_by(
        ingredient_id=ingredient.ingredient_id,
        allergen_id=allergen.allergen_id,
    ).first()

    assert mapping is not None
    assert mapping.relationship_type == "cross"


def test_duplicate_mapping_is_rejected(login_admin):
    ingredient = create_ingredient("Duplicate Test Ingredient")
    allergen = create_allergen("Duplicate Test Allergen")

    db.session.add(
        IngredientAllergen(
            ingredient_id=ingredient.ingredient_id,
            allergen_id=allergen.allergen_id,
            relationship_type="direct",
        )
    )
    db.session.commit()

    response = login_admin.post(
        "/admin/ingredient-allergens/add",
        data={
            "ingredient_id": str(ingredient.ingredient_id),
            "allergen_id": str(allergen.allergen_id),
            "relationship_type": "cross",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    assert IngredientAllergen.query.filter_by(
        ingredient_id=ingredient.ingredient_id,
        allergen_id=allergen.allergen_id,
    ).count() == 1


def test_invalid_relationship_type_is_rejected(login_admin):
    ingredient = create_ingredient("Invalid Type Ingredient")
    allergen = create_allergen("Invalid Type Allergen")

    response = login_admin.post(
        "/admin/ingredient-allergens/add",
        data={
            "ingredient_id": str(ingredient.ingredient_id),
            "allergen_id": str(allergen.allergen_id),
            "relationship_type": "invalid",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    assert IngredientAllergen.query.filter_by(
        ingredient_id=ingredient.ingredient_id,
        allergen_id=allergen.allergen_id,
    ).first() is None


def test_missing_selection_is_rejected(login_admin):
    response = login_admin.post(
        "/admin/ingredient-allergens/add",
        data={
            "ingredient_id": "",
            "allergen_id": "",
            "relationship_type": "direct",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert IngredientAllergen.query.count() == 0


def test_nonexistent_ingredient_is_rejected(login_admin):
    allergen = create_allergen("Existing Allergen")

    response = login_admin.post(
        "/admin/ingredient-allergens/add",
        data={
            "ingredient_id": "999999",
            "allergen_id": str(allergen.allergen_id),
            "relationship_type": "direct",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert IngredientAllergen.query.count() == 0


def test_admin_can_delete_mapping(login_admin):
    ingredient = create_ingredient("Delete Test Ingredient")
    allergen = create_allergen("Delete Test Allergen")

    mapping = IngredientAllergen(
        ingredient_id=ingredient.ingredient_id,
        allergen_id=allergen.allergen_id,
        relationship_type="direct",
    )

    db.session.add(mapping)
    db.session.commit()

    mapping_id = mapping.id

    response = login_admin.post(
        f"/admin/ingredient-allergens/delete/{mapping_id}",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert db.session.get(IngredientAllergen, mapping_id) is None


def test_admin_cannot_delete_nonexistent_mapping(login_admin):
    response = login_admin.post(
        "/admin/ingredient-allergens/delete/999999",
        follow_redirects=True,
    )

    assert response.status_code == 404
