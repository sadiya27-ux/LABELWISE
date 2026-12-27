
from flask import (
    Blueprint,
    render_template,
    abort,
    request,
    redirect,
    url_for,
    flash
)

from flask_login import login_required, current_user
from sqlalchemy import func, or_, case, select

from app.extensions import db

from app.models import (
    User,
    AnalysisHistory,
    AnalysisDetail,
    Feedback,
    DietaryProfile,
    Ingredient,
    IngredientCategory,
    RiskClassification,
    Allergen,
    IngredientAlias,
    IngredientAllergen,
    IngredientReference,
    FoodProduct
)


admin = Blueprint(
    "admin",
    __name__,
    url_prefix="/admin"
)


# ADMIN ACCESS PROTECTION
def admin_required():
    if not current_user.is_authenticated or current_user.role != "admin":
        abort(403)


# ADMIN DASHBOARD
@admin.route("/settings")
@login_required
def settings():
    admin_required()
    section = request.args.get("section")
    if section in ("privacy", "terms"):
        return render_template("policy.html", policy=section, staff=True)
    return render_template("admin_settings.html")


@admin.route("/")
@login_required
def dashboard():

    admin_required()

    section = request.args.get("section", "")
    # Existing account-search and pagination bookmarks still work.
    if not section and ("q" in request.args or "page" in request.args):
        section = "accounts"
    if section not in ("", "accounts", "catalog", "quality"):
        abort(404)
    if section == "accounts":
        page = max(1, min(10000, request.args.get("page", default=1, type=int) or 1))
        search = request.args.get("q", "").strip()[:100]
        query = User.query
        if search:
            query = query.filter(or_(User.name.icontains(search, autoescape=True), User.email.icontains(search, autoescape=True)))
        pagination = query.order_by(User.created_at.desc(), User.user_id.desc()).paginate(page=page, per_page=25, error_out=False)
        users = pagination.items
        scan_counts = dict(db.session.query(AnalysisHistory.user_id, func.count(AnalysisHistory.analysis_id))
            .filter(AnalysisHistory.user_id.in_([u.user_id for u in users]))
            .group_by(AnalysisHistory.user_id).all()) if users else {}

        return render_template("admin_dashboard.html", section="accounts",
                               users=users, pagination=pagination,
                               scan_counts=scan_counts, search=search)
    if section == "catalog":
        return render_template("admin_dashboard.html", section="catalog")
    if section == "quality":
        risk_name = func.lower(func.trim(RiskClassification.classification_name))
        def count_if(condition):
            return func.coalesce(func.sum(case((condition, 1), else_=0)), 0)

        def missing(column):
            return or_(column.is_(None), func.trim(column) == "")

        (total_ingredients, classified_ingredients, unclassified_ingredients,
         insufficient_information, starter_records, missing_additive_codes,
         missing_descriptions, missing_food_purposes) = db.session.execute(
            select(
                func.count(Ingredient.ingredient_id),
                count_if(risk_name.in_(["low concern", "moderate concern", "high concern"])),
                count_if(Ingredient.risk_id.is_(None)),
                count_if(risk_name == "insufficient information"),
                count_if(Ingredient.data_status == "starter"),
                count_if(missing(Ingredient.additive_code)),
                count_if(missing(Ingredient.description)),
                count_if(missing(Ingredient.food_purpose)),
            ).select_from(Ingredient).outerjoin(
                RiskClassification, Ingredient.risk_id == RiskClassification.risk_id
            )
        ).one()

        return render_template("admin_dashboard.html", section="quality",
            total_ingredients=total_ingredients, classified_ingredients=classified_ingredients,
            unclassified_ingredients=unclassified_ingredients, insufficient_information=insufficient_information,
            starter_records=starter_records, missing_additive_codes=missing_additive_codes,
            missing_descriptions=missing_descriptions, missing_food_purposes=missing_food_purposes)
    total_users, total_analyses, total_allergens, total_ingredients = db.session.execute(select(
        select(func.count(User.user_id)).scalar_subquery(),
        select(func.count(AnalysisHistory.analysis_id)).scalar_subquery(),
        select(func.count(Allergen.allergen_id)).scalar_subquery(),
        select(func.count(Ingredient.ingredient_id)).scalar_subquery(),
    )).one()

    return render_template("admin_dashboard.html", section="overview",
        total_users=total_users, total_analyses=total_analyses,
        total_ingredients=total_ingredients, total_allergens=total_allergens)


# DELETE USER SAFELY
@admin.route("/users/delete/<int:user_id>", methods=["POST"])
@login_required
def delete_user(user_id):

    admin_required()

    user = db.session.get(User, user_id)

    if user is None:
        abort(404)

    if user.role == "admin":
        flash(
            "Admin accounts cannot be deleted here.",
            "danger"
        )
        return redirect(url_for("admin.dashboard", section="accounts"))

    if user.user_id == current_user.user_id:
        flash(
            "You cannot delete your own account.",
            "danger"
        )
        return redirect(url_for("admin.dashboard", section="accounts"))

    has_analyses = AnalysisHistory.query.filter_by(
        user_id=user.user_id
    ).first() is not None

    has_feedback = Feedback.query.filter_by(
        user_id=user.user_id
    ).first() is not None

    has_dietary_profile = DietaryProfile.query.filter_by(
        user_id=user.user_id
    ).first() is not None

    has_products = FoodProduct.query.filter_by(
        user_id=user.user_id
    ).first() is not None

    if (
        has_analyses
        or has_feedback
        or has_dietary_profile
        or has_products
    ):
        flash(
            "This user cannot be deleted because linked records exist. "
            "Their data has been preserved.",
            "warning"
        )
        return redirect(url_for("admin.dashboard", section="accounts"))

    try:
        db.session.delete(user)
        db.session.commit()

        flash(
            "User account deleted successfully.",
            "success"
        )

    except Exception:
        db.session.rollback()

        flash(
            "Unable to delete this user. No changes were saved.",
            "danger"
        )

    return redirect(url_for("admin.dashboard", section="accounts"))


# VIEW ALL INGREDIENTS
@admin.route("/ingredients")
@login_required
def ingredients():

    admin_required()

    ingredients_list = (
        Ingredient.query
        .order_by(Ingredient.ingredient_name.asc())
        .all()
    )

    return render_template(
        "admin_ingredients.html",
        ingredients=ingredients_list
    )


# ADD NEW INGREDIENT
@admin.route("/ingredients/add", methods=["GET", "POST"])
@login_required
def add_ingredient():

    admin_required()

    categories = IngredientCategory.query.all()
    risks = RiskClassification.query.all()

    if request.method == "POST":

        ingredient_name = request.form.get(
            "ingredient_name", ""
        ).strip()

        if not ingredient_name or len(ingredient_name) > 150 or len(request.form.get("additive_code", "").strip()) > 30:
            if not ingredient_name:
                message = "Ingredient name is required."
            elif len(ingredient_name) > 150:
                message = "Ingredient name must be 150 characters or fewer."
            else:
                message = "Additive code must be 30 characters or fewer."
            flash(message, "danger")

            return render_template(
                "admin_add_ingredient.html",
                categories=categories,
                risks=risks
            )

        existing = Ingredient.query.filter(
            func.lower(Ingredient.ingredient_name)
            == ingredient_name.lower()
        ).first()

        if existing:
            flash("This ingredient already exists.", "danger")

            return render_template(
                "admin_add_ingredient.html",
                categories=categories,
                risks=risks
            )

        category_id = request.form.get("category_id") or None
        risk_id = request.form.get("risk_id") or None

        try:
            if category_id and not db.session.get(IngredientCategory, int(category_id)):
                raise ValueError("Invalid category")
            if risk_id and not db.session.get(RiskClassification, int(risk_id)):
                raise ValueError("Invalid risk")
            ingredient = Ingredient(
                ingredient_name=ingredient_name,
                additive_code=request.form.get(
                    "additive_code", ""
                ).strip() or None,
                category_id=int(category_id) if category_id else None,
                description=request.form.get(
                    "description", ""
                ).strip() or None,
                food_purpose=request.form.get(
                    "food_purpose", ""
                ).strip() or None,
                health_concerns=request.form.get(
                    "health_concerns", ""
                ).strip() or None,
                regulatory_information=request.form.get(
                    "regulatory_information", ""
                ).strip() or None,
                risk_id=int(risk_id) if risk_id else None,
                data_status="admin_added"
            )

            db.session.add(ingredient)
            db.session.commit()

            flash("Ingredient added successfully.", "success")

            return redirect(url_for("admin.ingredients"))

        except (ValueError, TypeError):
            db.session.rollback()
            flash("Invalid category or risk classification.", "danger")

        except Exception:
            db.session.rollback()

            flash(
                "Unable to add ingredient. Check the entered information.",
                "danger"
            )

    return render_template(
        "admin_add_ingredient.html",
        categories=categories,
        risks=risks
    )


# EDIT INGREDIENT
@admin.route(
    "/ingredients/edit/<int:ingredient_id>",
    methods=["GET", "POST"]
)
@login_required
def edit_ingredient(ingredient_id):

    admin_required()

    ingredient = db.session.get(Ingredient, ingredient_id)

    if ingredient is None:
        abort(404)

    categories = IngredientCategory.query.all()
    risks = RiskClassification.query.all()

    if request.method == "POST":

        ingredient_name = request.form.get(
            "ingredient_name", ""
        ).strip()

        if not ingredient_name or len(ingredient_name) > 150 or len(request.form.get("additive_code", "").strip()) > 30:
            if not ingredient_name:
                message = "Ingredient name is required."
            elif len(ingredient_name) > 150:
                message = "Ingredient name must be 150 characters or fewer."
            else:
                message = "Additive code must be 30 characters or fewer."
            flash(message, "danger")

            return render_template(
                "admin_edit_ingredient.html",
                ingredient=ingredient,
                categories=categories,
                risks=risks
            )

        duplicate = Ingredient.query.filter(
            func.lower(Ingredient.ingredient_name)
            == ingredient_name.lower(),
            Ingredient.ingredient_id != ingredient_id
        ).first()

        if duplicate:
            flash(
                "Another ingredient already uses this name.",
                "danger"
            )

            return render_template(
                "admin_edit_ingredient.html",
                ingredient=ingredient,
                categories=categories,
                risks=risks
            )

        category_id = request.form.get("category_id") or None
        risk_id = request.form.get("risk_id") or None

        try:
            if category_id and not db.session.get(IngredientCategory, int(category_id)):
                raise ValueError("Invalid category")
            if risk_id and not db.session.get(RiskClassification, int(risk_id)):
                raise ValueError("Invalid risk")
            ingredient.ingredient_name = ingredient_name

            ingredient.additive_code = (
                request.form.get("additive_code", "").strip() or None
            )

            ingredient.category_id = (
                int(category_id) if category_id else None
            )

            ingredient.description = (
                request.form.get("description", "").strip() or None
            )

            ingredient.food_purpose = (
                request.form.get("food_purpose", "").strip() or None
            )

            ingredient.health_concerns = (
                request.form.get("health_concerns", "").strip() or None
            )

            ingredient.regulatory_information = (
                request.form.get(
                    "regulatory_information", ""
                ).strip() or None
            )

            ingredient.risk_id = int(risk_id) if risk_id else None

            db.session.commit()

            flash("Ingredient updated successfully.", "success")

            return redirect(url_for("admin.ingredients"))

        except (ValueError, TypeError):
            db.session.rollback()
            flash("Invalid category or risk classification.", "danger")

        except Exception:
            db.session.rollback()

            flash(
                "Unable to update ingredient. Check the entered information.",
                "danger"
            )

    return render_template(
        "admin_edit_ingredient.html",
        ingredient=ingredient,
        categories=categories,
        risks=risks
    )


# DELETE INGREDIENT
@admin.route(
    "/ingredients/delete/<int:ingredient_id>",
    methods=["POST"]
)
@login_required
def delete_ingredient(ingredient_id):

    admin_required()

    ingredient = db.session.get(Ingredient, ingredient_id)

    if ingredient is None:
        abort(404)

    has_analysis_details = AnalysisDetail.query.filter_by(
        ingredient_id=ingredient_id
    ).first() is not None

    if has_analysis_details:
        flash(
            "This ingredient cannot be deleted because it is "
            "used in existing analysis history. "
            "Historical records have been preserved.",
            "warning"
        )
        return redirect(url_for("admin.ingredients"))

    try:
        db.session.delete(ingredient)
        db.session.commit()

        flash("Ingredient deleted successfully.", "success")

    except Exception:
        db.session.rollback()

        flash(
            "Cannot delete this ingredient because it is linked "
            "to other records.",
            "danger"
        )

    return redirect(url_for("admin.ingredients"))


# VIEW ALL INGREDIENT ALIASES
@admin.route("/aliases")
@login_required
def aliases():

    admin_required()

    aliases_list = (
        IngredientAlias.query
        .join(Ingredient)
        .order_by(IngredientAlias.alias_name.asc())
        .all()
    )

    return render_template(
        "admin_aliases.html",
        aliases=aliases_list
    )


# ADD INGREDIENT ALIAS
@admin.route("/aliases/add", methods=["GET", "POST"])
@login_required
def add_alias():

    admin_required()

    ingredients_list = (
        Ingredient.query
        .order_by(Ingredient.ingredient_name.asc())
        .all()
    )

    if request.method == "POST":

        alias_name = request.form.get(
            "alias_name", ""
        ).strip()

        ingredient_id = request.form.get(
            "ingredient_id", ""
        ).strip()

        if not alias_name or not ingredient_id or len(alias_name) > 150:
            flash(
                "Alias name must be 150 characters or fewer." if len(alias_name) > 150 else "Alias name and ingredient are required.",
                "danger"
            )

            return render_template(
                "admin_add_alias.html",
                ingredients=ingredients_list
            )

        try:
            ingredient_id = int(ingredient_id)
        except (ValueError, TypeError):
            flash("Invalid ingredient selected.", "danger")

            return render_template(
                "admin_add_alias.html",
                ingredients=ingredients_list
            )

        ingredient = db.session.get(Ingredient, ingredient_id)

        if ingredient is None:
            flash("Selected ingredient does not exist.", "danger")

            return render_template(
                "admin_add_alias.html",
                ingredients=ingredients_list
            )

        existing_alias = IngredientAlias.query.filter(
            func.lower(IngredientAlias.alias_name)
            == alias_name.lower()
        ).first()

        existing_ingredient = Ingredient.query.filter(
            func.lower(Ingredient.ingredient_name)
            == alias_name.lower()
        ).first()

        if existing_alias or existing_ingredient:
            flash(
                "This alias or ingredient name already exists.",
                "danger"
            )

            return render_template(
                "admin_add_alias.html",
                ingredients=ingredients_list
            )

        new_alias = IngredientAlias(
            alias_name=alias_name,
            ingredient_id=ingredient_id
        )

        try:
            db.session.add(new_alias)
            db.session.commit()

            flash("Ingredient alias added successfully.", "success")

            return redirect(url_for("admin.aliases"))

        except Exception:
            db.session.rollback()

            flash(
                "Unable to add alias. Please check the information.",
                "danger"
            )

    return render_template(
        "admin_add_alias.html",
        ingredients=ingredients_list
    )


# EDIT INGREDIENT ALIAS
@admin.route(
    "/aliases/edit/<int:alias_id>",
    methods=["GET", "POST"]
)
@login_required
def edit_alias(alias_id):

    admin_required()

    alias = db.session.get(IngredientAlias, alias_id)

    if alias is None:
        abort(404)

    ingredients_list = (
        Ingredient.query
        .order_by(Ingredient.ingredient_name.asc())
        .all()
    )

    if request.method == "POST":

        alias_name = request.form.get(
            "alias_name", ""
        ).strip()

        ingredient_id = request.form.get(
            "ingredient_id", ""
        ).strip()

        if not alias_name or not ingredient_id or len(alias_name) > 150:
            flash(
                "Alias name must be 150 characters or fewer." if len(alias_name) > 150 else "Alias name and ingredient are required.",
                "danger"
            )

            return render_template(
                "admin_edit_alias.html",
                alias=alias,
                ingredients=ingredients_list
            )

        try:
            ingredient_id = int(ingredient_id)
        except (ValueError, TypeError):
            flash("Invalid ingredient selected.", "danger")

            return render_template(
                "admin_edit_alias.html",
                alias=alias,
                ingredients=ingredients_list
            )

        ingredient = db.session.get(Ingredient, ingredient_id)

        if ingredient is None:
            flash("Selected ingredient does not exist.", "danger")

            return render_template(
                "admin_edit_alias.html",
                alias=alias,
                ingredients=ingredients_list
            )

        duplicate_alias = IngredientAlias.query.filter(
            func.lower(IngredientAlias.alias_name)
            == alias_name.lower(),
            IngredientAlias.alias_id != alias_id
        ).first()

        duplicate_ingredient = Ingredient.query.filter(
            func.lower(Ingredient.ingredient_name)
            == alias_name.lower()
        ).first()

        if duplicate_alias or duplicate_ingredient:
            flash(
                "This alias or ingredient name already exists.",
                "danger"
            )

            return render_template(
                "admin_edit_alias.html",
                alias=alias,
                ingredients=ingredients_list
            )

        alias.alias_name = alias_name
        alias.ingredient_id = ingredient_id

        try:
            db.session.commit()

            flash(
                "Ingredient alias updated successfully.",
                "success"
            )

            return redirect(url_for("admin.aliases"))

        except Exception:
            db.session.rollback()

            flash(
                "Unable to update alias. Please check the information.",
                "danger"
            )

    return render_template(
        "admin_edit_alias.html",
        alias=alias,
        ingredients=ingredients_list
    )


# DELETE INGREDIENT ALIAS
@admin.route("/aliases/delete/<int:alias_id>", methods=["POST"])
@login_required
def delete_alias(alias_id):

    admin_required()

    alias = db.session.get(IngredientAlias, alias_id)

    if alias is None:
        abort(404)

    try:
        db.session.delete(alias)
        db.session.commit()

        flash("Ingredient alias deleted successfully.", "success")

    except Exception:
        db.session.rollback()

        flash("Unable to delete this alias.", "danger")

    return redirect(url_for("admin.aliases"))


# VIEW ALL ALLERGENS
@admin.route("/allergens")
@login_required
def allergens():

    admin_required()

    allergens_list = (
        Allergen.query
        .order_by(Allergen.allergen_name.asc())
        .all()
    )

    return render_template(
        "admin_allergens.html",
        allergens=allergens_list
    )


# ADD NEW ALLERGEN
@admin.route("/allergens/add", methods=["GET", "POST"])
@login_required
def add_allergen():

    admin_required()

    if request.method == "POST":

        allergen_name = request.form.get(
            "allergen_name", ""
        ).strip()

        description = request.form.get(
            "description", ""
        ).strip()

        if not allergen_name or len(allergen_name) > 100:
            flash("Allergen name must be 100 characters or fewer." if allergen_name else "Allergen name is required.", "danger")
            return render_template("admin_add_allergen.html")

        existing = Allergen.query.filter(
            func.lower(Allergen.allergen_name)
            == allergen_name.lower()
        ).first()

        if existing:
            flash("This allergen already exists.", "danger")
            return render_template("admin_add_allergen.html")

        new_allergen = Allergen(
            allergen_name=allergen_name,
            description=description or None
        )

        try:
            db.session.add(new_allergen)
            db.session.commit()

            flash("Allergen added successfully.", "success")

            return redirect(url_for("admin.allergens"))

        except Exception:
            db.session.rollback()
            flash("Unable to add allergen.", "danger")

    return render_template("admin_add_allergen.html")


# EDIT ALLERGEN
@admin.route(
    "/allergens/edit/<int:allergen_id>",
    methods=["GET", "POST"]
)
@login_required
def edit_allergen(allergen_id):

    admin_required()

    allergen = db.session.get(Allergen, allergen_id)

    if allergen is None:
        abort(404)

    if request.method == "POST":

        allergen_name = request.form.get(
            "allergen_name", ""
        ).strip()

        description = request.form.get(
            "description", ""
        ).strip()

        if not allergen_name or len(allergen_name) > 100:
            flash("Allergen name must be 100 characters or fewer." if allergen_name else "Allergen name is required.", "danger")

            return render_template(
                "admin_edit_allergen.html",
                allergen=allergen
            )

        duplicate = Allergen.query.filter(
            func.lower(Allergen.allergen_name)
            == allergen_name.lower(),
            Allergen.allergen_id != allergen_id
        ).first()

        if duplicate:
            flash(
                "Another allergen already uses this name.",
                "danger"
            )

            return render_template(
                "admin_edit_allergen.html",
                allergen=allergen
            )

        allergen.allergen_name = allergen_name
        allergen.description = description or None

        try:
            db.session.commit()

            flash("Allergen updated successfully.", "success")

            return redirect(url_for("admin.allergens"))

        except Exception:
            db.session.rollback()
            flash("Unable to update allergen.", "danger")

    return render_template(
        "admin_edit_allergen.html",
        allergen=allergen
    )


# DELETE ALLERGEN
@admin.route("/allergens/delete/<int:allergen_id>", methods=["POST"])
@login_required
def delete_allergen(allergen_id):

    admin_required()

    allergen = db.session.get(Allergen, allergen_id)

    if allergen is None:
        abort(404)

    try:
        db.session.delete(allergen)
        db.session.commit()

        flash(
            "Allergen and its ingredient links deleted successfully.",
            "success"
        )

    except Exception:
        db.session.rollback()

        flash("Unable to delete this allergen.", "danger")

    return redirect(url_for("admin.allergens"))


# VIEW ALL INGREDIENT-ALLERGEN MAPPINGS
@admin.route("/ingredient-allergens")
@login_required
def ingredient_allergens():

    admin_required()

    mappings = (
        IngredientAllergen.query
        .join(Ingredient)
        .join(Allergen)
        .order_by(Ingredient.ingredient_name.asc())
        .all()
    )

    return render_template(
        "admin_ingredient_allergens.html",
        mappings=mappings
    )


# ADD INGREDIENT-ALLERGEN MAPPING
@admin.route(
    "/ingredient-allergens/add",
    methods=["GET", "POST"]
)
@login_required
def add_ingredient_allergen():

    admin_required()

    ingredients_list = (
        Ingredient.query
        .order_by(Ingredient.ingredient_name.asc())
        .all()
    )

    allergens_list = (
        Allergen.query
        .order_by(Allergen.allergen_name.asc())
        .all()
    )

    if request.method == "POST":

        ingredient_id = request.form.get(
            "ingredient_id", ""
        ).strip()

        allergen_id = request.form.get(
            "allergen_id", ""
        ).strip()

        relationship_type = request.form.get(
            "relationship_type", "direct"
        ).strip().lower()

        if not ingredient_id or not allergen_id:
            flash(
                "Please select both an ingredient and an allergen.",
                "danger"
            )

            return render_template(
                "admin_add_ingredient_allergen.html",
                ingredients=ingredients_list,
                allergens=allergens_list
            )

        if relationship_type not in ["direct", "cross"]:
            flash(
                "Invalid relationship type selected.",
                "danger"
            )

            return render_template(
                "admin_add_ingredient_allergen.html",
                ingredients=ingredients_list,
                allergens=allergens_list
            )

        try:
            ingredient_id = int(ingredient_id)
            allergen_id = int(allergen_id)

        except (ValueError, TypeError):
            flash(
                "Invalid ingredient or allergen selected.",
                "danger"
            )

            return render_template(
                "admin_add_ingredient_allergen.html",
                ingredients=ingredients_list,
                allergens=allergens_list
            )

        ingredient = db.session.get(Ingredient, ingredient_id)
        allergen = db.session.get(Allergen, allergen_id)

        if ingredient is None or allergen is None:
            flash(
                "The selected ingredient or allergen does not exist.",
                "danger"
            )

            return render_template(
                "admin_add_ingredient_allergen.html",
                ingredients=ingredients_list,
                allergens=allergens_list
            )

        existing = IngredientAllergen.query.filter_by(
            ingredient_id=ingredient_id,
            allergen_id=allergen_id
        ).first()

        if existing:
            flash(
                "This ingredient-allergen mapping already exists.",
                "danger"
            )

            return render_template(
                "admin_add_ingredient_allergen.html",
                ingredients=ingredients_list,
                allergens=allergens_list
            )

        new_mapping = IngredientAllergen(
            ingredient_id=ingredient_id,
            allergen_id=allergen_id,
            relationship_type=relationship_type
        )

        try:
            db.session.add(new_mapping)
            db.session.commit()

            flash(
                "Ingredient-allergen mapping added successfully.",
                "success"
            )

            return redirect(
                url_for("admin.ingredient_allergens")
            )

        except Exception:
            db.session.rollback()

            flash(
                "Unable to add mapping. Please check the information.",
                "danger"
            )

    return render_template(
        "admin_add_ingredient_allergen.html",
        ingredients=ingredients_list,
        allergens=allergens_list
    )


# DELETE INGREDIENT-ALLERGEN MAPPING
@admin.route(
    "/ingredient-allergens/delete/<int:mapping_id>",
    methods=["POST"]
)
@login_required
def delete_ingredient_allergen(mapping_id):

    admin_required()

    mapping = db.session.get(IngredientAllergen, mapping_id)

    if mapping is None:
        abort(404)

    try:
        db.session.delete(mapping)
        db.session.commit()

        flash(
            "Ingredient-allergen mapping deleted successfully.",
            "success"
        )

    except Exception:
        db.session.rollback()

        flash(
            "Unable to delete this mapping.",
            "danger"
        )

    return redirect(url_for("admin.ingredient_allergens"))
