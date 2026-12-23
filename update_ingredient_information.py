
from app import create_app
from app.extensions import db
from app.models import Ingredient

app = create_app()

with app.app_context():

    cocoa = Ingredient.query.filter_by(
        ingredient_name="Cocoa Powder"
    ).first()

    milk = Ingredient.query.filter_by(
        ingredient_name="Milk"
    ).first()

    if cocoa:
        cocoa.description = (
            "Powder obtained from processed cocoa beans "
            "after part of the cocoa butter is removed."
        )

        cocoa.food_purpose = (
            "Used to provide cocoa flavour, colour and "
            "characteristic taste in food products."
        )

    if milk:
        milk.description = (
            "A dairy product obtained from the normal "
            "mammary secretion of milking animals."
        )

        milk.food_purpose = (
            "Used to provide flavour, nutrients, texture "
            "and dairy components in food products."
        )

    db.session.commit()

    print("Ingredient information updated.")

    for ingredient in [cocoa, milk]:
        if ingredient:
            print(
                ingredient.ingredient_name,
                "| Description:", ingredient.description,
                "| Purpose:", ingredient.food_purpose
            )
