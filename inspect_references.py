from app import create_app
from app.models import Reference

app = create_app()

with app.app_context():
    refs = Reference.query.order_by(Reference.reference_id).all()

    print("EXISTING REFERENCES:", len(refs))

    for ref in refs:
        print("\nID:", ref.reference_id)
        print("Source:", ref.source_name)
        print("Title:", ref.title)
        print("URL:", ref.source_url)
        print("Jurisdiction:", ref.jurisdiction)
