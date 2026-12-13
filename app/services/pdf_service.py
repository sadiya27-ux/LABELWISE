
import os
from xml.sax.saxutils import escape, quoteattr

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether
)


class PDFService:

    def generate_pdf(self, report, output_path, allergen_declarations=None):

        if allergen_declarations is None:
            allergen_declarations = {
                "contains": None,
                "may_contain": None
            }

        output_directory = os.path.dirname(output_path)

        if output_directory:
            os.makedirs(output_directory, exist_ok=True)

        document = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            rightMargin=40,
            leftMargin=40,
            topMargin=40,
            bottomMargin=40
        )

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "ReportTitle",
            parent=styles["Title"],
            alignment=TA_CENTER,
            fontSize=20,
            spaceAfter=20
        )

        heading_style = ParagraphStyle(
            "SectionHeading",
            parent=styles["Heading2"],
            textColor=colors.darkblue,
            spaceBefore=12,
            spaceAfter=8
        )

        ingredient_heading_style = ParagraphStyle(
            "IngredientHeading",
            parent=styles["Heading3"],
            textColor=colors.darkblue,
            spaceBefore=10,
            spaceAfter=8
        )

        subheading_style = ParagraphStyle(
            "SubHeading",
            parent=styles["Heading4"],
            textColor=colors.darkblue,
            spaceBefore=7,
            spaceAfter=4
        )

        normal_style = styles["BodyText"]

        story = []

        def build_ingredient_details(
            ingredient,
            heading_label="Ingredient"
        ):

            ingredient_name_raw = str(
                ingredient.get("ingredient_name") or "Unknown"
            ).strip()

            ingredient_name = escape(ingredient_name_raw)

            details = []

            details.append(Paragraph(
                f"<b>{heading_label}:</b> {ingredient_name}",
                ingredient_heading_style
            ))

            # Original wording extracted from the food label.
            original_label_name = str(
                ingredient.get("original_label_name") or ""
            ).strip()

            if (
                original_label_name
                and original_label_name.casefold()
                != ingredient_name_raw.casefold()
            ):
                details.append(Paragraph(
                    "<b>Original label wording:</b> "
                    + escape(original_label_name),
                    normal_style
                ))

            # Explain the actual database matching result.
            identification_status = str(
                ingredient.get("identification_status") or ""
            ).strip().casefold()

            if identification_status == "identified":

                details.append(Paragraph(
                    "<b>Identification:</b> "
                    "Matched in ingredient database.",
                    normal_style
                ))

            elif identification_status == "unidentified":

                details.append(Paragraph(
                    "<b>Identification:</b> "
                    "Not identified in the current ingredient database.",
                    normal_style
                ))

                details.append(Paragraph(
                    "This ingredient could not be matched to an existing "
                    "database record. Its identity and properties have "
                    "not been verified by LabelWise.",
                    normal_style
                ))

            else:

                details.append(Paragraph(
                    "<b>Identification:</b> " +
                    escape(
                        str(
                            ingredient.get(
                                "identification_status",
                                "Not available"
                            )
                        )
                    ),
                    normal_style
                ))

            # Database curation status.
            if ingredient.get("data_status_label"):
                details.append(Paragraph(
                    "<b>Database Record Status:</b> " +
                    escape(str(ingredient["data_status_label"])),
                    normal_style
                ))

            # Database category.
            if ingredient.get("category"):
                details.append(Paragraph(
                    "<b>Category:</b> " +
                    escape(str(ingredient["category"])),
                    normal_style
                ))

            # Description.
            if ingredient.get("description"):
                details.append(Paragraph(
                    "<b>Description:</b> " +
                    escape(str(ingredient["description"])),
                    normal_style
                ))

            # Food purpose.
            if ingredient.get("food_purpose"):
                details.append(Paragraph(
                    "<b>Food Purpose:</b> " +
                    escape(str(ingredient["food_purpose"])),
                    normal_style
                ))

            # Allergen information.
            details.append(Paragraph(
                "Database Allergen Information",
                subheading_style
            ))

            allergens = ingredient.get("allergens") or []

            if allergens:
                allergen_names = []

                for item in allergens:
                    name = escape(str(
                        item.get("allergen_name", "Unknown")
                    ))

                    relationship = escape(str(
                        item.get("relationship_type", "")
                    ))

                    allergen_names.append(
                        f"{name} ({relationship})"
                        if relationship else name
                    )

                details.append(Paragraph(
                    ", ".join(allergen_names),
                    normal_style
                ))

                allergen_status = ingredient.get(
                    "allergen_information_status"
                )

                if allergen_status:
                    details.append(Paragraph(
                        "<i>" + escape(str(allergen_status)) + "</i>",
                        normal_style
                    ))

            else:
                details.append(Paragraph(
                    "No allergen associations are recorded for this "
                    "ingredient in the current database. This does not "
                    "confirm that the ingredient is allergen-free.",
                    normal_style
                ))

            # Risk classification.
            details.append(Paragraph(
                "Risk Classification",
                subheading_style
            ))

            risk = ingredient.get("risk_classification")

            if risk:

                risk_name = escape(str(
                    risk.get("classification_name", "Not available")
                ))

                risk_description = escape(str(
                    risk.get("description", "")
                ))

                details.append(Paragraph(
                    f"<b>{risk_name}</b>",
                    normal_style
                ))

                if risk_description:
                    details.append(Paragraph(
                        risk_description,
                        normal_style
                    ))

            else:

                risk_status = escape(str(
                    ingredient.get(
                        "risk_status",
                        "Not assessed - no risk classification recorded"
                    )
                ))

                details.append(Paragraph(
                    "<b>" + risk_status + "</b>",
                    normal_style
                ))

            # Health information.
            if ingredient.get("health_concerns"):

                details.append(Paragraph(
                    "Health Information",
                    subheading_style
                ))

                details.append(Paragraph(
                    escape(str(ingredient["health_concerns"])),
                    normal_style
                ))

            # Regulatory information.
            if ingredient.get("regulatory_information"):

                details.append(Paragraph(
                    "Regulatory Information",
                    subheading_style
                ))

                details.append(Paragraph(
                    escape(str(ingredient["regulatory_information"])),
                    normal_style
                ))

            # References.
            details.append(Paragraph(
                "References",
                subheading_style
            ))

            references = ingredient.get("references") or []

            if references:

                for reference in references:

                    source_name = escape(str(
                        reference.get("source_name", "Unknown")
                    ))

                    reference_title = escape(str(
                        reference.get("title", "Untitled")
                    ))

                    jurisdiction = reference.get("jurisdiction")

                    reference_text = (
                        f"<b>{source_name}:</b> {reference_title}"
                    )

                    if jurisdiction:
                        reference_text += (
                            f" ({escape(str(jurisdiction))})"
                        )

                    details.append(Paragraph(
                        reference_text,
                        normal_style
                    ))

                    source_url = reference.get("source_url")

                    if source_url and str(source_url).startswith(
                        ("https://", "http://")
                    ):

                        link = (
                            f'<link href={quoteattr(str(source_url))}>'
                            "View Source</link>"
                        )

                        details.append(Paragraph(
                            link,
                            normal_style
                        ))

            else:

                details.append(Paragraph(
                    "No references available in the database.",
                    normal_style
                ))

            return KeepTogether(details)

        # REPORT TITLE AND PRODUCT INFORMATION.

        story.append(Paragraph(
            escape(str(report["report_title"])),
            title_style
        ))

        story.append(Spacer(1, 12))

        story.append(Paragraph(
            f"<b>Product Name:</b> {escape(str(report['product_name']))}",
            normal_style
        ))

        story.append(Paragraph(
            f"<b>Generated At:</b> {escape(str(report['generated_at']))}",
            normal_style
        ))

        story.append(Spacer(1, 15))

        # INGREDIENT SUMMARY.

        story.append(Paragraph(
            "Ingredient Summary",
            heading_style
        ))

        summary = report["summary"]

        summary_data = [
            ["Metric", "Count"],
            ["Total Ingredients", str(summary["total_ingredients"])],
            ["Matched in Database", str(summary["identified_ingredients"])],
            ["Not Identified", str(summary["unidentified_ingredients"])],
            [
                "Unique Database Allergen Associations",
                str(summary["total_detected_allergens"])
            ]
        ]

        summary_table = Table(
            summary_data,
            colWidths=[300, 120],
            repeatRows=1
        )

        summary_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.lightblue),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.black),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 8),
        ]))

        story.append(summary_table)

        # ALLERGEN DECLARATIONS FROM PRODUCT LABEL.

        story.append(Paragraph(
            "Allergen Declarations from Product Label",
            heading_style
        ))

        contains_value = allergen_declarations.get("contains")
        may_contain_value = allergen_declarations.get("may_contain")

        story.append(Paragraph(
            "<b>Contains:</b> " + escape(str(contains_value))
            if contains_value
            else "<b>Contains:</b> No declaration identified.",
            normal_style
        ))

        story.append(Spacer(1, 6))

        story.append(Paragraph(
            "<b>May Contain:</b> " + escape(str(may_contain_value))
            if may_contain_value
            else "<b>May Contain:</b> No declaration identified.",
            normal_style
        ))

        story.append(Spacer(1, 8))

        story.append(Paragraph(
            "<i>Note: These declarations are extracted from the product "
            "label using OCR. OCR may misread or miss text. No declaration "
            "identified does not mean the product is allergen-free. "
            "Always verify the original packaging.</i>",
            normal_style
        ))

        # DATABASE ALLERGEN SUMMARY.

        story.append(Paragraph(
            "Database Allergen Summary",
            heading_style
        ))

        allergen_data = [
            ["Allergen", "Occurrences"]
        ]

        for allergen, count in report["allergen_summary"].items():

            allergen_data.append([
                escape(str(allergen)),
                str(count)
            ])

        if len(allergen_data) == 1:
            allergen_data.append([
                "No allergen associations recorded",
                "0"
            ])

        allergen_table = Table(
            allergen_data,
            colWidths=[300, 120],
            repeatRows=1
        )

        allergen_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.lightblue),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 8),
        ]))

        story.append(allergen_table)

        story.append(Spacer(1, 5))

        story.append(Paragraph(
            "<i>Counts represent database allergen associations across "
            "ingredients. They do not confirm the allergen content of "
            "the finished product.</i>",
            normal_style
        ))

        # RISK CLASSIFICATION SUMMARY.

        story.append(Paragraph(
            "Risk Classification Summary",
            heading_style
        ))

        risk_data = [
            ["Classification", "Count"]
        ]

        for risk, count in report["risk_summary"].items():

            risk_data.append([
                escape(str(risk)),
                str(count)
            ])

        if len(risk_data) == 1:
            risk_data.append([
                "No classifications recorded",
                "0"
            ])

        risk_table = Table(
            risk_data,
            colWidths=[300, 120],
            repeatRows=1
        )

        risk_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.lightblue),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 8),
        ]))

        story.append(risk_table)

        story.append(Spacer(1, 5))

        story.append(Paragraph(
            "<i>Not assessed means no risk classification is recorded. "
            "Insufficient information means the available information "
            "does not support a reliable assessment. Neither status "
            "establishes that an ingredient is safe or harmful.</i>",
            normal_style
        ))

        # INDIVIDUAL INGREDIENT ANALYSIS.

        story.append(Paragraph(
            "Individual Ingredient Analysis",
            heading_style
        ))

        ingredients = report["ingredient_details"]

        children_by_parent = {}

        for ingredient in ingredients:

            parent_name = ingredient.get("parent_ingredient")

            if parent_name:

                parent_key = str(parent_name).strip().casefold()

                children_by_parent.setdefault(
                    parent_key,
                    []
                ).append(ingredient)

        rendered_child_ids = set()

        for ingredient in ingredients:

            parent_name = ingredient.get("parent_ingredient")

            if parent_name:
                continue

            ingredient_name = str(
                ingredient.get("ingredient_name") or "Unknown"
            )

            ingredient_key = ingredient_name.strip().casefold()

            children = children_by_parent.get(
                ingredient_key,
                []
            )

            is_parent = (
                ingredient.get("is_parent_ingredient", False)
                or bool(children)
            )

            if is_parent:

                story.append(build_ingredient_details(
                    ingredient,
                    heading_label="Parent Ingredient"
                ))

                if children:

                    story.append(Paragraph(
                        "Subingredients",
                        subheading_style
                    ))

                    for child in children:

                        story.append(build_ingredient_details(
                            child,
                            heading_label="Subingredient"
                        ))

                        rendered_child_ids.add(id(child))

            else:

                story.append(build_ingredient_details(
                    ingredient,
                    heading_label="Ingredient"
                ))

            story.append(Spacer(1, 12))

        # Render children without a matching parent.

        for ingredient in ingredients:

            if (
                ingredient.get("parent_ingredient")
                and id(ingredient) not in rendered_child_ids
            ):

                story.append(build_ingredient_details(
                    ingredient,
                    heading_label="Ingredient"
                ))

                story.append(Spacer(1, 12))

        # DISCLAIMER.

        story.append(Spacer(1, 10))

        story.append(Paragraph(
            "<b>Disclaimer:</b> This report is generated using available "
            "ingredient database information. A database match confirms "
            "that an ingredient name was matched to a record; it does not "
            "guarantee that every detail has been independently verified. "
            "Results also depend on OCR accuracy and database completeness. "
            "Missing information does not establish that an ingredient "
            "is safe or allergen-free. Always verify allergen information "
            "using the original product packaging.",
            normal_style
        ))

        document.build(story)

        return output_path
