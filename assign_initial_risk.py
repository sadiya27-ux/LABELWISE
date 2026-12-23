
from app import create_app
from app.extensions import db
from app.models import Ingredient, RiskClassification

app = create_app()

with app.app_context():

    insufficient = RiskClassification.query.filter_by(
        classification_name="Insufficient information"
    ).first()

    if insufficient is None:
        print("Risk classification not found.")
    else:

        ingredients = Ingredient.query.all()

        updated_count = 0

        for ingredient in ingredients:

            if ingredient.risk_id is None:

                ingredient.risk_id = insufficient.risk_id
                updated_count += 1

        db.session.commit()

        print("Initial risk status assigned successfully!")
        print("Ingredients updated:", updated_count)

        print(
            "Classification:",
            insufficient.classification_name
        )
