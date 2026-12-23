
from app import create_app
from app.models import (
    Ingredient,
    Allergen,
    RiskClassification
)

app = create_app()

with app.app_context():

    print("\nDATABASE CONTENTS")
    print("=" * 45)

    print("\nTOTAL INGREDIENTS:",
          Ingredient.query.count())

    print("TOTAL ALLERGENS:",
          Allergen.query.count())

    print("TOTAL RISK CLASSIFICATIONS:",
          RiskClassification.query.count())

    print("\nINGREDIENT DETAILS")
    print("=" * 45)

    ingredients = Ingredient.query.all()

    for ingredient in ingredients:

        print("\nIngredient:", ingredient.ingredient_name)

        if ingredient.risk_id:
            print("Risk ID:", ingredient.risk_id)
        else:
            print("Risk: Not assigned")

        print("Allergens:")

        for link in ingredient.allergen_links:
            print("-", link.allergen.allergen_name)

        if not ingredient.allergen_links:
            print("- None recorded")
