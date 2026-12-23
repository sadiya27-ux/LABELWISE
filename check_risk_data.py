
from app import create_app
from app.models import RiskClassification, Reference

app = create_app()

with app.app_context():

    print("\nRISK CLASSIFICATIONS")
    print("=" * 45)

    classifications = RiskClassification.query.all()

    for risk in classifications:

        print("\nID:", risk.risk_id)
        print("Name:", risk.classification_name)
        print("Description:", risk.description)
        print("Criteria:", risk.classification_criteria)

    print("\nREFERENCE SOURCES")
    print("=" * 45)

    references = Reference.query.all()

    for reference in references:

        print("\nSource:", reference.source_name)
        print("Title:", reference.title)
        print("URL:", reference.source_url)
        print("Jurisdiction:", reference.jurisdiction)
