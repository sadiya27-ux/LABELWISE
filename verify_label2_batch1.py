from app import create_app
from app.models import Ingredient

app = create_app()

names = [
    "Malted Barley Flour",
    "Reduced Iron",
    "Thiamin Mononitrate",
    "Sodium Acid Pyrophosphate",
    "Honey Powder",
    "Degermed Yellow Cornmeal",
    "Natural Flavor",
    "Enriched Unbleached Flour"
]

with app.app_context():
    for name in names:
        item = Ingredient.query.filter_by(ingredient_name=name).first()

        print(f"\n{'=' * 55}")
        print(item.ingredient_id, "|", item.ingredient_name)
        print("Category:", item.category.category_name if item.category else None)
        print("Risk ID:", item.risk_id)
        print("Data status:", item.data_status)
        print("Description:", item.description)
        print("Health concerns:", item.health_concerns)
        print("Regulatory information:", item.regulatory_information)
        print("Allergens:", [
            link.allergen.allergen_name for link in item.allergen_links
        ])
        print("References:", [
            (link.reference.title, link.reference_purpose)
            for link in item.reference_links
        ])
