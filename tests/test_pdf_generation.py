from pathlib import Path

from pypdf import PdfReader

from app.services.pdf_service import PDFService


def sample_report():
    return {
        "report_title": "LabelWise Ingredient Analysis",
        "product_name": "Test Biscuit",
        "generated_at": "13-12-2026 10:00 PM",
        "summary": {
            "total_ingredients": 2,
            "identified_ingredients": 1,
            "unidentified_ingredients": 1,
            "total_detected_allergens": 1,
        },
        "allergen_summary": {
            "Wheat": 1,
        },
        "risk_summary": {
            "Low": 1,
            "Insufficient": 1,
        },
        "ingredient_details": [
            {
                "ingredient_name": "Wheat Flour",
                "identification_status": "identified",
                "category": "Flour",
                "description": "Processed wheat flour",
                "food_purpose": "Main ingredient",
                "allergens": [
                    {
                        "allergen_name": "Wheat",
                        "relationship_type": "Direct",
                    }
                ],
                "risk_classification": {
                    "classification_name": "Low",
                    "description": "Low recorded risk classification",
                },
                "references": [],
            },
            {
                "ingredient_name": "Unknown Ingredient",
                "identification_status": "unidentified",
                "allergens": [],
                "risk_status": "Not assessed",
                "references": [],
            },
        ],
    }


def test_pdf_is_generated_successfully(tmp_path):
    output_path = tmp_path / "reports" / "test_report.pdf"

    result = PDFService().generate_pdf(
        sample_report(),
        str(output_path),
        {
            "contains": "Wheat, Milk",
            "may_contain": "Peanuts",
        },
    )

    assert result == str(output_path)
    assert output_path.exists()
    assert output_path.stat().st_size > 0


def test_generated_file_has_valid_pdf_signature(tmp_path):
    output_path = tmp_path / "test_report.pdf"

    PDFService().generate_pdf(sample_report(), str(output_path))

    with open(output_path, "rb") as pdf_file:
        assert pdf_file.read(5) == b"%PDF-"


def test_generated_pdf_contains_report_information(tmp_path):
    output_path = tmp_path / "test_report.pdf"

    PDFService().generate_pdf(
        sample_report(),
        str(output_path),
        {
            "contains": "Wheat, Milk",
            "may_contain": "Peanuts",
        },
    )

    reader = PdfReader(str(output_path))
    text = "\n".join(page.extract_text() or "" for page in reader.pages)

    assert "Test Biscuit" in text
    assert "Wheat Flour" in text
    assert "Unknown Ingredient" in text
    assert "Wheat, Milk" in text
    assert "Peanuts" in text
    assert "Disclaimer" in text


def test_pdf_handles_empty_allergen_and_risk_summaries(tmp_path):
    report = sample_report()
    report["allergen_summary"] = {}
    report["risk_summary"] = {}

    output_path = tmp_path / "empty_summary.pdf"

    PDFService().generate_pdf(report, str(output_path))

    assert output_path.exists()
    assert output_path.stat().st_size > 0


def test_pdf_escapes_special_characters(tmp_path):
    report = sample_report()
    report["ingredient_details"][0]["ingredient_name"] = (
        "Sugar & <Sweetener>"
    )

    output_path = tmp_path / "special_characters.pdf"

    PDFService().generate_pdf(report, str(output_path))

    reader = PdfReader(str(output_path))
    text = "\n".join(page.extract_text() or "" for page in reader.pages)

    assert "Sugar &" in text
    assert "Sweetener" in text
