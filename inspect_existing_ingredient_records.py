from app import create_app
from app.models import Ingredient

app = create_app()

ids = [579, 258, 110, 568, 133]

with app.app_context():
    for ingredient_id in ids:
        item = Ingredient.query.get(ingredient_id)

        if not item:
            continue

        print("\n" + "=" * 60)
        print("ID:", item.ingredient_id)
        print("NAME:", item.ingredient_name)
        print("CATEGORY:", item.category.category_name if item.category else None)
        print("DESCRIPTION:", item.description)
        print("FOOD PURPOSE:", item.food_purpose)
        print("HEALTH CONCERNS:", item.health_concerns)
        print("REGULATORY:", item.regulatory_information)
        print("RISK ID:", item.risk_id)
        print("ALIASES:", [a.alias_name for a in item.aliases])
        print("REFERENCES:", [
            (r.reference.source_name, r.reference.title, r.reference_purpose)
            for r in item.reference_links
        ])
