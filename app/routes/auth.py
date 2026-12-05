from urllib.parse import urlparse
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.forms import LoginForm, RegisterForm
from app.models import User, db

auth_bp = Blueprint("auth", __name__)

AVATAR_ACCENTS = ["#C64B35", "#9B5B3E", "#5A6B53", "#4A5E7A", "#8B4D61", "#7A6248"]


def _is_safe_next_url(target: str | None) -> bool:
    """Prevent open redirects by validating next URL stays on same host."""
    if not target:
        return False
    parsed = urlparse(target)
    return not parsed.netloc and not parsed.scheme and target.startswith("/")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Handle new user registration."""
    if current_user.is_authenticated:
        return redirect(url_for("main.feed"))

    form = RegisterForm()
    if form.validate_on_submit():
        cleaned_username = form.username.data.strip().lower()
        cleaned_email = form.email.data.strip().lower()
        accent = AVATAR_ACCENTS[len(cleaned_username) % len(AVATAR_ACCENTS)]

        user = User(
            full_name=form.full_name.data.strip(),
            username=cleaned_username,
            email=cleaned_email,
            bio="Exploring ideas on Chatter Stream.",
            accent_color=accent,
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()

        login_user(user)
        flash("Welcome to Chatter Stream! Your account has been created.", "success")
        return redirect(url_for("main.feed"))

    return render_template("register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Handle user login via username or email."""
    if current_user.is_authenticated:
        return redirect(url_for("main.feed"))

    form = LoginForm()
    if form.validate_on_submit():
        identifier = form.identifier.data.strip().lower()
        user = User.query.filter(
            (User.username.ilike(identifier)) | (User.email.ilike(identifier))
        ).first()

        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember_me.data)
            flash(f"Welcome back, {user.full_name}.", "success")
            next_page = request.args.get("next")
            if _is_safe_next_url(next_page):
                return redirect(next_page)
            return redirect(url_for("main.feed"))

        flash("Invalid username/email or password. Please try again.", "danger")

    return render_template("login.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """Log out the current user safely via POST."""
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("main.landing"))
