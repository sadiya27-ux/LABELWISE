from app.extensions import db
from app.models import Ingredient, IngredientAlias
from app.services.ingredient_analyzer import identify_ingredients


def add_ingredient(name, alias=None):
    ingredient = Ingredient(ingredient_name=name)
    db.session.add(ingredient)
    db.session.flush()

    if alias:
        db.session.add(
            IngredientAlias(
                ingredient_id=ingredient.ingredient_id,
                alias_name=alias
            )
        )

    db.session.commit()
    return ingredient


def test_exact_ingredient_match(app):
    with app.app_context():
        ingredient = add_ingredient("Sugar")

        results = identify_ingredients("Sugar")

        assert len(results) == 1
        assert results[0]["ingredient"].ingredient_id == ingredient.ingredient_id
        assert results[0]["identification_status"] == "identified"


def test_approved_alias_match(app):
    with app.app_context():
        ingredient = add_ingredient(
            "Citric Acid",
            "INS 330"
        )

        results = identify_ingredients("INS 330")

        assert len(results) == 1
        assert results[0]["ingredient"].ingredient_id == ingredient.ingredient_id


def test_unknown_ingredient_remains_unidentified(app):
    with app.app_context():
        results = identify_ingredients("Unknown Test Ingredient")

        assert len(results) == 1
        assert results[0]["ingredient"] is None
        assert results[0]["identification_status"] == "unidentified"
def test_ins_322_with_description_matches_approved_alias(app):
    with app.app_context():
        ingredient = add_ingredient(
            "Lecithin",
            "INS 322"
        )

        results = identify_ingredients("INS 322 - Lecithin")

        assert len(results) == 1
        assert results[0]["ingredient"].ingredient_id == ingredient.ingredient_id
        assert results[0]["identification_status"] == "identified"


def test_ins_330_with_description_matches_approved_alias(app):
    with app.app_context():
        ingredient = add_ingredient(
            "Citric Acid",
            "INS 330"
        )

        results = identify_ingredients("INS 330 - Citric Acid")

        assert len(results) == 1
        assert results[0]["ingredient"].ingredient_id == ingredient.ingredient_id
        assert results[0]["identification_status"] == "identified"

def test_ocr_noise_before_wheat_flour_is_cleaned(app):
     with app.app_context():
        ingredient = add_ingredient("Wheat flour")

        results = identify_ingredients("Gy Wheat Flour (Maida)")

        assert len(results) == 1
        assert results[0]["ingredient"].ingredient_id == ingredient.ingredient_id


def test_ocr_noise_inside_vegetable_oil_is_cleaned(app):
    with app.app_context():
        ingredient = add_ingredient("Vegetable oil")

        results = identify_ingredients("Edible Vegetable > aE Oil (Palm)")

        assert len(results) == 1
        assert results[0]["ingredient"].ingredient_id == ingredient.ingredient_id