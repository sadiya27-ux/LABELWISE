
import os
import re

import cv2
import numpy as np
import pytesseract


class OCRService:

    def __init__(self):
        pass

    # ---------------------------------------------------------
    # STEP 1: CHECK IMAGE
    # ---------------------------------------------------------

    def check_image(self, image_path):

        if not image_path or not os.path.exists(image_path):
            raise FileNotFoundError("Image file not found.")

        image = cv2.imread(image_path)

        if image is None:
            raise ValueError("Unable to read the uploaded image.")

        return image

    # ---------------------------------------------------------
    # STEP 2: PREPROCESS IMAGE
    # ---------------------------------------------------------

    def preprocess_image(self, image_path):

        image = self.check_image(image_path)

        gray = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2GRAY
        )

        height, width = gray.shape

        if width < 1000:
            scale = 4
        elif width < 2000:
            scale = 2
        else:
            scale = 1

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
            9,
            75,
            75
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
    # STEP 3: CREATE IMAGE VARIANTS
    # ---------------------------------------------------------

    def create_image_variants(self, image_path):

        enhanced = self.preprocess_image(image_path)

        _, otsu = cv2.threshold(
            enhanced,
            0,
            255,
            cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )

        adaptive = cv2.adaptiveThreshold(
            enhanced,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            31,
            11
        )

        return [
            enhanced,
            otsu,
            adaptive
        ]

    # ---------------------------------------------------------
    # STEP 4: CORRECT COMMON OCR ERRORS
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
            "degermed yellow commeal": "degermed yellow cornmeal",
            "soybean oll": "soybean oil",
            "soyabean oil": "soybean oil",
            "soybeanoil": "soybean oil",
            "ascorbic acld": "ascorbic acid",
            "enrlched": "enriched",
            "maltedbarley": "malted barley",
            "folicacid": "folic acid",
            "thiaminmononitrate": "thiamin mononitrate",
            "naturalflavor": "natural flavor",
            "natural flavour": "natural flavor",
            "ouch conditioner": "dough conditioner",
            "refmed wheat flour": "refined wheat flour",
            "refmed wheat": "refined wheat",
            "refinedwheatflour": "refined wheat flour",
            "ediblevegetableoil": "edible vegetable oil",
            "edible vegetabie oil": "edible vegetable oil",
            "milksolids": "milk solids",
            "invertsugarsyrup": "invert sugar syrup",
            "invert sugar syfup": "invert sugar syrup",
            "cashewnuts": "cashew nuts",
            "lodised salt": "iodised salt",
            "iodised salt": "iodised salt",
            "iodized salt": "iodised salt",
            "emulsifier": "emulsifier",
            "acidity regulator": "acidity regulator",
            "artificialflavour": "artificial flavour",
            "artificial flavor": "artificial flavour",
            "artificial fiavour": "artificial flavour",
            "palm oi1": "palm oil",
            "potassium metabisulphite": "potassium metabisulphite",
            "potassium metabisulfite": "potassium metabisulphite"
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
            r"\bascorbic\s+acid\s+ough\s+conditioner\s*\]",
            "ascorbic acid [dough conditioner]",
            corrected,
            flags=re.IGNORECASE
        )

        corrected = re.sub(
            r"\bascorbic\s+acid\s+dough\s+conditioner\s*\]?",
            "ascorbic acid [dough conditioner]",
            corrected,
            flags=re.IGNORECASE
        )

        corrected = re.sub(
            r"\bthiamin\s+[^A-Za-z0-9\s]{1,8}\s*mononitrate\b",
            "thiamin mononitrate",
            corrected,
            flags=re.IGNORECASE
        )

        corrected = re.sub(
            r"\bleaveni\b",
            "leavening",
            corrected,
            flags=re.IGNORECASE
        )

        corrected = re.sub(
            r"\bleavening\s+tak\s+soda\b",
            "leavening (baking soda",
            corrected,
            flags=re.IGNORECASE
        )

        corrected = re.sub(
            r"\bbak\s+soda\b",
            "baking soda",
            corrected,
            flags=re.IGNORECASE
        )

        corrected = re.sub(
            r"\bsodium\s+acid\s+pee\s*[:;|}]*",
            "sodium acid pyrophosphate",
            corrected,
            flags=re.IGNORECASE
        )

        corrected = re.sub(
            r"\bsodium\s+acid\s+pope\s*7\b",
            "sodium acid pyrophosphate",
            corrected,
            flags=re.IGNORECASE
        )

        corrected = re.sub(
            r"\bleavening\b"
            r"[\s\"'|:;{}()\[\]]*"
            r"baking\s+soda"
            r"\s*[,;|:}]*\s*"
            r"sodium\s+acid\s+pyrophosphate"
            r"[\s\"'|:;{}()\[\]]*"
            r"soybean\s+oil\b",
            "leavening (baking soda, sodium acid pyrophosphate), soybean oil",
            corrected,
            flags=re.IGNORECASE
        )

        corrected = re.sub(
            r"\bpyrophosphate\s*\|\s*soybean\s+oil\b",
            "pyrophosphate), soybean oil",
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

        # Repair a closing bracket misread as J, I or l
        # immediately after a recognisable INS code.

        corrected = re.sub(
            r"\b(INS\s*\d{3,4}(?:\s*\([ivx]+\))?)\s*[JIl]\b",
            r"\1]",
            corrected,
            flags=re.IGNORECASE
        )

        # Repair stray OCR separators between words.

        corrected = re.sub(
            r"(?<=\w)\s+\|\s+(?=\w)",
            " ",
            corrected
        )

        corrected = corrected.replace("|", " ")

        corrected = re.sub(
            r"[ \t]+",
            " ",
            corrected
        )

        return corrected.strip()

    # ---------------------------------------------------------
    # STEP 5: SCORE OCR TEXT
    # ---------------------------------------------------------

    def score_text(self, text):

        if not text or not text.strip():
            return 0

        score = 0
        text_lower = text.lower()

        score += min(len(text), 2000) * 0.005

        if re.search(r"\bingredients?\b", text_lower):
            score += 35

        if re.search(r"\bmay\s+contain\b", text_lower):
            score += 12

        if re.search(r"\bcontains\b", text_lower):
            score += 12

        ingredient_terms = [
            "flour", "sugar", "oil", "milk", "solids",
            "syrup", "salt", "wheat", "maida", "atta",
            "raising", "agent", "emulsifier", "preservative",
            "flavour", "flavor", "acidity", "regulator",
            "nuts", "cashew", "palm", "starch", "protein"
        ]

        for term in ingredient_terms:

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

        if len(text) > 0:

            symbol_ratio = symbols / len(text)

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
    # STEP 6: RUN TESSERACT OCR
    # ---------------------------------------------------------

    def run_ocr(self, image):

        candidates = []

        configurations = [
            "--oem 3 --psm 6",
            "--oem 3 --psm 11",
            "--oem 3 --psm 4",
            "--oem 3 --psm 3"
        ]

        for config in configurations:

            try:

                extracted = pytesseract.image_to_string(
                    image,
                    config=config
                )

                if extracted and extracted.strip():

                    extracted = self.correct_ocr_words(
                        extracted
                    )

                    candidates.append(extracted)

            except pytesseract.TesseractError:
                continue

        return candidates

    # ---------------------------------------------------------
    # STEP 7: REMOVE NUTRITION NOISE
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
    # STEP 8: SCORE INGREDIENT CANDIDATES
    # ---------------------------------------------------------

    def ingredient_candidate_score(self, candidate):

        if not candidate:
            return 0

        score = self.score_text(candidate)

        heading_match = re.search(
            r"\bingredients?\b\s*[:\-]?",
            candidate,
            flags=re.IGNORECASE
        )

        if not heading_match:
            return score - 50

        score += 60

        ingredient_section = self.extract_ingredients_section(
            candidate
        )

        if (
            not ingredient_section
            or ingredient_section == "Ingredient section not found."
        ):
            return score - 30

        words = re.findall(
            r"[A-Za-z]{3,}",
            ingredient_section
        )

        score += min(len(words), 40)

        nutrition_terms = re.findall(
            r"\b(?:energy|protein|carbohydrates|cholesterol|sodium|"
            r"total fat|saturated fat|trans fat|added sugars)\b",
            ingredient_section,
            flags=re.IGNORECASE
        )

        score -= len(nutrition_terms) * 8

        return score

    # ---------------------------------------------------------
    # STEP 9: EXTRACT TEXT USING SPATIAL SEGMENTATION
    # ---------------------------------------------------------

    def extract_text(self, image_path):

        original = self.check_image(image_path)

        height, width = original.shape[:2]

        def read_region(region, configs=None):

            if region.size == 0:
                return ""

            gray = cv2.cvtColor(
                region,
                cv2.COLOR_BGR2GRAY
            )

            gray = cv2.resize(
                gray,
                None,
                fx=3,
                fy=3,
                interpolation=cv2.INTER_CUBIC
            )

            gray = cv2.createCLAHE(
                clipLimit=2.0,
                tileGridSize=(8, 8)
            ).apply(gray)

            if configs is None:

                configs = [
                    "--oem 3 --psm 6",
                    "--oem 3 --psm 4",
                    "--oem 3 --psm 11"
                ]

            candidates = []

            for config in configs:

                try:

                    result = pytesseract.image_to_string(
                        gray,
                        config=config
                    )

                    if result and result.strip():

                        result = self.correct_ocr_words(
                            result
                        )

                        candidates.append(result)

                except pytesseract.TesseractError:
                    continue

            if not candidates:
                return ""

            return max(
                candidates,
                key=self.score_text
            )

        # Existing spatial crop coordinates are preserved.
        # Recalibrate only after inspecting the actual image.

        ingredient_crop = original[
            int(height * 0.12):int(height * 0.33),
            int(width * 0.29):int(width * 0.66)
        ]

        ingredient_text = read_region(
            ingredient_crop
        )

        # Compare the fixed crop with a full-image OCR reading.
        # Use the full-image result only when an ingredient
        # heading and a usable ingredient section are detected.

        full_image_text = read_region(original)

        if full_image_text.strip():

            full_image_ingredients = (
                self.extract_ingredients_section(
                    full_image_text
                )
            )

            if (
                full_image_ingredients
                and full_image_ingredients
                != "Ingredient section not found."
                and self.score_text(full_image_ingredients)
                >= self.score_text(ingredient_text)
            ):

                ingredient_text = full_image_ingredients

        allergen_crop = original[
            int(height * 0.33):int(height * 0.44),
            int(width * 0.29):int(width * 0.56)
        ]

        allergen_text = read_region(
            allergen_crop
        )

        preservative_crop = original[
            int(height * 0.85):int(height * 0.95),
            int(width * 0.09):int(width * 0.51)
        ]

        preservative_text = read_region(
            preservative_crop
        )

        if not ingredient_text.strip():

            raise ValueError(
                "Could not read the ingredient column. "
                "Please upload a clearer image."
            )

        combined_text = (
            "INGREDIENTS:\n"
            + ingredient_text
        )

        if allergen_text.strip():

            combined_text += (
                "\nALLERGEN INFORMATION:\n"
                + allergen_text
            )

        if preservative_text.strip():

            combined_text += (
                "\nADDITIONAL PRESERVATIVE INFORMATION:\n"
                + preservative_text
            )

        return self.correct_ocr_words(
            combined_text
        )

    # ---------------------------------------------------------
    # STEP 10: EXTRACT INGREDIENT SECTION
    # ---------------------------------------------------------

    def extract_ingredients_section(self, text):

        if not text:
            return "Ingredient section not found."

        text = text.replace("\\n", "\n")

        heading_match = re.search(
            r"\bingredients?\b\s*[:\-]?\s*",
            text,
            flags=re.IGNORECASE
        )

        if not heading_match:
            return "Ingredient section not found."

        ingredient_text = text[heading_match.end():]

        # =====================================
        # REMOVE NUTRITION INFORMATION
        # =====================================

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

        # =====================================
        # OTHER SECTION BOUNDARIES
        # =====================================

        section_boundary = re.search(
            r"\b(?:"
            r"allergen[\W_]+information|"
            r"allergen[\W_]+declaration|"
            r"may\s+contain|"
            r"contains|"
            r"additional\s+preservative|"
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

        # =====================================
        # REMOVE REPEATED INGREDIENT HEADING
        # =====================================

        ingredient_text = re.sub(
            r"\bingredients?\s*:",
            " ",
            ingredient_text,
            flags=re.IGNORECASE
        )

        # =====================================
        # CLEAN INGREDIENT LINES
        # =====================================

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
            return "Ingredient section not found."

        return self.correct_ocr_words(
            ingredient_text
        )

    # ---------------------------------------------------------
    # STEP 11: EXTRACT ALLERGEN DECLARATIONS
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

        # Correct only a narrow, recognisable OCR error.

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
            "wheat",
            "gluten",
            "milk",
            "dairy",
            "nuts",
            "tree nuts",
            "cashew",
            "almond",
            "walnut",
            "pistachio",
            "hazelnut",
            "pecan",
            "macadamia",
            "peanut",
            "peanuts",
            "groundnut",
            "soy",
            "soya",
            "egg",
            "fish",
            "crustacean",
            "shellfish",
            "shrimp",
            "prawn",
            "crab",
            "sesame",
            "sulphites",
            "sulfites",
            "sulphur dioxide",
            "sulfur dioxide"
        ]

        allergen_heading = re.search(
            r"allergen[\W_]+(?:information|declaration)\s*:?",
            cleaned_text,
            flags=re.IGNORECASE
        )

        if allergen_heading:

            cleaned_text = cleaned_text[
                allergen_heading.end():
            ]

        packaging_boundary = re.compile(
            r"\b(?:"
            r"additional\s+preservative|"
            r"nutrition(?:al)?[\W_]+information|"
            r"nutritional\s+information|"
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

            if heading == "may contain":

                existing = declarations["may_contain"]

                if value.lower() not in existing.lower():

                    declarations["may_contain"] = (
                        f"{existing}; {value}"
                        if existing
                        else value
                    )

            elif heading == "contains":

                existing = declarations["contains"]

                if value.lower() not in existing.lower():

                    declarations["contains"] = (
                        f"{existing}; {value}"
                        if existing
                        else value
                    )

        return declarations

    # ---------------------------------------------------------
    # STEP 12: ANALYZE IMAGE
    # ---------------------------------------------------------

    def analyze_image(self, image_path):
        """
        Analyze a food-label image.

        Workflow:
        1. Extract text using OCR.
        2. Extract allergen declarations.
        3. Extract the ingredient section.
        4. Identify ingredients using the database.
        5. Analyze available ingredient risk information.

        ML predictions are intentionally excluded.
        Ingredient identity comes from database matching.
        """

        from app.services.ingredient_analyzer import (
            identify_ingredients,
            analyze_ingredient_risks
        )

        extracted_text = self.extract_text(image_path)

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

        ingredient_text = self.extract_ingredients_section(
            extracted_text
        )

        if (
            not ingredient_text
            or ingredient_text == "Ingredient section not found."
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
