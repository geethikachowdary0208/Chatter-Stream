import os
import re
import uuid
from datetime import datetime, timezone
from PIL import Image, UnidentifiedImageError
from flask import current_app
from werkzeug.utils import secure_filename

from app.models import Notification, Post, User, db, utcnow

POST_CATEGORIES = [
    "Thoughts",
    "Design",
    "Technology",
    "Culture",
    "Books",
    "Lifestyle",
    "Creative",
]


def allowed_file(filename: str) -> bool:
    """Return True if filename has an allowed image extension."""
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config["ALLOWED_IMAGE_EXTENSIONS"]


def save_uploaded_image(file_storage, prefix: str = "img") -> str:
    """Validate, verify as a real image, and save securely. Returns stored filename."""
    if not file_storage or not file_storage.filename:
        raise ValueError("No file provided.")

    original = secure_filename(file_storage.filename)
    if not allowed_file(original):
        raise ValueError("Unsupported image format. Please use PNG, JPG, GIF, or WebP.")

    ext = original.rsplit(".", 1)[1].lower()

    # Verify image contents using Pillow to block spoofed files
    try:
        file_storage.stream.seek(0)
        img = Image.open(file_storage.stream)
        img.verify()
        file_storage.stream.seek(0)
    except (UnidentifiedImageError, Exception) as exc:
        raise ValueError("Uploaded file is not a valid image.") from exc

    upload_dir = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_dir, exist_ok=True)

    unique_name = f"{prefix}_{uuid.uuid4().hex[:12]}.{ext}"
    target_path = os.path.join(upload_dir, unique_name)
    file_storage.save(target_path)
    return unique_name


def delete_uploaded_file(filename: str | None) -> None:
    """Safely remove an uploaded file from UPLOAD_FOLDER if it exists."""
    if not filename:
        return
    safe_name = os.path.basename(filename)
    target_path = os.path.join(current_app.config["UPLOAD_FOLDER"], safe_name)
    if os.path.isfile(target_path):
        try:
            os.remove(target_path)
        except OSError:
            pass


def create_notification(
    recipient_id: int,
    actor_id: int,
    notif_type: str,
    post_id: int | None = None,
    message: str | None = None,
) -> Notification | None:
    """Create a notification while avoiding self-notifications and duplicates."""
    if recipient_id == actor_id:
        return None

    actor = db.session.get(User, actor_id)
    if not actor:
        return None

    if message is None:
        if notif_type == "follow":
            message = f"{actor.full_name} started following you."
        elif notif_type == "like":
            message = f"{actor.full_name} liked your post."
        elif notif_type == "comment":
            message = f"{actor.full_name} commented on your post."
        else:
            message = f"{actor.full_name} interacted with your profile."

    # Prevent duplicate notifications for repeated like/follow toggles
    if notif_type in ("like", "follow"):
        existing = Notification.query.filter_by(
            recipient_id=recipient_id,
            actor_id=actor_id,
            notif_type=notif_type,
            post_id=post_id,
        ).first()
        if existing:
            existing.is_read = False
            existing.created_at = utcnow()
            existing.message = message
            return existing

    notif = Notification(
        recipient_id=recipient_id,
        actor_id=actor_id,
        post_id=post_id,
        notif_type=notif_type,
        message=message,
    )
    db.session.add(notif)
    return notif


def time_ago(dt: datetime | None) -> str:
    """Format UTC datetime into compact human-friendly relative string."""
    if dt is None:
        return ""
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    diff = now - dt
    seconds = int(diff.total_seconds())
    if seconds < 45:
        return "Just now"
    if seconds < 3600:
        return f"{seconds // 60}m ago"
    if seconds < 86400:
        return f"{seconds // 3600}h ago"
    if seconds < 604800:
        return f"{seconds // 86400}d ago"
    return dt.strftime("%b %d, %Y")


def extract_hashtags(posts: list[Post], limit: int = 5) -> list[tuple[str, int]]:
    """Extract trending hashtags or fallback popular categories from posts."""
    counts: dict[str, int] = {}
    for post in posts:
        tags = re.findall(r"#([A-Za-z0-9_]{2,30})", post.content or "")
        for tag in tags:
            key = f"#{tag.lower()}"
            counts[key] = counts.get(key, 0) + 1
    if counts:
        return sorted(counts.items(), key=lambda x: x[1], reverse=True)[:limit]
    cat_counts: dict[str, int] = {}
    for post in posts:
        cat = f"#{post.category.lower()}"
        cat_counts[cat] = cat_counts.get(cat, 0) + 1
    return sorted(cat_counts.items(), key=lambda x: x[1], reverse=True)[:limit]
