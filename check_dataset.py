
import pandas as pd

from app import create_app
from app.models import Ingredient

app = create_app()

csv_path = "datasets/ifid_ingredients.csv"

df = pd.read_csv(csv_path)

with app.app_context():

    existing = {
        ingredient.ingredient_name.strip().lower()
        for ingredient in Ingredient.query.all()
    }

    csv_names = {
        name.strip().lower()
        for name in df["ingredient_name"]
    }

    already_present = csv_names & existing
    new_ingredients = csv_names - existing

    print("CSV INGREDIENTS:", len(csv_names))
    print("EXISTING DATABASE INGREDIENTS:", len(existing))

    print("\nALREADY IN DATABASE:", len(already_present))
    for name in sorted(already_present):
        print("-", name)

    print("\nNEW INGREDIENTS TO REVIEW:", len(new_ingredients))

    print("\nFIRST 30 NEW INGREDIENTS:")
    for name in sorted(new_ingredients)[:30]:
        print("-", name)
