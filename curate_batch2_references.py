
from app import create_app
from app.extensions import db
from app.models import Reference, Ingredient, IngredientReference

app = create_app()

# Official FSSAI sources
sources = {
    "fortification": {
        "source_name": "FSSAI",
        "title": "Food Safety and Standards (Fortification of Foods) Regulations, 2018 - Compendium Version III",
        "source_url": "https://www.fssai.gov.in/upload/uploadfiles/files/Compendium_Food_Fortification_Regulations_30_09_2021.pdf",
        "jurisdiction": "India"
    },
    "additives": {
        "source_name": "FSSAI",
        "title": "Food Safety and Standards (Food Additives) Regulations - Compendium Version XXVI",
        "source_url": "https://www.fssai.gov.in/upload/uploadfiles/files/Compendium_Food_Additives_Regulations_20_12_2022.pdf",
        "jurisdiction": "India"
    }
}

# Ingredient ID, expected name, reference key, purpose
links = [
    (180, "Niacin (Vitamin B3)", "fortification", "food_regulatory_reference"),
    (220, "Riboflavin (INS 101)", "fortification", "food_regulatory_reference"),
    (113, "Folic Acid", "fortification", "food_regulatory_reference"),
    (234, "Sodium Bicarbonate (Baking Soda)", "additives", "food_additive_regulatory_information"),
    (559, "Soy Oil", "existing_soy", "food_regulatory_reference")
]

with app.app_context():
    try:
        # Validate all ingredients before making changes
        for ingredient_id, expected_name, _, _ in links:
            ingredient = Ingredient.query.filter_by(
                ingredient_id=ingredient_id
            ).first()

            if not ingredient:
                raise ValueError(f"Ingredient ID {ingredient_id} not found.")

            if ingredient.ingredient_name != expected_name:
                raise ValueError(
                    f"Unexpected ingredient at ID {ingredient_id}: "
                    f"{ingredient.ingredient_name}"
                )

        # Reuse or create the two new reference records
        reference_ids = {}

        for key, data in sources.items():
            reference = Reference.query.filter_by(
                source_url=data["source_url"]
            ).first()

            if not reference:
                reference = Reference(**data)
                db.session.add(reference)
                db.session.flush()
                print("NEW REFERENCE:", reference.reference_id, data["title"])
            else:
                print("EXISTING REFERENCE:", reference.reference_id, data["title"])

            reference_ids[key] = reference.reference_id

        # Reuse existing FSSAI product standards reference for Soy Oil
        soy_reference = Reference.query.filter_by(reference_id=1).first()

        if not soy_reference:
            raise ValueError("Existing FSSAI reference ID 1 was not found.")

        reference_ids["existing_soy"] = soy_reference.reference_id

        # Insert missing ingredient-reference links
        inserted = 0
        skipped = 0

        for ingredient_id, ingredient_name, source_key, purpose in links:
            reference_id = reference_ids[source_key]

            existing = IngredientReference.query.filter_by(
                ingredient_id=ingredient_id,
                reference_id=reference_id,
                reference_purpose=purpose
            ).first()

            if existing:
                print("LINK EXISTS:", ingredient_name)
                skipped += 1
                continue

            link = IngredientReference(
                ingredient_id=ingredient_id,
                reference_id=reference_id,
                reference_purpose=purpose
            )

            db.session.add(link)
            inserted += 1
            print("LINK ADDED:", ingredient_name, "-> Reference", reference_id)

        db.session.commit()

        print("\nBATCH 2 COMPLETED")
        print("New links:", inserted)
        print("Existing links skipped:", skipped)

    except Exception as error:
        db.session.rollback()
        print("\nBATCH 2 FAILED:", error)
        print("Database changes rolled back.")
