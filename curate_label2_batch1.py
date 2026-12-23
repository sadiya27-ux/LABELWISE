from app import create_app
from app.extensions import db
from app.models import (
    Ingredient, IngredientAllergen, IngredientCategory,
    Allergen, Reference, IngredientReference
)

app = create_app()

SOURCES = [
    {
        "source_name": "FDA",
        "title": "21 CFR 137.105 - Flour",
        "source_url": "https://www.law.cornell.edu/cfr/text/21/137.105",
        "jurisdiction": "United States"
    },
    {
        "source_name": "FDA",
        "title": "21 CFR 137.165 - Enriched Flour",
        "source_url": "https://www.law.cornell.edu/cfr/text/21/137.165",
        "jurisdiction": "United States"
    },
    {
        "source_name": "FDA",
        "title": "21 CFR 184.1375 - Reduced Iron",
        "source_url": "https://www.ecfr.gov/current/title-21/section-184.1375",
        "jurisdiction": "United States"
    },
    {
        "source_name": "FDA",
        "title": "21 CFR 184.1878 - Thiamine Mononitrate",
        "source_url": "https://www.ecfr.gov/current/title-21/section-184.1878",
        "jurisdiction": "United States"
    },
    {
        "source_name": "FDA",
        "title": "Substances Added to Food - Sodium Acid Pyrophosphate",
        "source_url": "https://hfpappexternal.fda.gov/scripts/fdcc/index.cfm?id=SODIUMACIDPYROPHOSPHATE&order=ASC&search=phosphate&set=FoodSubstances&sort=Sortterm_ID&startrow=1&type=basic",
        "jurisdiction": "United States"
    },
    {
        "source_name": "DirectFood",
        "title": "Honey Powder K14281 - Product Specification",
        "source_url": "https://directfood.net/ingredient/honey-powder-k14281",
        "jurisdiction": "Product-specific supplier information"
    },
    {
        "source_name": "USDA Agricultural Marketing Service",
        "title": "Commodity Requirements - Corn Products",
        "source_url": "https://www.ams.usda.gov/sites/default/files/media/Final_CRD_CornProducts_June_2021.pdf",
        "jurisdiction": "United States"
    },
    {
        "source_name": "FDA",
        "title": "21 CFR 101.22 - Flavoring Labels",
        "source_url": "https://www.govinfo.gov/content/pkg/CFR-2025-title21-vol2/xhtml/CFR-2025-title21-vol2-sec101-22.html",
        "jurisdiction": "United States"
    }
]

RECORDS = [
    {
        "name": "Malted Barley Flour",
        "category_id": 1,
        "description": "Flour produced from malted barley. It may be used as an ingredient in flour-based food products.",
        "food_purpose": "Flour ingredient; barley-derived ingredient; may be used in baking formulations.",
        "health_concerns": "Contains barley, a gluten-containing cereal. This is an allergen and labelling consideration, not a severity classification.",
        "regulatory_information": "FSSAI labelling rules identify barley among cereals containing gluten. The US flour standard also describes permitted optional ingredients under US rules.",
        "sources": [
            ("21 CFR 137.105 - Flour", "US flour standard; optional ingredients"),
            ("Food Safety and Standards (Labelling and Display) Regulations, 2020 - Compendium Version VIII", "Gluten-containing cereal labelling")
        ],
        "allergens": [10]
    },
    {
        "name": "Reduced Iron",
        "category_id": 11,
        "description": "A form of elemental iron used as an iron source in food fortification.",
        "food_purpose": "Iron fortification; micronutrient source.",
        "health_concerns": None,
        "regulatory_information": None,
        "sources": [
            ("21 CFR 184.1375 - Reduced Iron", "US regulatory reference; not an Indian approval determination")
        ],
        "allergens": []
    },
    {
        "name": "Thiamin Mononitrate",
        "category_id": 11,
        "description": "A form of vitamin B1 used as a source of thiamine in food fortification.",
        "food_purpose": "Vitamin B1 source; nutrient fortification.",
        "health_concerns": None,
        "regulatory_information": None,
        "sources": [
            ("21 CFR 184.1878 - Thiamine Mononitrate", "US regulatory reference; not an Indian approval determination")
        ],
        "allergens": []
    },
    {
        "name": "Sodium Acid Pyrophosphate",
        "category_id": 11,
        "description": "A phosphate food ingredient used for functions such as leavening and other formulation purposes, depending on the food and formulation.",
        "food_purpose": "Leavening agent; food formulation ingredient.",
        "health_concerns": None,
        "regulatory_information": None,
        "sources": [
            ("Substances Added to Food - Sodium Acid Pyrophosphate", "FDA-listed technical functions and US regulatory references")
        ],
        "allergens": []
    },
    {
        "name": "Honey Powder",
        "category_id": 7,
        "description": "A powdered honey ingredient. Commercial products may contain a carrier such as maltodextrin; the exact composition depends on the product specification.",
        "food_purpose": "Honey-derived sweetening ingredient; flavouring ingredient.",
        "health_concerns": None,
        "regulatory_information": None,
        "sources": [
            ("Honey Powder K14281 - Product Specification", "Example supplier specification; composition is product-specific")
        ],
        "allergens": []
    },
    {
        "name": "Degermed Yellow Cornmeal",
        "category_id": 15,
        "description": "Yellow cornmeal processed to remove the germ portion of the corn kernel.",
        "food_purpose": "Grain ingredient; flour and meal ingredient in food products.",
        "health_concerns": None,
        "regulatory_information": None,
        "sources": [
            ("Commodity Requirements - Corn Products", "USDA commodity specification for corn products")
        ],
        "allergens": []
    },
    {
        "name": "Natural Flavor",
        "category_id": 11,
        "description": "A general flavouring label term. The specific flavouring substances and their sources cannot be determined from this term alone.",
        "food_purpose": "Flavouring ingredient.",
        "health_concerns": None,
        "regulatory_information": None,
        "sources": [
            ("21 CFR 101.22 - Flavoring Labels", "US definition and labelling framework; not an Indian regulatory determination")
        ],
        "allergens": []
    },
    {
        "name": "Enriched Unbleached Flour",
        "category_id": 1,
        "description": "Unbleached wheat flour with added nutrients. The exact enrichment formulation depends on the product and applicable food standards.",
        "food_purpose": "Flour ingredient; baking and food formulation.",
        "health_concerns": "Wheat is a gluten-containing cereal. The product label may list additional cereal-derived subingredients; check the complete ingredient declaration.",
        "regulatory_information": "FSSAI labelling rules identify wheat among cereals containing gluten. The cited US enriched-flour standard applies to the United States and is not an Indian approval determination.",
        "sources": [
            ("21 CFR 137.165 - Enriched Flour", "US enriched-flour standard"),
            ("Food Safety and Standards (Labelling and Display) Regulations, 2020 - Compendium Version VIII", "Gluten-containing cereal labelling")
        ],
        "allergens": [7, 10]
    }
]

with app.app_context():
    try:
        references = {
            ref.title: ref
            for ref in Reference.query.all()
        }

        # Reuse existing references by URL or title.
        for source in SOURCES:
            ref = Reference.query.filter_by(
                source_url=source["source_url"]
            ).first()

            if not ref:
                ref = Reference(
                    source_name=source["source_name"],
                    title=source["title"],
                    source_url=source["source_url"],
                    jurisdiction=source["jurisdiction"]
                )
                db.session.add(ref)
                db.session.flush()

            references[ref.title] = ref

        # Existing FSSAI reference already in the database.
        fssai_ref = Reference.query.filter_by(
            reference_id=6
        ).first()

        if not fssai_ref:
            raise ValueError("Expected FSSAI labelling reference ID 6 was not found.")

        references[fssai_ref.title] = fssai_ref

        inserted = []
        skipped = []
        mappings_added = []
        references_added = []

        for item in RECORDS:
            category = db.session.get(
                IngredientCategory, item["category_id"]
            )

            if not category:
                raise ValueError(
                    f"Category ID {item['category_id']} not found."
                )

            ingredient = Ingredient.query.filter_by(
                ingredient_name=item["name"]
            ).first()

            if ingredient:
                skipped.append(item["name"])
                continue

            ingredient = Ingredient(
                ingredient_name=item["name"],
                category_id=item["category_id"],
                description=item["description"],
                food_purpose=item["food_purpose"],
                health_concerns=item["health_concerns"],
                regulatory_information=item["regulatory_information"],
                risk_id=None,
                data_status="starter"
            )
            db.session.add(ingredient)
            db.session.flush()
            inserted.append((ingredient.ingredient_id, item["name"]))

            for title, purpose in item["sources"]:
                ref = references.get(title)

                if not ref:
                    raise ValueError(
                        f"Reference not found: {title}"
                    )

                existing_link = IngredientReference.query.filter_by(
                    ingredient_id=ingredient.ingredient_id,
                    reference_id=ref.reference_id
                ).first()

                if not existing_link:
                    db.session.add(
                        IngredientReference(
                            ingredient_id=ingredient.ingredient_id,
                            reference_id=ref.reference_id,
                            reference_purpose=purpose
                        )
                    )
                    references_added.append(
                        (item["name"], ref.title)
                    )

            for allergen_id in item["allergens"]:
                allergen = db.session.get(Allergen, allergen_id)

                if not allergen:
                    raise ValueError(
                        f"Allergen ID {allergen_id} not found."
                    )

                existing_mapping = IngredientAllergen.query.filter_by(
                    ingredient_id=ingredient.ingredient_id,
                    allergen_id=allergen_id
                ).first()

                if not existing_mapping:
                    db.session.add(
                        IngredientAllergen(
                            ingredient_id=ingredient.ingredient_id,
                            allergen_id=allergen_id,
                            relationship_type="direct"
                        )
                    )
                    mappings_added.append(
                        (item["name"], allergen.allergen_name)
                    )

        db.session.commit()

        print("\n========== CURATION BATCH 1 ==========")
        print("\nNew ingredients:")
        for ingredient_id, name in inserted:
            print(f"{ingredient_id} | {name}")

        print("\nAlready existing; skipped:")
        for name in skipped:
            print(name)

        print("\nNew reference links:", len(references_added))
        print("New allergen mappings:", len(mappings_added))
        print("Risk classifications assigned: 0")
        print("Data status: starter")

        print("\nTotal ingredients:", Ingredient.query.count())
        print("Total ingredient references:", IngredientReference.query.count())
        print("Total allergen mappings:", IngredientAllergen.query.count())

    except Exception:
        db.session.rollback()
        raise
