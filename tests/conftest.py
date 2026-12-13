
import pytest

from app import create_app
from app.extensions import db
from app.models import User


@pytest.fixture
def app(tmp_path):

    test_db_path = tmp_path / "test_food_analyzer.db"

    test_config = {
        "TESTING": True,
        "SECRET_KEY": "test-secret-key",
        "SQLALCHEMY_DATABASE_URI": (
            f"sqlite:///{test_db_path.as_posix()}"
        ),
        "SQLALCHEMY_TRACK_MODIFICATIONS": False,
        "WTF_CSRF_ENABLED": False,
        "SKIP_DB_MIGRATIONS": True,
        "MAIL_SUPPRESS_SEND": True,
    }

    app = create_app(test_config)

    with app.app_context():
        db.create_all()

        yield app

        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def admin_user(app):

    with app.app_context():

        user = User(
            name="Test Admin",
            email="admin_test@example.com",
            role="admin",
            email_verified=True,
        )

        user.set_password("AdminTest123!")

        db.session.add(user)
        db.session.commit()

        return user.user_id


@pytest.fixture
def normal_user(app):

    with app.app_context():

        user = User(
            name="Test User",
            email="user_test@example.com",
            role="user",
            email_verified=True,
        )

        user.set_password("UserTest123!")

        db.session.add(user)
        db.session.commit()

        return user.user_id


@pytest.fixture
def login_admin(client, admin_user):

    with client.session_transaction() as session:
        session["_user_id"] = str(admin_user)
        session["_fresh"] = True

    return client


@pytest.fixture
def login_user(client, normal_user):

    with client.session_transaction() as session:
        session["_user_id"] = str(normal_user)
        session["_fresh"] = True

    return client
