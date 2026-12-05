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

from app.models import Notification, db
from app.routes.main import _get_sidebar_context

notifications_bp = Blueprint("notifications", __name__)


def _wants_json() -> bool:
    return (
        request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or request.accept_mimetypes.best == "application/json"
    )


@notifications_bp.route("/notifications")
@login_required
def list_notifications():
    """Display notifications for the current user."""
    items = (
        Notification.query.filter_by(recipient_id=current_user.id)
        .order_by(Notification.created_at.desc())
        .all()
    )
    sidebar = _get_sidebar_context(current_user)
    return render_template("notifications.html", notifications=items, **sidebar)


@notifications_bp.route("/notifications/<int:notif_id>/read", methods=["POST"])
@login_required
def mark_read(notif_id: int):
    """Mark a single notification as read."""
    notif = db.session.get(Notification, notif_id)
    if not notif:
        abort(404)
    if notif.recipient_id != current_user.id:
        abort(403)

    notif.is_read = True
    db.session.commit()

    if _wants_json():
        return jsonify(
            {
                "id": notif.id,
                "is_read": True,
                "unread_count": current_user.unread_notifications_count,
            }
        )

    return redirect(url_for("notifications.list_notifications"))


@notifications_bp.route("/notifications/read-all", methods=["POST"])
@login_required
def mark_all_read():
    """Mark all notifications for the current user as read."""
    Notification.query.filter_by(
        recipient_id=current_user.id, is_read=False
    ).update({"is_read": True})
    db.session.commit()

    if _wants_json():
        return jsonify({"unread_count": 0})

    flash("All notifications marked as read.", "success")
    return redirect(url_for("notifications.list_notifications"))
