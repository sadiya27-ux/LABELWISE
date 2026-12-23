
from app import create_app

from app.services.ingredient_analyzer import (
    identify_ingredients,
    analyze_ingredient_risks
)


app = create_app()

with app.app_context():

    sample = "Milk, Sugar, Cocoa Powder, Soy Lecithin"

    # Part 6: Identify ingredients
    identified = identify_ingredients(sample)

    # Part 7: Analyze allergens and risks
    results = analyze_ingredient_risks(identified)

    print("\nALLERGEN AND RISK ANALYSIS")
    print("=" * 45)

    for result in results:

        print("\nIngredient:", result["entered_name"])

        if result["ingredient"] is None:
            print("Identification: Not found")
            continue

        print("Identification:", result["identification_status"])

        print("Allergens:")

        if result["allergens"]:

            for allergen in result["allergens"]:
                print(
                    "-",
                    allergen["allergen_name"],
                    "(" + str(allergen["relationship_type"]) + ")"
                )

        else:
            print("- No allergen association recorded")

        print("Risk classification:")

        if result["risk_classification"]:
            print(
                result["risk_classification"]["classification_name"]
            )
        else:
            print("- No classification recorded")

        print("Health concerns:", result["health_concerns"])

        print(
            "Regulatory information:",
            result["regulatory_information"]
        )
