
import secrets
import hashlib
import hmac
import re
import json
from datetime import datetime, timedelta

from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    current_app,
    request,
    session
)

from flask_login import (
    login_user,
    logout_user,
    current_user,
    login_required
)

from flask_mail import Message
from sqlalchemy.exc import IntegrityError
from sqlalchemy import case, or_, update

from app import db
from app.extensions import mail
from app.models import User
from app.forms import RegistrationForm, LoginForm, ForgotPasswordForm, ResetPasswordForm
from app.services.password_service import create_password_hash
from app.services.login_lookup import lookup_worker_login
from werkzeug.exceptions import ServiceUnavailable


auth = Blueprint("auth", __name__)


def create_verification_token(user):
    """Create and store a one-hour email verification token."""

    user.verification_token = secrets.token_urlsafe(32)

    user.verification_token_expiry = (
        datetime.utcnow() + timedelta(hours=1)
    )

    db.session.commit()


VERIFICATION_RESEND_SECONDS = 60


def claim_verification_resend(user):
    """Atomically reserve one resend using the existing one-hour token expiry."""
    now = datetime.utcnow()
    cutoff = now + timedelta(hours=1, seconds=-VERIFICATION_RESEND_SECONDS)
    result = db.session.execute(
        update(User).where(
            User.user_id == user.user_id,
            User.email_verified.is_(False),
            or_(
                User.verification_token.is_(None),
                User.verification_token_expiry.is_(None),
                User.verification_token_expiry <= cutoff,
            ),
        ).values(
            verification_token=secrets.token_urlsafe(32),
            verification_token_expiry=now + timedelta(hours=1),
        ).execution_options(synchronize_session=False)
    )
    claimed = result.rowcount == 1
    db.session.commit()
    if claimed:
        db.session.refresh(user)
    return claimed


class VerificationDeliveryError(Exception):
    """Expected verification transport failure, without sensitive details."""


def send_worker_email(message):
    """Send via Brevo HTTPS from Workers, without attempting Python SMTP."""
    env = request.environ["workers.env"]
    api_key = getattr(env, "BREVO_API_KEY", None)
    sender = getattr(env, "MAIL_DEFAULT_SENDER", None)
    if not api_key or not sender:
        raise VerificationDeliveryError("Email sender is not configured.")

    from js import AbortSignal, Object, fetch
    from pyodide.ffi import run_sync, to_js
    payload = {
        "sender": {"name": "LabelWise", "email": str(sender)},
        "to": [{"email": address} for address in message.recipients],
        "subject": message.subject,
        "textContent": message.body,
    }
    try:
        response = run_sync(fetch("https://api.brevo.com/v3/smtp/email", to_js({
            "method": "POST",
            "headers": {"Content-Type": "application/json", "api-key": str(api_key)},
            "body": json.dumps(payload),
            "signal": AbortSignal.timeout(8000),
            "redirect": "error",
        }, dict_converter=Object.fromEntries)))
        if not response.ok:
            raise VerificationDeliveryError("Email provider returned HTTP %d." % response.status)
    except VerificationDeliveryError:
        raise
    except Exception:
        raise VerificationDeliveryError("Email provider is temporarily unavailable.") from None


def send_verification_email(user):
    """Send the email verification link."""

    public_url = current_app.config.get("PUBLIC_BASE_URL")
    # Keep verification secrets out of request URLs and HTTP access logs.
    # Fragments are handled by the browser, never sent with the HTTP GET.
    verification_url = (
        public_url.rstrip("/") + url_for("auth.verify_email_fragment", _anchor=user.verification_token)
        if public_url else url_for("auth.verify_email_fragment", _external=True, _anchor=user.verification_token)
    )

    message = Message(
        subject="Verify your LabelWise email address",
        recipients=[user.email],
        body=(
            f"Hello {user.name},\n\n"
            "Thank you for registering with LabelWise.\n\n"
            "Open this link and confirm that you created the LabelWise account:\n\n"
            f"{verification_url}\n\n"
            "This verification link expires in one hour.\n\n"
            "If you did not create this account, you can ignore this email.\n\n"
            "Regards,\n"
            "LabelWise Team"
        )
    )

    if current_app.config.get("WORKER_EMAIL", False):
        send_worker_email(message)
    else:
        mail.send(message)


def send_verification_safely(user):
    """Send email without crashing the registration or login process."""

    try:
        send_verification_email(user)
        return True

    except VerificationDeliveryError as error:
        current_app.logger.warning("Verification delivery unavailable: %s", error)
        return False
    except Exception as error:
        current_app.logger.warning("Verification delivery failed (%s).", type(error).__name__)
        return False


@auth.route("/")
def home():
    if request.host.split(":", 1)[0].lower() == current_app.config["ADMIN_HOST"]:
        return redirect(url_for("admin.dashboard"))
    return render_template("home.html" if current_user.is_authenticated else "guest_landing.html")


@auth.route("/settings")
@login_required
def settings():
    return render_template("settings.html")


@auth.route("/privacy")
def privacy():
    return render_template("policy.html", policy="privacy", staff=False)


@auth.route("/terms")
def terms():
    return render_template("policy.html", policy="terms", staff=False)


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
                "Account created! Check your email, open the verification link and confirm your email before logging in.",
                "success"
            )
        else:
            flash(
                "Your account was created, but the verification email could not be sent. Your email is still unverified. Try logging in with your password later to request another email.",
                "warning"
            )

        return redirect(url_for("auth.login"))

    return render_template("register.html", form=form)


@auth.route("/verify-email", methods=["GET"])
def verify_email_fragment():
    """Render a confirmation form without receiving the secret in the URL."""
    return render_template("verify_email.html", token=None)


@auth.route("/verify-email/<token>", methods=["GET"])
def verify_email(token):
    """Previewing the email link must not activate an account."""
    invalid = "This verification link is invalid or has already been used. Log in with your password to request another link."

    if not re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
        flash(invalid, "danger")
        return redirect(url_for("auth.login"))
    user = User.query.filter_by(verification_token=token).first()
    if not user or user.email_verified:
        flash(invalid, "danger")
        return redirect(url_for("auth.login"))
    if not user.verification_token_expiry or datetime.utcnow() >= user.verification_token_expiry:
        flash(
            "This verification link has expired. Log in with your password to request a new link.",
            "warning"
        )
        return redirect(url_for("auth.login"))
    # A browser preview or mail scanner can read this page without changing
    # verification state. Only a deliberate CSRF-protected form can confirm.
    return render_template("verify_email.html", token=token)


@auth.route("/verify-email/confirm", methods=["POST"])
def confirm_email():
    token = request.form.get("verification_token", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
        flash("This verification link is invalid. Log in with your password to request another link.", "danger")
        return redirect(url_for("auth.login"))

    # Recheck the current token, expiry and unverified state in one write.
    # Concurrent confirmations and a resend racing an old link cannot activate
    # an account with a token that was already consumed or replaced.
    try:
        now = datetime.utcnow()
        result = db.session.execute(
            update(User).where(
                User.verification_token == token,
                User.email_verified.is_(False),
                User.verification_token_expiry > now,
            ).values(
                email_verified=True,
                verification_token=None,
                verification_token_expiry=None,
            ).execution_options(synchronize_session=False)
        )
        verified = result.rowcount == 1
        db.session.commit()
    except Exception as error:
        db.session.rollback()
        current_app.logger.warning("Email confirmation failed (%s).", type(error).__name__)
        flash("Email verification is temporarily unavailable. Open the verification link and try again.", "danger")
        return redirect(url_for("auth.login"))

    if not verified:
        flash("This verification link is expired, replaced or already used. Log in with your password to request another link.", "warning")
        return redirect(url_for("auth.login"))

    flash("Email verified successfully! You can now log in.", "success")
    return redirect(url_for("auth.login"))


@auth.route("/login", methods=["GET", "POST"])
def login():
    admin_entry = request.host.split(":", 1)[0].lower() == current_app.config["ADMIN_HOST"]

    if current_user.is_authenticated:
        return redirect(url_for("admin.dashboard" if admin_entry else "auth.home"))

    form = LoginForm()

    if form.validate_on_submit():

        email = form.email.data.strip().lower()

        try:
            if current_app.config.get("WORKER_ROUTE_GROUP") == "auth" and "workers.env" in request.environ:
                user = lookup_worker_login(email, request.environ["workers.env"])
            else:
                user = User.query.filter_by(email=email).first()
            correct_password = user is not None and user.check_password(form.password.data)
        except ServiceUnavailable:
            flash("Login is temporarily unavailable. Please try again shortly.", "warning")
            return render_template("login.html", form=form), 503

        if correct_password:
            if admin_entry and user.role != "admin":
                flash("This account cannot sign in to the administration workspace.", "danger")
                return render_template("login.html", form=form), 403

            if not user.email_verified:

                # Verification resend needs the persistent ORM row. Ordinary
                # verified logins do not need to initialize ORM relationships.
                if not isinstance(user, User):
                    fresh = db.session.get(User, user.user_id)
                    if fresh is None or not hmac.compare_digest(fresh.password_hash, user.password_hash):
                        flash("Please try signing in again.", "warning")
                        return redirect(url_for("auth.login"))
                    if fresh.email_verified:
                        flash("Your email is now verified. Please sign in again.", "success")
                        return redirect(url_for("auth.login"))
                    user = fresh

                if not claim_verification_resend(user):
                    flash("Your email is not verified. If a verification email arrived, open its latest link and confirm your email. Otherwise, wait a minute before requesting another email.", "warning")
                    return redirect(url_for("auth.login"))

                if send_verification_safely(user):
                    flash(
                        "Your email is not verified. A new verification link has been sent. Open the latest link and confirm your email.",
                        "warning"
                    )
                else:
                    flash(
                        "Your email is not verified, and a new verification email could not be sent. You are not logged in. Please try again later.",
                        "danger"
                    )

                return redirect(url_for("auth.login"))

            login_user(user)
            session["portal"] = "admin" if admin_entry else "customer"
            session["password_stamp"] = password_stamp(user)

            flash("Login successful!", "success")

            return redirect(url_for("admin.dashboard" if admin_entry else "auth.home"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html", form=form)


def password_stamp(user):
    key = current_app.secret_key
    if isinstance(key, str):
        key = key.encode()
    return hmac.new(key, user.password_hash.encode(), hashlib.sha256).hexdigest()


RESET_TTL = timedelta(minutes=30)
RESET_COOLDOWN = timedelta(seconds=60)
RESET_GENERIC = "If this email is registered, a password reset link will be sent. Check your inbox or spam folder."
RESET_INVALID = "This reset link is invalid, expired or already used. Request a new link."


def reset_digest(token):
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def claim_password_reset(user, digest):
    """Reserve the existing verification slot for a purpose-specific hashed token."""
    now = datetime.utcnow()
    previous_reset = or_(User.verification_token.startswith("reset-used:"),
                         User.verification_token.startswith("reset-after:"))
    pending = or_(User.verification_token.startswith("reset:"),
                  User.verification_token.startswith("reset-after:"))
    result = db.session.execute(
        update(User).where(
            User.user_id == user.user_id,
            or_(User.verification_token.is_(None),
                ~pending,
                User.verification_token_expiry.is_(None),
                User.verification_token_expiry <= now + RESET_TTL - RESET_COOLDOWN)
        ).values(
            verification_token=case(
                (previous_reset, "reset-after:" + digest),
                else_="reset:" + digest
            ),
            verification_token_expiry=now + RESET_TTL
        ).execution_options(synchronize_session=False)
    )
    claimed = result.rowcount == 1
    db.session.commit()
    return claimed


@auth.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    form = ForgotPasswordForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        try:
            user = User.query.filter_by(email=email).first()
            token = secrets.token_urlsafe(32)
            if user and claim_password_reset(user, reset_digest(token)):
                public_url = current_app.config.get("PUBLIC_BASE_URL")
                # Never build a production recovery link from an untrusted Host header.
                if not public_url and not current_app.testing:
                    raise VerificationDeliveryError("Recovery URL is not configured.")
                path = url_for("auth.reset_password", _anchor=token)
                link = public_url.rstrip("/") + path if public_url else url_for(
                    "auth.reset_password", _external=True, _anchor=token)
                message = Message(
                    subject="Reset your LabelWise password",
                    recipients=[user.email],
                    body=("Someone requested a password reset for your LabelWise account.\n\n"
                          "To set a new password, open this link:\n" + link +
                          "\n\nThis link expires in 30 minutes and can only be used once. "
                          "If you did not request this, ignore this email; your password remains unchanged.")
                )
                if current_app.config.get("WORKER_EMAIL", False):
                    send_worker_email(message)
                else:
                    mail.send(message)
        except Exception as error:
            db.session.rollback()
            current_app.logger.warning("Password reset request unavailable (%s).", type(error).__name__)
        # Give every valid request the same result, regardless of account
        # existence, cooldown, or mail-delivery outcome. Never expose an address
        # or reset token in the URL or confirmation state.
        session["password_recovery_requested"] = True
        return redirect(url_for("auth.forgot_password", submitted=1))
    if (request.method == "GET" and request.args.get("submitted") == "1"
            and session.get("password_recovery_requested") is True):
        return render_template("password_recovery.html", reset=False,
                               requested=True, confirmation_message=RESET_GENERIC)
    session.pop("password_recovery_requested", None)
    return render_template("password_recovery.html", form=form, reset=False, token="")


@auth.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    form = ResetPasswordForm()
    token = request.form.get("reset_token", "") if request.method == "POST" else ""
    if request.method == "POST" and not re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
        flash(RESET_INVALID, "danger")
        return redirect(url_for("auth.forgot_password"))
    if form.validate_on_submit():
        digest = reset_digest(token)
        try:
            now = datetime.utcnow()
            user = User.query.filter(
                User.verification_token.in_(("reset:" + digest, "reset-after:" + digest)),
                User.verification_token_expiry > now
            ).first()
            if not user:
                flash(RESET_INVALID, "danger")
                return redirect(url_for("auth.forgot_password"))
            uid, old_hash = user.user_id, user.password_hash
            new_hash = create_password_hash(form.password.data)
            changed = db.session.execute(
                update(User).where(
                    User.user_id == uid,
                    User.password_hash == old_hash,
                    User.verification_token.in_(("reset:" + digest, "reset-after:" + digest)),
                    User.verification_token_expiry > datetime.utcnow()
                ).values(
                    password_hash=new_hash,
                    email_verified=True,
                    verification_token="reset-used:" + digest,
                    verification_token_expiry=None
                ).execution_options(synchronize_session=False)
            ).rowcount == 1
            db.session.commit()
            if not changed:
                flash(RESET_INVALID, "danger")
                return redirect(url_for("auth.forgot_password"))
            if current_user.is_authenticated and current_user.user_id == uid:
                logout_user()
                session.pop("password_stamp", None)
            flash("Password updated and email confirmed. Log in with your new password.", "success")
            return redirect(url_for("auth.login"))
        except Exception as error:
            db.session.rollback()
            current_app.logger.warning("Password reset unavailable (%s).", type(error).__name__)
            flash("Password reset is temporarily unavailable. Please try again.", "danger")
    return render_template("password_recovery.html", form=form, reset=True, token=token)


@auth.route("/logout", methods=["POST"])
def logout():

    if current_user.is_authenticated:
        logout_user()
        session.pop("password_stamp", None)
        session.pop("portal", None)
        flash("You have been logged out.", "success")

    return redirect(url_for("auth.login"))
