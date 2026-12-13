
import pytest

from app.services.nutrition_ocr_service import NutritionOCRService


@pytest.fixture
def svc():
    return NutritionOCRService()


def make_candidate(text, score=10):
    return {
        "text": text,
        "region": "full_image",
        "variant_index": 0,
        "config": "--oem 3 --psm 6",
        "score": score,
    }


def test_strong_agreement_returns_consistent_values(svc):
    candidates = [
        make_candidate("Sodium 320 mg"),
        make_candidate("Sodium 320 mg"),
        make_candidate("Sodium 320 mg"),
    ]

    best = svc.nutrition_service.extract_nutrition(
        candidates[0]["text"]
    )

    values, votes = svc._vote_on_fields(candidates, best)

    assert values["sodium_mg"] == 320
    assert votes["sodium_mg"] == (3, 3)


def test_conflicting_sodium_values_are_visible_in_votes(svc):
    candidates = [
        make_candidate("Sodium 320 mg"),
        make_candidate("Sodium 320 mg"),
        make_candidate("Sodium 20 mg"),
    ]

    best = svc.nutrition_service.extract_nutrition(
        candidates[0]["text"]
    )

    values, votes = svc._vote_on_fields(candidates, best)

    assert values["sodium_mg"] == 320
    assert votes["sodium_mg"] == (2, 3)


def test_weak_agreement_is_visible_in_votes(svc):
    candidates = [
        make_candidate("Protein 6 g"),
        make_candidate("Protein 7 g"),
        make_candidate("Protein 8 g"),
        make_candidate("Protein 9 g"),
    ]

    best = svc.nutrition_service.extract_nutrition(
        candidates[0]["text"]
    )

    values, votes = svc._vote_on_fields(candidates, best)

    assert values["protein_g"] == 6
    assert votes["protein_g"] == (1, 4)


def test_unit_misread_detection_is_preserved(svc):
    candidates = [
        make_candidate("Total Fat 189"),
        make_candidate("Total Fat 189"),
    ]

    nutrition = {"total_fat_g": 189}

    flagged = svc._find_unit_misread_fields(
        candidates,
        nutrition
    )

    assert "total_fat_g" in flagged


def test_missing_values_remain_none(svc):
    candidates = [
        make_candidate("Energy 450 kcal"),
        make_candidate("Energy 450 kcal"),
    ]

    best = svc.nutrition_service.extract_nutrition(
        candidates[0]["text"]
    )

    values, votes = svc._vote_on_fields(candidates, best)

    assert values["sodium_mg"] is None
    assert votes["sodium_mg"] == (0, 0)


def test_voting_does_not_automatically_correct_values(svc):
    candidates = [
        make_candidate("Sodium 20 mg"),
        make_candidate("Sodium 20 mg"),
        make_candidate("Sodium 320 mg"),
    ]

    best = svc.nutrition_service.extract_nutrition(
        candidates[0]["text"]
    )

    values, _ = svc._vote_on_fields(candidates, best)

    assert values["sodium_mg"] == 20


# -------------------------------------------------------
# OCR reliability checks
# -------------------------------------------------------

def test_unanimous_reading_is_not_flagged(svc):
    votes = {
        "sodium_mg": (10, 10),
        "protein_g": (8, 8),
    }

    flagged = svc._find_unreliable_fields(votes)

    assert flagged == set()


def test_sodium_disagreement_is_flagged(svc):
    votes = {
        "sodium_mg": (2, 3),
    }

    flagged = svc._find_unreliable_fields(votes)

    assert "sodium_mg" in flagged


def test_weak_agreement_is_flagged(svc):
    votes = {
        "protein_g": (1, 4),
    }

    flagged = svc._find_unreliable_fields(votes)

    assert "protein_g" in flagged


def test_any_disagreement_requires_review(svc):
    votes = {
        "energy_kcal": (9, 10),
        "sodium_mg": (10, 10),
    }

    flagged = svc._find_unreliable_fields(votes)

    assert flagged == {"energy_kcal"}


def test_missing_field_is_not_treated_as_agreement(svc):
    votes = {
        "sodium_mg": (0, 0),
    }

    flagged = svc._find_unreliable_fields(votes)

    assert "sodium_mg" in flagged
