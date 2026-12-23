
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
    "Oils and Fats": "Oils and fats used in food products.",
    "Proteins & Meats": "Protein sources and meat ingredients.",
    "Spices & Seasonings": "Spices, herbs and seasoning ingredients.",
    "Staples (Grains/Dals)": "Staple grains, cereals and pulses.",
    "Sweetener": "Sugar and other sweetening ingredients."
}

CATEGORY_MAP = {
    "Oils & Fats": "Oils and Fats",
    "Sweeteners": "Sweetener"
}


def import_ifid_dataset():

    imported = 0
    skipped = 0

    try:
        df = pd.read_csv(CSV_PATH)

        required_columns = {
            "ingredient_name",
            "category",
            "keywords"
        }

        missing_columns = required_columns - set(df.columns)

        if missing_columns:
            raise ValueError(
                f"Missing CSV columns: {', '.join(sorted(missing_columns))}"
            )

        existing_categories = {
            category.category_name: category
            for category in IngredientCategory.query.all()
        }

        # Create missing database categories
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

        # Load existing ingredient names for duplicate checking
        existing_names = {
            ingredient.ingredient_name.strip().casefold()
            for ingredient in Ingredient.query.all()
        }

        for _, row in df.iterrows():

            ingredient_name = (
                str(row["ingredient_name"]).strip()
                if pd.notna(row["ingredient_name"])
                else ""
            )

            dataset_category = (
                str(row["category"]).strip()
                if pd.notna(row["category"])
                else ""
            )

            keywords = (
                str(row["keywords"]).strip()
                if pd.notna(row["keywords"])
                else ""
            )

            # Skip empty records
            if not ingredient_name or not dataset_category:
                skipped += 1
                continue

            # Map dataset category to database category
            database_category = CATEGORY_MAP.get(
                dataset_category,
                dataset_category
            )

            category = existing_categories.get(database_category)

            # Skip records with missing categories
            if category is None:
                print("Category missing:", database_category)
                skipped += 1
                continue

            # Avoid existing and CSV-internal duplicates
            normalized_name = ingredient_name.casefold()

            if normalized_name in existing_names:
                skipped += 1
                continue

            ingredient = Ingredient(
                ingredient_name=ingredient_name,
                category_id=category.category_id,
                description="Imported from the IFID ingredient encyclopedia.",
                food_purpose=keywords,
                data_status="starter"
            )

            db.session.add(ingredient)

            existing_names.add(normalized_name)
            imported += 1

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


if __name__ == "__main__":

    with app.app_context():
        import_ifid_dataset()
