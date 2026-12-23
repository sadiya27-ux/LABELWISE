
from app import create_app
from app.services.ingredient_analyzer import identify_ingredients

app = create_app()

with app.app_context():

    sample = "Milk, Sugar, Cocoa Powder, Soy Lecithin"

    results = identify_ingredients(sample)

    print("\nINGREDIENT ANALYSIS RESULTS")
    print("=" * 40)

    for result in results:

        print("\nEntered:", result["entered_name"])

        if result["ingredient"]:

            print(
                "Identified:",
                result["ingredient"].ingredient_name
            )

            print("Match:", result["match_method"])

        else:

            print("Identified: Not found")

        print(
            "Status:",
            result["identification_status"]
        )
