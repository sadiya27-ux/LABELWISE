
import pandas as pd

from app import create_app
from app.extensions import db
from app.models import Ingredient, IngredientCategory

app = create_app()

CSV_PATH = "datasets/ifid_ingredients.csv"

CATEGORY_DESCRIPTIONS = {
    "Additives & Functional": "Food additives and functional ingredients.",
    "Dairy & Alternatives": "Dairy products and dairy alternatives.",
    "Fruits, Veg & Botanicals": "Fruits, vegetables and botanical ingredients.",
    "Spices & Seasonings": "Spices, herbs and seasoning ingredients.",
    "Staples (Grains/Dals)": "Staple grains, cereals and pulses.",
    "Proteins & Meats": "Protein sources and meat ingredients."
}

CATEGORY_MAP = {
    "Oils & Fats": "Oils and Fats",
    "Sweeteners": "Sweetener"
}

with app.app_context():

    df = pd.read_csv(CSV_PATH)

    existing_categories = {
        category.category_name: category
        for category in IngredientCategory.query.all()
    }

    # Create missing categories
    for category_name, description in CATEGORY_DESCRIPTIONS.items():

        if category_name not in existing_categories:

            category = IngredientCategory(
                category_name=category_name,
                description=description
            )

            db.session.add(category)

    db.session.flush()

    # Refresh category lookup
    existing_categories = {
        category.category_name: category
        for category in IngredientCategory.query.all()
    }

    imported = 0
    skipped = 0

    for _, row in df.iterrows():

        ingredient_name = str(row["ingredient_name"]).strip()
        dataset_category = str(row["category"]).strip()

        # Map dataset category to database category
        database_category = CATEGORY_MAP.get(
            dataset_category,
            dataset_category
        )

        category = existing_categories.get(database_category)

        if category is None:
            print("Category missing:", database_category)
            skipped += 1
            

        # Avoid duplicate ingredient names
        existing_ingredient = Ingredient.query.filter(
            db.func.lower(Ingredient.ingredient_name)
            == ingredient_name.lower()
        ).first()

        if existing_ingredient:
            skipped += 1
            continue

        ingredient = Ingredient(
        ingredient_name=ingredient_name,
        category_id=category.category_id,
        description="Imported from the IFID ingredient encyclopedia.",
        food_purpose=str(row["keywords"]),
        data_status="starter"
        )
        

        db.session.add(ingredient)
        imported += 1

    try:
        db.session.commit()

        print("\nIFID IMPORT COMPLETED")
        print("New ingredients imported:", imported)
        print("Records skipped:", skipped)

        print(
            "Total ingredients in database:",
            Ingredient.query.count()
        )

        print(
            "Total categories in database:",
            IngredientCategory.query.count()
        )

    except Exception:
        db.session.rollback()
        raise
