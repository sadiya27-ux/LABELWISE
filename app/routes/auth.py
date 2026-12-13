
import secrets
from datetime import datetime, timedelta

from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    current_app
)

from flask_login import (
    login_user,
    logout_user,
    current_user
)

from flask_mail import Message
from sqlalchemy.exc import IntegrityError

from app import db
from app.extensions import mail
from app.models import User
from app.forms import RegistrationForm, LoginForm


auth = Blueprint("auth", __name__)


def create_verification_token(user):
    """Create and store a one-hour email verification token."""

    user.verification_token = secrets.token_urlsafe(32)

    user.verification_token_expiry = (
        datetime.utcnow() + timedelta(hours=1)
    )

    db.session.commit()


def send_verification_email(user):
    """Send the email verification link."""

    verification_url = url_for(
        "auth.verify_email",
        token=user.verification_token,
        _external=True
    )

    message = Message(
        subject="Verify your LabelWise email address",
        recipients=[user.email],
        body=(
            f"Hello {user.name},\n\n"
            "Thank you for registering with LabelWise.\n\n"
            "Please verify your email address by opening this link:\n\n"
            f"{verification_url}\n\n"
            "This verification link expires in one hour.\n\n"
            "If you did not create this account, you can ignore this email.\n\n"
            "Regards,\n"
            "LabelWise Team"
        )
    )

    mail.send(message)


def send_verification_safely(user):
    """Send email without crashing the registration or login process."""

    try:
        send_verification_email(user)
        return True

    except Exception:
        current_app.logger.exception(
            "Could not send the LabelWise verification email."
        )
        return False


@auth.route("/")
def home():
    return render_template("home.html")


@auth.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("auth.home"))

    form = RegistrationForm()

    if form.validate_on_submit():

        email = form.email.data.strip().lower()

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash(
                "This email is already registered. Please use another email.",
                "danger"
            )
            return render_template("register.html", form=form)

        user = User(
            name=form.name.data.strip(),
            email=email,
            role="user",
            email_verified=False
        )

        user.set_password(form.password.data)

        try:
            db.session.add(user)
            db.session.flush()

            create_verification_token(user)

        except IntegrityError:
            db.session.rollback()

            flash(
                "This email is already registered. Please use another email.",
                "danger"
            )
            return render_template("register.html", form=form)

        if send_verification_safely(user):
            flash(
                "Account created! Check your email and click the verification link before logging in.",
                "success"
            )
        else:
            flash(
                "Your account was created, but the verification email could not be sent. Try logging in with your password to request another email.",
                "warning"
            )

        return redirect(url_for("auth.login"))

    return render_template("register.html", form=form)


@auth.route("/verify-email/<token>")
def verify_email(token):

    user = User.query.filter_by(
        verification_token=token
    ).first()

    if not user:
        flash(
            "This verification link is invalid or has already been used.",
            "danger"
        )
        return redirect(url_for("auth.login"))

    if user.email_verified:
        flash(
            "Your email address is already verified. You can log in.",
            "success"
        )
        return redirect(url_for("auth.login"))

    expiry = user.verification_token_expiry

    if not expiry or datetime.utcnow() > expiry:
        flash(
            "This verification link has expired. Log in with your password to request a new link.",
            "warning"
        )
        return redirect(url_for("auth.login"))

    user.email_verified = True
    user.verification_token = None
    user.verification_token_expiry = None

    db.session.commit()

    flash(
        "Email verified successfully! You can now log in.",
        "success"
    )

    return redirect(url_for("auth.login"))


@auth.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("auth.home"))

    form = LoginForm()

    if form.validate_on_submit():

        email = form.email.data.strip().lower()

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(form.password.data):

            if not user.email_verified:

                expiry = user.verification_token_expiry

                if (
                    not user.verification_token
                    or not expiry
                    or datetime.utcnow() > expiry
                ):
                    create_verification_token(user)

                if send_verification_safely(user):
                    flash(
                        "Your email is not verified. A verification link has been sent to your email.",
                        "warning"
                    )
                else:
                    flash(
                        "Your email is not verified, and the verification email could not be sent. Please try again later.",
                        "danger"
                    )

                return redirect(url_for("auth.login"))

            login_user(user)

            flash("Login successful!", "success")

            return redirect(url_for("auth.home"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html", form=form)


@auth.route("/logout", methods=["POST"])
def logout():

    if current_user.is_authenticated:
        logout_user()
        flash("You have been logged out.", "success")

    return redirect(url_for("auth.login"))
