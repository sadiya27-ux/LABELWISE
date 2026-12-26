
from flask import (
    Blueprint,
    render_template,
    request,
    current_app,
    abort
)

from flask_login import login_required, current_user

from app.services.assistant_service import (
    answer_ingredient_question
)


assistant = Blueprint("assistant", __name__)


# PERSONAL PORTAL ACCESS (records remain scoped to the signed-in account)
def user_only():
    if current_user.role not in ("user", "admin"):
        abort(403)


@assistant.route("/assistant", methods=["GET", "POST"])
@login_required
def chat():

    user_only()

    question = ""
    result = None
    error = None

    if request.method == "POST":

        question = request.form.get(
            "question", ""
        ).strip()

        if not question:
            error = (
                "Please enter an ingredient name "
                "or additive code."
            )

        elif len(question) > 150:
            error = (
                "Please keep your question "
                "within 150 characters."
            )

        else:
            try:
                result = answer_ingredient_question(
                    question
                )

            except Exception:
                current_app.logger.exception(
                    "LabelWise Assistant lookup failed."
                )

                error = (
                    "Sorry, the assistant could not "
                    "process your request. Please try again."
                )

    return render_template(
        "assistant.html",
        question=question,
        result=result,
        error=error
    )
