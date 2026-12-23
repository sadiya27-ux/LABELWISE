from app import create_app
from app.models import Ingredient

app = create_app()

with app.app_context():
    print("TABLE CONSTRAINTS:")
    for constraint in Ingredient.__table__.constraints:
        print(constraint)

    print("\nTABLE COLUMNS:")
    for column in Ingredient.__table__.columns:
        print(
            column.name,
            "| nullable:", column.nullable,
            "| default:", column.default
        )
