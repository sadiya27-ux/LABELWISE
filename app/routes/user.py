
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    current_app,
    abort
)

from flask_login import login_required, current_user

from app.extensions import db
from app.models import DietaryProfile


user = Blueprint("user", __name__)


# PERSONAL PORTAL ACCESS (records remain scoped to the signed-in account)
def user_only():
    if current_user.role not in ("user", "admin"):
        abort(403)


# =====================================
# VIEW AND UPDATE DIETARY PROFILE
# =====================================

@user.route("/profile", methods=["GET", "POST"])
@login_required
def dietary_profile():

    user_only()

    profile = DietaryProfile.query.filter_by(
        user_id=current_user.user_id
    ).first()

    if request.method == "POST":

        dietary_considerations = request.form.get(
            "dietary_considerations", ""
        ).strip()

        food_preferences = request.form.get(
            "food_preferences", ""
        ).strip()

        excluded_ingredients = request.form.get(
            "excluded_ingredients", ""
        ).strip()

        consent_given = (
            request.form.get("consent_given") == "on"
        )

        if any(len(value) > 2000 for value in (dietary_considerations, food_preferences, excluded_ingredients)):
            flash("Please use no more than 2,000 characters in each dietary preference field.", "warning")
            return render_template("user_dietary_profile.html", profile=profile)

        if not consent_given:

            flash(
                "Please provide consent before saving your profile.",
                "warning"
            )

            return render_template(
                "user_dietary_profile.html",
                profile=profile
            )

        if not any([
            dietary_considerations,
            food_preferences,
            excluded_ingredients
        ]):

            flash(
                "Please enter at least one food preference or consideration.",
                "warning"
            )

            return render_template(
                "user_dietary_profile.html",
                profile=profile
            )

        if profile is None:

            profile = DietaryProfile(
                user_id=current_user.user_id
            )

        profile.dietary_considerations = (
            dietary_considerations or None
        )

        profile.food_preferences = (
            food_preferences or None
        )

        profile.excluded_ingredients = (
            excluded_ingredients or None
        )

        profile.consent_given = True

        try:

            db.session.add(profile)
            db.session.commit()

            flash(
                "Dietary profile saved successfully.",
                "success"
            )

            return redirect(
                url_for("user.dietary_profile")
            )

        except Exception as error:

            db.session.rollback()

            current_app.logger.error("Dietary profile saving failed (%s).", type(error).__name__)

            flash(
                "Unable to save dietary profile. Please try again.",
                "danger"
            )

    return render_template(
        "user_dietary_profile.html",
        profile=profile
    )


# =====================================
# DELETE DIETARY PROFILE
# =====================================

@user.route("/profile/delete", methods=["POST"])
@login_required
def delete_dietary_profile():

    user_only()

    profile = DietaryProfile.query.filter_by(
        user_id=current_user.user_id
    ).first()

    if profile is None:

        flash(
            "No dietary profile was found.",
            "warning"
        )

        return redirect(
            url_for("user.dietary_profile")
        )

    try:

        db.session.delete(profile)
        db.session.commit()

        flash(
            "Dietary profile deleted successfully.",
            "success"
        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Dietary profile deletion failed."
        )

        flash(
            "Unable to delete dietary profile. Please try again.",
            "danger"
        )

    return redirect(
        url_for("user.dietary_profile")
    )
