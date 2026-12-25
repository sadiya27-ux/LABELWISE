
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
        filters=[lambda value: value.strip() if value else value],
        validators=[
            DataRequired(message="Please enter your name."),
            Length(min=2, max=100, message="Enter a name between 2 and 100 characters.")
        ]
    )

    email = StringField(
        "Email",
        filters=[lambda value: value.strip() if value else value],
        validators=[
            DataRequired(message="Please enter your email."),
            Email(message="Enter a valid email address, for example name@example.com."),
            Length(max=150, message="Email must be 150 characters or fewer.")
        ]
    )

    password = PasswordField(
        "Password",
        validators=[
            DataRequired(message="Please enter a password."),
            Length(min=8, max=128, message="Password must be between 8 and 128 characters."),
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
        filters=[lambda value: value.strip() if value else value],
        validators=[
            DataRequired(message="Please enter your email."),
            Email(message="Enter a valid email address, for example name@example.com."),
            Length(max=150, message="Email must be 150 characters or fewer.")
        ]
    )

    password = PasswordField(
        "Password",
        validators=[DataRequired(message="Please enter your password."), Length(max=128, message="Password must be 128 characters or fewer.")]
    )

    submit = SubmitField("Login")
