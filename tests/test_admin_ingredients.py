
from app.extensions import db
from app.models import (
    Ingredient,
    AnalysisHistory,
    AnalysisDetail,
)


def create_ingredient(name):
    ingredient = Ingredient(
        ingredient_name=name,
        description="Test ingredient",
        food_purpose="Test purpose",
        data_status="starter",
    )
    db.session.add(ingredient)
    db.session.commit()
    return ingredient


def test_admin_can_add_ingredient(login_admin):
    response = login_admin.post(
        "/admin/ingredients/add",
        data={
            "ingredient_name": "Test Citric Acid",
            "additive_code": "E330",
            "description": "Acidity regulator",
            "food_purpose": "Food preservation",
            "health_concerns": "None specified",
            "regulatory_information": "Test information",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert Ingredient.query.filter_by(
        ingredient_name="Test Citric Acid"
    ).first() is not None


def test_duplicate_ingredient_is_rejected(login_admin):
    create_ingredient("Citric Acid")

    response = login_admin.post(
        "/admin/ingredients/add",
        data={"ingredient_name": "citric acid"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert Ingredient.query.filter_by(
        ingredient_name="Citric Acid"
    ).count() == 1


def test_admin_can_edit_ingredient(login_admin):
    ingredient = create_ingredient("Old Ingredient")

    response = login_admin.post(
        f"/admin/ingredients/edit/{ingredient.ingredient_id}",
        data={
            "ingredient_name": "Updated Ingredient",
            "description": "Updated description",
            "food_purpose": "Updated purpose",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    updated = db.session.get(
        Ingredient, ingredient.ingredient_id
    )

    assert updated.ingredient_name == "Updated Ingredient"
    assert updated.description == "Updated description"


def test_admin_can_delete_unused_ingredient(login_admin):
    ingredient = create_ingredient("Unused Ingredient")
    ingredient_id = ingredient.ingredient_id

    response = login_admin.post(
        f"/admin/ingredients/delete/{ingredient_id}",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert db.session.get(Ingredient, ingredient_id) is None


def test_admin_cannot_delete_ingredient_used_in_history(
    login_admin,
    normal_user,
):
    ingredient = create_ingredient("Historical Ingredient")

    analysis = AnalysisHistory(
        user_id=normal_user,
        input_method="manual",
        original_input="Historical Ingredient",
    )

    db.session.add(analysis)
    db.session.flush()

    detail = AnalysisDetail(
        analysis_id=analysis.analysis_id,
        ingredient_id=ingredient.ingredient_id,
        entered_name="Historical Ingredient",
    )

    db.session.add(detail)
    db.session.commit()

    ingredient_id = ingredient.ingredient_id

    response = login_admin.post(
        f"/admin/ingredients/delete/{ingredient_id}",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert db.session.get(Ingredient, ingredient_id) is not None

    assert AnalysisDetail.query.filter_by(
        ingredient_id=ingredient_id
    ).count() == 1
