
import re
import math

from app.extensions import db
from app.models import FoodProduct, ProductNutrition


class NutritionService:

    FIELDS = [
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

    LABEL_PATTERNS = {
        "energy_kcal": r"^(?:energy|calories|e\s*kcal)\b",
        "carbohydrates_g": r"^(?:total\s+carbohydrates?|carbohydrates?|carbs?)\b",
        "total_sugars_g": r"^(?:total\s+sugars?|otal\s+sugars?|t0tal\s+sugars?|sugars?)\b",
        "added_sugars_g": r"^added\s+sugars?\b",
        "protein_g": r"^protein\b",
        "total_fat_g": r"^(?:total\s+fat|fat)\b",
        "saturated_fat_g": r"^(?:saturated\s+fat|sat\.?\s*fat)\b",
        "trans_fat_g": r"^trans\s+fat\b",
        "sodium_mg": r"^sodium\b"
    }

    REQUIRED_FIELDS = [
        "energy_kcal",
        "carbohydrates_g",
        "protein_g",
        "total_fat_g"
    ]

    GRAM_FIELDS_IN_ORDER = [
        "added_sugars_g",
        "saturated_fat_g",
        "trans_fat_g",
        "total_sugars_g",
        "carbohydrates_g",
        "total_fat_g",
        "protein_g"
    ]

    def normalize_text(self, text):

        if not text:
            return ""

        text = str(text).lower()
        text = text.replace(",", ".")
        text = text.replace("\r", "\n")
        text = text.replace("–", "-").replace("—", "-").replace("−", "-")
        text = re.sub(r"[ \t]+", " ", text)

        return text

    def _extract_line_value(self, line, nutrient):

        label_match = re.match(
            self.LABEL_PATTERNS[nutrient],
            line,
            re.IGNORECASE
        )

        if not label_match:
            return None

        remainder = line[label_match.end():]

        remainder = re.sub(
            r"\(\s*(?:g|9|gm|grams?|mg|kcal|kj)\s*\)",
            " ",
            remainder,
            flags=re.IGNORECASE
        )

        remainder = re.sub(
            r"\b(?:grams?|gm|mg|kcal|kj)\b",
            " ",
            remainder,
            flags=re.IGNORECASE
        )

        remainder = re.sub(
            r"(?<=\d)\s*(?:grams?|gm|mg|kcal|kj|g)\b",
            " ",
            remainder,
            flags=re.IGNORECASE
        )

        number_match = re.search(
            r"(?<![A-Za-z0-9])"
            r"([0-9]+(?:\.[0-9]+)?)"
            r"(?![A-Za-z0-9]|\.[0-9])",
            remainder
        )

        if not number_match:
            return None

        if remainder[number_match.end():].lstrip().startswith("%"):
            return None

        prefix = remainder[:number_match.start()]

        # An attached minus sign is not a valid non-negative amount. Keep
        # the value missing so the review can request manual correction.
        if prefix.endswith("-") or re.search(r"[A-Za-z0-9]", prefix):
            return None

        try:

            value = float(number_match.group(1))

            if not math.isfinite(value) or value < 0:
                return None

            if nutrient == "energy_kcal":

                unit_match = re.search(
                    r"\b(kj|kcal)\b",
                    line,
                    re.IGNORECASE
                )

                if (
                    unit_match
                    and unit_match.group(1).lower() == "kj"
                ):
                    value /= 4.184

            return round(value, 4)

        except (ValueError, TypeError):
            return None

    def extract_nutrition(self, text):

        normalized = self.normalize_text(text)

        result = {
            field: None
            for field in self.FIELDS
        }

        lines = [
            line.strip(" \t:;|")
            for line in normalized.splitlines()
            if line.strip()
        ]

        processing_order = [
            "added_sugars_g",
            "saturated_fat_g",
            "trans_fat_g",
            "total_sugars_g",
            "carbohydrates_g",
            "total_fat_g",
            "energy_kcal",
            "protein_g",
            "sodium_mg"
        ]

        for line in lines:

            for nutrient in processing_order:

                if result[nutrient] is not None:
                    continue

                value = self._extract_line_value(
                    line,
                    nutrient
                )

                if value is not None:
                    result[nutrient] = value

        return result

    def find_possible_unit_misreads(self, text):

        suspects = {}

        for raw_line in self.normalize_text(text).splitlines():

            line = raw_line.strip(" \t:;|")

            if not line:
                continue

            for field in self.GRAM_FIELDS_IN_ORDER:

                if field in suspects:
                    continue

                label_match = re.match(
                    self.LABEL_PATTERNS[field],
                    line,
                    re.IGNORECASE
                )

                if not label_match:
                    continue

                remainder = line[label_match.end():]

                if re.search(
                    r"\(\s*(?:g|9|gm|grams?)\s*\)",
                    remainder,
                    re.IGNORECASE
                ):
                    break

                tokens = remainder.split()

                if (
                    len(tokens) == 1
                    and len(tokens[0]) >= 2
                    and re.fullmatch(
                        r"[0-9]*\.?[0-9]*9",
                        tokens[0]
                    )
                ):

                    value = self._extract_line_value(
                        line,
                        field
                    )

                    if value is not None:
                        suspects[field] = value

                break

        return suspects

    def validate_nutrition(self, nutrition):

        missing_fields = [
            field
            for field in self.REQUIRED_FIELDS
            if nutrition.get(field) is None
        ]

        warnings = []

        gram_fields = [
            "carbohydrates_g",
            "total_sugars_g",
            "added_sugars_g",
            "protein_g",
            "total_fat_g",
            "saturated_fat_g",
            "trans_fat_g"
        ]

        for field in gram_fields:

            value = nutrition.get(field)

            if value is not None and value > 100:
                warnings.append(
                    f"{field} exceeds 100 g. "
                    "Check the OCR result and measurement basis."
                )

        energy = nutrition.get("energy_kcal")

        if energy is not None and energy > 900:
            warnings.append(
                "Energy exceeds 900 kcal. "
                "Check the source label and units."
            )

        sodium = nutrition.get("sodium_mg")

        if sodium is not None and sodium > 5000:
            warnings.append(
                "Sodium exceeds 5000 mg. "
                "Check the source label and units."
            )

        protein = nutrition.get("protein_g")

        if protein is not None and protein > 50:
            warnings.append(
                "Protein value is unusually high. "
                "Check the decimal point and source label manually."
            )

        total_sugars = nutrition.get("total_sugars_g")
        added_sugars = nutrition.get("added_sugars_g")
        carbohydrates = nutrition.get("carbohydrates_g")

        if (
            total_sugars is not None
            and carbohydrates is not None
            and total_sugars > carbohydrates
        ):
            warnings.append(
                "Reported total sugars exceed carbohydrates. "
                "Check the source label."
            )

        if (
            total_sugars is not None
            and added_sugars is not None
            and added_sugars > total_sugars
        ):
            warnings.append(
                "Reported added sugars exceed total sugars. "
                "Check the source label."
            )

        saturated_fat = nutrition.get("saturated_fat_g")
        total_fat = nutrition.get("total_fat_g")

        if (
            saturated_fat is not None
            and total_fat is not None
            and saturated_fat > total_fat
        ):
            warnings.append(
                "Reported saturated fat exceeds total fat. "
                "Check the source label."
            )

        if (
            energy is not None
            and carbohydrates is not None
            and protein is not None
            and total_fat is not None
        ):

            estimated_energy = (
                4 * (carbohydrates + protein)
                + 9 * total_fat
            )

            difference = abs(
                energy - estimated_energy
            )

            if (
                difference > 30
                and difference > 0.25 * max(
                    energy,
                    estimated_energy
                )
            ):
                warnings.append(
                    "Energy does not match the carbohydrate, protein "
                    "and fat values (they suggest about "
                    f"{round(estimated_energy)} kcal). "
                    "Check the source label."
                )

        complete = (
            len(missing_fields) == 0
            and len(warnings) == 0
        )

        return {
            "missing_fields": missing_fields,
            "warnings": warnings,
            "complete": complete,
            "requires_manual_review": (
                len(missing_fields) > 0
                or len(warnings) > 0
            )
        }

    def _validate_numeric_values(self, nutrition):

        for field in self.FIELDS:

            value = nutrition.get(field)

            if value is None:
                continue

            if (
                not isinstance(value, (int, float))
                or isinstance(value, bool)
                or not math.isfinite(value)
                or value < 0
            ):
                raise ValueError(
                    f"Invalid value for {field}."
                )

    def _to_per_100g(self, nutrition, basis, serving_size_g):

        factor = (
            1.0
            if basis == "per_100g"
            else 100.0 / serving_size_g
        )

        return {
            field: (
                None
                if nutrition.get(field) is None
                else nutrition[field] * factor
            )
            for field in self.FIELDS
        }

    def save_product_nutrition(
        self,
        product_id,
        nutrition,
        basis="per_100g",
        serving_size_g=None,
        extraction_status="manual_or_ocr",
        source_text=None
    ):

        product = db.session.get(
            FoodProduct,
            product_id
        )

        if product is None:
            raise ValueError(
                "Food product was not found."
            )

        if basis not in ("per_100g", "per_serving"):
            raise ValueError(
                "Invalid nutrition basis."
            )

        if not isinstance(nutrition, dict):
            raise ValueError(
                "Invalid nutrition data."
            )

        if serving_size_g is not None:

            if (
                not isinstance(serving_size_g, (int, float))
                or isinstance(serving_size_g, bool)
                or not math.isfinite(serving_size_g)
                or serving_size_g <= 0
            ):
                raise ValueError(
                    "Serving size must be greater than zero."
                )

        if basis == "per_serving" and serving_size_g is None:
            raise ValueError(
                "Serving size is required for per-serving nutrition."
            )

        self._validate_numeric_values(nutrition)

        normalized_nutrition = {
            field: nutrition.get(field)
            for field in self.FIELDS
        }

        nutrition_100g = self._to_per_100g(
            normalized_nutrition,
            basis,
            serving_size_g if basis == "per_serving" else 100
        )

        protein = nutrition_100g["protein_g"]
        carbohydrates = nutrition_100g["carbohydrates_g"]
        total_sugars = nutrition_100g["total_sugars_g"]
        added_sugars = nutrition_100g["added_sugars_g"]
        total_fat = nutrition_100g["total_fat_g"]
        saturated_fat = nutrition_100g["saturated_fat_g"]

        if protein is not None and protein > 50:
            raise ValueError(
                "Protein value is unusually high. "
                "Verify the original food label before saving."
            )

        if (
            carbohydrates is not None
            and total_sugars is not None
            and total_sugars > carbohydrates
        ):
            raise ValueError(
                "Total sugars cannot exceed carbohydrates. "
                "Verify the original food label."
            )

        if (
            total_sugars is not None
            and added_sugars is not None
            and added_sugars > total_sugars
        ):
            raise ValueError(
                "Added sugars cannot exceed total sugars. "
                "Verify the original food label."
            )

        if (
            total_fat is not None
            and saturated_fat is not None
            and saturated_fat > total_fat
        ):
            raise ValueError(
                "Saturated fat cannot exceed total fat. "
                "Verify the original food label."
            )

        validation = self.validate_nutrition(
            nutrition_100g
        )

        record = ProductNutrition.query.filter_by(
            product_id=product_id
        ).first()

        if record is None:
            record = ProductNutrition(
                product_id=product_id
            )

        record.basis = basis
        record.serving_size_g = serving_size_g
        record.extraction_status = extraction_status
        record.source_text = source_text

        for field in self.FIELDS:
            setattr(
                record,
                field,
                normalized_nutrition[field]
            )

        try:

            db.session.add(record)
            db.session.commit()

        except Exception:

            db.session.rollback()
            raise

        return {
            "product_id": product_id,
            "nutrition_id": record.nutrition_id,
            "validation": validation
        }

    def get_product_nutrition(self, product_id):

        record = ProductNutrition.query.filter_by(
            product_id=product_id
        ).first()

        if record is None:
            return None

        result = {
            "nutrition_id": record.nutrition_id,
            "product_id": record.product_id,
            "basis": record.basis,
            "serving_size_g": record.serving_size_g,
            "extraction_status": record.extraction_status,
            "source_text": record.source_text
        }

        for field in self.FIELDS:
            result[field] = getattr(record, field)

        validation_data = {
            field: result[field]
            for field in self.FIELDS
        }

        if record.basis == "per_serving":

            if not record.serving_size_g or record.serving_size_g <= 0:
                raise ValueError(
                    "Stored serving size is invalid."
                )

            validation_data = self._to_per_100g(
                validation_data,
                "per_serving",
                record.serving_size_g
            )

        validation = self.validate_nutrition(
            validation_data
        )

        result["validation"] = validation
        result["warnings"] = validation["warnings"]
        result["requires_manual_review"] = (
            validation["requires_manual_review"]
        )

        return result
