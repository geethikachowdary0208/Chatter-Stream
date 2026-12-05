from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import and_, or_

from app.models import Message, User, db
from app.routes.main import _get_sidebar_context

messages_bp = Blueprint("messages", __name__)


@messages_bp.route("/messages")
@login_required
def inbox():
    """Direct messaging inbox and active conversation thread."""
    contacts = (
        User.query.filter(User.id != current_user.id)
        .order_by(User.full_name.asc())
        .all()
    )

    selected_username = request.args.get("user", "").strip()
    active_contact = None
    if selected_username:
        active_contact = User.query.filter(
            User.username.ilike(selected_username), User.id != current_user.id
        ).first()

    if not active_contact and contacts:
        active_contact = contacts[0]

    thread = []
    if active_contact:
        thread = (
            Message.query.filter(
                or_(
                    and_(
                        Message.sender_id == current_user.id,
                        Message.recipient_id == active_contact.id,
                    ),
                    and_(
                        Message.sender_id == active_contact.id,
                        Message.recipient_id == current_user.id,
                    ),
                )
            )
            .order_by(Message.created_at.asc())
            .all()
        )
        # Mark incoming messages from active contact as read
        Message.query.filter_by(
            sender_id=active_contact.id,
            recipient_id=current_user.id,
            is_read=False,
        ).update({"is_read": True})
        db.session.commit()

    sidebar = _get_sidebar_context(current_user)
    return render_template(
        "messages.html",
        contacts=contacts,
        active_contact=active_contact,
        thread=thread,
        **sidebar,
    )


@messages_bp.route("/messages/send", methods=["POST"])
@login_required
def send_message():
    """Send a direct message to another user."""
    recipient_username = request.form.get("recipient", "").strip()
    body = request.form.get("body", "").strip()

    recipient = User.query.filter(
        User.username.ilike(recipient_username), User.id != current_user.id
    ).first()

    if not recipient:
        flash("Recipient not found.", "danger")
        return redirect(url_for("messages.inbox"))

    if not body or len(body) > 500:
        flash("Message must be between 1 and 500 characters.", "danger")
        return redirect(url_for("messages.inbox", user=recipient.username))

    msg = Message(
        sender_id=current_user.id,
        recipient_id=recipient.id,
        body=body,
    )
    db.session.add(msg)
    db.session.commit()
    return redirect(url_for("messages.inbox", user=recipient.username))
