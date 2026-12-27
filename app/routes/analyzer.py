
import os
import uuid
from io import BytesIO

from flask import (
    Blueprint,
    render_template,
    request,
    flash,
    redirect,
    url_for,
    current_app,
    send_from_directory,
    send_file,
    abort
)

from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import AnalysisHistory, AnalysisDetail

from app.services.report_service import ReportService
from app.services.report_storage import generate_report_pdf, save_report, load_report


analyzer = Blueprint(
    "analyzer",
    __name__,
    url_prefix="/analyzer"
)

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}


# PERSONAL PORTAL ACCESS (records remain scoped to the signed-in account)
def user_only():
    if current_user.role not in ("user", "admin"):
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

        browser_ocr = current_app.config.get("BROWSER_OCR", False)
        extracted_text = None
        image_path = None

        if browser_ocr:
            original_filename = secure_filename(request.form.get("label_filename", ""))
            extracted_text = request.form.get("label_ocr_text", "")
            if len(extracted_text) > 40000:
                flash("The label text is too long. Please scan a smaller label.", "danger")
                return redirect(url_for("analyzer.upload"))
            if not allowed_file(original_filename) or not extracted_text.strip():
                flash("Select a readable food-label image and wait for the scan to finish.", "danger")
                return redirect(url_for("analyzer.upload"))
        else:
            image_file = request.files.get("label_image")
            if not image_file or not image_file.filename:
                flash("Please upload an image or take a photo.", "danger")
                return redirect(url_for("analyzer.upload"))

            if not allowed_file(image_file.filename):
                flash("Only JPG, JPEG and PNG images are allowed.", "danger")
                return redirect(url_for("analyzer.upload"))

            original_filename = secure_filename(image_file.filename)
            if not allowed_file(original_filename):
                flash("Invalid image filename.", "danger")
                return redirect(url_for("analyzer.upload"))
            extension = original_filename.rsplit(".", 1)[1].lower()
            unique_filename = f"{uuid.uuid4().hex}.{extension}"
            upload_folder = current_app.config["ANALYZER_UPLOAD_FOLDER"]
            os.makedirs(upload_folder, exist_ok=True)
            image_path = os.path.join(upload_folder, unique_filename)
            image_file.save(image_path)

        try:

            # OCR AND INGREDIENT ANALYSIS

            from app.services.ocr_service import OCRService
            ocr_service = OCRService()

            if browser_ocr:
                results = ocr_service.analyze_text(extracted_text)
            else:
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

            report_folder = current_app.config[
             "REPORT_FOLDER"
            ]

            os.makedirs(report_folder, exist_ok=True)

            pdf_filename = f"{uuid.uuid4().hex}.pdf"

            pdf_path = os.path.join(
                report_folder,
                pdf_filename
            )

            generate_report_pdf(report, pdf_path, allergen_declarations)

            save_report(pdf_filename, pdf_path)
            if current_app.config.get("REPORTS_KV", False):
                os.remove(pdf_path)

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

            current_app.logger.error("Food label analysis failed (%s).", type(error).__name__)

            flash(
                "Analysis could not be completed. Try a clearer label and try again.",
                "danger"
            )

            return redirect(url_for("analyzer.upload"))

    return render_template("upload.html")


# VIEW ANALYSIS HISTORY
@analyzer.route("/history")
@login_required
def history():

    user_only()

    page = request.args.get("page", default=1, type=int)
    if page < 1 or page > 10000:
        page = 1
    search = request.args.get("q", "").strip()[:100]
    query = AnalysisHistory.query.filter_by(user_id=current_user.user_id)
    if search:
        query = query.filter(AnalysisHistory.original_input.icontains(search, autoescape=True))
    pagination = (
        query.options(selectinload(AnalysisHistory.details))
        .order_by(AnalysisHistory.created_at.desc(), AnalysisHistory.analysis_id.desc())
        .paginate(page=page, per_page=25, error_out=False)
    )

    return render_template(
        "analysis_history.html",
        analyses=pagination.items,
        pagination=pagination, search=search,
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

    if current_app.config.get("REPORTS_KV", False):
        pdf_data = load_report(filename)
        if not pdf_data:
            return render_template(
                "report_unavailable.html", analysis_id=analysis.analysis_id
            ), 404
        response = send_file(
            BytesIO(pdf_data), mimetype="application/pdf",
            as_attachment=True, download_name="food_ingredient_analysis_report.pdf",
            max_age=0
        )
        response.cache_control.private = True
        response.cache_control.no_store = True
        return response

    report_folder = current_app.config[
    "REPORT_FOLDER"
    ]

    return send_from_directory(
        report_folder,
        filename,
        as_attachment=True,
        download_name="food_ingredient_analysis_report.pdf"
    )

# The catalog is a separate read-only lookup, not a substitute for label analysis.
from app.routes.barcode import barcode_lookup
analyzer.add_url_rule("/barcode", endpoint="barcode_lookup", view_func=barcode_lookup, methods=["GET", "POST"])
