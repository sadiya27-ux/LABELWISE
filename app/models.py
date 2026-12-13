
from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from app.extensions import db


def utc_now():
    return datetime.now(timezone.utc)


# 1. USERS TABLE
class User(UserMixin, db.Model):

    __tablename__ = "users"

    user_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user")
    created_at = db.Column(db.DateTime, default=utc_now)

    # EMAIL VERIFICATION
    # Existing accounts remain verified by default.
    email_verified = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    verification_token = db.Column(
        db.String(255),
        nullable=True,
        unique=True
    )

    verification_token_expiry = db.Column(
        db.DateTime,
        nullable=True
    )

    analyses = db.relationship(
        "AnalysisHistory",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    feedback = db.relationship(
        "Feedback",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    dietary_profile = db.relationship(
        "DietaryProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan"
    )

    def get_id(self):
        return str(self.user_id)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


# 2. INGREDIENT CATEGORY TABLE
class IngredientCategory(db.Model):

    __tablename__ = "ingredient_categories"

    category_id = db.Column(db.Integer, primary_key=True)
    category_name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text)

    ingredients = db.relationship(
        "Ingredient",
        back_populates="category"
    )


# 3. RISK CLASSIFICATION TABLE
class RiskClassification(db.Model):

    __tablename__ = "risk_classifications"

    risk_id = db.Column(db.Integer, primary_key=True)
    classification_name = db.Column(db.String(50), unique=True, nullable=False)
    description = db.Column(db.Text)
    classification_criteria = db.Column(db.Text)


# 4. INGREDIENT TABLE
class Ingredient(db.Model):

    __tablename__ = "ingredients"

    ingredient_id = db.Column(db.Integer, primary_key=True)
    ingredient_name = db.Column(db.String(150), unique=True, nullable=False)
    additive_code = db.Column(db.String(30))

    category_id = db.Column(
        db.Integer,
        db.ForeignKey("ingredient_categories.category_id")
    )

    description = db.Column(db.Text)
    food_purpose = db.Column(db.Text)
    health_concerns = db.Column(db.Text)
    regulatory_information = db.Column(db.Text)

    risk_id = db.Column(
        db.Integer,
        db.ForeignKey("risk_classifications.risk_id"),
        nullable=True
    )

    risk_classification = db.relationship("RiskClassification")

    data_status = db.Column(
        db.String(30),
        default="starter",
        nullable=False
    )

    category = db.relationship(
        "IngredientCategory",
        back_populates="ingredients"
    )

    aliases = db.relationship(
        "IngredientAlias",
        back_populates="ingredient",
        cascade="all, delete-orphan"
    )

    allergen_links = db.relationship(
        "IngredientAllergen",
        back_populates="ingredient",
        cascade="all, delete-orphan"
    )

    reference_links = db.relationship(
        "IngredientReference",
        back_populates="ingredient",
        cascade="all, delete-orphan"
    )


# 5. INGREDIENT ALIASES TABLE
class IngredientAlias(db.Model):

    __tablename__ = "ingredient_aliases"

    alias_id = db.Column(db.Integer, primary_key=True)

    ingredient_id = db.Column(
        db.Integer,
        db.ForeignKey("ingredients.ingredient_id"),
        nullable=False
    )

    alias_name = db.Column(db.String(150), unique=True, nullable=False)

    ingredient = db.relationship(
        "Ingredient",
        back_populates="aliases"
    )


# 6. ALLERGEN TABLE
class Allergen(db.Model):

    __tablename__ = "allergens"

    allergen_id = db.Column(db.Integer, primary_key=True)
    allergen_name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text)

    ingredient_links = db.relationship(
        "IngredientAllergen",
        back_populates="allergen",
        cascade="all, delete-orphan"
    )


# 7. INGREDIENT-ALLERGEN RELATIONSHIP TABLE
class IngredientAllergen(db.Model):

    __tablename__ = "ingredient_allergens"

    id = db.Column(db.Integer, primary_key=True)

    ingredient_id = db.Column(
        db.Integer,
        db.ForeignKey("ingredients.ingredient_id"),
        nullable=False
    )

    allergen_id = db.Column(
        db.Integer,
        db.ForeignKey("allergens.allergen_id"),
        nullable=False
    )

    relationship_type = db.Column(db.String(30), default="direct")

    __table_args__ = (
        db.UniqueConstraint(
            "ingredient_id",
            "allergen_id",
            name="unique_ingredient_allergen"
        ),
    )

    ingredient = db.relationship(
        "Ingredient",
        back_populates="allergen_links"
    )

    allergen = db.relationship(
        "Allergen",
        back_populates="ingredient_links"
    )


# 8. REFERENCES TABLE
class Reference(db.Model):

    __tablename__ = "references"

    reference_id = db.Column(db.Integer, primary_key=True)
    source_name = db.Column(db.String(150), nullable=False)
    title = db.Column(db.String(250), nullable=False)
    source_url = db.Column(db.String(500), unique=True, nullable=False)
    jurisdiction = db.Column(db.String(100))

    ingredient_links = db.relationship(
        "IngredientReference",
        back_populates="reference",
        cascade="all, delete-orphan"
    )


# 9. INGREDIENT-REFERENCE RELATIONSHIP TABLE
class IngredientReference(db.Model):

    __tablename__ = "ingredient_references"

    id = db.Column(db.Integer, primary_key=True)

    ingredient_id = db.Column(
        db.Integer,
        db.ForeignKey("ingredients.ingredient_id"),
        nullable=False
    )

    reference_id = db.Column(
        db.Integer,
        db.ForeignKey("references.reference_id"),
        nullable=False
    )

    reference_purpose = db.Column(db.Text, nullable=True)

    __table_args__ = (
        db.UniqueConstraint(
            "ingredient_id",
            "reference_id",
            name="unique_ingredient_reference"
        ),
    )

    ingredient = db.relationship(
        "Ingredient",
        back_populates="reference_links"
    )

    reference = db.relationship(
        "Reference",
        back_populates="ingredient_links"
    )


# 10. ANALYSIS HISTORY TABLE
class AnalysisHistory(db.Model):

    __tablename__ = "analysis_history"

    analysis_id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False
    )

    input_method = db.Column(db.String(20), nullable=False)
    original_input = db.Column(db.Text, nullable=False)
    ocr_extracted_text = db.Column(db.Text)
    declared_contains = db.Column(db.Text)
    declared_may_contain = db.Column(db.Text)
    pdf_filename = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=utc_now)

    user = db.relationship(
        "User",
        back_populates="analyses"
    )

    details = db.relationship(
        "AnalysisDetail",
        back_populates="analysis",
        cascade="all, delete-orphan"
    )


# 11. ANALYSIS DETAILS TABLE
class AnalysisDetail(db.Model):

    __tablename__ = "analysis_details"

    detail_id = db.Column(db.Integer, primary_key=True)

    analysis_id = db.Column(
        db.Integer,
        db.ForeignKey("analysis_history.analysis_id"),
        nullable=False
    )

    ingredient_id = db.Column(
        db.Integer,
        db.ForeignKey("ingredients.ingredient_id"),
        nullable=True
    )

    entered_name = db.Column(db.String(200), nullable=False)
    identification_status = db.Column(db.String(30), default="identified")
    match_method = db.Column(db.String(30))
    predicted_category = db.Column(db.String(100))
    prediction_confidence = db.Column(db.Float)

    risk_id = db.Column(
        db.Integer,
        db.ForeignKey("risk_classifications.risk_id"),
        nullable=True
    )

    result_explanation = db.Column(db.Text)

    analysis = db.relationship(
        "AnalysisHistory",
        back_populates="details"
    )

    ingredient = db.relationship("Ingredient")


# 12. FEEDBACK TABLE
class Feedback(db.Model):

    __tablename__ = "feedback"

    feedback_id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False
    )

    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now)

    user = db.relationship(
        "User",
        back_populates="feedback"
    )


# 13. DIETARY PROFILE TABLE
class DietaryProfile(db.Model):

    __tablename__ = "dietary_profiles"

    profile_id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        unique=True,
        nullable=False
    )

    dietary_considerations = db.Column(db.Text)

    food_preferences = db.Column(db.Text)

    excluded_ingredients = db.Column(db.Text)

    consent_given = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    updated_at = db.Column(
        db.DateTime,
        default=utc_now,
        onupdate=utc_now
    )

    user = db.relationship(
        "User",
        back_populates="dietary_profile"
    )


# 14. FOOD PRODUCTS TABLE
class FoodProduct(db.Model):

    __tablename__ = "food_products"

    product_id = db.Column(db.Integer, primary_key=True)

    # Owner of the uploaded product
    # Nullable to preserve existing product records
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=True
    )

    user = db.relationship("User")

    product_name = db.Column(
        db.String(200),
        nullable=False
    )

    manufacturer = db.Column(db.String(150))

    barcode = db.Column(db.String(100), unique=True)

    ingredients_text = db.Column(db.Text)

    source_type = db.Column(
        db.String(30),
        default="user_uploaded"
    )

    created_at = db.Column(
        db.DateTime,
        default=utc_now
    )

    nutrition = db.relationship(
        "ProductNutrition",
        back_populates="product",
        uselist=False,
        cascade="all, delete-orphan"
    )


# 15. PRODUCT NUTRITION TABLE
class ProductNutrition(db.Model):

    __tablename__ = "product_nutrition"

    nutrition_id = db.Column(db.Integer, primary_key=True)

    product_id = db.Column(
        db.Integer,
        db.ForeignKey("food_products.product_id"),
        unique=True,
        nullable=False
    )

    basis = db.Column(
        db.String(20),
        nullable=False
    )

    serving_size_g = db.Column(db.Float)

    energy_kcal = db.Column(db.Float)
    carbohydrates_g = db.Column(db.Float)
    total_sugars_g = db.Column(db.Float)
    added_sugars_g = db.Column(db.Float)
    protein_g = db.Column(db.Float)
    total_fat_g = db.Column(db.Float)
    saturated_fat_g = db.Column(db.Float)
    trans_fat_g = db.Column(db.Float)
    sodium_mg = db.Column(db.Float)

    extraction_status = db.Column(
        db.String(30),
        default="manual_or_ocr"
    )

    source_text = db.Column(db.Text)

    product = db.relationship(
        "FoodProduct",
        back_populates="nutrition"
    )
