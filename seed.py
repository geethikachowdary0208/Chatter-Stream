"""
Idempotent demo data seeder for Chatter Stream.
Safe to run multiple times: never creates duplicates and never deletes existing users.
"""

from datetime import timedelta

from app import create_app
from app.models import (
    Bookmark,
    Comment,
    Follow,
    Like,
    Notification,
    Post,
    User,
    db,
    utcnow,
)
from app.utils import create_notification

DEMO_USERS = [
    {
        "full_name": "Elena Vance",
        "username": "elenavance",
        "email": "elena@chatterstream.demo",
        "password": "Password123!",
        "bio": "Editorial designer & typography nerd. Collecting quiet interfaces and morning coffee thoughts.",
        "accent_color": "#C64B35",
    },
    {
        "full_name": "Marcus Cole",
        "username": "marcuscole",
        "email": "marcus@chatterstream.demo",
        "password": "Password123!",
        "bio": "Independent writer exploring slow software, essays, and intentional living.",
        "accent_color": "#5A6B53",
    },
    {
        "full_name": "Priya Nair",
        "username": "priyanair",
        "email": "priya@chatterstream.demo",
        "password": "Password123!",
        "bio": "Product builder & weekend ceramicist. Thinking out loud about craft and technology.",
        "accent_color": "#4A5E7A",
    },
    {
        "full_name": "Julian Mercer",
        "username": "julianmercer",
        "email": "julian@chatterstream.demo",
        "password": "Password123!",
        "bio": "Bookworm, neighborhood cyclist, and chronic margin-note writer.",
        "accent_color": "#9B5B3E",
    },
    {
        "full_name": "Sora Takahashi",
        "username": "soratakahashi",
        "email": "sora@chatterstream.demo",
        "password": "Password123!",
        "bio": "Full-stack engineer fascinated by readable code, film photography, and city walks.",
        "accent_color": "#8B4D61",
    },
]

DEMO_POSTS = [
    (
        "elenavance",
        "Design",
        "Good interfaces feel like quiet rooms: warm light, generous margins, and space to breathe between ideas. #design #typography",
        24,
    ),
    (
        "marcuscole",
        "Books",
        "Currently annotating essays on slow software and intentional reading habits. What book changed how you think this year? #books #reading",
        20,
    ),
    (
        "priyanair",
        "Technology",
        "Small, focused tools built for real people almost always outlast bloated platforms chasing every trend. #technology #craft",
        16,
    ),
    (
        "julianmercer",
        "Culture",
        "A rainy Sunday afternoon, a fresh notebook, and zero notifications for three hours is underrated therapy. #culture #slowliving",
        13,
    ),
    (
        "soratakahashi",
        "Creative",
        "Shot a roll of 35mm film around the old bookshop district this morning. Analog patience teaches you to frame twice before clicking. #creative",
        10,
    ),
    (
        "elenavance",
        "Thoughts",
        "Warm cream backgrounds reduce eye strain far more than harsh pure white—especially for long afternoon reading sessions. #design",
        8,
    ),
    (
        "marcuscole",
        "Thoughts",
        "The 280-character limit forces clarity. If you can't state the core idea cleanly in two sentences, you probably haven't distilled it yet. #writing",
        6,
    ),
    (
        "priyanair",
        "Lifestyle",
        "Switched my morning scroll for ten minutes of sketching ideas on paper. Noticeably calmer start to the workday. #lifestyle",
        4,
    ),
    (
        "julianmercer",
        "Books",
        "Reminder: you don't have to finish every book you start. Life is short and the library is infinite. #books",
        2,
    ),
    (
        "soratakahashi",
        "Technology",
        "Nothing beats watching a freshly built web app pass every single integration test on the first clean run. #technology #python",
        1,
    ),
]


def seed_demo_data() -> dict[str, int]:
    """Insert demo users, posts, comments, likes, follows, bookmarks, notifications once."""
    now = utcnow()
    users_by_username: dict[str, User] = {}
    created_users = 0

    for item in DEMO_USERS:
        user = User.query.filter_by(username=item["username"]).first()
        if not user:
            user = User(
                full_name=item["full_name"],
                username=item["username"],
                email=item["email"],
                bio=item["bio"],
                accent_color=item["accent_color"],
            )
            user.set_password(item["password"])
            db.session.add(user)
            db.session.flush()
            created_users += 1
        users_by_username[item["username"]] = user

    posts_list: list[Post] = []
    created_posts = 0
    for username, category, content, hours_ago in DEMO_POSTS:
        author = users_by_username[username]
        existing_post = Post.query.filter_by(
            user_id=author.id, content=content
        ).first()
        if not existing_post:
            existing_post = Post(
                user_id=author.id,
                category=category,
                content=content,
                created_at=now - timedelta(hours=hours_ago),
            )
            db.session.add(existing_post)
            db.session.flush()
            created_posts += 1
        posts_list.append(existing_post)

    # Sample follows
    follow_pairs = [
        ("elenavance", "marcuscole"),
        ("elenavance", "priyanair"),
        ("marcuscole", "elenavance"),
        ("marcuscole", "julianmercer"),
        ("priyanair", "elenavance"),
        ("priyanair", "soratakahashi"),
        ("julianmercer", "marcuscole"),
        ("soratakahashi", "elenavance"),
        ("soratakahashi", "priyanair"),
    ]
    for follower_name, followed_name in follow_pairs:
        f_user = users_by_username[follower_name]
        t_user = users_by_username[followed_name]
        if not Follow.query.filter_by(
            follower_id=f_user.id, followed_id=t_user.id
        ).first():
            db.session.add(Follow(follower_id=f_user.id, followed_id=t_user.id))
            create_notification(
                recipient_id=t_user.id,
                actor_id=f_user.id,
                notif_type="follow",
            )

    # Sample likes
    like_pairs = [
        ("marcuscole", 0),
        ("priyanair", 0),
        ("soratakahashi", 0),
        ("elenavance", 1),
        ("julianmercer", 1),
        ("elenavance", 2),
        ("soratakahashi", 2),
        ("priyanair", 4),
        ("elenavance", 6),
        ("marcuscole", 9),
    ]
    for liker_name, post_idx in like_pairs:
        liker = users_by_username[liker_name]
        post = posts_list[post_idx]
        if not Like.query.filter_by(user_id=liker.id, post_id=post.id).first():
            db.session.add(Like(user_id=liker.id, post_id=post.id))
            create_notification(
                recipient_id=post.user_id,
                actor_id=liker.id,
                notif_type="like",
                post_id=post.id,
            )

    # Sample comments
    sample_comments = [
        ("marcuscole", 0, "Warm margins make such a huge difference for focus."),
        ("priyanair", 0, "Completely agree—calm spacing is an underrated feature."),
        ("julianmercer", 1, "Reading 'The Timeless Way of Building' right now and loving it."),
        ("elenavance", 2, "Craft over bloat every single time."),
        ("elenavance", 4, "Would love to see a couple of frames from that roll!"),
    ]
    for author_name, post_idx, text in sample_comments:
        commenter = users_by_username[author_name]
        post = posts_list[post_idx]
        if not Comment.query.filter_by(
            user_id=commenter.id, post_id=post.id, content=text
        ).first():
            db.session.add(
                Comment(user_id=commenter.id, post_id=post.id, content=text)
            )
            create_notification(
                recipient_id=post.user_id,
                actor_id=commenter.id,
                notif_type="comment",
                post_id=post.id,
            )

    # Sample bookmarks
    bookmark_pairs = [
        ("elenavance", 1),
        ("elenavance", 2),
        ("marcuscole", 0),
        ("priyanair", 6),
    ]
    for bm_user_name, post_idx in bookmark_pairs:
        bm_user = users_by_username[bm_user_name]
        post = posts_list[post_idx]
        if not Bookmark.query.filter_by(user_id=bm_user.id, post_id=post.id).first():
            db.session.add(Bookmark(user_id=bm_user.id, post_id=post.id))

    db.session.commit()
    return {
        "created_users": created_users,
        "created_posts": created_posts,
        "total_users": User.query.count(),
        "total_posts": Post.query.count(),
        "total_notifications": Notification.query.count(),
    }


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        summary = seed_demo_data()
        print("Chatter Stream demo seed complete:", summary)
