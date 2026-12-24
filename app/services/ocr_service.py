
import os
import re
import time

# Native image processing is available on Docker/local deployments. The
# Cloudflare deployment supplies OCR text from the browser instead.
try:
    import cv2
    import numpy as np
    import pytesseract
    from pytesseract import Output
except ImportError:
    cv2 = np = pytesseract = Output = None


class OCRService:
    """
    Optimized OCR service for food ingredient labels.

    Uses fast-first OCR, full-image fallback, confidence
    scoring and ingredient-aware candidate selection.

    Ingredient identification and risk classification remain
    the responsibility of ingredient_analyzer.py.

    ML predictions are intentionally excluded.
    """

    NOT_FOUND = "Ingredient section not found."

    PRIMARY_CONFIG = "--oem 3 --psm 6"
    FALLBACK_CONFIG = "--oem 3 --psm 11"

    INGREDIENT_TERMS = [
        "flour", "sugar", "oil", "milk", "solids",
        "syrup", "salt", "wheat", "maida", "atta",
        "raising", "agent", "emulsifier", "preservative",
        "flavour", "flavor", "acidity", "regulator",
        "nuts", "cashew", "palm", "starch", "protein",
        "lecithin", "citric", "vanilla", "colour",
        "color", "extract", "powder", "corn", "rice",
        "soy", "peanut", "almond", "butter"
    ]

    PACKAGING_TERMS = [
        "nutrition information",
        "nutritional information",
        "manufactured by",
        "marketed by",
        "customer care",
        "net weight",
        "best before",
        "use before",
        "batch number",
        "batch no",
        "mrp",
        "storage instructions",
        "store in a cool",
        "keep in a cool",
    ]

    def __init__(self):
        self.last_ocr_candidates = []

    # ---------------------------------------------------------
    # STEP 1: IMAGE VALIDATION
    # ---------------------------------------------------------

    def check_image(self, image_path):

        if not image_path or not os.path.exists(image_path):
            raise FileNotFoundError("Image file not found.")

        image = cv2.imread(image_path)

        if image is None:
            raise ValueError(
                "Unable to read the uploaded image."
            )

        if len(image.shape) != 3:
            raise ValueError(
                "Unsupported image format."
            )

        height, width = image.shape[:2]

        if height < 50 or width < 50:
            raise ValueError(
                "Image resolution is too small."
            )

        return image

    # ---------------------------------------------------------
    # STEP 2: IMAGE ORIENTATION
    # ---------------------------------------------------------

    def correct_orientation(self, image):

        try:
            osd = pytesseract.image_to_osd(
                image,
                config="--psm 0"
            )

            match = re.search(
                r"Rotate:\s*(\d+)",
                osd
            )

            if not match:
                return image

            angle = int(match.group(1)) % 360

            if angle == 90:
                return cv2.rotate(
                    image,
                    cv2.ROTATE_90_CLOCKWISE
                )

            if angle == 180:
                return cv2.rotate(
                    image,
                    cv2.ROTATE_180
                )

            if angle == 270:
                return cv2.rotate(
                    image,
                    cv2.ROTATE_90_COUNTERCLOCKWISE
                )

        except (
            pytesseract.TesseractError,
            RuntimeError,
            ValueError
        ):
            pass

        return image

    # ---------------------------------------------------------
    # STEP 3: DESKEW IMAGE
    # ---------------------------------------------------------

    def deskew_image(self, image):

        if image is None or image.size == 0:
            return image

        gray = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2GRAY
        )

        blurred = cv2.GaussianBlur(
            gray,
            (3, 3),
            0
        )

        binary = cv2.threshold(
            blurred,
            0,
            255,
            cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
        )[1]

        coordinates = np.column_stack(
            np.where(binary > 0)
        )

        if len(coordinates) < 100:
            return image

        angle = cv2.minAreaRect(
            coordinates.astype(np.float32)
        )[-1]

        if angle < -45:
            angle = -(90 + angle)
        else:
            angle = -angle

        if abs(angle) < 0.4 or abs(angle) > 7:
            return image

        height, width = image.shape[:2]

        center = (
            width // 2,
            height // 2
        )

        matrix = cv2.getRotationMatrix2D(
            center,
            angle,
            1.0
        )

        return cv2.warpAffine(
            image,
            matrix,
            (width, height),
            flags=cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_REPLICATE
        )

    # ---------------------------------------------------------
    # STEP 4: IMAGE QUALITY
    # ---------------------------------------------------------

    def assess_image_quality(self, image):

        gray = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2GRAY
        )

        height, width = gray.shape

        blur_score = float(
            cv2.Laplacian(
                gray,
                cv2.CV_64F
            ).var()
        )

        contrast = float(np.std(gray))

        return {
            "width": width,
            "height": height,
            "blur_score": round(blur_score, 2),
            "contrast": round(contrast, 2)
        }

    # ---------------------------------------------------------
    # STEP 5: PREPROCESS IMAGE
    # ---------------------------------------------------------

    def preprocess_image(self, image_path=None, image=None):

        if image is None:
            image = self.check_image(image_path)
            image = self.correct_orientation(image)
            image = self.deskew_image(image)

        if image is None or image.size == 0:
            raise ValueError(
                "Invalid image for preprocessing."
            )

        gray = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2GRAY
        )

        height, width = gray.shape

        if width < 900:
            scale = min(3.0, 2400 / width)
        elif width < 1600:
            scale = min(2.0, 2600 / width)
        else:
            scale = min(1.5, 3000 / width)

        if scale > 1:
            gray = cv2.resize(
                gray,
                None,
                fx=scale,
                fy=scale,
                interpolation=cv2.INTER_CUBIC
            )

        clahe = cv2.createCLAHE(
            clipLimit=2.0,
            tileGridSize=(8, 8)
        )

        enhanced = clahe.apply(gray)

        denoised = cv2.bilateralFilter(
            enhanced,
            7,
            50,
            50
        )

        sharpen_kernel = np.array(
            [
                [0, -1, 0],
                [-1, 5, -1],
                [0, -1, 0]
            ],
            dtype=np.float32
        )

        return cv2.filter2D(
            denoised,
            -1,
            sharpen_kernel
        )

    # ---------------------------------------------------------
    # STEP 6: CREATE IMAGE VARIANTS
    # ---------------------------------------------------------

    def create_image_variants(self, image):

        enhanced = self.preprocess_image(
            image=image
        )

        otsu = cv2.threshold(
            enhanced,
            0,
            255,
            cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )[1]

        return {
            "enhanced": enhanced,
            "otsu": otsu
        }

    # ---------------------------------------------------------
    # STEP 7: CONSERVATIVE OCR CORRECTION
    # ---------------------------------------------------------

    def correct_ocr_words(self, text):

        if not text:
            return text

        corrected = text

        phrase_corrections = {
            "fiboflavin": "riboflavin",
            "fibofiavin": "riboflavin",
            "commeal": "cornmeal",
            "cornmeai": "cornmeal",
            "degermed yellow commeal":
                "degermed yellow cornmeal",
            "soybean oll": "soybean oil",
            "soyabean oil": "soybean oil",
            "soybeanoil": "soybean oil",
            "ascorbic acld": "ascorbic acid",
            "enrlched": "enriched",
            "maltedbarley": "malted barley",
            "folicacid": "folic acid",
            "thiaminmononitrate":
                "thiamin mononitrate",
            "naturalflavor": "natural flavor",
            "natural flavour": "natural flavor",
            "ouch conditioner": "dough conditioner",
            "refmed wheat flour":
                "refined wheat flour",
            "refmed wheat": "refined wheat",
            "refinedwheatflour":
                "refined wheat flour",
            "ediblevegetableoil":
                "edible vegetable oil",
            "edible vegetabie oil":
                "edible vegetable oil",
            "milksolids": "milk solids",
            "invertsugarsyrup":
                "invert sugar syrup",
            "invert sugar syfup":
                "invert sugar syrup",
            "cashewnuts": "cashew nuts",
            "lodised salt": "iodised salt",
            "iodized salt": "iodised salt",
            "artificialflavour":
                "artificial flavour",
            "artificial flavor":
                "artificial flavour",
            "artificial fiavour":
                "artificial flavour",
            "palm oi1": "palm oil",
            "potassium metabisulfite":
                "potassium metabisulphite"
        }

        for wrong, right in phrase_corrections.items():

            pattern = (
                r"(?<![A-Za-z0-9])"
                + re.escape(wrong)
                + r"(?![A-Za-z0-9])"
            )

            corrected = re.sub(
                pattern,
                right,
                corrected,
                flags=re.IGNORECASE
            )

        corrected = re.sub(
            r"\bI\s*N\s*S\s*[-:]?\s*(\d{3,4})",
            r"INS \1",
            corrected,
            flags=re.IGNORECASE
        )

        corrected = re.sub(
            r"\bINS\s*503\s*\(\s*1\s*i\s*\)",
            "INS 503(ii)",
            corrected,
            flags=re.IGNORECASE
        )

        corrected = re.sub(
            r"\bINS\s*(\d{3,4})\s*\(\s*ii\s*\)",
            r"INS \1(ii)",
            corrected,
            flags=re.IGNORECASE
        )

        corrected = re.sub(
            r"\bINS\s*(\d{3,4})\s*\(\s*i\s*\)",
            r"INS \1(i)",
            corrected,
            flags=re.IGNORECASE
        )

        corrected = re.sub(
            r"[ \t]+",
            " ",
            corrected
        )

        return corrected.strip()

    # ---------------------------------------------------------
    # STEP 8: SCORE OCR TEXT
    # ---------------------------------------------------------

    def score_text(self, text):

        if not text or not text.strip():
            return 0

        text_lower = text.lower()

        score = min(len(text), 2000) * 0.005

        if re.search(r"\bingredients?\b", text_lower):
            score += 35

        if re.search(r"\bmay\s+contain\b", text_lower):
            score += 12

        if re.search(r"\bcontains\b", text_lower):
            score += 12

        for term in self.INGREDIENT_TERMS:

            if re.search(
                r"\b" + re.escape(term) + r"\b",
                text_lower
            ):
                score += 3

        ins_codes = re.findall(
            r"\bINS\s*\d{3,4}(?:\s*\([ivx]+\))?\b",
            text,
            flags=re.IGNORECASE
        )

        score += min(len(ins_codes), 10) * 3

        symbols = len(
            re.findall(
                r"[^A-Za-z0-9\s,.:;()%\-]",
                text
            )
        )

        symbol_ratio = symbols / max(len(text), 1)

        if symbol_ratio > 0.12:
            score -= 15

        words = re.findall(
            r"[A-Za-z]+",
            text
        )

        if words:

            short_words = sum(
                1 for word in words
                if len(word) <= 2
            )

            if short_words / len(words) > 0.45:
                score -= 12

        return score

    # ---------------------------------------------------------
    # STEP 9: INGREDIENT CANDIDATE SCORE
    # ---------------------------------------------------------

    def ingredient_candidate_score(self, candidate):

        if not candidate:
            return 0

        score = self.score_text(candidate)

        heading = re.search(
            r"\bingredients?\b\s*[:\-]?",
            candidate,
            flags=re.IGNORECASE
        )

        if not heading:
            return score - 50

        score += 60

        ingredient_section = (
            self.extract_ingredients_section(candidate)
        )

        if (
            not ingredient_section
            or ingredient_section == self.NOT_FOUND
        ):
            return score - 30

        words = re.findall(
            r"[A-Za-z]{3,}",
            ingredient_section
        )

        score += min(len(words), 40)

        nutrition_terms = re.findall(
            r"\b(?:energy|protein|carbohydrates|cholesterol|"
            r"sodium|total fat|saturated fat|trans fat|"
            r"added sugars)\b",
            ingredient_section,
            flags=re.IGNORECASE
        )

        score -= len(nutrition_terms) * 8

        packaging_matches = sum(
            1
            for term in self.PACKAGING_TERMS
            if term in ingredient_section.lower()
        )

        score -= packaging_matches * 10

        return score

    # ---------------------------------------------------------
    # STEP 10: RUN OCR
    # ---------------------------------------------------------

    def run_ocr(self, image, config=None):

        if config is None:
            config = self.PRIMARY_CONFIG

        start = time.perf_counter()

        try:

            extracted = pytesseract.image_to_string(
                image,
                config=config
            ).strip()

            if not extracted:
                return []

            corrected = self.correct_ocr_words(
                extracted
            )

            confidence = 0.0

            try:

                data = pytesseract.image_to_data(
                    image,
                    config=config,
                    output_type=Output.DICT
                )

                confidences = []

                for value in data.get("conf", []):

                    try:
                        value = float(value)

                        if value >= 0:
                            confidences.append(value)

                    except (TypeError, ValueError):
                        continue

                if confidences:
                    confidence = float(
                        np.mean(confidences)
                    )

            except (
                pytesseract.TesseractError,
                RuntimeError,
                ValueError
            ):

                if re.search(
                    r"\bingredients?\b",
                    corrected,
                    flags=re.IGNORECASE
                ):
                    confidence = 55.0

            candidate = {
                "text": corrected,
                "original_text": extracted,
                "config": config,
                "confidence": confidence,
                "score": self.score_text(corrected)
            }

            print(
                f"[OCR TIMING] {config}: "
                f"{time.perf_counter() - start:.2f}s",
                flush=True
            )

            return [candidate]

        except (
            pytesseract.TesseractError,
            RuntimeError,
            ValueError
        ) as error:

            print(
                f"[OCR ERROR] {error}",
                flush=True
            )

            return []

    # ---------------------------------------------------------
    # STEP 11: SELECT BEST OCR CANDIDATE
    # ---------------------------------------------------------

    def select_best_candidate(self, candidates):

        if not candidates:
            return ""

        def candidate_score(candidate):

            quality_score = self.ingredient_candidate_score(
                candidate["text"]
            )

            confidence_score = (
                candidate["confidence"] * 0.35
            )

            return quality_score + confidence_score

        selected = max(
            candidates,
            key=candidate_score
        )

        return selected["text"]

    # ---------------------------------------------------------
    # STEP 12: CLEAN NUTRITION LINES
    # ---------------------------------------------------------

    def clean_nutrition_line(self, line):

        if not line:
            return ""

        nutrition_pattern = re.compile(
            r"\b(?:"
            r"nutrition\s+information|"
            r"nutritional\s+information|"
            r"energy\s*\(?\s*kcal|"
            r"protein\s*\(?\s*g|"
            r"carbohydrates?\s*\(?\s*g|"
            r"total\s+sugars?\s*\(?\s*g|"
            r"added\s+sugars?\s*\(?\s*g|"
            r"total\s+fat\s*\(?\s*g|"
            r"saturated\s+fat\s*\(?\s*g|"
            r"trans\s+fat\s*\(?\s*g|"
            r"cholesterol\s*\(?\s*mg|"
            r"sodium\s*\(?\s*mg|"
            r"energy|"
            r"cholesterol|"
            r"total\s+fat|"
            r"saturated\s+fat|"
            r"trans\s+fat|"
            r"added\s+sugars?|"
            r"rda\s+values?|"
            r"rda\s+based\s+on|"
            r"per\s+100\s*g"
            r")\b",
            flags=re.IGNORECASE
        )

        match = nutrition_pattern.search(line)

        if match:
            line = line[:match.start()]

        return line.strip()

    # ---------------------------------------------------------
    # STEP 13: EXTRACT TEXT FROM IMAGE
    # ---------------------------------------------------------

    def extract_text(self, image_path):

        total_start = time.perf_counter()

        original = self.check_image(image_path)

        original = self.correct_orientation(original)
        original = self.deskew_image(original)

        preparation_start = time.perf_counter()

        enhanced = self.preprocess_image(
            image=original
        )

        print(
            f"[OCR TIMING] Image preparation: "
            f"{time.perf_counter() - preparation_start:.2f}s",
            flush=True
        )

        candidates = []

        # First pass: enhanced image.
        first_candidates = self.run_ocr(
            enhanced,
            self.PRIMARY_CONFIG
        )

        candidates.extend(first_candidates)

        first_candidate = (
            first_candidates[0]
            if first_candidates else None
        )

        needs_retry = (
            first_candidate is None
            or not re.search(
                r"\bingredients?\b",
                first_candidate["text"],
                flags=re.IGNORECASE
            )
            or first_candidate["confidence"] < 55
        )

        if needs_retry:

            print(
                "[OCR] First result weak. Running full-image fallback.",
                flush=True
            )

            # Fallback uses the full original image.
            full_image = cv2.cvtColor(
                original,
                cv2.COLOR_BGR2GRAY
            )

            height, width = full_image.shape

            if width < 1600:
                scale = min(2.0, 2400 / width)
            else:
                scale = min(1.5, 3000 / width)

            if scale > 1:
                full_image = cv2.resize(
                    full_image,
                    None,
                    fx=scale,
                    fy=scale,
                    interpolation=cv2.INTER_CUBIC
                )

            fallback_candidates = self.run_ocr(
                full_image,
                self.FALLBACK_CONFIG
            )

            candidates.extend(
                fallback_candidates
            )

        if not candidates:

            self.last_ocr_candidates = []

            raise ValueError(
                "OCR could not read the image. "
                "Please upload a clearer food-label image."
            )

        for candidate in candidates:

            candidate["final_score"] = (
                self.ingredient_candidate_score(
                    candidate["text"]
                )
                + candidate["confidence"] * 0.35
            )

        selected = max(
            candidates,
            key=lambda item: item["final_score"]
        )

        selected_text = selected["text"]

        self.last_ocr_candidates = candidates

        if not selected_text.strip():

            raise ValueError(
                "No readable text was found in the image."
            )

        print(
            f"[OCR TIMING] Total OCR processing: "
            f"{time.perf_counter() - total_start:.2f}s",
            flush=True
        )

        return selected_text

    # ---------------------------------------------------------
    # STEP 14: EXTRACT INGREDIENT SECTION
    # ---------------------------------------------------------

    def extract_ingredients_section(self, text):

        if not text:
            return self.NOT_FOUND

        text = text.replace("\\n", "\n")

        heading_match = re.search(
            r"\bingredients?\b\s*[:\-]?\s*",
            text,
            flags=re.IGNORECASE
        )

        if not heading_match:
            return self.NOT_FOUND

        ingredient_text = text[heading_match.end():]

        nutrition_boundary = re.search(
            r"(?:^|[.;,\n])\s*(?:"
            r"nutrition[\W_]+information|"
            r"nutritional[\W_]+information|"
            r"energy\s*(?:\(\s*(?:kcal|kj)|"
            r"kcal|kj|:|=|\d)|"
            r"carbohydrates?\s*(?:\(|:|=|\d)|"
            r"total\s+sugars?\s*(?:\(|:|=|\d)|"
            r"added\s+sugars?\s*(?:\(|:|=|\d)|"
            r"protein\s*(?:\(\s*g|:|=|\s+\d)|"
            r"total\s+fat\s*(?:\(\s*g|:|=|\s+\d)|"
            r"saturated\s+fat\s*(?:\(\s*g|:|=|\s+\d)|"
            r"trans\s+fat\s*(?:\(\s*g|:|=|\s+\d)|"
            r"cholesterol\s*(?:\(\s*mg|:|=|\s+\d)|"
            r"sodium\s*(?:\(\s*mg|:|=|\s+\d)"
            r")",
            ingredient_text,
            flags=re.IGNORECASE
        )

        if nutrition_boundary:
            ingredient_text = ingredient_text[
                :nutrition_boundary.start()
            ]

        section_boundary = re.search(
            r"\b(?:"
            r"allergen[\W_]+information|"
            r"allergen[\W_]+declaration|"
            r"may\s+contain|"
            r"contains|"
            r"nutrition(?:al)?[\W_]+information|"
            r"store\s+in|"
            r"away\s+from|"
            r"net\s+weight|"
            r"batch\s+no|"
            r"mfd\.?|"
            r"manufactured|"
            r"use\s+by|"
            r"best\s+before"
            r")\b",
            ingredient_text,
            flags=re.IGNORECASE
        )

        if section_boundary:
            ingredient_text = ingredient_text[
                :section_boundary.start()
            ]

        cleaned_lines = []

        for line in ingredient_text.splitlines():

            line = line.strip()

            if not line:
                continue

            line = self.clean_nutrition_line(line)

            if not line:
                continue

            if re.fullmatch(r"[\W\d_]+", line):
                continue

            line = re.sub(
                r"^[|{}\[\]~`]+\s*",
                "",
                line
            )

            if line.strip():
                cleaned_lines.append(line)

        ingredient_text = " ".join(cleaned_lines)

        ingredient_text = re.sub(
            r"\s+",
            " ",
            ingredient_text
        )

        ingredient_text = ingredient_text.strip(
            " \t\n\r|;:.-"
        )

        if not ingredient_text:
            return self.NOT_FOUND

        return self.correct_ocr_words(
            ingredient_text
        )

    # ---------------------------------------------------------
    # STEP 15: EXTRACT ALLERGEN DECLARATIONS
    # ---------------------------------------------------------

    def extract_allergen_declarations(self, text):

        declarations = {
            "contains": "",
            "may_contain": ""
        }

        if not text:
            return declarations

        cleaned_text = text.replace("\\n", "\n")
        cleaned_text = cleaned_text.replace("|", " ")

        cleaned_text = re.sub(
            r"\b(soy|soya)\s+an\s+(nuts?)\b",
            r"\1 and \2",
            cleaned_text,
            flags=re.IGNORECASE
        )

        cleaned_text = re.sub(
            r"[ \t]+",
            " ",
            cleaned_text
        )

        known_allergens = [
            "wheat", "gluten", "milk", "dairy",
            "nuts", "tree nuts", "cashew", "almond",
            "walnut", "pistachio", "hazelnut", "pecan",
            "macadamia", "peanut", "peanuts", "groundnut",
            "soy", "soya", "egg", "fish", "crustacean",
            "shellfish", "shrimp", "prawn", "crab",
            "sesame", "sulphites", "sulfites",
            "sulphur dioxide", "sulfur dioxide"
        ]

        packaging_boundary = re.compile(
            r"\b(?:"
            r"additional\s+preservative|"
            r"nutrition(?:al)?[\W_]+information|"
            r"store\s+in|"
            r"away\s+from|"
            r"net\s+weight|"
            r"batch\s+no|"
            r"mfd\.?|"
            r"manufactured|"
            r"use\s+by|"
            r"best\s+before|"
            r"permitted\s+class|"
            r"vegetarian|"
            r"non[- ]?vegetarian"
            r")\b",
            flags=re.IGNORECASE
        )

        pattern = re.compile(
            r"\b(may\s+contain|contains)\b"
            r"\s*[:\-]?\s*"
            r"(.*?)"
            r"(?=\bmay\s+contain\b|"
            r"\bcontains\b|$)",
            flags=re.IGNORECASE | re.DOTALL
        )

        for match in pattern.finditer(cleaned_text):

            heading = re.sub(
                r"\s+",
                " ",
                match.group(1).lower()
            ).strip()

            value = match.group(2).strip()

            boundary = packaging_boundary.search(value)

            if boundary:
                value = value[:boundary.start()]

            value = re.sub(
                r"[\s.,;:|()\[\]{}\-]+$",
                "",
                value
            ).strip()

            if not value:
                continue

            contains_known_allergen = any(
                re.search(
                    r"\b" + re.escape(allergen) + r"\b",
                    value,
                    flags=re.IGNORECASE
                )
                for allergen in known_allergens
            )

            if not contains_known_allergen:
                continue

            key = (
                "may_contain"
                if heading == "may contain"
                else "contains"
            )

            existing = declarations[key]

            if value.lower() not in existing.lower():

                declarations[key] = (
                    f"{existing}; {value}"
                    if existing
                    else value
                )

        return declarations

    # ---------------------------------------------------------
    # STEP 16: ANALYZE IMAGE
    # ---------------------------------------------------------

    def analyze_image(self, image_path):
        """
        Analyze a food-label image.

        1. Extract text using adaptive OCR.
        2. Extract allergen declarations.
        3. Extract the ingredient section.
        4. Identify ingredients using the database.
        5. Analyze available ingredient risk information.

        ML predictions are intentionally excluded.
        """

        if cv2 is None or pytesseract is None:
            raise RuntimeError("Native OCR is unavailable in this runtime.")
        return self.analyze_text(self.extract_text(image_path), correct=False)

    def analyze_text(self, extracted_text, *, correct=True):
        """Analyze text from either OCR runtime with the same rules."""
        from app.services.ingredient_analyzer import (
            identify_ingredients,
            analyze_ingredient_risks
        )

        if not isinstance(extracted_text, str):
            raise ValueError("Invalid extracted text.")
        if len(extracted_text) > 40000:
            raise ValueError("The extracted label text is too long.")
        if correct:
            extracted_text = self.correct_ocr_words(extracted_text)

        if not extracted_text or not extracted_text.strip():

            raise ValueError(
                "Could not extract readable text from the image. "
                "Please upload a clearer food-label image."
            )

        allergen_declarations = (
            self.extract_allergen_declarations(
                extracted_text
            )
        )

        ingredient_text = (
            self.extract_ingredients_section(
                extracted_text
            )
        )

        if (
            not ingredient_text
            or ingredient_text == self.NOT_FOUND
        ):

            raise ValueError(
                "Could not find the ingredient section. "
                "Please upload an image showing the ingredients heading."
            )

        identified_results = identify_ingredients(
            ingredient_text
        )

        analysis_results = analyze_ingredient_risks(
            identified_results
        )

        return {
            "extracted_text": extracted_text,
            "ingredient_text": ingredient_text,
            "allergen_declarations": allergen_declarations,
            "analysis_results": analysis_results
        }
