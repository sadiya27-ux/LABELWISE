
from app import create_app
from app.extensions import db
from app.models import Ingredient, Reference, IngredientReference

app = create_app()

updates = {
    180: {
        "name": "Niacin (Vitamin B3)",
        "description": (
            "Niacin is a water-soluble B vitamin, also known as vitamin B3. "
            "It is required for normal energy metabolism and cellular function."
        ),
        "food_purpose": (
            "Vitamin B3; nutrient; nutritional fortification; "
            "food enrichment; nicotinic acid; nicotinamide"
        ),
        "health_concerns": (
            "High-dose nicotinic acid supplements or medicines can cause "
            "flushing and other adverse effects. These effects should not "
            "be assumed from ordinary food-level use. The amount in a "
            "product cannot be determined from the ingredient name alone."
        ),
        "regulatory_information": (
            "FSSAI Food Safety and Standards (Fortification of Foods) "
            "Regulations, 2018, Compendium Version III, provides "
            "requirements for specified fortified foods. Applicability "
            "depends on the food category and prescribed fortification "
            "requirements. Ingredient presence alone does not establish "
            "regulatory compliance."
        )
    },
    220: {
        "name": "Riboflavin (INS 101)",
        "description": (
            "Riboflavin is a water-soluble B vitamin, also known as "
            "vitamin B2. It supports normal energy metabolism and "
            "cellular function."
        ),
        "food_purpose": (
            "Vitamin B2; nutrient; nutritional fortification; "
            "food enrichment; INS 101; food colourant"
        ),
        "health_concerns": (
            "Riboflavin has a low reported toxicity from food and "
            "supplement intake. NIH reports that no tolerable upper "
            "intake level has been established. This does not establish "
            "the safety of every possible dose or product."
        ),
        "regulatory_information": (
            "FSSAI Food Safety and Standards (Fortification of Foods) "
            "Regulations, 2018, Compendium Version III, provides "
            "requirements for specified fortified foods. Applicability "
            "depends on the food category and prescribed fortification "
            "requirements."
        )
    },
    113: {
        "name": "Folic Acid",
        "description": (
            "Folic acid is a synthetic form of vitamin B9 (folate). "
            "It is used in fortified foods and contributes to normal "
            "DNA synthesis and cell division."
        ),
        "food_purpose": (
            "Vitamin B9; folate source; nutritional fortification; "
            "food enrichment; nutrient"
        ),
        "health_concerns": (
            "Excessive folic acid intake from supplements and fortified "
            "foods can exceed age-specific upper intake limits. High "
            "intakes can also mask the anaemia associated with vitamin "
            "B12 deficiency. The quantity in this product is unknown."
        ),
        "regulatory_information": (
            "FSSAI Food Safety and Standards (Fortification of Foods) "
            "Regulations, 2018, Compendium Version III, provides "
            "requirements for specified fortified foods. Applicability "
            "depends on the food category and prescribed fortification "
            "requirements."
        )
    },
    234: {
        "name": "Sodium Bicarbonate (Baking Soda)",
        "description": (
            "Sodium bicarbonate is an inorganic compound commonly "
            "known as baking soda. It releases carbon dioxide when "
            "reacting with acidic ingredients and can affect food pH."
        ),
        "food_purpose": (
            "Leavening agent; pH control agent; acidity regulation; "
            "baking soda; INS 500(ii)"
        ),
        "health_concerns": (
            "Sodium bicarbonate contributes sodium to a food. Its "
            "contribution to total sodium intake depends on the amount "
            "used. The ingredient list alone does not reveal that amount."
        ),
        "regulatory_information": (
            "FSSAI Food Safety and Standards (Food Products Standards "
            "and Food Additives) Regulations, 2011, Compendium "
            "Version XXVII, identifies sodium bicarbonate as INS "
            "500(ii), a pH control agent. The applicable conditions "
            "of use must be checked for the relevant food category."
        )
    },
    559: {
        "name": "Soy Oil",
        "description": (
            "Soy oil, also called soybean oil, is an edible vegetable "
            "oil obtained from soybean seeds. It is used in cooking "
            "and food manufacturing."
        ),
        "food_purpose": (
            "Edible vegetable oil; cooking oil; food formulation; "
            "soybean oil; refined soybean oil; dietary fat"
        ),
        "health_concerns": (
            "Soy oil is derived from soybeans. Allergen relevance can "
            "depend on processing and residual soy protein. This record "
            "does not establish the refining method of a particular "
            "product, so do not assume it is allergen-free."
        ),
        "regulatory_information": (
            "FSSAI Food Safety and Standards (Food Products Standards "
            "and Food Additives) Regulations, 2011, includes standards "
            "for soybean oil and refined soybean oil. The applicable "
            "standard depends on the specific oil and processing type."
        )
    }
}

# International technical reference for the soy-oil allergen caveat.
soy_allergen_source = {
    "source_name": "Health Canada",
    "title": (
        "Health Canada's Position on Highly Refined Oils "
        "Derived from Food Allergen Sources"
    ),
    "source_url": (
        "https://www.canada.ca/en/health-canada/services/"
        "food-nutrition/food-labelling/allergen-labelling/"
        "position-highly-refined-oils-derived-food-allergen-sources.html"
    ),
    "jurisdiction": "Canada"
}

with app.app_context():
    try:
        # Validate every ingredient before updating anything.
        for ingredient_id, data in updates.items():
            item = db.session.get(Ingredient, ingredient_id)

            if not item:
                raise ValueError(
                    f"Ingredient ID {ingredient_id} not found."
                )

            if item.ingredient_name != data["name"]:
                raise ValueError(
                    f"Unexpected ingredient at ID {ingredient_id}: "
                    f"{item.ingredient_name}"
                )

        # Add or reuse the international allergen reference.
        soy_ref = Reference.query.filter_by(
            source_url=soy_allergen_source["source_url"]
        ).first()

        if not soy_ref:
            soy_ref = Reference(**soy_allergen_source)
            db.session.add(soy_ref)
            db.session.flush()
            print("NEW REFERENCE:", soy_ref.reference_id)
        else:
            print("EXISTING REFERENCE:", soy_ref.reference_id)

        # Update the five ingredient records.
        for ingredient_id, data in updates.items():
            item = db.session.get(Ingredient, ingredient_id)

            item.description = data["description"]
            item.food_purpose = data["food_purpose"]
            item.health_concerns = data["health_concerns"]
            item.regulatory_information = data["regulatory_information"]

            print("UPDATED:", item.ingredient_name)

        # Link the soy-oil allergen reference.
        existing_link = IngredientReference.query.filter_by(
            ingredient_id=559,
            reference_id=soy_ref.reference_id,
            reference_purpose="allergen_information"
        ).first()

        if not existing_link:
            db.session.add(
                IngredientReference(
                    ingredient_id=559,
                    reference_id=soy_ref.reference_id,
                    reference_purpose="allergen_information"
                )
            )
            print("SOY ALLERGEN REFERENCE LINK ADDED")
        else:
            print("SOY ALLERGEN REFERENCE LINK ALREADY EXISTS")

        db.session.commit()

        print("\nBATCH 3 COMPLETED")
        print("Ingredients updated:", len(updates))
        print("Risk classifications unchanged.")
        print("Allergen mappings unchanged.")

    except Exception as error:
        db.session.rollback()
        print("\nBATCH 3 FAILED:", error)
        print("Database changes rolled back.")

