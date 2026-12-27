import pytest

from app.services.ocr_service import OCRService


@pytest.fixture
def ocr():
    return OCRService()


def test_known_ocr_typo_is_corrected(ocr):
    result = ocr.correct_ocr_words("fiboflavin")
    assert result.lower() == "riboflavin"


def test_phrase_correction_does_not_modify_longer_words(ocr):
    result = ocr.correct_ocr_words("soybean olligator")
    assert result == "soybean olligator"


def test_ingredient_section_excludes_nutrition(ocr):
    text = (
        "INGREDIENTS:\n"
        "Refined wheat flour, Sugar, Edible vegetable oil, Salt\n"
        "NUTRITION INFORMATION\n"
        "Energy 450 kcal"
    )

    result = ocr.extract_ingredients_section(text)

    assert "Refined wheat flour" in result
    assert "Sugar" in result
    assert "Edible vegetable oil" in result
    assert "Energy 450 kcal" not in result


def test_allergen_declaration_supports_wrapped_lines(ocr):
    text = (
        "ALLERGEN INFORMATION:\n"
        "Contains: Milk,\n"
        "Soy\n"
        "May contain: Peanuts\n"
        "Nutrition Information"
    )

    result = ocr.extract_allergen_declarations(text)

    assert "Milk" in result["contains"]
    assert "Soy" in result["contains"]
    assert "Peanuts" in result["may_contain"]

def test_extract_text_falls_back_to_full_image(ocr, monkeypatch):
    import numpy as np
    import app.services.ocr_service as ocr_module

    image = np.zeros((100, 100, 3), dtype=np.uint8)

    monkeypatch.setattr(
        ocr,
        "check_image",
        lambda image_path: image
    )

    # This fixture exercises OCR candidate selection, not native orientation detection.
    monkeypatch.setattr(ocr, "correct_orientation", lambda original: original)

    def fake_ocr(processed_image, config=""):
        height, width = processed_image.shape[:2]

        if (height, width) == (300, 300):
            return (
                "Ingredients: Whole wheat flour, Sugar, Salt\n"
                "Contains: Milk"
            )

        if (height, width) == (63, 111):
            return "Unrelated product text"

        return ""

    monkeypatch.setattr(
        ocr_module.pytesseract,
        "image_to_string",
        fake_ocr
    )

    monkeypatch.setattr(ocr_module.pytesseract, "image_to_data", lambda *args, **kwargs: {"conf": []})

    result = ocr.extract_text("dummy-image.jpg")

    assert "Whole wheat flour" in result
    assert "Sugar" in result
    assert "Unrelated product text" not in result
