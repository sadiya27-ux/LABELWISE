
from app import create_app
from app.extensions import db
from app.models import Ingredient, Reference, IngredientReference

app = create_app()

with app.app_context():

    sources = [
        {
            "source_name": "FSSAI",
            "title": "Food Products Standards and Food Additives Regulations - Version XXIII",
            "source_url": "https://fssai.gov.in/upload/uploadfiles/files/Compendium_Food_Additives_Regulations_06_06_2022.pdf",
            "jurisdiction": "India",
            "ingredients": ["Cocoa Powder", "Milk"]
        },
        {
            "source_name": "Codex Alimentarius",
            "title": "Standard for Cocoa Powders - CXS 105-1981",
            "source_url": "https://openknowledge.fao.org/handle/20.500.14283/cd8968en",
            "jurisdiction": "International",
            "ingredients": ["Cocoa Powder"]
        }
    ]

    for source in sources:

        reference = Reference.query.filter_by(
            source_url=source["source_url"]
        ).first()

        if reference is None:
            reference = Reference(
                source_name=source["source_name"],
                title=source["title"],
                source_url=source["source_url"],
                jurisdiction=source["jurisdiction"]
            )

            db.session.add(reference)
            db.session.flush()

        for ingredient_name in source["ingredients"]:

            ingredient = Ingredient.query.filter_by(
                ingredient_name=ingredient_name
            ).first()

            if ingredient is None:
                print("Ingredient not found:", ingredient_name)
                continue

            existing_link = IngredientReference.query.filter_by(
                ingredient_id=ingredient.ingredient_id,
                reference_id=reference.reference_id
            ).first()

            if existing_link is None:
                link = IngredientReference(
                    ingredient_id=ingredient.ingredient_id,
                    reference_id=reference.reference_id
                )

                db.session.add(link)

    db.session.commit()

    print("Ingredient references added successfully.")
