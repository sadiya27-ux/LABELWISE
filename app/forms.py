
import re

from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import (
    DataRequired,
    Email,
    EqualTo,
    Length,
    ValidationError
)


class StrongPassword:

    def __init__(self, message=None):
        self.message = message or (
            "Password must contain at least 8 characters, "
            "one uppercase letter, one lowercase letter, "
            "one number, and one special character."
        )

    def __call__(self, form, field):
        password = field.data or ""

        if not re.search(r"[A-Z]", password):
            raise ValidationError(self.message)

        if not re.search(r"[a-z]", password):
            raise ValidationError(self.message)

        if not re.search(r"[0-9]", password):
            raise ValidationError(self.message)

        if not re.search(r"[^A-Za-z0-9]", password):
            raise ValidationError(self.message)


class RegistrationForm(FlaskForm):

    name = StringField(
        "Name",
        validators=[
            DataRequired(message="Please enter your name."),
            Length(min=2, max=100)
        ]
    )

    email = StringField(
        "Email",
        validators=[
            DataRequired(message="Please enter your email."),
            Email(message="Enter a valid email address."),
            Length(max=254)
        ]
    )

    password = PasswordField(
        "Password",
        validators=[
            DataRequired(message="Please enter a password."),
            Length(min=8, max=128),
            StrongPassword()
        ]
    )

    confirm_password = PasswordField(
        "Confirm Password",
        validators=[
            DataRequired(message="Please confirm your password."),
            EqualTo("password", message="Passwords do not match.")
        ]
    )

    submit = SubmitField("Create Account")


class LoginForm(FlaskForm):

    email = StringField(
        "Email",
        validators=[
            DataRequired(),
            Email()
        ]
    )

    password = PasswordField(
        "Password",
        validators=[DataRequired()]
    )

    submit = SubmitField("Login")
