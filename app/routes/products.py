import os
import uuid
import math
import re
import json

from flask import (
    Blueprint,
    render_template,
    request,
    flash,
    redirect,
    url_for,
    current_app,
    abort
)

from flask_login import login_required, current_user

from app.services.product_service import ProductService
from app.models import DietaryProfile


products = Blueprint(
    "products",
    __name__,
    url_prefix="/products"
)


# =====================================
# COMPARISON NUTRITION FIELDS
# =====================================

COMPARISON_NUTRIENTS = [
    ("energy_kcal", "Energy", "kcal"),
    ("carbohydrates_g", "Carbohydrates", "g"),
    ("total_sugars_g", "Total Sugars", "g"),
    ("added_sugars_g", "Added Sugars", "g"),
    ("protein_g", "Protein", "g"),
    ("total_fat_g", "Total Fat", "g"),
    ("saturated_fat_g", "Saturated Fat", "g"),
    ("trans_fat_g", "Trans Fat", "g"),
    ("sodium_mg", "Sodium", "mg")
]


# =====================================
# NUTRITION NORMALIZATION
# =====================================

def normalize_comparison_nutrition(nutrition):
    """
    Normalize nutrition values to per 100 g.

    Returns None if the measurement basis
    cannot be reliably normalized.
    """

    if not nutrition:
        return None

    basis = nutrition.get("basis")

    if basis == "per_100g":
        factor = 1.0

    elif basis == "per_serving":

        serving_size = nutrition.get("serving_size_g")

        if (
            not isinstance(serving_size, (int, float))
            or isinstance(serving_size, bool)
            or not math.isfinite(serving_size)
            or serving_size <= 0
        ):
            return None

        factor = 100.0 / serving_size

    else:
        return None

    normalized = {}

    for field, _, _ in COMPARISON_NUTRIENTS:

        value = nutrition.get(field)

        if (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
            and value >= 0
        ):
            normalized[field] = round(value * factor, 2)

        else:
            normalized[field] = None

    return normalized


# =====================================
# INGREDIENT NAME NORMALIZATION
# =====================================

def normalize_comparison_ingredient(value):
    """
    Normalize ingredient text for comparison.

    Removes percentages and normalizes whitespace
    and capitalization.

    Does not guess synonyms or correct ingredient names.
    """

    if not value:
        return ""

    value = str(value)

    value = re.sub(
        r"\(\s*\d+(?:\.\d+)?\s*%\s*\)",
        "",
        value
    )

    value = re.sub(
        r"\s+",
        " ",
        value
    )

    return value.strip(" ,.;:-").casefold()


# =====================================
# INGREDIENT SECTION BOUNDARY
# =====================================

def remove_ingredient_section_tail(text):
    """
    Remove recognizable sections that appear after
    the ingredient declaration.
    """

    if not text:
        return ""

    section_pattern = re.compile(
        r"(?:^|[.;\n])\s*"
        r"(?:"
        r"allergen\s+information|"
        r"allergen\s+declaration|"
        r"contains\s+allergens?|"
        r"may\s+contain|"
        r"storage\s+instructions?|"
        r"manufactured\s+by|"
        r"marketed\s+by|"
        r"customer\s+care|"
        r"net\s+weight|"
        r"best\s+before|"
        r"expiry\s+date|"
        r"nutrition(?:al)?[\W_]+information"
        r")\b",
        re.IGNORECASE
    )

    match = section_pattern.search(text)

    if match:
        text = text[:match.start()]

    nutrition_pattern = re.compile(
        r"(?:^|[.;\n])\s*"
        r"(?:"
        r"energy|"
        r"calories|"
        r"carbohydrates?|"
        r"total\s+sugars?|"
        r"added\s+sugars?|"
        r"protein|"
        r"total\s+fat|"
        r"saturated\s+fat|"
        r"trans\s+fat|"
        r"cholesterol|"
        r"sodium"
        r")\s*(?:\(|:|=|\d)",
        re.IGNORECASE
    )

    match = nutrition_pattern.search(text)

    if match:
        text = text[:match.start()]

    return text.strip()


# =====================================
# OCR BRACKET REPAIR
# =====================================

def repair_comparison_ocr_brackets(text):
    """
    Repair limited, recognizable OCR errors involving
    closing square brackets.
    """

    if not text:
        return ""

    # INS 503(ii) J, -> INS 503(ii)],
    text = re.sub(
        r"(?<=\))\s*[Jj](?=\s*[,;])",
        "]",
        text
    )

    # INS 330 J, -> INS 330],
    text = re.sub(
        r"(\bINS\s+\d+(?:\([ivx]+\))?)"
        r"\s+[Jj](?=\s*[,;])",
        r"\1]",
        text,
        flags=re.IGNORECASE
    )

    return text


# =====================================
# EXTRACT INGREDIENT COMPARISON TERMS
# =====================================

def extract_comparison_ingredient_terms(text):
    """
    Extract ingredient entries from OCR text.

    Preserves nested groups such as:
    Raising Agents [INS 500(ii), INS 503(ii)]

    Splits only at top-level commas and semicolons.
    """

    if not text:
        return []

    text = str(text)

    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    # Remove optional INGREDIENTS heading.
    text = re.sub(
        r"^\s*ingredients?\s*[:\-]?\s*",
        "",
        text.strip(),
        count=1,
        flags=re.IGNORECASE
    )

    text = remove_ingredient_section_tail(text)

    if not text:
        return []

    text = repair_comparison_ocr_brackets(text)

    text = re.sub(
        r"\s+",
        " ",
        text
    ).strip()

    if not text:
        return []

    opening_to_closing = {
        "(": ")",
        "[": "]",
        "{": "}"
    }

    closing_to_opening = {
        ")": "(",
        "]": "[",
        "}": "{"
    }

    stack = []
    terms = []
    current = []

    for char in text:

        if char in opening_to_closing:
            stack.append(opening_to_closing[char])

        elif char in closing_to_opening:

            if stack and stack[-1] == char:
                stack.pop()

        if char in ",;" and not stack:

            term = "".join(current).strip()

            if term:
                terms.append(term)

            current = []

        else:
            current.append(char)

    final_term = "".join(current).strip()

    if final_term:
        terms.append(final_term)

    # Remove duplicate entries while preserving order.
    results = []
    seen = set()

    for term in terms:

        term = term.strip(" ,.;:-")

        key = normalize_comparison_ingredient(term)

        if not key or key in seen:
            continue

        seen.add(key)
        results.append(term)

    return results


# =====================================
# COMPARE INGREDIENT TEXT
# =====================================

def compare_ingredient_text(product_a_text, product_b_text):
    """
    Compare OCR-derived ingredient entries.

    Uses exact normalized text matching.
    Does not automatically infer synonyms.
    """

    ingredient_terms_a = extract_comparison_ingredient_terms(
        product_a_text
    )

    ingredient_terms_b = extract_comparison_ingredient_terms(
        product_b_text
    )

    keys_a = {
        normalize_comparison_ingredient(term)
        for term in ingredient_terms_a
    }

    keys_b = {
        normalize_comparison_ingredient(term)
        for term in ingredient_terms_b
    }

    common_ingredients = [
        term
        for term in ingredient_terms_a
        if normalize_comparison_ingredient(term) in keys_b
    ]

    only_in_a = [
        term
        for term in ingredient_terms_a
        if normalize_comparison_ingredient(term) not in keys_b
    ]

    only_in_b = [
        term
        for term in ingredient_terms_b
        if normalize_comparison_ingredient(term) not in keys_a
    ]

    return (
        common_ingredients,
        only_in_a,
        only_in_b
    )


# =====================================
# INGREDIENT OCR READABILITY CHECK
# =====================================

def is_comparison_ingredient_text_readable(text):
    """
    Detect clearly corrupted OCR text.

    This is a basic quality check, not proof
    that the extracted text is accurate.
    """

    if not text:
        return False

    value = str(text).strip()

    if len(value) < 12:
        return False

    lowered = value.casefold()

    suspicious_phrases = [
        "nutrition information",
        "tion information",
        "ingredients information",
        "ng redismtc",
        "occinin",
        "whfat ciqiid"
    ]

    if any(phrase in lowered for phrase in suspicious_phrases):
        return False

    letters = re.findall(r"[A-Za-z]", value)

    if len(letters) < 8:
        return False

    readable_ratio = len(letters) / len(value)

    return readable_ratio >= 0.35


# =====================================
# PRODUCT IMAGE VALIDATION
# =====================================

def allowed_product_file(filename):

    if not filename or "." not in filename:
        return False

    extension = filename.rsplit(".", 1)[1].lower()

    return extension in current_app.config.get(
        "PRODUCT_ALLOWED_EXTENSIONS",
        {"jpg", "jpeg", "png", "webp"}
    )


# =====================================
# PRODUCT UPLOAD PAGE
# =====================================

@products.route("/", methods=["GET"])
@login_required
def index():

    return render_template(
        "product_upload.html"
    )


# =====================================
# SAVED PRODUCTS
# =====================================

@products.route("/saved", methods=["GET"])
@login_required
def saved_products():

    service = ProductService()

    products_list = service.get_user_products(
        current_user.user_id
    )

    return render_template(
        "saved_products.html",
        saved_products=products_list
    )


# =====================================
# UPLOAD AND ANALYZE PRODUCT LABELS
# =====================================

@products.route("/upload", methods=["POST"])
@login_required
def upload():

    product_name = request.form.get(
        "product_name", ""
    ).strip()

    manufacturer = request.form.get(
        "manufacturer", ""
    ).strip()

    barcode = request.form.get(
        "barcode", ""
    ).strip()

    ingredient_image = request.files.get(
        "ingredient_image"
    )

    nutrition_image = request.files.get(
        "nutrition_image"
    )

    if not product_name:

        flash(
            "Product name is required.",
            "danger"
        )

        return redirect(url_for("products.index"))

    for value, label, maximum in (
        (product_name, "Product name", 200),
        (manufacturer, "Manufacturer", 150),
        (barcode, "Barcode", 100),
    ):
        if len(value) > maximum:
            flash(f"{label} must be {maximum} characters or fewer.", "danger")
            return redirect(url_for("products.index"))

    browser_ocr = current_app.config.get("BROWSER_OCR", False)
    ingredient_path = nutrition_path = None

    try:
        service = ProductService()
        if browser_ocr:
            ingredient_text = request.form.get("ingredient_ocr_text", "")
            try:
                nutrition_candidates = json.loads(request.form.get("nutrition_ocr_candidates", "[]"))
            except (ValueError, TypeError):
                raise ValueError("Invalid nutrition scan. Please scan the labels again.")
            if not ingredient_text.strip():
                raise ValueError("Please scan a readable ingredient label.")
            if not allowed_product_file(request.form.get("ingredient_filename", "")):
                raise ValueError("Unsupported ingredient image format.")
            if not allowed_product_file(request.form.get("nutrition_filename", "")):
                raise ValueError("Unsupported nutrition image format.")
            results = service.analyze_label_texts(ingredient_text, nutrition_candidates)
        else:
            if not ingredient_image or not ingredient_image.filename:
                raise ValueError("Please upload the ingredient label image.")
            if not nutrition_image or not nutrition_image.filename:
                raise ValueError("Please upload the nutrition label image.")
            if not allowed_product_file(ingredient_image.filename):
                raise ValueError("Unsupported ingredient image format.")
            if not allowed_product_file(nutrition_image.filename):
                raise ValueError("Unsupported nutrition image format.")
            upload_folder = current_app.config["PRODUCT_UPLOAD_FOLDER"]
            os.makedirs(upload_folder, exist_ok=True)
            ingredient_extension = ingredient_image.filename.rsplit(".", 1)[1].lower()
            nutrition_extension = nutrition_image.filename.rsplit(".", 1)[1].lower()
            ingredient_path = os.path.join(upload_folder, f"{uuid.uuid4().hex}.{ingredient_extension}")
            nutrition_path = os.path.join(upload_folder, f"{uuid.uuid4().hex}.{nutrition_extension}")
            ingredient_image.save(ingredient_path)
            nutrition_image.save(nutrition_path)
            results = service.analyze_label_images(ingredient_path, nutrition_path)

        ingredient_analysis = results["ingredient_analysis"]
        nutrition_analysis = results["nutrition_analysis"]

        current_app.logger.warning(
            "===== NUTRITION OCR DEBUG ====="
        )

        current_app.logger.warning(
            "NUTRITION OCR RESULT: %r",
            nutrition_analysis
        )

        current_app.logger.warning(
            "NUTRITION OCR SOURCE TEXT: %r",
            nutrition_analysis.get("source_text")
        )

        current_app.logger.warning(
            "NUTRITION OCR PARSED VALUES: %r",
            nutrition_analysis.get("nutrition")
        )

        current_app.logger.warning(
            "NUTRITION OCR VALIDATION: %r",
            nutrition_analysis.get("validation")
        )

        current_app.logger.warning(
            "==============================="
        )

        product = service.create_product(
            user_id=current_user.user_id,
            product_name=product_name,
            manufacturer=manufacturer or None,
            barcode=barcode or None,
            ingredients_text=ingredient_analysis.get(
                "ingredient_text"
            )
        )

        return render_template(
            "product_review.html",
            product=product,
            ingredient_analysis=ingredient_analysis,
            nutrition_analysis=nutrition_analysis
        )

    except ValueError as error:

        current_app.logger.warning(
            "Product label validation failed: %s",
            error
        )

        flash(str(error), "danger")

        return redirect(url_for("products.index"))

    except Exception:

        current_app.logger.exception(
            "Product label analysis failed."
        )

        flash(
            "Product analysis failed. Please check the images and try again.",
            "danger"
        )

        return redirect(url_for("products.index"))

    finally:

        for image_path in [
            ingredient_path,
            nutrition_path
        ]:

            try:

                if image_path and os.path.exists(image_path):
                    os.remove(image_path)

            except OSError:

                current_app.logger.warning(
                    "Could not remove temporary product image."
                )


# =====================================
# SAVE CONFIRMED NUTRITION
# =====================================

@products.route(
    "/<int:product_id>/save-nutrition",
    methods=["POST"]
)
@login_required
def save_nutrition(product_id):

    service = ProductService()

    product = service.get_owned_product(
        current_user.user_id,
        product_id
    )

    if product is None:
        abort(404)

    fields = [
        "energy_kcal",
        "carbohydrates_g",
        "total_sugars_g",
        "added_sugars_g",
        "protein_g",
        "total_fat_g",
        "saturated_fat_g",
        "trans_fat_g",
        "sodium_mg"
    ]

    nutrition = {}

    try:

        for field in fields:

            raw_value = request.form.get(
                field, ""
            ).strip()

            if raw_value == "":
                nutrition[field] = None
                continue

            try:
                value = float(raw_value)

            except ValueError:
                raise ValueError(
                    f"Please enter a valid number for "
                    f"{field.replace('_', ' ')}."
                )

            if not math.isfinite(value) or value < 0:
                raise ValueError(
                    f"Invalid value for "
                    f"{field.replace('_', ' ')}."
                )

            nutrition[field] = value

        if all(value is None for value in nutrition.values()):

            raise ValueError(
                "All nutrition fields are empty. Enter at least one "
                "verified nutrition value from the packaging before saving."
            )

        basis = request.form.get("basis", "").strip()

        if basis not in ("per_100g", "per_serving"):

            raise ValueError(
                "Please select the nutrition measurement basis."
            )

        raw_serving_size = request.form.get(
            "serving_size_g", ""
        ).strip()

        serving_size = None

        if raw_serving_size:

            try:
                serving_size = float(raw_serving_size)

            except ValueError:
                raise ValueError(
                    "Please enter a valid serving size."
                )

            if (
                not math.isfinite(serving_size)
                or serving_size <= 0
            ):

                raise ValueError(
                    "Serving size must be greater than zero."
                )

        if basis == "per_serving" and serving_size is None:

            raise ValueError(
                "Please enter the serving size printed on the label."
            )

        # Validate protein after converting it to a per-100-g basis.

        protein = nutrition.get("protein_g")

        if protein is not None:

            if basis == "per_100g":
                protein_per_100g = protein

            else:
                protein_per_100g = (
                    protein * 100.0 / serving_size
                )

            if protein_per_100g > 50:

                raise ValueError(
                    "Protein value is unusually high. "
                    "Check the original packaging and correct "
                    "the value before saving."
                )

        # Check basic nutrition consistency.

        carbohydrates = nutrition.get("carbohydrates_g")
        total_sugars = nutrition.get("total_sugars_g")
        added_sugars = nutrition.get("added_sugars_g")
        total_fat = nutrition.get("total_fat_g")
        saturated_fat = nutrition.get("saturated_fat_g")

        if (
            carbohydrates is not None
            and total_sugars is not None
            and total_sugars > carbohydrates
        ):
            raise ValueError(
                "Total sugars cannot be greater than carbohydrates. "
                "Please verify the label values."
            )

        if (
            total_sugars is not None
            and added_sugars is not None
            and added_sugars > total_sugars
        ):
            raise ValueError(
                "Added sugars cannot be greater than total sugars. "
                "Please verify the label values."
            )

        if (
            total_fat is not None
            and saturated_fat is not None
            and saturated_fat > total_fat
        ):
            raise ValueError(
                "Saturated fat cannot be greater than total fat. "
                "Please verify the label values."
            )

        service.save_confirmed_nutrition(
            user_id=current_user.user_id,
            product_id=product_id,
            nutrition=nutrition,
            basis=basis,
            serving_size_g=serving_size,
            source_text=None
        )

        flash(
            "Reviewed nutrition information saved successfully.",
            "success"
        )

        return redirect(
            url_for(
                "products.product_detail",
                product_id=product_id
            )
        )

    except ValueError as error:

        flash(str(error), "danger")

        return redirect(
            url_for(
                "products.product_detail",
                product_id=product_id
            )
        )

    except Exception:

        current_app.logger.exception(
            "Saving product nutrition failed."
        )

        flash(
            "Could not save nutrition information. Please try again.",
            "danger"
        )

        return redirect(
            url_for(
                "products.product_detail",
                product_id=product_id
            )
        )


# =====================================
# PRODUCT DETAILS + DIETARY PREFERENCES
# =====================================

@products.route(
    "/<int:product_id>",
    methods=["GET"]
)
@login_required
def product_detail(product_id):

    service = ProductService()

    product = service.get_owned_product(
        current_user.user_id,
        product_id
    )

    if product is None:
        abort(404)

    nutrition = service.nutrition_service.get_product_nutrition(
        product_id
    )

    dietary_profile = DietaryProfile.query.filter_by(
        user_id=current_user.user_id,
        consent_given=True
    ).first()

    ingredients_text = product.ingredients_text or ""

    matched_excluded_ingredients = []
    unmatched_excluded_ingredients = []

    if dietary_profile and dietary_profile.excluded_ingredients:

        excluded_terms = re.split(
            r"[,;\n]+",
            dietary_profile.excluded_ingredients
        )

        for term in excluded_terms:

            term = term.strip()

            if not term:
                continue

            pattern = re.compile(
                r"(?<!\w)"
                + re.escape(term)
                + r"(?!\w)",
                re.IGNORECASE
            )

            if pattern.search(ingredients_text):
                matched_excluded_ingredients.append(term)

            else:
                unmatched_excluded_ingredients.append(term)

    return render_template(
        "product_detail.html",
        product=product,
        nutrition=nutrition,
        dietary_profile=dietary_profile,
        matched_excluded_ingredients=matched_excluded_ingredients,
        unmatched_excluded_ingredients=unmatched_excluded_ingredients
    )


# =====================================
# PRODUCT COMPARISON - SELECT PRODUCTS
# =====================================

@products.route(
    "/compare",
    methods=["GET", "POST"]
)
@login_required
def compare_products():

    service = ProductService()

    saved_products = service.get_user_products(
        current_user.user_id
    )

    if len(saved_products) < 2:

        flash(
            "Upload at least two products before comparing.",
            "warning"
        )

        return redirect(url_for("products.index"))

    if request.method == "GET":

        return render_template(
            "product_compare_select.html",
            saved_products=saved_products
        )

    try:

        product_a_id = int(
            request.form.get("product_a", "")
        )

        product_b_id = int(
            request.form.get("product_b", "")
        )

    except (ValueError, TypeError):

        flash(
            "Please select two valid products.",
            "danger"
        )

        return redirect(url_for("products.compare_products"))

    if product_a_id == product_b_id:

        flash(
            "Please select two different products.",
            "warning"
        )

        return redirect(url_for("products.compare_products"))

    product_a = service.get_owned_product(
        current_user.user_id,
        product_a_id
    )

    product_b = service.get_owned_product(
        current_user.user_id,
        product_b_id
    )

    if product_a is None or product_b is None:
        abort(404)

    # Retrieve nutrition information.

    nutrition_a = service.nutrition_service.get_product_nutrition(
        product_a_id
    )

    nutrition_b = service.nutrition_service.get_product_nutrition(
        product_b_id
    )

    # Normalize nutrition.

    normalized_a = normalize_comparison_nutrition(
        nutrition_a
    )

    normalized_b = normalize_comparison_nutrition(
        nutrition_b
    )

    comparison_rows = []

    for field, label, unit in COMPARISON_NUTRIENTS:

        value_a = (
            normalized_a.get(field)
            if normalized_a is not None
            else None
        )

        value_b = (
            normalized_b.get(field)
            if normalized_b is not None
            else None
        )

        difference = None

        if value_a is not None and value_b is not None:

            difference = round(
                value_b - value_a,
                2
            )

        comparison_rows.append({
            "field": field,
            "label": label,
            "unit": unit,
            "product_a": value_a,
            "product_b": value_b,
            "difference": difference
        })

    # Check ingredient OCR readability.

    ingredient_a_readable = is_comparison_ingredient_text_readable(
        product_a.ingredients_text
    )

    ingredient_b_readable = is_comparison_ingredient_text_readable(
        product_b.ingredients_text
    )

    # Compare ingredients only when both declarations
    # pass the basic readability check.

    if ingredient_a_readable and ingredient_b_readable:

        (
            common_ingredients,
            only_in_a,
            only_in_b
        ) = compare_ingredient_text(
            product_a.ingredients_text,
            product_b.ingredients_text
        )

    else:

        common_ingredients = []
        only_in_a = []
        only_in_b = []

    # Display comparison results.

    return render_template(
        "product_compare_result.html",

        product_a=product_a,
        product_b=product_b,

        nutrition_a=nutrition_a,
        nutrition_b=nutrition_b,

        comparison_rows=comparison_rows,

        basis_a=(
            "Per 100 g (normalized)"
            if normalized_a is not None
            else "Not comparable"
        ),

        basis_b=(
            "Per 100 g (normalized)"
            if normalized_b is not None
            else "Not comparable"
        ),

        common_ingredients=common_ingredients,
        only_in_a=only_in_a,
        only_in_b=only_in_b,

        ingredient_a_readable=ingredient_a_readable,
        ingredient_b_readable=ingredient_b_readable
    )