from datetime import datetime, timezone
from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()


def utcnow():
    """Return timezone-naive UTC datetime for consistent SQLite storage."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    """Registered user account."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(40), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    bio = db.Column(db.String(240), default="", nullable=False)
    avatar_filename = db.Column(db.String(255), nullable=True)
    accent_color = db.Column(db.String(20), default="#C64B35", nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    # Relationships
    posts = db.relationship(
        "Post",
        back_populates="author",
        cascade="all, delete-orphan",
        order_by="desc(Post.created_at)",
    )
    likes = db.relationship(
        "Like",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    comments = db.relationship(
        "Comment",
        back_populates="author",
        cascade="all, delete-orphan",
    )
    bookmarks = db.relationship(
        "Bookmark",
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="desc(Bookmark.created_at)",
    )
    reposts = db.relationship(
        "Repost",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    following_links = db.relationship(
        "Follow",
        foreign_keys="Follow.follower_id",
        back_populates="follower",
        cascade="all, delete-orphan",
    )
    follower_links = db.relationship(
        "Follow",
        foreign_keys="Follow.followed_id",
        back_populates="followed",
        cascade="all, delete-orphan",
    )
    notifications_received = db.relationship(
        "Notification",
        foreign_keys="Notification.recipient_id",
        back_populates="recipient",
        cascade="all, delete-orphan",
        order_by="desc(Notification.created_at)",
    )

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    @property
    def initials(self) -> str:
        parts = [p for p in self.full_name.strip().split() if p]
        if not parts:
            return self.username[:2].upper()
        if len(parts) == 1:
            return parts[0][:2].upper()
        return (parts[0][0] + parts[-1][0]).upper()

    @property
    def followers_count(self) -> int:
        return Follow.query.filter_by(followed_id=self.id).count()

    @property
    def following_count(self) -> int:
        return Follow.query.filter_by(follower_id=self.id).count()

    @property
    def unread_notifications_count(self) -> int:
        return Notification.query.filter_by(recipient_id=self.id, is_read=False).count()

    def is_following(self, other_user) -> bool:
        if not other_user or other_user.id == self.id:
            return False
        return (
            Follow.query.filter_by(
                follower_id=self.id, followed_id=other_user.id
            ).first()
            is not None
        )

    def __repr__(self) -> str:
        return f"<User @{self.username}>"


class Post(db.Model):
    """Microblog post (max 280 characters, optional image)."""

    __tablename__ = "posts"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    content = db.Column(db.String(280), nullable=False)
    category = db.Column(db.String(40), default="Thoughts", nullable=False, index=True)
    image_filename = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    # Relationships
    author = db.relationship("User", back_populates="posts")
    likes = db.relationship(
        "Like", back_populates="post", cascade="all, delete-orphan"
    )
    comments = db.relationship(
        "Comment",
        back_populates="post",
        cascade="all, delete-orphan",
        order_by="asc(Comment.created_at)",
    )
    bookmarks = db.relationship(
        "Bookmark", back_populates="post", cascade="all, delete-orphan"
    )
    reposts = db.relationship(
        "Repost", back_populates="post", cascade="all, delete-orphan"
    )
    notifications = db.relationship(
        "Notification", back_populates="post", cascade="all, delete-orphan"
    )

    @property
    def likes_count(self) -> int:
        return len(self.likes)

    @property
    def comments_count(self) -> int:
        return len(self.comments)

    @property
    def reposts_count(self) -> int:
        return len(self.reposts)

    def is_liked_by(self, user) -> bool:
        if not user or not getattr(user, "is_authenticated", False):
            return False
        return any(like.user_id == user.id for like in self.likes)

    def is_bookmarked_by(self, user) -> bool:
        if not user or not getattr(user, "is_authenticated", False):
            return False
        return any(bm.user_id == user.id for bm in self.bookmarks)

    def is_reposted_by(self, user) -> bool:
        if not user or not getattr(user, "is_authenticated", False):
            return False
        return any(rp.user_id == user.id for rp in self.reposts)

    def __repr__(self) -> str:
        return f"<Post {self.id} by User {self.user_id}>"


class Like(db.Model):
    """User like on a post (unique per user-post pair)."""

    __tablename__ = "likes"
    __table_args__ = (
        db.UniqueConstraint("user_id", "post_id", name="uq_like_user_post"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    post_id = db.Column(
        db.Integer, db.ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    user = db.relationship("User", back_populates="likes")
    post = db.relationship("Post", back_populates="likes")


class Comment(db.Model):
    """User comment on a post."""

    __tablename__ = "comments"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    post_id = db.Column(
        db.Integer, db.ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    content = db.Column(db.String(280), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    author = db.relationship("User", back_populates="comments")
    post = db.relationship("Post", back_populates="comments")


class Follow(db.Model):
    """Directed follower relationship between users."""

    __tablename__ = "follows"
    __table_args__ = (
        db.UniqueConstraint("follower_id", "followed_id", name="uq_follow_pair"),
        db.CheckConstraint("follower_id != followed_id", name="ck_no_self_follow"),
    )

    id = db.Column(db.Integer, primary_key=True)
    follower_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    followed_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    follower = db.relationship(
        "User", foreign_keys=[follower_id], back_populates="following_links"
    )
    followed = db.relationship(
        "User", foreign_keys=[followed_id], back_populates="follower_links"
    )


class Bookmark(db.Model):
    """Saved post bookmark for a user."""

    __tablename__ = "bookmarks"
    __table_args__ = (
        db.UniqueConstraint("user_id", "post_id", name="uq_bookmark_user_post"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    post_id = db.Column(
        db.Integer, db.ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    user = db.relationship("User", back_populates="bookmarks")
    post = db.relationship("Post", back_populates="bookmarks")


class Notification(db.Model):
    """User activity notification (like, comment, follow)."""

    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    recipient_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    actor_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    post_id = db.Column(
        db.Integer, db.ForeignKey("posts.id", ondelete="CASCADE"), nullable=True, index=True
    )
    notif_type = db.Column(db.String(20), nullable=False, index=True)  # like, comment, follow
    message = db.Column(db.String(255), nullable=False)
    is_read = db.Column(db.Boolean, default=False, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)

    recipient = db.relationship(
        "User", foreign_keys=[recipient_id], back_populates="notifications_received"
    )
    actor = db.relationship("User", foreign_keys=[actor_id])
    post = db.relationship("Post", back_populates="notifications")


class Repost(db.Model):
    """User repost / echo on a post (unique per user-post pair)."""

    __tablename__ = "reposts"
    __table_args__ = (
        db.UniqueConstraint("user_id", "post_id", name="uq_repost_user_post"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    post_id = db.Column(
        db.Integer, db.ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    user = db.relationship("User", back_populates="reposts")
    post = db.relationship("Post", back_populates="reposts")


class Message(db.Model):
    """Direct message between two users."""

    __tablename__ = "messages"

    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    recipient_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    body = db.Column(db.String(500), nullable=False)
    is_read = db.Column(db.Boolean, default=False, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)

    sender = db.relationship("User", foreign_keys=[sender_id])
    recipient = db.relationship("User", foreign_keys=[recipient_id])
