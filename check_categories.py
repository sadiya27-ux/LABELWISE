
from app import create_app
from app.models import IngredientCategory

app = create_app()

with app.app_context():

    categories = IngredientCategory.query.order_by(
        IngredientCategory.category_name
    ).all()

    print("EXISTING DATABASE CATEGORIES:\n")

    for category in categories:
        print(
            category.category_id,
            "-",
            category.category_name
        )
