
import re
from sqlalchemy import func

from app.models import (
    Ingredient,
    IngredientAlias,
)


def normalize_ingredient_name(value):
    """
    Normalize ingredient names for exact matching.

    Removes a trailing INS code in parentheses.
    Does not use fuzzy matching.
    """

    value = (value or "").strip().lower()

    value = re.sub(
        r"\s*\(\s*ins\s*\d+[a-z]?(?:\s*\([^)]*\))?\s*\)\s*$",
        "",
        value,
        flags=re.IGNORECASE
    )

    return " ".join(value.split())


def find_ingredient(query):
    """
    Find an ingredient using:
    1. Normalized exact ingredient name
    2. Exact registered alias
    3. Exact additive code

    A match does not establish ingredient identity or safety.
    """

    if not query or not isinstance(query, str):
        return None, None

    search_term = query.strip()

    if not search_term or len(search_term) > 150:
        return None, None

    normalized = normalize_ingredient_name(search_term)

    # 1. Exact normalized ingredient-name match
    ingredients = Ingredient.query.all()

    for ingredient in ingredients:
        if normalize_ingredient_name(
            ingredient.ingredient_name
        ) == normalized:
            return ingredient, "ingredient_name"

    # 2. Exact registered alias match
    alias = IngredientAlias.query.filter(
        func.lower(IngredientAlias.alias_name) == search_term.lower()
    ).first()

    if alias:
        return alias.ingredient, "alias"

    # 3. Exact additive-code match
    ingredient = Ingredient.query.filter(
        func.lower(
            func.trim(Ingredient.additive_code)
        ) == search_term.lower()
    ).first()

    if ingredient:
        return ingredient, "additive_code"

    return None, None


def get_ingredient_details(query):
    """
    Retrieve ingredient information from LabelWise.

    Returns only information stored in the database.
    """

    ingredient, match_method = find_ingredient(query)

    if ingredient is None:
        return {
            "found": False,
            "query": query,
            "message": (
                "This ingredient was not found in the "
                "LabelWise database. Check the spelling or "
                "try a registered alias or additive code."
            )
        }

    category_name = (
        ingredient.category.category_name
        if ingredient.category
        else None
    )

    risk_name = (
        ingredient.risk_classification.classification_name
        if ingredient.risk_classification
        else None
    )

    allergens = []

    for link in ingredient.allergen_links:
        if link.allergen:
            allergens.append({
                "name": link.allergen.allergen_name,
                "relationship_type": link.relationship_type
            })

    references = []

    for link in ingredient.reference_links:
        if link.reference:
            references.append({
                "source_name": link.reference.source_name,
                "title": link.reference.title,
                "url": link.reference.source_url,
                "jurisdiction": link.reference.jurisdiction,
                "purpose": link.reference_purpose
            })

    return {
        "found": True,
        "query": query,
        "match_method": match_method,
        "ingredient_id": ingredient.ingredient_id,
        "ingredient_name": ingredient.ingredient_name,
        "additive_code": ingredient.additive_code,
        "category": category_name,
        "description": ingredient.description,
        "food_purpose": ingredient.food_purpose,
        "health_concerns": ingredient.health_concerns,
        "regulatory_information": ingredient.regulatory_information,
        "risk_classification": risk_name,
        "data_status": ingredient.data_status,
        "allergens": allergens,
        "references": references
    }


def answer_ingredient_question(query):
    """
    Generate a database-grounded ingredient explanation.

    Missing information is explicitly identified.
    No independent safety or medical conclusion is made.
    """

    details = get_ingredient_details(query)

    if not details["found"]:
        return {
            "found": False,
            "answer": details["message"],
            "details": None
        }

    def display(value):
        return value if value else "Not available in the database"

    lines = [
        f"Ingredient: {details['ingredient_name']}",
        f"Additive code: {display(details['additive_code'])}",
        f"Category: {display(details['category'])}",
        f"Description: {display(details['description'])}",
        f"Food purpose: {display(details['food_purpose'])}",
        f"Health information: {display(details['health_concerns'])}",
        (
            "Regulatory information: "
            f"{display(details['regulatory_information'])}"
        ),
        (
            "Database risk classification: "
            f"{display(details['risk_classification'])}"
        )
    ]

    if details["allergens"]:
        lines.append("Linked allergen information:")

        for allergen in details["allergens"]:
            lines.append(
                f"- {allergen['name']} "
                f"({allergen['relationship_type']})"
            )
    else:
        lines.append(
            "Linked allergen information: "
            "No allergen mapping is recorded in the database."
        )

    if details["references"]:
        lines.append("Available references:")

        for reference in details["references"]:
            lines.append(
                f"- {reference['source_name']}: "
                f"{reference['title']}"
            )

            if reference["url"]:
                lines.append(f"  Source: {reference['url']}")
    else:
        lines.append(
            "References: No linked references are available."
        )

    lines.extend([
        "",
        (
            "Important: This explanation reflects information "
            "stored in the LabelWise database. Missing information "
            "does not mean an ingredient is safe or allergen-free. "
            "This is educational information, not a medical "
            "or food-safety guarantee."
        )
    ])

    return {
        "found": True,
        "answer": "\n".join(lines),
        "details": details
    }
