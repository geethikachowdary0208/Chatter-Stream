from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import (
    BooleanField,
    PasswordField,
    SelectField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import DataRequired, Email, EqualTo, Length, Regexp, ValidationError

from app.models import User
from app.utils import POST_CATEGORIES


class RegisterForm(FlaskForm):
    """User registration form with duplicate and format validation."""

    full_name = StringField(
        "Full Name",
        validators=[
            DataRequired(message="Please enter your full name."),
            Length(min=2, max=100, message="Full name must be between 2 and 100 characters."),
        ],
    )
    username = StringField(
        "Username",
        validators=[
            DataRequired(message="Please choose a username."),
            Length(min=3, max=40, message="Username must be between 3 and 40 characters."),
            Regexp(
                r"^[A-Za-z0-9_]+$",
                message="Username can only contain letters, numbers, and underscores.",
            ),
        ],
    )
    email = StringField(
        "Email",
        validators=[
            DataRequired(message="Please enter your email address."),
            Email(message="Please enter a valid email address."),
            Length(max=120),
        ],
    )
    password = PasswordField(
        "Password",
        validators=[
            DataRequired(message="Please create a password."),
            Length(min=6, max=128, message="Password must be at least 6 characters long."),
        ],
    )
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[
            DataRequired(message="Please confirm your password."),
            EqualTo("password", message="Passwords must match."),
        ],
    )
    submit = SubmitField("Create Account")

    def validate_username(self, field):
        cleaned = field.data.strip().lower()
        existing = User.query.filter(User.username.ilike(cleaned)).first()
        if existing:
            raise ValidationError("That username is already taken. Please try another.")

    def validate_email(self, field):
        cleaned = field.data.strip().lower()
        existing = User.query.filter(User.email.ilike(cleaned)).first()
        if existing:
            raise ValidationError("An account with this email already exists.")


class LoginForm(FlaskForm):
    """Login form supporting username or email."""

    identifier = StringField(
        "Username or Email",
        validators=[DataRequired(message="Please enter your username or email.")],
    )
    password = PasswordField(
        "Password",
        validators=[DataRequired(message="Please enter your password.")],
    )
    remember_me = BooleanField("Remember me")
    submit = SubmitField("Sign In")


class PostForm(FlaskForm):
    """Post creation and editing form (280 character limit)."""

    content = TextAreaField(
        "Post Content",
        validators=[
            DataRequired(message="Write something before posting."),
            Length(max=280, message="Posts cannot exceed 280 characters."),
        ],
    )
    category = SelectField(
        "Topic",
        choices=[(c, c) for c in POST_CATEGORIES],
        default="Thoughts",
    )
    image = FileField(
        "Attach Image",
        validators=[
            FileAllowed(
                ["png", "jpg", "jpeg", "gif", "webp"],
                "Images only (PNG, JPG, GIF, WebP).",
            )
        ],
    )
    remove_image = BooleanField("Remove existing image")
    submit = SubmitField("Publish")


class CommentForm(FlaskForm):
    """Comment creation form."""

    content = TextAreaField(
        "Comment",
        validators=[
            DataRequired(message="Please enter a comment."),
            Length(max=280, message="Comments cannot exceed 280 characters."),
        ],
    )
    submit = SubmitField("Reply")


class EditProfileForm(FlaskForm):
    """User profile editing form."""

    full_name = StringField(
        "Full Name",
        validators=[
            DataRequired(message="Full name cannot be empty."),
            Length(min=2, max=100, message="Full name must be between 2 and 100 characters."),
        ],
    )
    bio = TextAreaField(
        "Bio",
        validators=[
            Length(max=240, message="Bio cannot exceed 240 characters."),
        ],
    )
    avatar = FileField(
        "Profile Picture",
        validators=[
            FileAllowed(
                ["png", "jpg", "jpeg", "gif", "webp"],
                "Images only (PNG, JPG, GIF, WebP).",
            )
        ],
    )
    submit = SubmitField("Save Changes")
