import re
from collections import Counter

try:
    import cv2
    import pytesseract
except ImportError:
    cv2 = pytesseract = None

from app.services.nutrition_service import NutritionService


class NutritionOCRService:

    def __init__(self):
        self.nutrition_service = NutritionService()

    def _create_variants(self, image):
        """
        Create multiple image variants to improve OCR recognition.
        """

        if image is None or image.size == 0:
            return []

        if len(image.shape) == 2:
            gray = image.copy()
        else:
            gray = cv2.cvtColor(
                image,
                cv2.COLOR_BGR2GRAY
            )

        height, width = gray.shape

        scale = max(
            2,
            min(3, 1600 // max(width, 1))
        )

        resized = cv2.resize(
            gray,
            None,
            fx=scale,
            fy=scale,
            interpolation=cv2.INTER_CUBIC
        )

        enhanced = cv2.createCLAHE(
            clipLimit=2.0,
            tileGridSize=(8, 8)
        ).apply(resized)

        _, otsu = cv2.threshold(
            enhanced,
            0,
            255,
            cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )

        return [
            gray,
            resized,
            enhanced,
            otsu
        ]

    def _find_nutrition_region(self, image):
        """
        Locate the nutrition heading and crop the nutrition table.

        The crop focuses on the left side of the package because
        the nutrition table is separate from the packaging text.
        """

        if image is None or image.size == 0:
            return None

        gray = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2GRAY
        )

        height, width = gray.shape

        preview = cv2.resize(
            gray,
            None,
            fx=0.5,
            fy=0.5,
            interpolation=cv2.INTER_AREA
        )

        text = pytesseract.image_to_data(
            preview,
            config="--oem 3 --psm 11",
            output_type=pytesseract.Output.DICT
        )

        heading_terms = (
            "nutrition",
            "nutritional"
        )

        heading_y = None

        # Find the nutrition heading.
        for index, word in enumerate(text["text"]):

            cleaned = re.sub(
                r"[^a-z]",
                "",
                word.lower()
            )

            if cleaned in heading_terms:

                heading_y = int(
                    text["top"][index] * 2
                )

                break

        if heading_y is None:
            return None

        # Include a small margin above the heading.
        start_y = max(
            0,
            heading_y - 25
        )

        # Include the complete nutrition table below it.
        end_y = min(
            height,
            heading_y + int(height * 0.49)
        )

        # Exclude unrelated packaging text on the right.
        end_x = min(
            width,
            int(width * 0.60)
        )

        if end_y <= start_y or end_x <= 0:
            return None

        nutrition_crop = image[
            start_y:end_y,
            0:end_x
        ]

        if nutrition_crop.size == 0:
            return None

        return nutrition_crop

    def _score_candidate(self, text, region_name=None):
        """
        Score OCR candidates using recognized nutrition fields,
        nutrient labels and numeric content.

        Nutrition-table crops receive a small preference over
        full-package OCR results.
        """

        parsed = self.nutrition_service.extract_nutrition(
            text
        )

        extracted_count = sum(
            value is not None
            for value in parsed.values()
        )

        lowered = text.lower()

        keywords = [
            "energy",
            "protein",
            "carbohydrate",
            "sugar",
            "fat",
            "sodium",
            "nutrition",
            "saturated",
            "trans"
        ]

        keyword_count = sum(
            keyword in lowered
            for keyword in keywords
        )

        numeric_count = len(
            re.findall(
                r"\d+(?:[.,]\d+)?",
                text
            )
        )

        score = (
            extracted_count * 10
            + keyword_count * 2
            + min(numeric_count, 15)
        )

        # Prefer the dedicated nutrition-table crop.
        if region_name == "nutrition_crop":
            score += 12

        return score

    def _vote_on_fields(self, candidates, best_values):
        """
        For each nutrition field, collect the value read from every OCR
        candidate and keep the value most candidates agree on.

        A tie falls back to the best-scoring candidate's value.
        Returns (values, votes) where votes[field] is
        (candidates_agreeing, candidates_that_read_the_field).
        """

        readings = {
            field: []
            for field in self.nutrition_service.FIELDS
        }

        for candidate in candidates:

            parsed = self.nutrition_service.extract_nutrition(
                candidate["text"]
            )

            for field, value in parsed.items():

                if value is not None:
                    readings[field].append(value)

        values = {}
        votes = {}

        for field, found in readings.items():

            if not found:
                values[field] = best_values.get(field)
                votes[field] = (0, 0)
                continue

            counts = Counter(found).most_common()

            top_value, top_count = counts[0]

            tied = [
                value
                for value, count in counts
                if count == top_count
            ]

            if len(tied) > 1 and best_values.get(field) in tied:
                top_value = best_values[field]

            values[field] = top_value
            votes[field] = (top_count, len(found))

        return values, votes

    def _find_unreliable_fields(self, votes):
        """
        Return fields that have missing or inconsistent OCR readings.

        votes[field] contains (most_common_count, total_readings).
        A field is reliable only when every available reading agrees.
        This method flags uncertainty; it never changes nutrition values.
        """

        unreliable = set()

        for field, counts in votes.items():
            top_count, total_count = counts

            if total_count == 0 or top_count < total_count:
                unreliable.add(field)

        return unreliable

    def _find_unit_misread_fields(self, candidates, nutrition):
        """
        Return the fields whose winning value looks like a "g" that
        was read as "9" (e.g. "18 g" read as "189").
        Only flags; never changes a value.
        """

        flagged = set()

        for candidate in candidates:

            suspects = self.nutrition_service.find_possible_unit_misreads(
                candidate["text"]
            )

            for field, value in suspects.items():

                if nutrition.get(field) == value:
                    flagged.add(field)

        return flagged

    def extract_from_image(self, image_path):
        """
        Extract nutrition information from an uploaded image.

        The result remains subject to manual verification.
        """

        if cv2 is None or pytesseract is None:
            raise RuntimeError("Native OCR is unavailable in this runtime.")
        image = cv2.imread(image_path)

        if image is None:
            raise ValueError(
                "Unable to read the uploaded image."
            )

        regions = [
            ("full_image", image)
        ]

        # Try to locate and crop the nutrition table.
        try:
            nutrition_region = self._find_nutrition_region(
                image
            )

            if nutrition_region is not None:
                regions.append(
                    ("nutrition_crop", nutrition_region)
                )

        except Exception as error:
            print(
                "Nutrition region detection failed:",
                error
            )

        configs = [
            "--oem 3 --psm 6",
            "--oem 3 --psm 4",
            "--oem 3 --psm 3",
            "--oem 3 --psm 11",
            "--oem 3 --psm 12"
        ]

        candidates = []

        for region_name, region_image in regions:

            variants = self._create_variants(
                region_image
            )

            for variant_index, variant in enumerate(variants):

                for config in configs:

                    try:
                        extracted_text = pytesseract.image_to_string(
                            variant,
                            config=config
                        )

                        if extracted_text and extracted_text.strip():

                            candidate = {
                                "text": extracted_text.strip(),
                                "region": region_name,
                                "variant_index": variant_index,
                                "config": config
                            }

                            candidate["score"] = (
                                self._score_candidate(
                                    candidate["text"],
                                    region_name
                                )
                            )

                            candidates.append(candidate)

                    except pytesseract.TesseractError:
                        continue

        return self._analyze_candidates(candidates)

    def extract_from_text_candidates(self, texts):
        """Use the original scorer and nutrition voting for browser OCR."""
        if not isinstance(texts, list) or not 1 <= len(texts) <= 4:
            raise ValueError("Invalid nutrition OCR candidates.")
        candidates = []
        for index, text in enumerate(texts):
            if not isinstance(text, str) or len(text) > 40000:
                raise ValueError("Invalid nutrition OCR text.")
            text = text.strip()
            if text:
                candidates.append({
                    "text": text,
                    "region": "browser",
                    "variant_index": index,
                    "config": "browser OCR",
                    "score": self._score_candidate(text, None),
                })
        result = self._analyze_candidates(candidates)
        result["validation"]["requires_manual_review"] = True
        return result

    def _analyze_candidates(self, candidates):
        if not candidates:
            raise ValueError(
                "Nutrition text could not be extracted."
            )

        # Select the highest-scoring OCR candidate.
        best = max(
            enumerate(candidates),
            key=lambda item: (
                item[1]["score"],
                -item[0]
            )
        )[1]

        extracted_text = best["text"]

        # Combine all candidates: for each field keep the value
        # most OCR attempts agree on.
        best_values = self.nutrition_service.extract_nutrition(
            extracted_text
        )

        nutrition, field_votes = self._vote_on_fields(
            candidates,
            best_values
        )

        validation = self.nutrition_service.validate_nutrition(
            nutrition
        )

        # Flag fields with missing or inconsistent OCR readings.
        unreliable_fields = self._find_unreliable_fields(
            field_votes
        )

        for field in sorted(unreliable_fields):

            # Missing values are already reported by nutrition validation.
            if nutrition.get(field) is not None:
                validation["warnings"].append(
                    f"{field} was read inconsistently across OCR attempts. "
                    "Check it against the packaging."
                )

        if unreliable_fields:
            validation["complete"] = False
            validation["requires_manual_review"] = True

        # Flag values that look like a "g" misread as "9".
        unit_suspects = self._find_unit_misread_fields(
            candidates,
            nutrition
        )

        if unit_suspects:

            for field in sorted(unit_suspects):

                validation["warnings"].append(
                    f"{field} may have been misread "
                    "(the unit 'g' can be read as the digit 9). "
                    "Check it against the packaging."
                )

            validation["complete"] = False
            validation["requires_manual_review"] = True

        return {
            "source_text": extracted_text,
            "nutrition": nutrition,
            "validation": validation,
            "field_votes": field_votes,
            "ocr_region": best["region"],
            "ocr_config": best["config"]
        }