import re

from flask import current_app, has_app_context
from sqlalchemy import func
from sqlalchemy.orm import joinedload
from app.extensions import db

from app.models import (
    Ingredient,
    IngredientAlias,
    RiskClassification
)


def normalize_ingredient_name(name):
    """Normalize a name for exact database matching."""

    if not name:
        return ""

    name = name.lower().strip()
    name = re.sub(r"[^a-z0-9]+", " ", name)

    return " ".join(name.split())


def repair_known_ocr_errors(text):
    """
    Repair specific, recognizable OCR errors.
    Corrections do not establish ingredient identity or safety.
    """

    if not text:
        return text

    text = text.replace("â€”", " ")
    text = text.replace("â€“", " ")
    text = text.replace("âˆ’", " ")

    corrections = [
        (r"\bfiboflavin\b", "riboflavin"),
        (r"\bfibofiavin\b", "riboflavin"),
        (r"\bcommeal\b", "cornmeal"),
        (r"\bcornmeai\b", "cornmeal"),
        (r"\bascorbicacid\b", "ascorbic acid"),
        (r"\bmaltedbarley\b", "malted barley"),
        (r"\bsoybeanoil\b", "soybean oil"),
        (r"\bfolicacid\b", "folic acid"),
        (r"\bthiaminmononitrate\b", "thiamin mononitrate"),
        (r"\bnaturalflavor\b", "natural flavor"),
        (r"\bnaturalflavour\b", "natural flavour"),
        (r"\bough\s+conditioner\b", "dough conditioner"),
        (r"\bouch\s+conditioner\b", "dough conditioner"),
        (r"\bleaveni\b", "leavening"),
        (r"\bleavenin\b", "leavening"),
        (r"\bbak\s+soda\b", "baking soda"),
        (r"\btak\s+soda\b", "baking soda"),
        (r"\bbakin\s+soda\b", "baking soda"),
        (r"\bsodium\s+acid\s+toga\b", "sodium acid pyrophosphate"),
        (r"\bsodium\s+acid\s+pee\b", "sodium acid pyrophosphate"),
        (r"\blodised\b", "iodised"),
        (r"^\s*Gy\s+(?=Wheat\s+Flour\b)", ""),
        (r"\bEdible\s+Vegetable\s*>\s*aE\s+Oil\b", "Edible Vegetable Oil"),
    ]

    for pattern, replacement in corrections:
        text = re.sub(
            pattern,
            replacement,
            text,
            flags=re.IGNORECASE
        )

    # Correct OCR characters after INS 330.
    # For example: INS 330 J -> INS 330
    text = re.sub(
        r"\bINS\s*330\s*[JjIl|](?=\s*(?:[,;]|$))",
        "INS 330",
        text,
        flags=re.IGNORECASE
    )

    # Normalize spacing in additive codes.
    text = re.sub(
        r"\bINS\s*(\d{3}(?:\s*\([ivx]+\))?)",
        r"INS \1",
        text,
        flags=re.IGNORECASE
    )

    # Repair a missing closing bracket in acidity regulator.
    # Example: Acidity Regulator [ INS 330
    # becomes: Acidity Regulator [ INS 330]
    text = re.sub(
        r"(\bAcidity\s+Regulator\s*\[\s*INS\s*330)"
        r"\s*(?=,|;|$)",
        r"\1]",
        text,
        flags=re.IGNORECASE
    )

    flour_pattern = (
        r"(enriched\s+unbleached\s+flour\s*)"
        r"\(\s*"
        r"(wheat\s+flour\s*,\s*"
        r"malted\s+barley\s+flour\s*,\s*"
        r"ascorbic\s+acid\s*\[?\s*"
        r"dough\s+conditioner\s*\]?\s*,\s*"
        r"niacin\s*,\s*"
        r"reduced\s+iron\s*,\s*"
        r"thiamin\s+mononitrate\s*,\s*"
        r"riboflavin\s*,\s*"
        r"folic\s+acid)"
        r"\s*\)?"
    )

    text = re.sub(
        flour_pattern,
        lambda match: (
            match.group(1)
            + "("
            + match.group(2)
            + ")"
        ),
        text,
        flags=re.IGNORECASE
    )

    leavening_pattern = (
        r"\bleavening\b"
        r"[\s\"'|:;{}()\[\]]*"
        r"baking\s+soda"
        r"[\s,;|:}]*"
        r"sodium\s+acid\s+pyrophosphate"
        r"\s*\)?"
        r"[\s,;|:}]*"
        r"soybean\s+oil"
    )

    text = re.sub(
        leavening_pattern,
        "leavening (baking soda, sodium acid pyrophosphate), soybean oil",
        text,
        flags=re.IGNORECASE
    )

    text = text.replace("|", " ")
    text = text.replace('"', "")
    text = text.replace("â€œ", "")
    text = text.replace("â€", "")
    text = text.replace("'", "")

    text = re.sub(
        r"[\s,;]*\\?_\s*$",
        "",
        text
    )

    text = re.sub(r"\s+", " ", text)

    return text.strip()


def repair_damaged_ingredient_groups(text):
    """
    Repair known damaged ingredient groups.
    """

    if not text:
        return text

    # Repair missing opening bracket after Raising Agents.
    text = re.sub(
        r"\b(Raising\s+Agents?)\s+"
        r"(?=INS\s*\d+\s*\()",
        r"\1 [",
        text,
        flags=re.IGNORECASE
    )

    # Close Raising Agents before iodised salt.
    text = re.sub(
        r"(\bRaising\s+Agents?\s*\["
        r".*?INS\s*\d+\s*\([^)]*\)"
        r"(?:\s*[,;]\s*INS\s*\d+\s*\([^)]*\))?)"
        r"\s*(?:J)?\s*[,;]\s*"
        r"(?=(?:iodised)\s+Salt\b)",
        r"\1], ",
        text,
        flags=re.IGNORECASE
    )

    # Close a damaged acidity regulator group.
    text = re.sub(
        r"(\bAcidity\s+Regulator\s*\[\s*INS\s*330)"
        r"\s*(?:J|I|l|\|)?\s*"
        r"(?=,|;|$)",
        r"\1]",
        text,
        flags=re.IGNORECASE
    )

    return text


def split_top_level(text):
    """
    Split ingredients at top-level commas and semicolons.
    Preserve commas inside balanced brackets.
    """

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
    matched_openings = set()

    for index, char in enumerate(text):

        if char in opening_to_closing:
            stack.append((char, index))

        elif char in closing_to_opening:

            if stack and stack[-1][0] == closing_to_opening[char]:
                _, opening_index = stack.pop()
                matched_openings.add(opening_index)

    ingredients = []
    current = []
    bracket_stack = []

    for index, char in enumerate(text):

        if char in opening_to_closing and index in matched_openings:
            bracket_stack.append(opening_to_closing[char])

        elif char in closing_to_opening:

            if bracket_stack and char == bracket_stack[-1]:
                bracket_stack.pop()

        if char in ",;" and not bracket_stack:

            item = "".join(current).strip(" .:-\t\n\r")

            if item and re.search(r"[A-Za-z]{2,}", item):
                ingredients.append(item)

            current = []
            continue

        current.append(char)

    final_item = "".join(current).strip(" .:-\t\n\r")

    if final_item and re.search(r"[A-Za-z]{2,}", final_item):
        ingredients.append(final_item)

    return ingredients


def extract_parent_and_subingredients(ingredient):
    """
    Extract the parent and the contents of one balanced
    trailing bracket group.
    """

    ingredient = ingredient.strip()

    if not ingredient:
        return ingredient, []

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

    opening_position = None

    for index, char in enumerate(ingredient):

        if char in opening_to_closing:
            opening_position = index
            break

    if opening_position is None:
        return ingredient, []

    parent = ingredient[:opening_position].strip()

    if not parent:
        return ingredient, []

    stack = []
    closing_position = None

    for index in range(opening_position, len(ingredient)):

        char = ingredient[index]

        if char in opening_to_closing:
            stack.append(opening_to_closing[char])

        elif char in closing_to_opening:

            if not stack or char != stack[-1]:
                return ingredient, []

            stack.pop()

            if not stack:
                closing_position = index
                break

    if closing_position is None:
        return ingredient, []

    if ingredient[closing_position + 1:].strip():
        return ingredient, []

    inner_text = ingredient[
        opening_position + 1:closing_position
    ].strip()

    if not inner_text:
        return ingredient, []

    children = split_top_level(inner_text)

    if not children:
        return ingredient, []

    return parent, children


def clean_ingredient_text(text):
    """Clean OCR text and split top-level ingredients."""

    if not text or not text.strip():
        return []

    text = re.sub(
        r"^\s*ingredients?\s*[:\-]?",
        "",
        text.strip(),
        flags=re.IGNORECASE
    )

    text = repair_known_ocr_errors(text)
    text = repair_damaged_ingredient_groups(text)

    text = re.sub(
        r"[,;]\s*[,;]+",
        ",",
        text
    )

    return split_top_level(text)


def get_matching_variants(name):
    """Generate conservative matching variants."""

    variants = []

    original = normalize_ingredient_name(name)

    if original:
        variants.append(original)

    without_percentage = re.sub(
        r"\(\s*\d+(?:\.\d+)?\s*%\s*\)",
        "",
        name
    )

    normalized_percentage = normalize_ingredient_name(
        without_percentage
    )

    if normalized_percentage and normalized_percentage not in variants:
        variants.append(normalized_percentage)

    if re.fullmatch(
        r"\s*edible\s+vegetable\s+oil\s*",
        name,
        flags=re.IGNORECASE
    ):
        vegetable_oil_variant = normalize_ingredient_name(
            "Vegetable oil"
        )

        if vegetable_oil_variant not in variants:
            variants.append(vegetable_oil_variant)

    return variants


def _normalized_db_name(column):
    # Equivalent to normalize_ingredient_name for the PostgreSQL catalog.
    return func.btrim(func.regexp_replace(func.lower(column), "[^a-z0-9]+", " ", "g"))


def _lookup_keys_for_names(names):
    keys = set()
    for name in names:
        keys.update(get_matching_variants(name))
        match = re.match(
            r"^\s*(INS\s+\d{3}(?:\s*\([ivx]+\))?)"
            r"(?=\s*[-–—:]\s*|\s|$)", name, flags=re.IGNORECASE
        )
        if match:
            keys.add(normalize_ingredient_name(match.group(1)))
    return keys


def build_ingredient_lookup(matching_keys=None):
    """Build canonical-name and approved-alias lookup.

    Cloudflare can restrict the query to the same exact candidate keys. This
    avoids loading the whole catalog while keeping precedence and ambiguity rules.
    """

    ingredient_lookup = {}

    if matching_keys is not None and not matching_keys:
        return ingredient_lookup

    ingredients = Ingredient.query
    if matching_keys is not None:
        ingredients = ingredients.filter(
            _normalized_db_name(Ingredient.ingredient_name).in_(matching_keys)
        )
    for ingredient in ingredients.all():

        normalized_name = normalize_ingredient_name(
            ingredient.ingredient_name
        )

        if not normalized_name:
            continue

        if normalized_name not in ingredient_lookup:

            ingredient_lookup[normalized_name] = (
                ingredient,
                "exact"
            )

        else:

            existing = ingredient_lookup[normalized_name]

            if existing is None:
                continue

            existing_ingredient = existing[0]

            if existing_ingredient.ingredient_id != ingredient.ingredient_id:
                ingredient_lookup[normalized_name] = None

    canonical_names = set(ingredient_lookup.keys())

    aliases = IngredientAlias.query
    if matching_keys is not None:
        aliases = aliases.filter(
            _normalized_db_name(IngredientAlias.alias_name).in_(matching_keys)
        ).options(joinedload(IngredientAlias.ingredient))
    for alias in aliases.all():

        normalized_alias = normalize_ingredient_name(
            alias.alias_name
        )

        if not normalized_alias:
            continue

        if normalized_alias in canonical_names:
            continue

        existing = ingredient_lookup.get(normalized_alias)

        alias_ingredient = alias.ingredient
        if alias_ingredient is None:
            continue

        if normalized_alias not in ingredient_lookup:
            ingredient_lookup[normalized_alias] = (
                alias_ingredient,
                "alias"
            )

        elif existing is None:
            continue

        else:

            existing_ingredient = existing[0]

            if existing_ingredient.ingredient_id != alias_ingredient.ingredient_id:
                ingredient_lookup[normalized_alias] = None

    return ingredient_lookup


def match_single_ingredient(entered_name, ingredient_lookup):
    """Match using exact names or approved additive-code aliases."""

    variants = get_matching_variants(entered_name)

    # First, preserve existing exact and alias matching.
    ambiguous_match = False

    for variant in variants:
        if variant not in ingredient_lookup:
            continue

        match = ingredient_lookup[variant]

        if match is None:
            ambiguous_match = True
            continue

        ingredient, match_method = match

        return {
            "entered_name": entered_name,
            "ingredient": ingredient,
            "identification_status": "identified",
            "match_method": match_method
        }

    # Then check an approved INS alias at the beginning.
    code_match = re.match(
        r"^\s*(INS\s+\d{3}(?:\s*\([ivx]+\))?)"
        r"(?=\s*[-–—:]\s*|\s|$)",
        entered_name,
        flags=re.IGNORECASE
    )

    if code_match:
        code_variant = normalize_ingredient_name(
            code_match.group(1)
        )

        match = ingredient_lookup.get(code_variant)

        if match is not None:
            ingredient, match_method = match

            return {
                "entered_name": entered_name,
                "ingredient": ingredient,
                "identification_status": "identified",
                "match_method": match_method
            }

    return {
        "entered_name": entered_name,
        "ingredient": None,
        "identification_status": "unidentified",
        "match_method": None
    }


def identify_ingredients(text):
    """
    Identify ingredients without creating duplicate records
    for alternative names, percentages or additive descriptions.

    Genuine compound ingredients retain their parent-child
    relationships, even when the parent is unidentified.
    """

    cleaned_ingredients = clean_ingredient_text(text)

    # Parse each name once, then load only its candidate records on Workers.
    entries = [(name, *extract_parent_and_subingredients(name)) for name in cleaned_ingredients]
    if (has_app_context() and current_app.config.get("BROWSER_OCR")
            and db.engine.dialect.name == "postgresql"):
        names = [part for _, parent, children in entries for part in [parent, *children]]
        ingredient_lookup = build_ingredient_lookup(_lookup_keys_for_names(names))
    else:
        ingredient_lookup = build_ingredient_lookup()

    results = []

    for entered_name, parent_name, children in entries:

        parent_result = match_single_ingredient(
            parent_name,
            ingredient_lookup
        )

        parent_result["is_parent_ingredient"] = False
        parent_result["parent_ingredient"] = None

        if not children:

            parent_result["entered_name"] = entered_name
            results.append(parent_result)
            continue

        child_results = []

        for child_name in children:

            child_result = match_single_ingredient(
                child_name,
                ingredient_lookup
            )

            child_result["is_parent_ingredient"] = False
            child_result["parent_ingredient"] = parent_name

            child_results.append(child_result)

        all_additive_codes = all(
            re.match(
                r"^\s*INS\s*\d+",
                item["entered_name"],
                flags=re.IGNORECASE
            )
            for item in child_results
        )

        if all_additive_codes:

            for item in child_results:
                item["parent_ingredient"] = None
                results.append(item)

            continue

        if len(child_results) == 1:

            child_result = child_results[0]

            if parent_result["identification_status"] == "identified":

                parent_result["entered_name"] = entered_name
                results.append(parent_result)

            elif child_result["identification_status"] == "identified":

                child_result["entered_name"] = entered_name
                child_result["parent_ingredient"] = None
                results.append(child_result)

            else:

                parent_result["entered_name"] = entered_name
                results.append(parent_result)

            continue

        parent_result["entered_name"] = entered_name
        parent_result["is_parent_ingredient"] = True

        results.append(parent_result)

        results.extend(child_results)

    return results


def analyze_ingredient_risks(identified_results):
    """Retrieve available database information for each ingredient."""

    analysis_results = []

    for result in identified_results:

        ingredient = result["ingredient"]

        if ingredient is None:

            analysis_results.append({
                **result,
                "data_status": None,
                "category": None,
                "description": None,
                "food_purpose": None,
                "allergens": [],
                "risk_classification": None,
                "health_concerns": None,
                "regulatory_information": None,
                "references": []
            })

            continue

        allergens = []

        for link in ingredient.allergen_links:

            allergens.append({
                "allergen_name": link.allergen.allergen_name,
                "relationship_type": link.relationship_type
            })

        risk = None

        if ingredient.risk_id is not None:

            risk = RiskClassification.query.filter_by(
                risk_id=ingredient.risk_id
            ).first()

        risk_information = None

        if risk:

            risk_information = {
                "classification_name": risk.classification_name,
                "description": risk.description,
                "criteria": risk.classification_criteria
            }

        references = []

        for link in ingredient.reference_links:

            reference = link.reference

            references.append({
                "source_name": reference.source_name,
                "title": reference.title,
                "source_url": reference.source_url,
                "jurisdiction": reference.jurisdiction
            })

        category_name = None

        if ingredient.category:
            category_name = ingredient.category.category_name

        analysis_results.append({
            **result,
            "data_status": ingredient.data_status,
            "category": category_name,
            "description": ingredient.description,
            "food_purpose": ingredient.food_purpose,
            "allergens": allergens,
            "risk_classification": risk_information,
            "health_concerns": ingredient.health_concerns,
            "regulatory_information": ingredient.regulatory_information,
            "references": references
        })

    return analysis_results
