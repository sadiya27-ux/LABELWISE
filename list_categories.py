from app import create_app
from app.models import IngredientCategory

app = create_app()

with app.app_context():
    for category in IngredientCategory.query.order_by(
        IngredientCategory.category_id
    ).all():
        print(category.category_id, "|", category.category_name)
