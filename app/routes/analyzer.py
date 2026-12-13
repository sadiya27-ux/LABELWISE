
import os
import uuid

from flask import (
    Blueprint,
    render_template,
    request,
    flash,
    redirect,
    url_for,
    current_app,
    send_from_directory,
    abort
)

from flask_login import login_required, current_user
from werkzeug.utils import secure_filename

from app.extensions import db
from app.models import AnalysisHistory, AnalysisDetail

from app.services.ocr_service import OCRService
from app.services.report_service import ReportService
from app.services.pdf_service import PDFService


analyzer = Blueprint(
    "analyzer",
    __name__,
    url_prefix="/analyzer"
)

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}


# USER-ONLY ACCESS PROTECTION
def user_only():
    if current_user.role == "admin":
        abort(403)


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# UPLOAD AND ANALYZE FOOD PRODUCT
@analyzer.route("/", methods=["GET", "POST"])
@login_required
def upload():

    user_only()

    if request.method == "POST":

        image_file = request.files.get("label_image")

        if not image_file or image_file.filename == "":
            flash(
                "Please upload an image or take a photo.",
                "danger"
            )
            return redirect(url_for("analyzer.upload"))

        if not allowed_file(image_file.filename):
            flash(
                "Only JPG, JPEG and PNG images are allowed.",
                "danger"
            )
            return redirect(url_for("analyzer.upload"))

        original_filename = secure_filename(image_file.filename)
        extension = original_filename.rsplit(".", 1)[1].lower()

        unique_filename = f"{uuid.uuid4().hex}.{extension}"

        upload_folder = os.path.join(
            current_app.instance_path,
            "uploads"
        )

        os.makedirs(upload_folder, exist_ok=True)

        image_path = os.path.join(
            upload_folder,
            unique_filename
        )

        image_file.save(image_path)

        try:

            # OCR AND INGREDIENT ANALYSIS

            ocr_service = OCRService()

            results = ocr_service.analyze_image(image_path)

            product_name = os.path.splitext(
                original_filename
            )[0]

            # EXTRACT LABEL ALLERGEN DECLARATIONS

            allergen_declarations = results.get(
                "allergen_declarations",
                {
                    "contains": None,
                    "may_contain": None
                }
            )

            # GENERATE REPORT

            report_service = ReportService()

            report = report_service.generate_report(
                results["analysis_results"],
                product_name=product_name
            )

            # GENERATE PDF

            report_folder = os.path.join(
                current_app.instance_path,
                "reports"
            )

            os.makedirs(report_folder, exist_ok=True)

            pdf_filename = f"{uuid.uuid4().hex}.pdf"

            pdf_path = os.path.join(
                report_folder,
                pdf_filename
            )

            pdf_service = PDFService()

            pdf_service.generate_pdf(
                report,
                pdf_path,
                allergen_declarations=allergen_declarations
            )

            # SAVE ANALYSIS HISTORY

            history = AnalysisHistory(
                user_id=current_user.user_id,
                input_method="image",
                original_input=product_name,
                ocr_extracted_text=results["extracted_text"],
                declared_contains=allergen_declarations.get("contains"),
                declared_may_contain=allergen_declarations.get("may_contain"),
                pdf_filename=pdf_filename
            )

            db.session.add(history)

            db.session.flush()

            # SAVE INDIVIDUAL INGREDIENT RESULTS

            for item in results["analysis_results"]:

                ingredient = item.get("ingredient")

                risk = item.get("risk_classification")

                if risk:
                    explanation = risk.get("description")

                elif ingredient is None:
                    explanation = "Ingredient not found in the database."

                else:
                    explanation = "No risk classification is available."

                # Use actual database category for identified ingredients.
                # Use ML suggestion only for unidentified ingredients.

                if ingredient and ingredient.category:

                    predicted_category = (
                        ingredient.category.category_name
                    )

                    prediction_confidence = None

                elif ingredient is None:

                    predicted_category = item.get(
                        "predicted_category"
                    )

                    prediction_confidence = item.get(
                        "prediction_confidence"
                    )

                else:

                    predicted_category = None
                    prediction_confidence = None

                detail = AnalysisDetail(
                    analysis_id=history.analysis_id,

                    ingredient_id=(
                        ingredient.ingredient_id
                        if ingredient else None
                    ),

                    entered_name=item["entered_name"],

                    identification_status=item["identification_status"],

                    match_method=item.get("match_method"),

                    predicted_category=predicted_category,

                    prediction_confidence=prediction_confidence,

                    risk_id=(
                        ingredient.risk_id
                        if ingredient else None
                    ),

                    result_explanation=explanation
                )

                db.session.add(detail)

            db.session.commit()

            return render_template(
                "analysis_result.html",
                results=results,
                report=report,
                pdf_filename=pdf_filename,
                allergen_declarations=allergen_declarations
            )

        except Exception as error:

            db.session.rollback()

            current_app.logger.exception(
                "Food label analysis failed"
            )

            flash(
                f"Analysis failed: {error}",
                "danger"
            )

            return redirect(url_for("analyzer.upload"))

    return render_template("upload.html")


# VIEW ANALYSIS HISTORY
@analyzer.route("/history")
@login_required
def history():

    user_only()

    analyses = (
        AnalysisHistory.query
        .filter_by(user_id=current_user.user_id)
        .order_by(AnalysisHistory.created_at.desc())
        .all()
    )

    return render_template(
        "analysis_history.html",
        analyses=analyses
    )


# VIEW INDIVIDUAL SAVED ANALYSIS
@analyzer.route("/history/<int:analysis_id>")
@login_required
def history_detail(analysis_id):

    user_only()

    analysis = AnalysisHistory.query.filter_by(
        analysis_id=analysis_id,
        user_id=current_user.user_id
    ).first_or_404()

    return render_template(
        "history_detail.html",
        analysis=analysis
    )


# DOWNLOAD PDF REPORT - WITH OWNERSHIP VERIFICATION
@analyzer.route("/download/<filename>")
@login_required
def download_report(filename):

    user_only()

    filename = secure_filename(filename)

    if not filename.lower().endswith(".pdf"):
        abort(404)

    # Verify that the PDF belongs to the logged-in user.

    analysis = AnalysisHistory.query.filter_by(
        pdf_filename=filename,
        user_id=current_user.user_id
    ).first()

    if analysis is None:
        abort(404)

    report_folder = os.path.join(
        current_app.instance_path,
        "reports"
    )

    return send_from_directory(
        report_folder,
        filename,
        as_attachment=True,
        download_name="food_ingredient_analysis_report.pdf"
    )
