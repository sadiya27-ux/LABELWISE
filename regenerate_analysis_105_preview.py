
from pathlib import Path
from datetime import datetime

from pypdf import PdfReader

from app import create_app
from app.extensions import db
from app.models import AnalysisHistory, RiskClassification
from app.services.report_service import ReportService
from app.services.pdf_service import PDFService


app = create_app()

with app.app_context():

    record = AnalysisHistory.query.filter_by(
        analysis_id=105
    ).first()

    if not record:
        raise Exception("Analysis 105 was not found.")

    analysis_results = []

    for detail in record.details:

        ingredient = detail.ingredient

        if not ingredient:
            print(
                "WARNING: Missing ingredient record:",
                detail.entered_name
            )
            continue

        # Category
        category = (
            ingredient.category.category_name
            if ingredient.category else None
        )

        # Risk classification
        risk = None

        if detail.risk_id:
            risk_record = db.session.get(
                RiskClassification,
                detail.risk_id
            )

            if risk_record:
                risk = {
                    "classification_name": getattr(
                        risk_record,
                        "classification_name",
                        "Not assessed"
                    ),
                    "description": getattr(
                        risk_record,
                        "description",
                        ""
                    )
                }

        if not risk and ingredient.risk_classification:
            risk_record = ingredient.risk_classification

            risk = {
                "classification_name": getattr(
                    risk_record,
                    "classification_name",
                    "Not assessed"
                ),
                "description": getattr(
                    risk_record,
                    "description",
                    ""
                )
            }

        # Allergen associations
        allergens = []

        for link in ingredient.allergen_links:
            if link.allergen:
                allergens.append({
                    "allergen_name": link.allergen.allergen_name,
                    "relationship_type": link.relationship_type
                })

        # References
        references = []

        for link in ingredient.reference_links:
            if link.reference:
                references.append({
                    "source_name": link.reference.source_name,
                    "title": link.reference.title,
                    "source_url": link.reference.source_url,
                    "jurisdiction": link.reference.jurisdiction,
                    "reference_purpose": link.reference_purpose
                })

        # Ingredient information passed to ReportService
        analysis_results.append({

            "entered_name": detail.entered_name,

            "database_ingredient_name": ingredient.ingredient_name,

            "additive_code": ingredient.additive_code,

            "identification_status": detail.identification_status,

            "data_status": ingredient.data_status,

            "risk_classification": risk,

            "allergens": allergens,

            "category": category,

            "description": ingredient.description,

            "food_purpose": ingredient.food_purpose,

            "health_concerns": ingredient.health_concerns,

            "regulatory_information": ingredient.regulatory_information,

            "references": references,

            "predicted_category": detail.predicted_category,

            "prediction_confidence": detail.prediction_confidence

        })

    print("ANALYSIS:", record.analysis_id)
    print("SAVED DETAILS:", len(record.details))
    print("REPORT INGREDIENTS:", len(analysis_results))

    # Build report
    report = ReportService().generate_report(
        analysis_results,
        product_name=record.original_input
    )

    # Preserve OCR allergen declarations
    allergen_declarations = {
        "contains": record.declared_contains or "",
        "may_contain": record.declared_may_contain or ""
    }

    # Unique preview filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    output = (
        Path("instance")
        / "reports"
        / f"analysis_105_final_preview_{timestamp}.pdf"
    )

    output.parent.mkdir(parents=True, exist_ok=True)

    # Generate PDF
    PDFService().generate_pdf(
        report,
        str(output),
        allergen_declarations=allergen_declarations
    )

    # Verify PDF
    reader = PdfReader(str(output))

    extracted_text = "\n".join(
        page.extract_text() or ""
        for page in reader.pages
    )

    print("\nPREVIEW CREATED")
    print("File:", output)
    print("Pages:", len(reader.pages))
    print("Size:", output.stat().st_size, "bytes")

    # Validation checks
    checks = {
        "All 14 ingredients included": (
            report["summary"]["total_ingredients"] == 14
        ),
        "Contains declaration": (
            "Wheat, Milk, Cashew Nuts" in extracted_text
        ),
        "May contain declaration": (
            "Soy and Peanuts" in extracted_text
        ),
        "Sulphites association": (
            "Sulphites" in extracted_text
        ),
        "ADI range": (
            "0-0.7 mg/kg body weight" in extracted_text
        ),
        "Database status": (
            "Starter" in extracted_text
        ),
        "New allergen explanation": (
            "do not independently confirm" in extracted_text
        ),
        "Recognised Sodium Bicarbonate": (
            "Sodium Bicarbonate" in extracted_text
        ),
        "Recognised Ammonium Hydrogen Carbonate": (
            "Ammonium Hydrogen Carbonate" in extracted_text
        ),
        "Recognised Lecithin": (
            "Lecithin" in extracted_text
        ),
        "Recognised Citric Acid": (
            "Citric Acid" in extracted_text
        ),
        "Recognised Potassium Metabisulphite": (
            "Potassium Metabisulphite" in extracted_text
        ),
        "Original label wording preserved": (
            "Original label wording" in extracted_text
        )
    }

    print("\nPREVIEW VALIDATION")

    for name, passed in checks.items():
        print(f"{name}: {'PASS' if passed else 'FAIL'}")

    print(
        "\nOVERALL:",
        "PASS" if all(checks.values()) else "CHECK FAILED"
    )
