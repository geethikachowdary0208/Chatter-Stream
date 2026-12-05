from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func, or_

from app.forms import CommentForm, EditProfileForm, PostForm
from app.models import Bookmark, Comment, Follow, Like, Post, User, db
from app.utils import (
    POST_CATEGORIES,
    delete_uploaded_file,
    extract_hashtags,
    save_uploaded_image,
)

main_bp = Blueprint("main", __name__)


def _get_sidebar_context(user=None):
    """Build shared right-sidebar data from live database records."""
    recent_posts = Post.query.order_by(Post.created_at.desc()).limit(50).all()
    trending_topics = extract_hashtags(recent_posts, limit=5)

    # Popular posts ranked by likes + comments
    all_posts = Post.query.order_by(Post.created_at.desc()).limit(30).all()
    popular_posts = sorted(
        all_posts,
        key=lambda p: (len(p.likes) * 2 + len(p.comments)),
        reverse=True,
    )[:3]

    # Suggested users excluding current_user and already-followed users
    suggested_query = User.query
    if user and getattr(user, "is_authenticated", False):
        followed_ids = [
            f.followed_id for f in Follow.query.filter_by(follower_id=user.id).all()
        ]
        excluded_ids = set(followed_ids + [user.id])
        suggested_query = suggested_query.filter(~User.id.in_(excluded_ids))

    suggested_users = suggested_query.order_by(User.created_at.desc()).limit(4).all()

    stats = {
        "users_count": User.query.count(),
        "posts_count": Post.query.count(),
        "interactions_count": Like.query.count() + Comment.query.count(),
    }

    return {
        "trending_topics": trending_topics,
        "popular_posts": popular_posts,
        "suggested_users": suggested_users,
        "stats": stats,
    }


@main_bp.route("/")
def landing():
    """Render editorial landing page (or redirect authenticated users unless ?landing=1)."""
    if current_user.is_authenticated and request.args.get("landing") != "1":
        return redirect(url_for("main.feed"))

    recent_posts = Post.query.order_by(Post.created_at.desc()).limit(25).all()
    trending_posts = sorted(
        recent_posts,
        key=lambda p: (len(p.likes) + len(p.comments)),
        reverse=True,
    )[:4]
    featured_creators = User.query.order_by(User.created_at.asc()).limit(4).all()
    stats = {
        "users_count": User.query.count(),
        "posts_count": Post.query.count(),
        "conversations_count": Comment.query.count(),
    }
    return render_template(
        "landing.html",
        trending_posts=trending_posts,
        featured_creators=featured_creators,
        stats=stats,
    )


@main_bp.route("/about")
def about():
    """Render About Chatter Stream page."""
    stats = {
        "users_count": User.query.count(),
        "posts_count": Post.query.count(),
        "comments_count": Comment.query.count(),
    }
    return render_template("about.html", stats=stats)


@main_bp.route("/feed")
@login_required
def feed():
    """Render the three-column social feed dashboard."""
    active_tab = request.args.get("tab", "for_you")
    if active_tab not in ("for_you", "following"):
        active_tab = "for_you"

    if active_tab == "following":
        followed_ids = [
            f.followed_id
            for f in Follow.query.filter_by(follower_id=current_user.id).all()
        ]
        # Include user's own posts and posts from followed accounts
        visible_ids = followed_ids + [current_user.id]
        posts = (
            Post.query.filter(Post.user_id.in_(visible_ids))
            .order_by(Post.created_at.desc())
            .all()
        )
    else:
        posts = Post.query.order_by(Post.created_at.desc()).all()

    post_form = PostForm()
    comment_form = CommentForm()
    sidebar = _get_sidebar_context(current_user)

    return render_template(
        "feed.html",
        posts=posts,
        active_tab=active_tab,
        post_form=post_form,
        comment_form=comment_form,
        **sidebar,
    )


@main_bp.route("/explore")
def explore():
    """Discovery page with real database search and category filters."""
    query_str = request.args.get("q", "").strip()
    category = request.args.get("category", "All").strip()

    posts_query = Post.query
    matching_users = []

    if query_str:
        pattern = f"%{query_str}%"
        posts_query = posts_query.join(User, Post.user_id == User.id).filter(
            or_(
                Post.content.ilike(pattern),
                User.username.ilike(pattern),
                User.full_name.ilike(pattern),
            )
        )
        matching_users = (
            User.query.filter(
                or_(
                    User.username.ilike(pattern),
                    User.full_name.ilike(pattern),
                    User.bio.ilike(pattern),
                )
            )
            .order_by(User.full_name.asc())
            .all()
        )

    if category and category != "All":
        posts_query = posts_query.filter(Post.category == category)

    posts = posts_query.order_by(Post.created_at.desc()).all()

    comment_form = CommentForm()
    sidebar = _get_sidebar_context(current_user if current_user.is_authenticated else None)

    return render_template(
        "explore.html",
        posts=posts,
        matching_users=matching_users,
        query_str=query_str,
        selected_category=category,
        categories=["All"] + POST_CATEGORIES,
        comment_form=comment_form,
        **sidebar,
    )


@main_bp.route("/bookmarks")
@login_required
def bookmarks():
    """Display posts bookmarked by the current user."""
    saved_entries = (
        Bookmark.query.filter_by(user_id=current_user.id)
        .order_by(Bookmark.created_at.desc())
        .all()
    )
    posts = [entry.post for entry in saved_entries if entry.post is not None]
    comment_form = CommentForm()
    sidebar = _get_sidebar_context(current_user)

    return render_template(
        "bookmarks.html",
        posts=posts,
        comment_form=comment_form,
        **sidebar,
    )


@main_bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    """Account and profile settings page for the logged-in user."""
    form = EditProfileForm(obj=current_user)
    if form.validate_on_submit():
        current_user.full_name = form.full_name.data.strip()
        current_user.bio = (form.bio.data or "").strip()

        if form.avatar.data and form.avatar.data.filename:
            try:
                new_filename = save_uploaded_image(form.avatar.data, prefix="avatar")
                old_filename = current_user.avatar_filename
                current_user.avatar_filename = new_filename
                delete_uploaded_file(old_filename)
            except ValueError as exc:
                flash(str(exc), "danger")
                return render_template("settings.html", form=form)

        db.session.commit()
        flash("Your profile settings have been updated.", "success")
        return redirect(url_for("main.settings"))

    sidebar = _get_sidebar_context(current_user)
    return render_template("settings.html", form=form, **sidebar)
