
from app.extensions import db
from app.models import (
    FoodProduct,
    DietaryProfile,
    ProductNutrition,
    User,
)
from app.services.nutrition_service import NutritionService


# =====================================
# HELPER FUNCTIONS
# =====================================

def create_product(user_id, ingredients):
    product = FoodProduct(
        user_id=user_id,
        product_name="Test Food Product",
        manufacturer="Test Manufacturer",
        ingredients_text=ingredients,
        source_type="user_uploaded",
    )

    db.session.add(product)
    db.session.commit()

    return product.product_id


def create_profile(user_id, excluded, consent=True):
    profile = DietaryProfile(
        user_id=user_id,
        dietary_considerations="Vegetarian",
        food_preferences="Plant-based",
        excluded_ingredients=excluded,
        consent_given=consent,
    )

    db.session.add(profile)
    db.session.commit()


def valid_nutrition_form():
    return {
        "energy_kcal": "120",
        "carbohydrates_g": "20",
        "total_sugars_g": "5",
        "added_sugars_g": "2",
        "protein_g": "3",
        "total_fat_g": "4",
        "saturated_fat_g": "1",
        "trans_fat_g": "0",
        "sodium_mg": "100",
        "basis": "per_100g",
        "serving_size_g": "",
    }


# =====================================
# PRODUCT DETAIL TESTS
# =====================================

def test_user_can_view_own_product(
    app, login_user, normal_user
):
    with app.app_context():
        product_id = create_product(
            normal_user,
            "Milk, Sugar, Cocoa"
        )

    response = login_user.get(
        f"/products/{product_id}"
    )

    assert response.status_code == 200
    assert b"Test Food Product" in response.data


def test_user_cannot_view_another_users_product(
    app, login_user, normal_user
):
    with app.app_context():
        other_user = User(
            name="Other User",
            email="product_other@example.com",
            role="user",
            email_verified=True,
        )
        other_user.set_password("OtherTest123!")

        db.session.add(other_user)
        db.session.commit()

        product_id = create_product(
            other_user.user_id,
            "Milk, Sugar"
        )

    response = login_user.get(
        f"/products/{product_id}"
    )

    assert response.status_code == 404


def test_product_detail_detects_excluded_ingredients(
    app, login_user, normal_user
):
    with app.app_context():
        product_id = create_product(
            normal_user,
            "Milk, Sugar, Cocoa"
        )

        create_profile(
            normal_user,
            "milk, peanut"
        )

    response = login_user.get(
        f"/products/{product_id}"
    )

    assert response.status_code == 200
    assert b"Matching ingredient terms found" in response.data
    assert b"milk" in response.data
    assert b"Excluded terms not found in extracted text" in response.data
    assert b"peanut" in response.data


def test_product_detail_matching_is_case_insensitive(
    app, login_user, normal_user
):
    with app.app_context():
        product_id = create_product(
            normal_user,
            "MILK, SUGAR, COCOA"
        )

        create_profile(
            normal_user,
            "milk"
        )

    response = login_user.get(
        f"/products/{product_id}"
    )

    assert response.status_code == 200
    assert b"Matching ingredient terms found" in response.data


def test_product_detail_ignores_profile_without_consent(
    app, login_user, normal_user
):
    with app.app_context():
        product_id = create_product(
            normal_user,
            "Milk, Sugar, Cocoa"
        )

        create_profile(
            normal_user,
            "milk",
            consent=False
        )

    response = login_user.get(
        f"/products/{product_id}"
    )

    assert response.status_code == 200
    assert b"Matching ingredient terms found" not in response.data
    assert b"Create Dietary Profile" in response.data


# =====================================
# NUTRITION SAVING TESTS
# =====================================

def test_user_can_save_product_nutrition(
    app, login_user, normal_user
):
    with app.app_context():
        product_id = create_product(
            normal_user,
            "Milk, Sugar"
        )

    response = login_user.post(
        f"/products/{product_id}/save-nutrition",
        data=valid_nutrition_form()
    )

    assert response.status_code == 302

    with app.app_context():
        record = ProductNutrition.query.filter_by(
            product_id=product_id
        ).first()

        assert record is not None
        assert record.energy_kcal == 120
        assert record.protein_g == 3
        assert record.basis == "per_100g"
        assert record.extraction_status == "user_reviewed_ocr"


def test_user_cannot_save_nutrition_for_another_users_product(
    app, login_user, normal_user
):
    with app.app_context():
        other_user = User(
            name="Nutrition Other User",
            email="nutrition_other@example.com",
            role="user",
            email_verified=True,
        )
        other_user.set_password("OtherTest123!")

        db.session.add(other_user)
        db.session.commit()

        product_id = create_product(
            other_user.user_id,
            "Other Product"
        )

    response = login_user.post(
        f"/products/{product_id}/save-nutrition",
        data=valid_nutrition_form()
    )

    assert response.status_code == 404


def test_user_cannot_save_nutrition_for_missing_product(
    login_user
):
    response = login_user.post(
        "/products/99999/save-nutrition",
        data=valid_nutrition_form()
    )

    assert response.status_code == 404


def test_nutrition_save_rejects_empty_values(
    app, login_user, normal_user
):
    with app.app_context():
        product_id = create_product(
            normal_user,
            "Empty Nutrition Product"
        )

    data = valid_nutrition_form()

    for field in (
        "energy_kcal",
        "carbohydrates_g",
        "total_sugars_g",
        "added_sugars_g",
        "protein_g",
        "total_fat_g",
        "saturated_fat_g",
        "trans_fat_g",
        "sodium_mg",
    ):
        data[field] = ""

    response = login_user.post(
        f"/products/{product_id}/save-nutrition",
        data=data,
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"All nutrition fields are empty" in response.data

    with app.app_context():
        assert ProductNutrition.query.filter_by(
            product_id=product_id
        ).first() is None


def test_nutrition_save_rejects_negative_values(
    app, login_user, normal_user
):
    with app.app_context():
        product_id = create_product(
            normal_user,
            "Negative Nutrition Product"
        )

    data = valid_nutrition_form()
    data["energy_kcal"] = "-10"

    response = login_user.post(
        f"/products/{product_id}/save-nutrition",
        data=data,
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Invalid value for energy kcal" in response.data

    with app.app_context():
        assert ProductNutrition.query.filter_by(
            product_id=product_id
        ).first() is None


def test_nutrition_save_requires_serving_size(
    app, login_user, normal_user
):
    with app.app_context():
        product_id = create_product(
            normal_user,
            "Serving Size Product"
        )

    data = valid_nutrition_form()
    data["basis"] = "per_serving"
    data["serving_size_g"] = ""

    response = login_user.post(
        f"/products/{product_id}/save-nutrition",
        data=data,
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"serving size" in response.data.lower()

    with app.app_context():
        assert ProductNutrition.query.filter_by(
            product_id=product_id
        ).first() is None


def test_nutrition_save_updates_existing_record(
    app, login_user, normal_user
):
    with app.app_context():
        product_id = create_product(
            normal_user,
            "Nutrition Update Product"
        )

    first_response = login_user.post(
        f"/products/{product_id}/save-nutrition",
        data=valid_nutrition_form()
    )

    assert first_response.status_code == 302

    with app.app_context():
        original = ProductNutrition.query.filter_by(
            product_id=product_id
        ).first()

        original_id = original.nutrition_id

    updated_data = valid_nutrition_form()
    updated_data["energy_kcal"] = "150"
    updated_data["protein_g"] = "5"

    second_response = login_user.post(
        f"/products/{product_id}/save-nutrition",
        data=updated_data
    )

    assert second_response.status_code == 302

    with app.app_context():
        records = ProductNutrition.query.filter_by(
            product_id=product_id
        ).all()

        assert len(records) == 1
        assert records[0].nutrition_id == original_id
        assert records[0].energy_kcal == 150
        assert records[0].protein_g == 5


# =====================================
# NUTRITION CONSISTENCY TESTS
# =====================================

def test_nutrition_save_rejects_sugars_exceeding_carbohydrates(
    app, login_user, normal_user
):
    with app.app_context():
        product_id = create_product(
            normal_user, "Sugar Test Product"
        )

    data = valid_nutrition_form()
    data["carbohydrates_g"] = "5"
    data["total_sugars_g"] = "10"

    response = login_user.post(
        f"/products/{product_id}/save-nutrition",
        data=data,
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Total sugars cannot be greater than carbohydrates" in response.data

    with app.app_context():
        assert ProductNutrition.query.filter_by(
            product_id=product_id
        ).first() is None


def test_nutrition_save_rejects_added_sugars_exceeding_total_sugars(
    app, login_user, normal_user
):
    with app.app_context():
        product_id = create_product(
            normal_user, "Added Sugar Test Product"
        )

    data = valid_nutrition_form()
    data["total_sugars_g"] = "5"
    data["added_sugars_g"] = "8"

    response = login_user.post(
        f"/products/{product_id}/save-nutrition",
        data=data,
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Added sugars cannot be greater than total sugars" in response.data

    with app.app_context():
        assert ProductNutrition.query.filter_by(
            product_id=product_id
        ).first() is None


def test_nutrition_save_rejects_saturated_fat_exceeding_total_fat(
    app, login_user, normal_user
):
    with app.app_context():
        product_id = create_product(
            normal_user, "Fat Test Product"
        )

    data = valid_nutrition_form()
    data["total_fat_g"] = "3"
    data["saturated_fat_g"] = "5"

    response = login_user.post(
        f"/products/{product_id}/save-nutrition",
        data=data,
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Saturated fat cannot be greater than total fat" in response.data

    with app.app_context():
        assert ProductNutrition.query.filter_by(
            product_id=product_id
        ).first() is None


def test_nutrition_save_rejects_unusually_high_protein(
    app, login_user, normal_user
):
    with app.app_context():
        product_id = create_product(
            normal_user, "High Protein Test Product"
        )

    data = valid_nutrition_form()
    data["protein_g"] = "60"

    response = login_user.post(
        f"/products/{product_id}/save-nutrition",
        data=data,
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Protein value is unusually high" in response.data

    with app.app_context():
        assert ProductNutrition.query.filter_by(
            product_id=product_id
        ).first() is None


def test_nutrition_save_rejects_invalid_basis(
    app, login_user, normal_user
):
    with app.app_context():
        product_id = create_product(
            normal_user, "Invalid Basis Test Product"
        )

    data = valid_nutrition_form()
    data["basis"] = "invalid_basis"

    response = login_user.post(
        f"/products/{product_id}/save-nutrition",
        data=data,
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Please select the nutrition measurement basis" in response.data

    with app.app_context():
        assert ProductNutrition.query.filter_by(
            product_id=product_id
        ).first() is None


def test_nutrition_save_accepts_valid_per_serving_values(
    app, login_user, normal_user
):
    with app.app_context():
        product_id = create_product(
            normal_user, "Per Serving Test Product"
        )

    data = valid_nutrition_form()
    data["basis"] = "per_serving"
    data["serving_size_g"] = "50"
    data["protein_g"] = "10"
    data["carbohydrates_g"] = "15"
    data["total_sugars_g"] = "5"
    data["added_sugars_g"] = "2"
    data["total_fat_g"] = "4"
    data["saturated_fat_g"] = "1"

    response = login_user.post(
        f"/products/{product_id}/save-nutrition",
        data=data
    )

    assert response.status_code == 302

    with app.app_context():
        record = ProductNutrition.query.filter_by(
            product_id=product_id
        ).first()

        assert record is not None
        assert record.basis == "per_serving"
        assert record.serving_size_g == 50
        assert record.protein_g == 10


# =====================================
# NUTRITION RETRIEVAL TESTS
# =====================================

def test_get_product_nutrition_returns_none_when_missing(
    app, normal_user
):
    with app.app_context():
        product_id = create_product(
            normal_user,
            "Product Without Nutrition"
        )

        result = NutritionService().get_product_nutrition(product_id)

        assert result is None


def test_get_product_nutrition_returns_saved_per_100g_values(
    app, normal_user
):
    with app.app_context():
        product_id = create_product(
            normal_user,
            "Per 100g Retrieval Product"
        )

        record = ProductNutrition(
            product_id=product_id,
            basis="per_100g",
            serving_size_g=None,
            energy_kcal=120,
            carbohydrates_g=20,
            total_sugars_g=5,
            added_sugars_g=2,
            protein_g=3,
            total_fat_g=4,
            saturated_fat_g=1,
            trans_fat_g=0,
            sodium_mg=100,
            extraction_status="user_reviewed_ocr",
            source_text="Energy 120 kcal"
        )

        db.session.add(record)
        db.session.commit()

        result = NutritionService().get_product_nutrition(product_id)

        assert result is not None
        assert result["product_id"] == product_id
        assert result["basis"] == "per_100g"
        assert result["energy_kcal"] == 120
        assert result["carbohydrates_g"] == 20
        assert result["protein_g"] == 3
        assert result["total_fat_g"] == 4
        assert result["source_text"] == "Energy 120 kcal"
        assert result["extraction_status"] == "user_reviewed_ocr"


def test_get_product_nutrition_preserves_per_serving_values(
    app, normal_user
):
    with app.app_context():
        product_id = create_product(
            normal_user,
            "Per Serving Retrieval Product"
        )

        record = ProductNutrition(
            product_id=product_id,
            basis="per_serving",
            serving_size_g=50,
            energy_kcal=60,
            carbohydrates_g=10,
            total_sugars_g=2.5,
            added_sugars_g=1,
            protein_g=1.5,
            total_fat_g=2,
            saturated_fat_g=0.5,
            trans_fat_g=0,
            sodium_mg=50,
            extraction_status="user_reviewed_ocr",
            source_text="Energy 60 kcal per serving"
        )

        db.session.add(record)
        db.session.commit()

        result = NutritionService().get_product_nutrition(product_id)

        assert result is not None
        assert result["basis"] == "per_serving"
        assert result["serving_size_g"] == 50

        # Original stored values remain unchanged.
        assert result["energy_kcal"] == 60
        assert result["carbohydrates_g"] == 10
        assert result["protein_g"] == 1.5
        assert result["total_fat_g"] == 2

        # Validation uses per-100-g equivalents.
        assert result["validation"]["complete"] is True
        assert result["requires_manual_review"] is False


def test_get_product_nutrition_returns_validation_metadata(
    app, normal_user
):
    with app.app_context():
        product_id = create_product(
            normal_user,
            "Nutrition Metadata Product"
        )

        record = ProductNutrition(
            product_id=product_id,
            basis="per_100g",
            serving_size_g=None,
            energy_kcal=120,
            carbohydrates_g=20,
            total_sugars_g=5,
            added_sugars_g=2,
            protein_g=3,
            total_fat_g=4,
            saturated_fat_g=1,
            trans_fat_g=0,
            sodium_mg=100,
            extraction_status="user_reviewed_ocr",
            source_text="Test nutrition source"
        )

        db.session.add(record)
        db.session.commit()

        result = NutritionService().get_product_nutrition(product_id)

        assert "validation" in result
        assert "warnings" in result
        assert "requires_manual_review" in result
        assert result["validation"]["missing_fields"] == []
        assert result["validation"]["warnings"] == []
        assert result["validation"]["complete"] is True
        assert result["requires_manual_review"] is False


def test_get_product_nutrition_detects_missing_required_fields(
    app, normal_user
):
    with app.app_context():
        product_id = create_product(
            normal_user,
            "Incomplete Nutrition Product"
        )

        record = ProductNutrition(
            product_id=product_id,
            basis="per_100g",
            energy_kcal=None,
            carbohydrates_g=20,
            total_sugars_g=5,
            added_sugars_g=2,
            protein_g=3,
            total_fat_g=4,
            saturated_fat_g=1,
            trans_fat_g=0,
            sodium_mg=100
        )

        db.session.add(record)
        db.session.commit()

        result = NutritionService().get_product_nutrition(product_id)

        assert "energy_kcal" in result["validation"]["missing_fields"]
        assert result["validation"]["complete"] is False
        assert result["requires_manual_review"] is True


def test_get_product_nutrition_detects_energy_mismatch(
    app, normal_user
):
    with app.app_context():
        product_id = create_product(
            normal_user,
            "Energy Mismatch Product"
        )

        record = ProductNutrition(
            product_id=product_id,
            basis="per_100g",
            energy_kcal=300,
            carbohydrates_g=20,
            total_sugars_g=5,
            added_sugars_g=2,
            protein_g=3,
            total_fat_g=4,
            saturated_fat_g=1,
            trans_fat_g=0,
            sodium_mg=100
        )

        db.session.add(record)
        db.session.commit()

        result = NutritionService().get_product_nutrition(product_id)

        assert any(
            "Energy does not match" in warning
            for warning in result["warnings"]
        )
        assert result["validation"]["complete"] is False
        assert result["requires_manual_review"] is True
