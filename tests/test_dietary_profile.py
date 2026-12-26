
from app.extensions import db
from app.models import DietaryProfile, User


# =====================================
# ACCESS CONTROL TESTS
# =====================================

def test_dietary_profile_requires_login(client):
    response = client.get("/profile")

    assert response.status_code in (302, 401)


def test_admin_can_access_own_dietary_profile(login_admin):
    response = login_admin.get("/profile")

    assert response.status_code == 200


def test_user_can_view_dietary_profile(login_user):
    response = login_user.get("/profile")

    assert response.status_code == 200


# =====================================
# PROFILE VALIDATION TESTS
# =====================================

def test_profile_requires_consent(login_user, app, normal_user):
    response = login_user.post(
        "/profile",
        data={
            "dietary_considerations": "Vegetarian",
            "food_preferences": "Plant-based",
            "excluded_ingredients": "Gelatin",
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"consent" in response.data.lower()

    with app.app_context():
        profile = DietaryProfile.query.filter_by(
            user_id=normal_user
        ).first()

        assert profile is None


def test_profile_requires_at_least_one_entry(login_user):
    response = login_user.post(
        "/profile",
        data={
            "dietary_considerations": "",
            "food_preferences": "",
            "excluded_ingredients": "",
            "consent_given": "on",
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"at least one" in response.data.lower()


# =====================================
# PROFILE CREATION TEST
# =====================================

def test_user_can_save_dietary_profile(
    login_user, app, normal_user
):
    response = login_user.post(
        "/profile",
        data={
            "dietary_considerations": "Vegetarian",
            "food_preferences": "Plant-based",
            "excluded_ingredients": "Gelatin",
            "consent_given": "on",
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"saved successfully" in response.data.lower()

    with app.app_context():
        profile = DietaryProfile.query.filter_by(
            user_id=normal_user
        ).first()

        assert profile is not None
        assert profile.dietary_considerations == "Vegetarian"
        assert profile.food_preferences == "Plant-based"
        assert profile.excluded_ingredients == "Gelatin"
        assert profile.consent_given is True


# =====================================
# PROFILE UPDATE TEST
# =====================================

def test_user_can_update_dietary_profile(
    login_user, app, normal_user
):
    login_user.post(
        "/profile",
        data={
            "dietary_considerations": "Vegetarian",
            "food_preferences": "Plant-based",
            "excluded_ingredients": "Gelatin",
            "consent_given": "on",
        },
    )

    response = login_user.post(
        "/profile",
        data={
            "dietary_considerations": "Vegan",
            "food_preferences": "Whole foods",
            "excluded_ingredients": "Gelatin, dairy",
            "consent_given": "on",
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    with app.app_context():
        profiles = DietaryProfile.query.filter_by(
            user_id=normal_user
        ).all()

        assert len(profiles) == 1
        assert profiles[0].dietary_considerations == "Vegan"
        assert profiles[0].food_preferences == "Whole foods"
        assert profiles[0].excluded_ingredients == "Gelatin, dairy"


# =====================================
# PROFILE DELETION TEST
# =====================================

def test_user_can_delete_dietary_profile(
    login_user, app, normal_user
):
    login_user.post(
        "/profile",
        data={
            "dietary_considerations": "Vegetarian",
            "food_preferences": "Plant-based",
            "excluded_ingredients": "Gelatin",
            "consent_given": "on",
        },
    )

    response = login_user.post(
        "/profile/delete",
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"deleted successfully" in response.data.lower()

    with app.app_context():
        profile = DietaryProfile.query.filter_by(
            user_id=normal_user
        ).first()

        assert profile is None


# =====================================
# USER DATA ISOLATION TEST
# =====================================

def test_user_cannot_access_another_users_profile(
    app, client, normal_user
):
    with app.app_context():
        other_user = User(
            name="Other User",
            email="other_test@example.com",
            role="user",
            email_verified=True,
        )

        other_user.set_password("OtherTest123!")

        db.session.add(other_user)
        db.session.commit()

        other_user_id = other_user.user_id

        profile = DietaryProfile(
            user_id=other_user_id,
            dietary_considerations="Vegan",
            food_preferences="Plant-based",
            consent_given=True,
        )

        db.session.add(profile)
        db.session.commit()

    with client.session_transaction() as session:
        session["_user_id"] = str(normal_user)
        session["_fresh"] = True

    response = client.get("/profile")

    assert response.status_code == 200
    assert b"Vegan" not in response.data
