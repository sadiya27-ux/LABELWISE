
from app import create_app
from app.models import IngredientCategory

app = create_app()

ifid_categories = [
    "Additives & Functional",
    "Dairy & Alternatives",
    "Fruits, Veg & Botanicals",
    "Spices & Seasonings",
    "Staples (Grains/Dals)",
    "Proteins & Meats"
]

with app.app_context():

    existing = {
        category.category_name.lower()
        for category in IngredientCategory.query.all()
    }

    print("CATEGORIES TO CREATE:\n")

    for name in ifid_categories:
        if name.lower() not in existing:
            print("-", name)
        else:
            print("-", name, "(already exists)")
