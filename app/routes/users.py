from flask import (
    Blueprint,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required

from app.forms import CommentForm, EditProfileForm
from app.models import Follow, Post, User, db
from app.utils import (
    create_notification,
    delete_uploaded_file,
    save_uploaded_image,
)

users_bp = Blueprint("users", __name__)


def _wants_json() -> bool:
    return (
        request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or request.accept_mimetypes.best == "application/json"
    )


@users_bp.route("/u/<username>")
def profile(username: str):
    """Display an individual user's profile and posts."""
    user = User.query.filter(User.username.ilike(username.strip())).first()
    if not user:
        abort(404)

    posts = (
        Post.query.filter_by(user_id=user.id)
        .order_by(Post.created_at.desc())
        .all()
    )
    comment_form = CommentForm()
    is_following = (
        current_user.is_following(user)
        if current_user.is_authenticated
        else False
    )

    return render_template(
        "profile.html",
        profile_user=user,
        posts=posts,
        is_following=is_following,
        comment_form=comment_form,
    )


@users_bp.route("/profile/edit", methods=["GET", "POST"])
@login_required
def edit_profile():
    """Edit the currently authenticated user's own profile."""
    form = EditProfileForm(obj=current_user)
    if form.validate_on_submit():
        current_user.full_name = form.full_name.data.strip()
        current_user.bio = (form.bio.data or "").strip()

        if form.avatar.data and form.avatar.data.filename:
            try:
                new_avatar = save_uploaded_image(form.avatar.data, prefix="avatar")
                old_avatar = current_user.avatar_filename
                current_user.avatar_filename = new_avatar
                delete_uploaded_file(old_avatar)
            except ValueError as exc:
                flash(str(exc), "danger")
                return render_template("edit_profile.html", form=form)

        db.session.commit()
        flash("Profile updated successfully.", "success")
        return redirect(url_for("users.profile", username=current_user.username))

    return render_template("edit_profile.html", form=form)


@users_bp.route("/u/<username>/follow", methods=["POST"])
@login_required
def toggle_follow(username: str):
    """Follow or unfollow another user (prevents self-follow and duplicates)."""
    target = User.query.filter(User.username.ilike(username.strip())).first()
    if not target:
        abort(404)

    if target.id == current_user.id:
        if _wants_json():
            return jsonify({"error": "You cannot follow yourself."}), 400
        flash("You cannot follow yourself.", "warning")
        return redirect(url_for("users.profile", username=target.username))

    existing = Follow.query.filter_by(
        follower_id=current_user.id, followed_id=target.id
    ).first()

    if existing:
        db.session.delete(existing)
        following = False
    else:
        follow = Follow(follower_id=current_user.id, followed_id=target.id)
        db.session.add(follow)
        create_notification(
            recipient_id=target.id,
            actor_id=current_user.id,
            notif_type="follow",
        )
        following = True

    db.session.commit()

    if _wants_json():
        return jsonify(
            {
                "following": following,
                "username": target.username,
                "followers_count": target.followers_count,
                "following_count": target.following_count,
            }
        )

    flash(
        f"You are now following @{target.username}."
        if following
        else f"Unfollowed @{target.username}.",
        "info",
    )
    referrer = request.referrer
    if referrer and referrer.startswith(request.host_url):
        return redirect(referrer)
    return redirect(url_for("users.profile", username=target.username))
