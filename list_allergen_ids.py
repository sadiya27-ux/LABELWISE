from app import create_app
from app.models import Allergen

app = create_app()

with app.app_context():
    for item in Allergen.query.order_by(Allergen.allergen_id).all():
        print(item.allergen_id, "|", item.allergen_name)
