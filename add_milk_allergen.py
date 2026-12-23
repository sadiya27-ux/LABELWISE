
from app import create_app
from app.extensions import db
from app.models import Ingredient, Allergen, IngredientAllergen

app = create_app()

with app.app_context():

    milk = Ingredient.query.filter_by(
        ingredient_name="Milk"
    ).first()

    milk_allergen = Allergen.query.filter_by(
        allergen_name="Milk"
    ).first()

    if milk is None or milk_allergen is None:
        print("Milk ingredient or allergen not found.")

    else:

        existing = IngredientAllergen.query.filter_by(
            ingredient_id=milk.ingredient_id,
            allergen_id=milk_allergen.allergen_id
        ).first()

        if existing:
            print("Milk allergen relationship already exists.")

        else:
            relationship = IngredientAllergen(
                ingredient_id=milk.ingredient_id,
                allergen_id=milk_allergen.allergen_id,
                relationship_type="direct"
            )

            db.session.add(relationship)
            db.session.commit()

            print("Milk allergen relationship added successfully!")
