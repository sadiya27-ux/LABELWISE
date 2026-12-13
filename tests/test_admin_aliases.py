
from app.extensions import db
from app.models import Ingredient, IngredientAlias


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


def test_admin_can_add_alias(login_admin):
    ingredient = create_test_ingredient("Citric Acid")

    response = login_admin.post(
        "/admin/aliases/add",
        data={
            "alias_name": "Sour Salt",
            "ingredient_id": str(ingredient.ingredient_id),
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    alias = IngredientAlias.query.filter_by(
        alias_name="Sour Salt"
    ).first()

    assert alias is not None
    assert alias.ingredient_id == ingredient.ingredient_id


def test_duplicate_alias_is_rejected(login_admin):
    ingredient = create_test_ingredient("Citric Acid")

    db.session.add(
        IngredientAlias(
            alias_name="Sour Salt",
            ingredient_id=ingredient.ingredient_id,
        )
    )
    db.session.commit()

    response = login_admin.post(
        "/admin/aliases/add",
        data={
            "alias_name": "sour salt",
            "ingredient_id": str(ingredient.ingredient_id),
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    assert IngredientAlias.query.filter(
        db.func.lower(IngredientAlias.alias_name) == "sour salt"
    ).count() == 1


def test_admin_can_edit_alias(login_admin):
    ingredient = create_test_ingredient("Citric Acid")

    alias = IngredientAlias(
        alias_name="Old Alias",
        ingredient_id=ingredient.ingredient_id,
    )

    db.session.add(alias)
    db.session.commit()

    response = login_admin.post(
        f"/admin/aliases/edit/{alias.alias_id}",
        data={
            "alias_name": "Updated Alias",
            "ingredient_id": str(ingredient.ingredient_id),
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    updated_alias = db.session.get(
        IngredientAlias, alias.alias_id
    )

    assert updated_alias.alias_name == "Updated Alias"


def test_admin_can_delete_alias(login_admin):
    ingredient = create_test_ingredient("Citric Acid")

    alias = IngredientAlias(
        alias_name="Temporary Alias",
        ingredient_id=ingredient.ingredient_id,
    )

    db.session.add(alias)
    db.session.commit()

    alias_id = alias.alias_id

    response = login_admin.post(
        f"/admin/aliases/delete/{alias_id}",
        follow_redirects=True,
    )

    assert response.status_code == 200

    assert db.session.get(IngredientAlias, alias_id) is None


def test_alias_rejects_invalid_ingredient(login_admin):
    response = login_admin.post(
        "/admin/aliases/add",
        data={
            "alias_name": "Invalid Alias",
            "ingredient_id": "999999",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    assert IngredientAlias.query.filter_by(
        alias_name="Invalid Alias"
    ).first() is None
