from app.extensions import db
from app.models import FoodProduct, ProductNutrition

from functools import cached_property


class ProductService:

    @cached_property
    def ingredient_ocr(self):
        from app.services.ocr_service import OCRService
        return OCRService()

    @cached_property
    def nutrition_ocr(self):
        from app.services.nutrition_ocr_service import NutritionOCRService
        return NutritionOCRService()

    @cached_property
    def nutrition_service(self):
        from app.services.nutrition_service import NutritionService
        return NutritionService()

    def analyze_label_images(
        self,
        ingredient_image_path,
        nutrition_image_path
    ):
        """Analyze ingredient and nutrition label images."""

        ingredient_result = self.ingredient_ocr.analyze_image(
            ingredient_image_path
        )

        nutrition_result = self.nutrition_ocr.extract_from_image(
            nutrition_image_path
        )

        return {
            "ingredient_analysis": ingredient_result,
            "nutrition_analysis": nutrition_result
        }

    def analyze_label_texts(self, ingredient_text, nutrition_candidates):
        return {
            "ingredient_analysis": self.ingredient_ocr.analyze_text(ingredient_text),
            "nutrition_analysis": self.nutrition_ocr.extract_from_text_candidates(nutrition_candidates),
        }

    def create_product(
        self,
        user_id,
        product_name,
        manufacturer=None,
        barcode=None,
        ingredients_text=None
    ):
        """Create a product owned by the specified user."""

        if not user_id:
            raise ValueError("A valid user account is required.")

        if not product_name or not product_name.strip():
            raise ValueError("Product name is required.")

        product = FoodProduct(
            user_id=user_id,
            product_name=product_name.strip(),
            manufacturer=manufacturer.strip() if manufacturer else None,
            barcode=barcode.strip() if barcode else None,
            ingredients_text=ingredients_text,
            source_type="user_uploaded"
        )

        try:
            db.session.add(product)
            db.session.commit()

        except Exception:
            db.session.rollback()
            raise

        return product

    def save_confirmed_nutrition(
        self,
        user_id,
        product_id,
        nutrition,
        basis,
        serving_size_g=None,
        source_text=None
    ):
        """Save nutrition only after user review."""

        product = self.get_owned_product(
            user_id,
            product_id
        )

        if product is None:
            raise ValueError("Product not found.")

        return self.nutrition_service.save_product_nutrition(
            product_id=product_id,
            nutrition=nutrition,
            basis=basis,
            serving_size_g=serving_size_g,
            extraction_status="user_reviewed_ocr",
            source_text=source_text
        )

    def get_owned_product(self, user_id, product_id):
        """Prevent access to another user's product."""

        return FoodProduct.query.filter_by(
            product_id=product_id,
            user_id=user_id
        ).first()

    def get_user_products(self, user_id, search=None):
        """Return products belonging only to this user."""

        query = FoodProduct.query.filter_by(user_id=user_id)
        if search:
            query = query.filter(FoodProduct.product_name.icontains(search, autoescape=True))
        return query.order_by(FoodProduct.created_at.desc()).all()

    def delete_product(self, user_id, product_id):
        """Delete only a product owned by this user."""

        product = self.get_owned_product(
            user_id,
            product_id
        )

        if product is None:
            return False

        db.session.delete(product)
        db.session.commit()

        return True
