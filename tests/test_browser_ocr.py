import json

import pytest

from app.extensions import db
from app.models import AnalysisHistory, FoodProduct
from app.services.ocr_service import OCRService
from app.services.nutrition_ocr_service import NutritionOCRService

INGREDIENTS = "Ingredients: wheat flour, sugar, salt. Contains: Wheat. May contain: Milk."
NUTRITION = "Nutrition Information per 100 g\nEnergy 120 kcal\nCarbohydrate 20 g\nProtein 3 g\nTotal Fat 4 g"


def test_browser_text_uses_same_analyzer_without_native_ocr(app, monkeypatch):
    import app.services.ocr_service as ocr_module
    monkeypatch.setattr(ocr_module, "cv2", None)
    monkeypatch.setattr(ocr_module, "pytesseract", None)
    with app.app_context():
        result = OCRService().analyze_text(INGREDIENTS)
    assert "wheat flour" in result["ingredient_text"].lower()
    assert "Wheat" in result["allergen_declarations"]["contains"]
    assert "Milk" in result["allergen_declarations"]["may_contain"]


def test_nutrition_browser_ocr_retains_manual_review():
    service = NutritionOCRService()
    result = service.extract_from_text_candidates([NUTRITION, NUTRITION])
    assert result["nutrition"]["energy_kcal"] == 120
    assert result["validation"]["requires_manual_review"]


def test_browser_ocr_rejects_malformed_candidates():
    service = NutritionOCRService()
    with pytest.raises(ValueError):
        service.extract_from_text_candidates({"text": NUTRITION})
    with pytest.raises(ValueError):
        service.extract_from_text_candidates(["X" * 40001])


def test_browser_upload_keeps_history_and_pdf(app, login_user, normal_user, tmp_path):
    app.config.update(BROWSER_OCR=True, REPORT_FOLDER=str(tmp_path))
    response = login_user.post("/analyzer/", data={
        "label_filename": "example.png", "label_ocr_text": INGREDIENTS,
    })
    assert response.status_code == 200
    with app.app_context():
        history = AnalysisHistory.query.filter_by(user_id=normal_user).one()
        assert history.ocr_extracted_text
        assert history.pdf_filename
        filename = history.pdf_filename
    response = login_user.get(f"/analyzer/download/{filename}")
    assert response.status_code == 200
    assert response.data.startswith(b"%PDF")


def test_browser_product_upload_preserves_manual_review(app, login_user, normal_user):
    app.config["BROWSER_OCR"] = True
    response = login_user.post("/products/upload", data={
        "product_name": "Test Label",
        "ingredient_filename": "label.png",
        "nutrition_filename": "nutrition.png",
        "ingredient_ocr_text": INGREDIENTS,
        "nutrition_ocr_candidates": json.dumps([NUTRITION, NUTRITION]),
    })
    assert response.status_code == 200
    with app.app_context():
        assert FoodProduct.query.filter_by(user_id=normal_user, product_name="Test Label").count() == 1


def test_browser_forms_include_local_assets_only_when_enabled(app, login_user):
    native = login_user.get("/analyzer/")
    assert b"browser-ocr.js" not in native.data
    app.config["BROWSER_OCR"] = True
    browser = login_user.get("/analyzer/")
    assert b"browser-ocr.js" in browser.data
    assert b"vendor/ocr/tesseract.min.js" in browser.data


def test_browser_report_storage_requires_owner(app, login_user, normal_user, admin_user, tmp_path, monkeypatch):
    import app.routes.analyzer as routes
    store = {}
    app.config.update(BROWSER_OCR=True, REPORTS_KV=True, REPORT_FOLDER=str(tmp_path))
    monkeypatch.setattr(routes, "save_report", lambda name, path: store.__setitem__(name, open(path, "rb").read()))
    monkeypatch.setattr(routes, "load_report", lambda name: store.get(name))
    response = login_user.post("/analyzer/", data={"label_filename": "example.png", "label_ocr_text": INGREDIENTS})
    assert response.status_code == 200
    filename = next(iter(store))
    assert not (tmp_path / filename).exists()
    response = login_user.get(f"/analyzer/download/{filename}")
    assert response.status_code == 200 and response.data.startswith(b"%PDF")
    assert "no-store" in response.headers["Cache-Control"]
    other = app.test_client()
    with other.session_transaction() as session:
        session["_user_id"] = str(admin_user)
        session["_fresh"] = True
    with app.app_context():
        assert other.get(f"/analyzer/download/{filename}").status_code == 403
