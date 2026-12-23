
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
        cocoa.health_concerns = (
            "The available product standard defines quality "
            "requirements but does not establish a general "
            "health-risk classification for cocoa powder. "
            "Check the complete product label for other "
            "ingredients and allergens."
        )

        cocoa.regulatory_information = (
            "FSSAI Food Products Standards and Food Additives "
            "Regulations, Section 2.7.7, defines cocoa powder "
            "and specifies quality requirements including "
            "moisture, cocoa butter and other parameters."
        )

    if milk:
        milk.health_concerns = (
            "Milk is a recognised food allergen. Individuals "
            "with milk allergy should pay attention to milk "
            "and milk-product declarations on food labels."
        )

        milk.regulatory_information = (
            "FSSAI Labelling and Display Regulations require "
            "milk and milk products to be declared separately "
            "as an allergen on food labels."
        )

    db.session.commit()

    print("Health and regulatory information updated.")

    for ingredient in [cocoa, milk]:
        if ingredient:
            print("\n", ingredient.ingredient_name)
            print("Health:", ingredient.health_concerns)
            print("Regulatory:", ingredient.regulatory_information)
