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

from app.forms import CommentForm, PostForm
from app.models import Bookmark, Comment, Like, Post, Repost, db
from app.utils import (
    create_notification,
    delete_uploaded_file,
    save_uploaded_image,
    time_ago,
)

posts_bp = Blueprint("posts", __name__)


def _wants_json() -> bool:
    return (
        request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or request.accept_mimetypes.best == "application/json"
    )


def _safe_redirect_back(fallback_endpoint: str = "main.feed"):
    referrer = request.referrer
    if referrer and referrer.startswith(request.host_url):
        return redirect(referrer)
    return redirect(url_for(fallback_endpoint))


@posts_bp.route("/posts/create", methods=["POST"])
@login_required
def create_post():
    """Create a new post (max 280 chars, optional image)."""
    form = PostForm()
    if form.validate_on_submit():
        content = form.content.data.strip()
        if not content:
            flash("Post content cannot be empty.", "danger")
            return _safe_redirect_back()

        image_filename = None
        if form.image.data and form.image.data.filename:
            try:
                image_filename = save_uploaded_image(form.image.data, prefix="post")
            except ValueError as exc:
                flash(str(exc), "danger")
                return _safe_redirect_back()

        post = Post(
            user_id=current_user.id,
            content=content,
            category=form.category.data or "Thoughts",
            image_filename=image_filename,
        )
        db.session.add(post)
        db.session.commit()
        flash("Your thought has been published.", "success")
        return redirect(url_for("main.feed"))

    # Collect validation errors
    for field_errors in form.errors.values():
        for err in field_errors:
            flash(err, "danger")
    return _safe_redirect_back()


@posts_bp.route("/posts/<int:post_id>")
def view_post(post_id: int):
    """Single post permalink view with comments."""
    post = db.session.get(Post, post_id)
    if not post:
        abort(404)
    comment_form = CommentForm()
    return render_template("post_detail.html", post=post, comment_form=comment_form)


@posts_bp.route("/posts/<int:post_id>/edit", methods=["GET", "POST"])
@login_required
def edit_post(post_id: int):
    """Edit own post."""
    post = db.session.get(Post, post_id)
    if not post:
        abort(404)
    if post.user_id != current_user.id:
        abort(403)

    form = PostForm(obj=post)
    if form.validate_on_submit():
        content = form.content.data.strip()
        if not content:
            flash("Post content cannot be empty.", "danger")
            return render_template("edit_post.html", form=form, post=post)

        post.content = content
        post.category = form.category.data or post.category

        if form.remove_image.data and post.image_filename:
            delete_uploaded_file(post.image_filename)
            post.image_filename = None

        if form.image.data and form.image.data.filename:
            try:
                new_img = save_uploaded_image(form.image.data, prefix="post")
                old_img = post.image_filename
                post.image_filename = new_img
                delete_uploaded_file(old_img)
            except ValueError as exc:
                flash(str(exc), "danger")
                return render_template("edit_post.html", form=form, post=post)

        db.session.commit()
        flash("Post updated successfully.", "success")
        return redirect(url_for("posts.view_post", post_id=post.id))

    return render_template("edit_post.html", form=form, post=post)


@posts_bp.route("/posts/<int:post_id>/delete", methods=["POST"])
@login_required
def delete_post(post_id: int):
    """Delete own post and clean up any attached image."""
    post = db.session.get(Post, post_id)
    if not post:
        abort(404)
    if post.user_id != current_user.id:
        abort(403)

    image_to_delete = post.image_filename
    db.session.delete(post)
    db.session.commit()
    delete_uploaded_file(image_to_delete)

    if _wants_json():
        return jsonify({"deleted": True, "post_id": post_id})

    flash("Post deleted.", "info")
    next_url = request.form.get("next")
    if next_url and next_url.startswith("/"):
        return redirect(next_url)
    return redirect(url_for("main.feed"))


@posts_bp.route("/posts/<int:post_id>/like", methods=["POST"])
@login_required
def toggle_like(post_id: int):
    """Like or unlike a post (prevents duplicate likes)."""
    post = db.session.get(Post, post_id)
    if not post:
        abort(404)

    existing = Like.query.filter_by(
        user_id=current_user.id, post_id=post.id
    ).first()

    if existing:
        db.session.delete(existing)
        liked = False
    else:
        like = Like(user_id=current_user.id, post_id=post.id)
        db.session.add(like)
        create_notification(
            recipient_id=post.user_id,
            actor_id=current_user.id,
            notif_type="like",
            post_id=post.id,
        )
        liked = True

    db.session.commit()
    likes_count = Like.query.filter_by(post_id=post.id).count()

    if _wants_json():
        return jsonify({"liked": liked, "likes_count": likes_count, "post_id": post.id})

    return _safe_redirect_back()


@posts_bp.route("/posts/<int:post_id>/bookmark", methods=["POST"])
@login_required
def toggle_bookmark(post_id: int):
    """Bookmark or unbookmark a post (prevents duplicates)."""
    post = db.session.get(Post, post_id)
    if not post:
        abort(404)

    existing = Bookmark.query.filter_by(
        user_id=current_user.id, post_id=post.id
    ).first()

    if existing:
        db.session.delete(existing)
        bookmarked = False
    else:
        bm = Bookmark(user_id=current_user.id, post_id=post.id)
        db.session.add(bm)
        bookmarked = True

    db.session.commit()

    if _wants_json():
        return jsonify({"bookmarked": bookmarked, "post_id": post.id})

    flash(
        "Post saved to bookmarks." if bookmarked else "Removed from bookmarks.",
        "info",
    )
    return _safe_redirect_back()


@posts_bp.route("/posts/<int:post_id>/repost", methods=["POST"])
@login_required
def toggle_repost(post_id: int):
    """Repost or undo repost on a post (prevents duplicates)."""
    post = db.session.get(Post, post_id)
    if not post:
        abort(404)

    existing = Repost.query.filter_by(
        user_id=current_user.id, post_id=post.id
    ).first()

    if existing:
        db.session.delete(existing)
        reposted = False
    else:
        rp = Repost(user_id=current_user.id, post_id=post.id)
        db.session.add(rp)
        reposted = True

    db.session.commit()
    reposts_count = Repost.query.filter_by(post_id=post.id).count()

    if _wants_json():
        return jsonify(
            {
                "reposted": reposted,
                "reposts_count": reposts_count,
                "post_id": post.id,
            }
        )

    flash("Reposted to your stream." if reposted else "Repost removed.", "info")
    return _safe_redirect_back()


@posts_bp.route("/posts/<int:post_id>/comments", methods=["POST"])
@login_required
def add_comment(post_id: int):
    """Add a comment to a post."""
    post = db.session.get(Post, post_id)
    if not post:
        abort(404)

    form = CommentForm()
    if form.validate_on_submit():
        content = form.content.data.strip()
        if not content:
            if _wants_json():
                return jsonify({"error": "Comment cannot be empty."}), 400
            flash("Comment cannot be empty.", "danger")
            return _safe_redirect_back()

        comment = Comment(
            user_id=current_user.id,
            post_id=post.id,
            content=content,
        )
        db.session.add(comment)
        create_notification(
            recipient_id=post.user_id,
            actor_id=current_user.id,
            notif_type="comment",
            post_id=post.id,
        )
        db.session.commit()

        if _wants_json():
            comments_count = Comment.query.filter_by(post_id=post.id).count()
            return jsonify(
                {
                    "id": comment.id,
                    "post_id": post.id,
                    "content": comment.content,
                    "author_name": current_user.full_name,
                    "author_username": current_user.username,
                    "author_initials": current_user.initials,
                    "author_avatar": current_user.avatar_filename,
                    "author_accent": current_user.accent_color,
                    "created_at": time_ago(comment.created_at),
                    "comments_count": comments_count,
                }
            ), 201

        flash("Reply posted.", "success")
        return _safe_redirect_back()

    if _wants_json():
        return jsonify({"error": "Invalid comment input."}), 400
    flash("Please write a valid comment (max 280 characters).", "danger")
    return _safe_redirect_back()


@posts_bp.route("/comments/<int:comment_id>/delete", methods=["POST"])
@login_required
def delete_comment(comment_id: int):
    """Delete own comment."""
    comment = db.session.get(Comment, comment_id)
    if not comment:
        abort(404)
    if comment.user_id != current_user.id:
        abort(403)

    post_id = comment.post_id
    db.session.delete(comment)
    db.session.commit()

    if _wants_json():
        comments_count = Comment.query.filter_by(post_id=post_id).count()
        return jsonify(
            {"deleted": True, "comment_id": comment_id, "comments_count": comments_count}
        )

    flash("Comment removed.", "info")
    return _safe_redirect_back()
