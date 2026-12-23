from app import create_app
from app.models import (
    Ingredient, IngredientAlias, IngredientAllergen,
    IngredientReference, RiskClassification
)

app = create_app()

with app.app_context():
    ingredients = Ingredient.query.all()
    total = len(ingredients)

    checks = {
        "Missing description": lambda x: not x.description or not x.description.strip(),
        "Missing food purpose": lambda x: not x.food_purpose or not x.food_purpose.strip(),
        "Missing health concerns": lambda x: not x.health_concerns or not x.health_concerns.strip(),
        "Missing regulatory information": lambda x: not x.regulatory_information or not x.regulatory_information.strip(),
        "Missing risk classification": lambda x: x.risk_id is None,
        "Missing category": lambda x: x.category_id is None,
        "No allergen mappings": lambda x: len(x.allergen_links) == 0,
        "No references": lambda x: len(x.reference_links) == 0,
    }

    print("\n========== INGREDIENT DATABASE AUDIT ==========")
    print("Total ingredients:", total)

    for label, check in checks.items():
        count = sum(1 for ingredient in ingredients if check(ingredient))
        print(f"{label}: {count} / {total}")

    print("\n========== DATA STATUS ==========")
    for status, count in (
        Ingredient.query.with_entities(
            Ingredient.data_status,
            __import__("sqlalchemy").func.count(Ingredient.ingredient_id)
        ).group_by(Ingredient.data_status).all()
    ):
        print(status, ":", count)

    print("\n========== OTHER TABLE COUNTS ==========")
    print("Aliases:", IngredientAlias.query.count())
    print("Allergen mappings:", IngredientAllergen.query.count())
    print("Ingredient references:", IngredientReference.query.count())
    print("Risk classifications:", RiskClassification.query.count())

    print("\n========== FIRST 20 INCOMPLETE INGREDIENTS ==========")
    for ingredient in ingredients:
        if (
            not ingredient.description
            or not ingredient.food_purpose
            or ingredient.risk_id is None
            or not ingredient.reference_links
        ):
            print(
                ingredient.ingredient_id,
                "|", ingredient.ingredient_name,
                "| category:", ingredient.category.category_name if ingredient.category else "MISSING",
                "| risk:", ingredient.risk_classification.classification_name if ingredient.risk_classification else "MISSING",
                "| references:", len(ingredient.reference_links)
            )
