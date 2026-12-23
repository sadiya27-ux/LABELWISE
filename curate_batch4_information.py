from app import create_app
from app.extensions import db
from app.models import Ingredient, Reference, IngredientReference

app = create_app()

updates = {
    630: {
        "description": "Reduced iron is a form of elemental iron used as an iron source in some food-fortification applications.",
        "food_purpose": "Iron source; food fortification; elemental iron",
        "health_concerns": "Iron is an essential nutrient, but excessive iron intake can be harmful. The amount contributed by this ingredient cannot be determined from its name alone.",
        "regulatory_information": "The existing reference describes US requirements for reduced iron. The cited FSSAI fortified-cereal schedule lists specific iron sources and does not list reduced iron among those sources. This does not establish approval or prohibition for every Indian food category."
    },
    631: {
        "description": "Thiamin mononitrate is a stable form of vitamin B1 used to provide thiamine in fortified foods.",
        "food_purpose": "Vitamin B1 source; nutritional fortification; food enrichment; thiamine",
        "health_concerns": "Thiamine is an essential water-soluble vitamin. This ingredient name does not reveal the quantity present in a food product.",
        "regulatory_information": "FSSAI's fortification schedule identifies thiamine mononitrate as a permitted thiamine source in specified fortified cereal products. Applicability depends on the food category and prescribed fortification levels."
    },
    634: {
        "description": "Degermed yellow cornmeal is ground yellow maize from which the germ portion has been removed.",
        "food_purpose": "Maize ingredient; cornmeal; cereal ingredient; food texture and structure",
        "health_concerns": "This ingredient is derived from maize. The ingredient name alone does not establish the product's complete nutritional composition or contamination status.",
        "regulatory_information": "FSSAI provides a standard for whole maize flour. That standard should not automatically be treated as a complete specification for every degermed yellow cornmeal product. The applicable product category and specifications must be checked."
    },
    633: {
        "description": "Honey powder is a powdered ingredient made using honey. Its exact composition and any carrier ingredients depend on the manufacturer's product specification.",
        "food_purpose": "Honey-derived ingredient; sweetening; flavouring; powdered food ingredient",
        "health_concerns": "The exact honey content and any carrier ingredients cannot be determined from the name alone. Product-specific composition should be checked before making ingredient or allergen conclusions.",
        "regulatory_information": "The linked supplier specification is an example for a particular commercial product, not a universal standard for all honey powders. Applicable Indian requirements depend on the actual composition and food category."
    },
    635: {
        "description": "Natural flavor is a general food-label term for flavouring ingredients classified as natural under applicable regulations. It does not identify the specific flavouring substances or their sources.",
        "food_purpose": "Flavouring; taste and aroma enhancement; food formulation",
        "health_concerns": "The specific flavouring substances and their sources cannot be determined from this generic label term. Product-specific composition is needed for ingredient-level assessment.",
        "regulatory_information": "FSSAI's food-additive regulations define natural flavours and natural flavouring substances and set conditions for flavouring agents. The generic label term alone does not establish the exact composition of the flavouring preparation."
    }
}

with app.app_context():
    new_reference = Reference.query.filter_by(
        source_url="https://fssai.gov.in/upload/uploadfiles/files/Compendium_Food_Additives_Regulations_30_06_2022.pdf"
    ).first()

    if not new_reference:
        new_reference = Reference(
            source_name="FSSAI",
            title="Food Products Standards and Food Additives Regulations - Flavouring Agents, Compendium Version XXIV",
            source_url="https://fssai.gov.in/upload/uploadfiles/files/Compendium_Food_Additives_Regulations_30_06_2022.pdf",
            jurisdiction="India"
        )
        db.session.add(new_reference)
        db.session.flush()

    links_to_add = [
        (630, 15, "Indian fortification reference; specified cereal iron sources"),
        (631, 15, "Indian fortification reference; thiamine mononitrate"),
        (634, 1, "General FSSAI food standards reference; maize product standards"),
        (635, new_reference.reference_id, "Indian food-additive reference; natural flavouring agents")
    ]

    for ingredient_id, reference_id, purpose in links_to_add:
        existing = IngredientReference.query.filter_by(
            ingredient_id=ingredient_id,
            reference_id=reference_id
        ).first()

        if not existing:
            db.session.add(IngredientReference(
                ingredient_id=ingredient_id,
                reference_id=reference_id,
                reference_purpose=purpose
            ))

    for ingredient_id, values in updates.items():
        item = db.session.get(Ingredient, ingredient_id)

        if not item:
            raise ValueError(f"Ingredient ID {ingredient_id} not found")

        for field, value in values.items():
            setattr(item, field, value)

    db.session.commit()

    print("BATCH 4 COMPLETED")
    print("Ingredients updated:", len(updates))
    print("New reference ID:", new_reference.reference_id)
    print("Risk classifications unchanged.")
    print("Allergen mappings unchanged.")