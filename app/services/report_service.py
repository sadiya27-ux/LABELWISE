
from datetime import datetime


class ReportService:

    def generate_report(self, analysis_results, product_name="Unknown Product"):

        total_ingredients = len(analysis_results)

        identified_count = 0
        unidentified_count = 0

        allergen_summary = {}
        risk_summary = {}

        ingredient_details = []

        # Validate product name.
        product_name = str(product_name or "").strip()

        if not product_name or product_name.casefold() in {
            "unknown",
            "unknown product",
            "chat",
            "none",
            "null"
        }:
            product_name = "Product name not provided"

        for result in analysis_results:

            # Original wording from the food label.
            original_label_name = str(
                result.get("entered_name") or "Unknown"
            ).strip()

            # Recognised database ingredient name.
            database_ingredient_name = str(
                result.get("database_ingredient_name") or ""
            ).strip()

            additive_code = str(
                result.get("additive_code") or ""
            ).strip()

            # Prefer the recognised database name.
            if database_ingredient_name:

                ingredient_name = database_ingredient_name

                # Add the additive code only if it is not
                # already included in the database name.
                if (
                    additive_code
                    and additive_code.casefold()
                    not in ingredient_name.casefold()
                ):
                    ingredient_name = (
                        f"{ingredient_name} ({additive_code})"
                    )

            else:
                ingredient_name = original_label_name

            identification_status = str(
                result.get(
                    "identification_status",
                    "unidentified"
                )
            ).strip().lower()

            allergens = result.get("allergens") or []

            risk = result.get("risk_classification")

            # Identification counts.
            if identification_status == "identified":
                identified_count += 1
            else:
                unidentified_count += 1

            # Database allergen associations.
            for allergen in allergens:

                allergen_name = allergen.get(
                    "allergen_name",
                    "Unknown"
                )

                allergen_summary[allergen_name] = (
                    allergen_summary.get(allergen_name, 0) + 1
                )

            # Risk classification.
            if risk and risk.get("classification_name"):

                classification = str(
                    risk.get("classification_name")
                ).strip()

                risk_status = classification

            else:

                classification = "Not assessed"

                risk_status = (
                    "Not assessed - no risk classification recorded"
                )

            risk_summary[classification] = (
                risk_summary.get(classification, 0) + 1
            )

            # Database record status.
            if identification_status == "unidentified":

                data_status = None

                data_status_label = (
                    "Not applicable - ingredient not identified"
                )

            else:

                data_status = result.get("data_status")

                if data_status:
                    data_status = str(data_status).strip().lower()

                if data_status == "curated":

                    data_status_label = "Curated"

                elif data_status == "starter":

                    data_status_label = (
                        "Starter - not yet fully reviewed"
                    )

                else:

                    data_status_label = "Not recorded"

            # Allergen information status.
            if allergens:

                allergen_information_status = (
                    "Database allergen associations recorded. "
                    "These associations do not independently confirm "
                    "the allergen content of the finished product."
                )

            else:

                allergen_information_status = (
                    "No allergen associations are recorded "
                    "for this ingredient in the current database. "
                    "This does not confirm allergen absence."
                )

            # Preserve the ingredient's complete details.
            ingredient_details.append({

                "ingredient_name": ingredient_name,

                "original_label_name": original_label_name,

                "database_ingredient_name": (
                    database_ingredient_name or None
                ),

                "additive_code": additive_code or None,

                "identification_status": identification_status,

                "data_status": data_status,

                "data_status_label": data_status_label,

                "is_parent_ingredient": result.get(
                    "is_parent_ingredient",
                    False
                ),

                "parent_ingredient": result.get(
                    "parent_ingredient"
                ),

                "allergens": allergens,

                "allergen_information_status": (
                    allergen_information_status
                ),

                "risk_classification": risk,

                "risk_status": risk_status,

                "category": result.get("category"),

                "description": result.get("description"),

                "food_purpose": result.get("food_purpose"),

                "health_concerns": result.get("health_concerns"),

                "regulatory_information": result.get(
                    "regulatory_information"
                ),

                "references": result.get("references") or [],

                "predicted_category": (
                    result.get("predicted_category")
                    if identification_status == "unidentified"
                    else None
                ),

                "prediction_confidence": (
                    result.get("prediction_confidence")
                    if identification_status == "unidentified"
                    else None
                )

            })

        # Final report.
        report = {

            "report_title": "Food Ingredient Analysis Report",

            "product_name": product_name,

            "generated_at": datetime.now().strftime(
                "%d-%m-%Y %H:%M:%S"
            ),

            "summary": {

                "total_ingredients": total_ingredients,

                "identified_ingredients": identified_count,

                "unidentified_ingredients": unidentified_count,

                "total_detected_allergens": len(allergen_summary)

            },

            "allergen_summary": allergen_summary,

            "risk_summary": risk_summary,

            "ingredient_details": ingredient_details

        }

        return report
