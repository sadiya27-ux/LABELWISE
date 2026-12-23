from app import create_app
from app.models import Ingredient

app = create_app()

terms = [
    "barley", "malted", "reduced iron", "thiamin",
    "pyrophosphate", "honey", "cornmeal", "corn meal",
    "natural flavor", "enriched flour", "leavening"
]

with app.app_context():
    for term in terms:
        print("\n---", term, "---")
        matches = Ingredient.query.filter(
            Ingredient.ingredient_name.ilike(f"%{term}%")
        ).all()

        if not matches:
            print("No similar records")
        else:
            for item in matches:
                print(item.ingredient_id, "|", item.ingredient_name)
