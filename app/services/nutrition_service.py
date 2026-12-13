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
        "energy_kcal": (
            r"^(?:energy|calories|e\s*kcal)\b"
        ),
        "carbohydrates_g": (
            r"^(?:total\s+carbohydrates?|carbohydrates?|carbs?)\b"
        ),
        "total_sugars_g": (
            r"^(?:total\s+sugars?|otal\s+sugars?|"
            r"t0tal\s+sugars?|sugars?)\b"
        ),
        "added_sugars_g": (
            r"^added\s+sugars?\b"
        ),
        "protein_g": (
            r"^protein\b"
        ),
        "total_fat_g": (
            r"^(?:total\s+fat|fat)\b"
        ),
        "saturated_fat_g": (
            r"^(?:saturated\s+fat|sat\.?\s*fat)\b"
        ),
        "trans_fat_g": (
            r"^trans\s+fat\b"
        ),
        "sodium_mg": (
            r"^sodium\b"
        )
    }

    REQUIRED_FIELDS = [
        "energy_kcal",
        "carbohydrates_g",
        "protein_g",
        "total_fat_g"
    ]

    # =====================================
    # TEXT NORMALIZATION
    # =====================================

    def normalize_text(self, text):

        if not text:
            return ""

        text = str(text).lower()
        text = text.replace(",", ".")
        text = text.replace("\r", "\n")
        text = text.replace("–", "-").replace("—", "-")
        text = re.sub(r"[ \t]+", " ", text)

        return text

    # =====================================
    # EXTRACT ONE NUTRITION VALUE
    # =====================================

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

        # FIX 1: strip a unit written right after a number
        # ("18g", "25 g", "0.2g"). Previously a bare "g" glued to the
        # number made the whole value get rejected.
        remainder = re.sub(
            r"(?<=\d)\s*(?:grams?|gm|mg|kcal|kj|g)\b",
            " ",
            remainder,
            flags=re.IGNORECASE
        )

        # FIX 2: (?!\.[0-9]) stops the regex from backtracking from
        # "0.2x" to "0" and silently returning 0 instead of rejecting.
        number_match = re.search(
            r"(?<![A-Za-z0-9])"
            r"([0-9]+(?:\.[0-9]+)?)"
            r"(?![A-Za-z0-9]|\.[0-9])",
            remainder
        )

        if not number_match:
            return None

        # FIX 3: a first number followed by "%" is a percentage
        # (an ingredient percentage or %RDA), not a nutrient amount.
        if remainder[number_match.end():].lstrip().startswith("%"):
            return None

        prefix = remainder[:number_match.start()]

        if re.search(r"[A-Za-z0-9]", prefix):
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
                    value = value / 4.184

            return round(value, 4)

        except (ValueError, TypeError):
            return None

    # =====================================
    # EXTRACT NUTRITION FROM OCR TEXT
    # =====================================

    def extract_nutrition(self, text):
        """
        Extract nutrition values from OCR text.

        Extracted values must be checked against
        the original food packaging.
        """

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

    # =====================================
    # DETECT POSSIBLE "g" -> "9" OCR MISREADS
    # =====================================

    GRAM_FIELDS_IN_ORDER = [
        "added_sugars_g",
        "saturated_fat_g",
        "trans_fat_g",
        "total_sugars_g",
        "carbohydrates_g",
        "total_fat_g",
        "protein_g"
    ]

    def find_possible_unit_misreads(self, text):
        """
        OCR on blurry or tilted photos often reads the unit "g" as the
        digit 9 and glues it to the number: "18 g" -> "189".

        This flags (never corrects) gram fields where a single-column
        line is just a number ending in 9 with no unit after it.
        Returns {field: value_that_was_read}.
        """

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

                # Unit stated in the header, e.g. "Protein (g) 7.7 2.4".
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
                    and re.fullmatch(r"[0-9]*\.?[0-9]*9", tokens[0])
                ):
                    value = self._extract_line_value(line, field)

                    if value is not None:
                        suspects[field] = value

                break

        return suspects

    # =====================================
    # VALIDATE NUTRITION
    # =====================================

    def validate_nutrition(self, nutrition):
        """
        Check completeness and suspicious values.

        Does not automatically correct OCR values.
        """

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

        # Energy should roughly equal 4 x carbohydrates + 4 x protein
        # + 9 x fat. A large gap usually means one value was misread.
        if (
            energy is not None
            and carbohydrates is not None
            and protein is not None
            and total_fat is not None
        ):

            estimated_energy = (
                4 * (carbohydrates + protein) + 9 * total_fat
            )

            difference = abs(energy - estimated_energy)

            if (
                difference > 30
                and difference > 0.25 * max(energy, estimated_energy)
            ):
                warnings.append(
                    "Energy does not match the carbohydrate, protein and "
                    f"fat values (they suggest about "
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

    # =====================================
    # VALIDATE NUMERIC VALUES
    # =====================================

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

    # =====================================
    # SAVE PRODUCT NUTRITION
    # =====================================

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

        protein = nutrition.get("protein_g")
        carbohydrates = nutrition.get("carbohydrates_g")
        total_sugars = nutrition.get("total_sugars_g")
        added_sugars = nutrition.get("added_sugars_g")
        total_fat = nutrition.get("total_fat_g")
        saturated_fat = nutrition.get("saturated_fat_g")

        factor = (
            1.0
            if basis == "per_100g"
            else 100.0 / serving_size_g
        )

        def per_100g(value):
            if value is None:
                return None
            return value * factor

        protein_100g = per_100g(protein)
        carbohydrates_100g = per_100g(carbohydrates)
        total_sugars_100g = per_100g(total_sugars)
        added_sugars_100g = per_100g(added_sugars)
        total_fat_100g = per_100g(total_fat)
        saturated_fat_100g = per_100g(saturated_fat)

        if protein_100g is not None and protein_100g > 50:
            raise ValueError(
                "Protein value is unusually high. "
                "Verify the original food label before saving."
            )

        if (
            carbohydrates_100g is not None
            and total_sugars_100g is not None
            and total_sugars_100g > carbohydrates_100g
        ):
            raise ValueError(
                "Total sugars cannot exceed carbohydrates. "
                "Verify the original food label."
            )

        if (
            total_sugars_100g is not None
            and added_sugars_100g is not None
            and added_sugars_100g > total_sugars_100g
        ):
            raise ValueError(
                "Added sugars cannot exceed total sugars. "
                "Verify the original food label."
            )

        if (
            total_fat_100g is not None
            and saturated_fat_100g is not None
            and saturated_fat_100g > total_fat_100g
        ):
            raise ValueError(
                "Saturated fat cannot exceed total fat. "
                "Verify the original food label."
            )

        validation = self.validate_nutrition(nutrition)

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
                nutrition.get(field)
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

    # =====================================
    # GET PRODUCT NUTRITION
    # =====================================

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

        # Validate using a per-100-g equivalent when
        # the stored record is based on one serving.

        validation_data = {
            field: result[field]
            for field in self.FIELDS
        }

        if (
            record.basis == "per_serving"
            and record.serving_size_g
            and record.serving_size_g > 0
        ):

            factor = 100.0 / record.serving_size_g

            for field in self.FIELDS:

                value = validation_data[field]

                if value is not None:
                    validation_data[field] = value * factor

        validation = self.validate_nutrition(
            validation_data
        )

        result["validation"] = validation
        result["warnings"] = validation["warnings"]
        result["requires_manual_review"] = (
            validation["requires_manual_review"]
        )

        return result
