"""
Regression tests for NutritionService.extract_nutrition (no images needed).

Put in tests/ and run from the project root:
    python -m pytest tests/test_nutrition_parser_cases.py -v
"""
import pytest

from app.services.nutrition_service import NutritionService


@pytest.fixture(scope="module")
def svc():
    return NutritionService()


# The exact label text Tesseract produced for your test label.
LABEL_TEXT = """NUTRITION INFORMATION
Energy 450 kcal
Total Fat 18g
Saturated Fat 8g
Trans Fat 0.2g
Carbohydrates 65g
Total Sugars 25g
Added Sugars 15g
Protein 6g
Sodium 320 mg"""

EXPECTED = {
    "energy_kcal": 450, "total_fat_g": 18, "saturated_fat_g": 8,
    "trans_fat_g": 0.2, "carbohydrates_g": 65, "total_sugars_g": 25,
    "added_sugars_g": 15, "protein_g": 6, "sodium_mg": 320,
}


def test_full_label_all_nine_fields(svc):
    result = svc.extract_nutrition(LABEL_TEXT)
    for field, truth in EXPECTED.items():
        assert result[field] == pytest.approx(truth), field


@pytest.mark.parametrize("line, field, expected", [
    ("Total Fat 18g", "total_fat_g", 18),
    ("Total Fat 18 g", "total_fat_g", 18),
    ("Saturated Fat 8g", "saturated_fat_g", 8),
    ("Trans Fat 0.2g", "trans_fat_g", 0.2),      # was silently read as 0.0
    ("Trans Fat 0.2 g", "trans_fat_g", 0.2),
    ("Protein 6g", "protein_g", 6),
    ("Sodium 320mg", "sodium_mg", 320),
    ("Energy 450 kcal", "energy_kcal", 450),
    ("Energy (kcal) 463 143 7%", "energy_kcal", 463),   # first column
    ("Protein (g) 7.7 2.4", "protein_g", 7.7),
])
def test_single_lines(svc, line, field, expected):
    assert svc.extract_nutrition(line)[field] == pytest.approx(expected)


def test_kj_is_converted_to_kcal(svc):
    assert svc.extract_nutrition("Energy 1884 kJ")["energy_kcal"] == pytest.approx(450.3, abs=0.1)


@pytest.mark.parametrize("line", [
    "Protein",              # label with no value
    "Protein 6x",           # garbage after the number
    "Total Fat",
])
def test_missing_or_garbled_value_is_none_not_a_guess(svc, line):
    assert all(v is None for v in svc.extract_nutrition(line).values())


@pytest.mark.parametrize("text", [
    "Sugar 10%, Edible vegetable oil, Salt",
    "Fat 12%, Sugar 5%",
    "Refined wheat flour (65%), Sugar (12%), Salt",
])
def test_ingredient_text_is_not_read_as_nutrition(svc, text):
    assert all(v is None for v in svc.extract_nutrition(text).values())


def test_g_misread_as_9_is_caught_by_validation(svc):
    # OCR sometimes reads the unit "g" as "9": "25 g" -> "259g".
    # The parser cannot know, so validation must flag it for review.
    n = svc.extract_nutrition("Carbohydrates 65g\nTotal Sugars 259g")
    v = svc.validate_nutrition(n)
    assert v["requires_manual_review"] is True


# ---------------------------------------------------------------
# Energy consistency and "g read as 9" flags
# ---------------------------------------------------------------

def test_correct_label_has_no_warnings(svc):
    n = svc.extract_nutrition(LABEL_TEXT)
    v = svc.validate_nutrition(n)
    assert v["warnings"] == []
    assert v["requires_manual_review"] is False


def test_energy_mismatch_is_flagged(svc):
    n = dict(EXPECTED)
    n["carbohydrates_g"] = 6.5      # decimal point lost: energy no longer fits
    v = svc.validate_nutrition(n)
    assert any("Energy does not match" in w for w in v["warnings"])


@pytest.mark.parametrize("text, field, value", [
    ("Total Fat 189", "total_fat_g", 189),
    ("Trans Fat 0.29", "trans_fat_g", 0.29),
    ("Protein 69", "protein_g", 69),
])
def test_unit_misread_is_flagged(svc, text, field, value):
    assert svc.find_possible_unit_misreads(text) == {field: value}


@pytest.mark.parametrize("text", [
    "Total Fat 18g",                  # unit present
    "Total Fat 18 g",
    "Protein (g) 19 2.4",             # unit in header, two columns
    "Protein (g) 9",
    "Total Fat 17.1 5.3",             # two columns
])
def test_no_false_unit_misread_flag(svc, text):
    assert svc.find_possible_unit_misreads(text) == {}

@pytest.mark.parametrize("line, field", [
    ("Protein -6g", "protein_g"),
    ("Energy -450 kcal", "energy_kcal"),
    ("Sodium −320 mg", "sodium_mg"),
    ("Total Fat -0.2 g", "total_fat_g"),
])
def test_negative_ocr_amount_is_not_silently_made_positive(svc, line, field):
    assert svc.extract_nutrition(line)[field] is None


def test_spaced_label_separator_is_supported(svc):
    assert svc.extract_nutrition("Protein - 6g")["protein_g"] == 6
