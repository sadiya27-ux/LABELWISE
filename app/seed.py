from app import create_app
from app.extensions import db

from app.models import (
    IngredientCategory,
    Ingredient,
    IngredientAlias,
    Allergen,
    IngredientAllergen,
    RiskClassification,
    Reference,
    IngredientReference
)


app = create_app()


def seed_database():

    with app.app_context():

        # Create database tables
        db.create_all()

        print("Creating initial database records...")

       
        # --------------------------------
        # 1. INGREDIENT CATEGORIES
        # --------------------------------

        categories = [
            ("Flour and Starch", "Flour-based ingredients."),
            ("Dairy", "Milk-based food ingredients."),
            ("Nuts and Seeds", "Nut and seed ingredients."),
            ("Emulsifier", "Ingredients used to help mix components."),
            ("Antioxidant", "Ingredients used to limit oxidation."),
            ("Gelling Agent", "Ingredients used to form gels."),
            ("Sweetener", "Ingredients used to provide sweetness."),
            ("Seasoning", "Ingredients used to provide flavour."),
            ("Oils and Fats", "Edible oils and fats used in food products.")
        ]

        for name, description in categories:

            if not IngredientCategory.query.filter_by(
                category_name=name
            ).first():

                db.session.add(
                    IngredientCategory(
                        category_name=name,
                        description=description
                    )
                )

        # --------------------------------
        # 2. RISK CLASSIFICATIONS
        # --------------------------------

        classifications = [
            (
                "Low concern",
                "Lower concern based on the available evidence.",
                "Requires appropriate context and permitted-use information."
            ),
            (
                "Moderate concern",
                "Additional attention may be required.",
                "Consider exposure, frequency and individual sensitivities."
            ),
            (
                "High concern",
                "Documented safety concerns under particular conditions.",
                "Requires reliable evidence and a clearly documented basis."
            ),
            (
                "Insufficient information",
                "Available information is insufficient for a reliable assessment.",
                "Do not assume the ingredient is safe or harmful."
            )
        ]

        for name, description, criteria in classifications:

            if not RiskClassification.query.filter_by(
                classification_name=name
            ).first():

                db.session.add(
                    RiskClassification(
                        classification_name=name,
                        description=description,
                        classification_criteria=criteria
                    )
                )

        # --------------------------------
        # 3. ALLERGENS
        # --------------------------------

        allergens = [
            ("Milk", "Milk and milk-derived ingredients."),
            ("Egg", "Egg and egg-derived ingredients."),
            ("Fish", "Fish-derived ingredients."),
            ("Crustacean shellfish", "Crustacean-derived ingredients."),
            ("Tree nuts", "Ingredients derived from tree nuts."),
            ("Peanut", "Peanut and peanut-derived ingredients."),
            ("Wheat", "Wheat and wheat-derived ingredients."),
            ("Soy", "Soybean and soy-derived ingredients."),
            ("Sesame", "Sesame and sesame-derived ingredients."),
            (
                "Gluten-containing cereals",
                "Cereals containing gluten, where relevant."
            )
        ]

        for name, description in allergens:

            if not Allergen.query.filter_by(
                allergen_name=name
            ).first():

                db.session.add(
                    Allergen(
                        allergen_name=name,
                        description=description
                    )
                )

        # --------------------------------
        # 4. REFERENCES
        # --------------------------------

        references = [
            {
                "source_name": "FSSAI",
                "title": "Food Products Standards and Food Additives Compendium",
                "source_url": (
                    "https://fssai.gov.in/food-law/regulations/"
                    "compendium/food-products-standards"
                ),
                "jurisdiction": "India"
            },
            {
                "source_name": "EFSA",
                "title": "Food Additives",
                "source_url": (
                    "https://www.efsa.europa.eu/en/topics/"
                    "topic/food-additives"
                ),
                "jurisdiction": "European Union"
            },
            {
                "source_name": "FDA",
                "title": "Food Allergies",
                "source_url": (
                    "https://www.fda.gov/food/nutrition-food-labeling-"
                    "and-critical-foods/food-allergies"
                ),
                "jurisdiction": "United States"
            }
        ]

        for item in references:

            if not Reference.query.filter_by(
                source_url=item["source_url"]
            ).first():

                db.session.add(
                    Reference(**item)
                )

        db.session.flush()

        # --------------------------------
        # 5. INGREDIENT DATA
        # --------------------------------

        ingredient_data = [
            {
                "name": "Wheat flour",
                "category": "Flour and Starch",
                "description": "Flour obtained from wheat grains.",
                "purpose": "Used as a base ingredient in bakery and cereal products.",
                "aliases": ["wheat flour"],
                "allergens": ["Wheat", "Gluten-containing cereals"]
            },
            {
                "name": "Milk solids",
                "category": "Dairy",
                "description": "Solid components obtained from milk.",
                "purpose": "Used to provide milk-derived components in food products.",
                "aliases": ["milk solids"],
                "allergens": ["Milk"]
            },
            {
                "name": "Peanut",
                "category": "Nuts and Seeds",
                "description": "An edible legume commonly used in food products.",
                "purpose": "Used as an ingredient for flavour and texture.",
                "aliases": ["groundnut", "peanuts"],
                "allergens": ["Peanut"]
            },
            {
                "name": "Soy lecithin",
                "category": "Emulsifier",
                "code": "E322",
                "description": "A lecithin ingredient derived from soy.",
                "purpose": "Used as an emulsifier to help mix ingredients.",
                "aliases": ["lecithin (soy)", "soy lecithin"],
                "allergens": ["Soy"]
            },
            {
                "name": "Ascorbic acid",
                "category": "Antioxidant",
                "code": "E300",
                "description": "Also known as vitamin C.",
                "purpose": "Used as an antioxidant in food applications.",
                "aliases": ["vitamin c", "E300"],
                "allergens": []
            },
            {
                "name": "Pectin",
                "category": "Gelling Agent",
                "code": "E440",
                "description": "A naturally occurring plant-derived substance.",
                "purpose": "Used for gelling and thickening in suitable food products.",
                "aliases": ["E440"],
                "allergens": []
            },
            {
                "name": "Sugar",
                "category": "Sweetener",
                "description": "A sweet-tasting carbohydrate ingredient.",
                "purpose": "Used to provide sweetness.",
                "aliases": ["sucrose", "table sugar"],
                "allergens": []
            },
            {
                "name": "Salt",
                "category": "Seasoning",
                "description": "Commonly known as sodium chloride.",
                "purpose": "Used for flavour and seasoning.",
                "aliases": ["sodium chloride", "table salt"],
                "allergens": []
            },
            {
                "name": "Vegetable oil",
                "category": "Oils and Fats",
                "description": "Oil derived from plant sources and used in food products.",
                "purpose": "Used for cooking, texture and food preparation.",
                "aliases": ["vegetable oil"],
                "allergens": []
            }
        ]

        for item in ingredient_data:

            existing = Ingredient.query.filter_by(
                ingredient_name=item["name"]
            ).first()

            if existing:
                continue

            category = IngredientCategory.query.filter_by(
                category_name=item["category"]
            ).first()

            ingredient = Ingredient(
                ingredient_name=item["name"],
                additive_code=item.get("code"),
                category_id=category.category_id,
                description=item["description"],
                food_purpose=item["purpose"],
                health_concerns=(
                    "No ingredient-specific risk conclusion "
                    "is assigned by this starter dataset."
                ),
                regulatory_information=(
                    "Check the applicable food category and "
                    "current regulatory provisions before "
                    "making a regulatory determination."
                ),
                risk_id=None,
                data_status="curated"
            )

            db.session.add(ingredient)

            db.session.flush()

            # Add aliases
            for alias in item["aliases"]:

                if not IngredientAlias.query.filter_by(
                    alias_name=alias
                ).first():

                    db.session.add(
                        IngredientAlias(
                            ingredient_id=ingredient.ingredient_id,
                            alias_name=alias
                        )
                    )

            # Add allergen relationships
            for allergen_name in item["allergens"]:

                allergen = Allergen.query.filter_by(
                    allergen_name=allergen_name
                ).first()

                if allergen:

                    db.session.add(
                        IngredientAllergen(
                            ingredient_id=ingredient.ingredient_id,
                            allergen_id=allergen.allergen_id,
                            relationship_type="direct"
                        )
                    )

            # Add supporting references
            reference_urls = [
                "https://fssai.gov.in/food-law/regulations/compendium/food-products-standards"
            ]

            if item["name"] in [
                "Ascorbic acid",
                "Pectin",
                "Soy lecithin"
            ]:
                reference_urls.append(
                    "https://www.efsa.europa.eu/en/topics/topic/food-additives"
                )

            if item["allergens"]:
                reference_urls.append(
                    "https://www.fda.gov/food/nutrition-food-labeling-and-critical-foods/food-allergies"
                )

            for url in reference_urls:

                reference = Reference.query.filter_by(
                    source_url=url
                ).first()

                if reference:

                    db.session.add(
                        IngredientReference(
                            ingredient_id=ingredient.ingredient_id,
                            reference_id=reference.reference_id
                        )
                    )

        # Save everything
        db.session.commit()

        print("Database created successfully!")
        print("Initial ingredient dataset inserted.")


if __name__ == "__main__":
    seed_database()