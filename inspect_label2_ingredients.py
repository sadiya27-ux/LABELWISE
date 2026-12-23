from app import create_app
from app.models import Ingredient

app = create_app()

targets = [
    "Malted Barley Flour",
    "Reduced Iron",
    "Thiamin Mononitrate",
    "Sodium Acid Pyrophosphate",
    "Honey Powder",
    "Degermed Yellow Cornmeal",
    "Natural Flavor",
    "Enriched Unbleached Flour",
    "Leavening"
]

with app.app_context():
    for name in targets:
        item = Ingredient.query.filter(
            Ingredient.ingredient_name.ilike(name)
        ).first()

        print("\n" + "=" * 65)
        print("SEARCH:", name)

        if not item:
            print("NOT FOUND")
            continue

        print("ID:", item.ingredient_id)
        print("Name:", item.ingredient_name)
        print("Description:", item.description)
        print("Food purpose:", item.food_purpose)
        print("Health concerns:", item.health_concerns)
        print("Regulatory information:", item.regulatory_information)
        print("Risk ID:", item.risk_id)
        print("Category:", item.category.category_name if item.category else "MISSING")
        print("Allergen mappings:", len(item.allergen_links))
        print("References:", len(item.reference_links))
