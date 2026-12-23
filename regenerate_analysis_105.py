
from datetime import datetime
from pathlib import Path

from app import create_app
from app.extensions import db
from app.models import (
    AnalysisHistory,
    AnalysisDetail,
    RiskClassification
)
from app.services.report_service import ReportService
from app.services.pdf_service import PDFService


ANALYSIS_ID = 105


app = create_app()

with app.app_context():

    print("Loading Analysis 105...")

    analysis = db.session.get(AnalysisHistory, ANALYSIS_ID)

    if analysis is None:
        raise Exception("Analysis 105 was not found.")

    details = (
        AnalysisDetail.query
        .filter_by(analysis_id=ANALYSIS_ID)
        .order_by(AnalysisDetail.detail_id)
        .all()
    )

    if not details:
        raise Exception("No saved ingredient details found.")

    print("Saved ingredient details:", len(details))

    analysis_results = []

    for detail in details:

        ingredient = detail.ingredient

        allergens = []
        references = []
        risk_data = None

        if ingredient:

            for link in ingredient.allergen_links:
                if link.allergen:
                    allergens.append({
                        "allergen_name": link.allergen.allergen_name,
                        "relationship_type": link.relationship_type
                    })

            for link in ingredient.reference_links:
                if link.reference:
                    reference = link.reference

                    references.append({
                        "source_name": reference.source_name,
                        "title": reference.title,
                        "source_url": reference.source_url,
                        "jurisdiction": reference.jurisdiction
                    })

        risk = (
            db.session.get(RiskClassification, detail.risk_id)
            if detail.risk_id is not None
            else None
        )

        if risk:
            risk_data = {
                "classification_name": risk.classification_name,
                "description": risk.description
            }

        analysis_results.append({

            "entered_name": detail.entered_name,

            "identification_status": detail.identification_status,

            "data_status": (
                ingredient.data_status if ingredient else None
            ),

            "allergens": allergens,

            "risk_classification": risk_data,

            "category": (
                ingredient.category.category_name
                if ingredient and ingredient.category
                else None
            ),

            "description": (
                ingredient.description if ingredient else None
            ),

            "food_purpose": (
                ingredient.food_purpose if ingredient else None
            ),

            "health_concerns": (
                ingredient.health_concerns if ingredient else None
            ),

            "regulatory_information": (
                ingredient.regulatory_information
                if ingredient else None
            ),

            "references": references,

            "predicted_category": detail.predicted_category,

            "prediction_confidence": detail.prediction_confidence,

            "is_parent_ingredient": False,

            "parent_ingredient": None
        })

    print("Reconstructed ingredient records:", len(analysis_results))

    # Rebuild report using current database information.
    report_service = ReportService()

    report = report_service.generate_report(
        analysis_results,
        product_name=analysis.original_input
    )

    allergen_declarations = {
        "contains": analysis.declared_contains,
        "may_contain": analysis.declared_may_contain
    }

    # Generate a separate preview; do not overwrite the original PDF.
    report_folder = Path(app.instance_path) / "reports"
    report_folder.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    preview_path = (
        report_folder /
        f"analysis_105_corrected_preview_{timestamp}.pdf"
    )

    pdf_service = PDFService()

    pdf_service.generate_pdf(
        report,
        str(preview_path),
        allergen_declarations=allergen_declarations
    )

    if not preview_path.exists() or preview_path.stat().st_size == 0:
        raise Exception("PDF generation failed.")

    print("\nPREVIEW PDF CREATED")
    print("File:", preview_path)
    print("Size:", preview_path.stat().st_size, "bytes")

    # Verify extracted PDF text.
    from pypdf import PdfReader

    reader = PdfReader(str(preview_path))

    pdf_text = "\n".join(
        page.extract_text() or ""
        for page in reader.pages
    )

    print("\nPDF VERIFICATION")
    print("Pages:", len(reader.pages))
    print(
        "Potassium Metabisulphite found:",
        "Potassium Metabisulphite" in pdf_text
    )
    print(
        "Correct range found:",
        "0-0.7 mg/kg body weight" in pdf_text
    )
    print(
        "Old corrupted range found:",
        "0?0.7 mg/kg body weight" in pdf_text
    )

    position = pdf_text.find("0-0.7")

    if position >= 0:
        print("\nCORRECTED TEXT CONTEXT:")
        print(pdf_text[max(0, position - 150):position + 500])

    print("\nOriginal Analysis 105 history was not modified.")
    print("Original PDF was not overwritten.")
