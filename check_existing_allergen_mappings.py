from app import create_app
from app.models import Ingredient

app = create_app()

ids = [579, 258, 110, 568, 133]

with app.app_context():
    for ingredient_id in ids:
        item = Ingredient.query.get(ingredient_id)
        print("\n", item.ingredient_name)

        if item.allergen_links:
            for link in item.allergen_links:
                print(
                    "  ",
                    link.allergen.allergen_name,
                    "|",
                    link.relationship_type
                )
        else:
            print("  No allergen mappings")
