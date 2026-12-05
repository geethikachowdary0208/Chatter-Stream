import io
from PIL import Image

from app.models import Bookmark, Comment, Follow, Like, Notification, Post, User, db
from seed import seed_demo_data


def _make_test_image_bytes(fmt="PNG") -> io.BytesIO:
    buf = io.BytesIO()
    img = Image.new("RGB", (24, 24), color=(198, 75, 53))
    img.save(buf, format=fmt)
    buf.seek(0)
    return buf


def _register_user(client, full_name, username, email, password="Password123!"):
    return client.post(
        "/register",
        data={
            "full_name": full_name,
            "username": username,
            "email": email,
            "password": password,
            "confirm_password": password,
        },
        follow_redirects=True,
    )


def _login_user(client, identifier, password="Password123!"):
    return client.post(
        "/login",
        data={"identifier": identifier, "password": password},
        follow_redirects=True,
    )


def test_public_pages_load(client):
    assert client.get("/").status_code == 200
    assert client.get("/about").status_code == 200
    assert client.get("/explore").status_code == 200
    assert client.get("/login").status_code == 200
    assert client.get("/register").status_code == 200


def test_protected_routes_require_login(client):
    for path in ["/feed", "/bookmarks", "/notifications", "/settings", "/profile/edit"]:
        resp = client.get(path, follow_redirects=False)
        assert resp.status_code == 302
        assert "/login" in resp.headers["Location"]

    assert client.post("/posts/create", data={"content": "Hi"}).status_code == 302


def test_registration_password_hashing_and_duplicate_prevention(app, client):
    resp = _register_user(client, "Alice Writer", "alicew", "alice@example.com")
    assert resp.status_code == 200
    assert b"Your Feed" in resp.data

    with app.app_context():
        user = User.query.filter_by(username="alicew").first()
        assert user is not None
        assert user.password_hash != "Password123!"
        assert user.check_password("Password123!")

    # Log out then try duplicate username / email
    client.post("/logout", follow_redirects=True)

    dup_user = _register_user(client, "Alice Two", "ALICEW", "alice2@example.com")
    assert b"already taken" in dup_user.data

    dup_email = _register_user(client, "Alice Three", "alice3", "ALICE@example.com")
    assert b"already exists" in dup_email.data


def test_login_with_username_or_email_and_logout(client):
    _register_user(client, "Bob Reader", "bobr", "bob@example.com")
    client.post("/logout", follow_redirects=True)

    # Login by username
    resp1 = _login_user(client, "bobr")
    assert b"Your Feed" in resp1.data
    client.post("/logout", follow_redirects=True)

    # Login by email
    resp2 = _login_user(client, "bob@example.com")
    assert b"Your Feed" in resp2.data

    # Invalid password
    client.post("/logout", follow_redirects=True)
    resp3 = _login_user(client, "bobr", "WrongPass!")
    assert b"Invalid username/email or password" in resp3.data


def test_post_crud_image_upload_and_authorization(app, client):
    _register_user(client, "Carla Author", "carla", "carla@example.com")

    # Over 280 chars rejected
    too_long = "a" * 281
    resp_long = client.post(
        "/posts/create", data={"content": too_long, "category": "Thoughts"}, follow_redirects=True
    )
    assert b"cannot exceed 280 characters" in resp_long.data

    # Spoofed invalid image rejected
    bad_img = (io.BytesIO(b"not an image at all"), "fake.png")
    resp_bad = client.post(
        "/posts/create",
        data={"content": "Valid text", "category": "Design", "image": bad_img},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert b"not a valid image" in resp_bad.data

    # Valid post with real PNG
    valid_img = (_make_test_image_bytes(), "photo.png")
    resp_ok = client.post(
        "/posts/create",
        data={"content": "Hello Chatter Stream! #design", "category": "Design", "image": valid_img},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp_ok.status_code == 200
    assert b"Hello Chatter Stream! #design" in resp_ok.data

    with app.app_context():
        post = Post.query.first()
        assert post is not None
        assert post.image_filename is not None
        post_id = post.id

    # Edit own post
    resp_edit = client.post(
        f"/posts/{post_id}/edit",
        data={"content": "Edited thought!", "category": "Books"},
        follow_redirects=True,
    )
    assert b"Edited thought!" in resp_edit.data

    # Another user cannot edit or delete Carla's post
    client.post("/logout", follow_redirects=True)
    _register_user(client, "Dave Intruder", "dave", "dave@example.com")
    assert client.post(f"/posts/{post_id}/edit", data={"content": "Hacked"}).status_code == 403
    assert client.post(f"/posts/{post_id}/delete").status_code == 403

    # Owner can delete
    client.post("/logout", follow_redirects=True)
    _login_user(client, "carla")
    resp_del = client.post(f"/posts/{post_id}/delete", follow_redirects=True)
    assert resp_del.status_code == 200
    with app.app_context():
        assert db.session.get(Post, post_id) is None


def test_likes_comments_bookmarks_follows_and_notifications(app, client):
    _register_user(client, "Author One", "author1", "a1@example.com")
    client.post("/posts/create", data={"content": "First post on stream", "category": "Thoughts"})
    with app.app_context():
        post = Post.query.first()
        post_id = post.id
    client.post("/logout", follow_redirects=True)

    _register_user(client, "Reader Two", "reader2", "r2@example.com")

    # Follow & unfollow + self-follow check
    self_follow = client.post("/u/reader2/follow", headers={"X-Requested-With": "XMLHttpRequest"})
    assert self_follow.status_code == 400

    follow_resp = client.post("/u/author1/follow", headers={"X-Requested-With": "XMLHttpRequest"})
    assert follow_resp.status_code == 200
    assert follow_resp.get_json()["following"] is True

    # Following feed includes author1's post
    following_feed = client.get("/feed?tab=following")
    assert b"First post on stream" in following_feed.data

    # Like & unlike (no duplicates)
    like_resp = client.post(f"/posts/{post_id}/like", headers={"X-Requested-With": "XMLHttpRequest"})
    assert like_resp.get_json()["liked"] is True
    assert like_resp.get_json()["likes_count"] == 1

    unlike_resp = client.post(f"/posts/{post_id}/like", headers={"X-Requested-With": "XMLHttpRequest"})
    assert unlike_resp.get_json()["liked"] is False
    assert unlike_resp.get_json()["likes_count"] == 0

    # Re-like for notification check
    client.post(f"/posts/{post_id}/like", headers={"X-Requested-With": "XMLHttpRequest"})

    # Bookmark & view on /bookmarks
    bm_resp = client.post(f"/posts/{post_id}/bookmark", headers={"X-Requested-With": "XMLHttpRequest"})
    assert bm_resp.get_json()["bookmarked"] is True
    bm_page = client.get("/bookmarks")
    assert b"First post on stream" in bm_page.data

    # Comment create & delete
    c_resp = client.post(
        f"/posts/{post_id}/comments",
        data={"content": "Great perspective!"},
        headers={"X-Requested-With": "XMLHttpRequest"},
    )
    assert c_resp.status_code == 201
    comment_id = c_resp.get_json()["id"]

    # Check author1 received notifications (1 follow, 1 like, 1 comment -> no duplicate like notif)
    client.post("/logout", follow_redirects=True)
    _login_user(client, "author1")
    notif_page = client.get("/notifications")
    assert b"Reader Two" in notif_page.data

    with app.app_context():
        author1 = User.query.filter_by(username="author1").first()
        notifs = Notification.query.filter_by(recipient_id=author1.id).all()
        assert len(notifs) == 3
        assert author1.unread_notifications_count == 3

        # Author1 cannot delete Reader Two's comment
    assert client.post(f"/comments/{comment_id}/delete").status_code == 403

    # Mark all notifications as read
    read_all = client.post("/notifications/read-all", headers={"X-Requested-With": "XMLHttpRequest"})
    assert read_all.get_json()["unread_count"] == 0

    # Reader Two can delete own comment
    client.post("/logout", follow_redirects=True)
    _login_user(client, "reader2")
    del_c = client.post(f"/comments/{comment_id}/delete", headers={"X-Requested-With": "XMLHttpRequest"})
    assert del_c.get_json()["deleted"] is True


def test_profile_edit_and_search(app, client):
    _register_user(client, "Elena Test", "elenat", "elenat@example.com")
    avatar = (_make_test_image_bytes(), "avatar.png")
    resp = client.post(
        "/profile/edit",
        data={"full_name": "Elena Updated", "bio": "Editorial writer bio", "avatar": avatar},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert b"Elena Updated" in resp.data
    assert b"Editorial writer bio" in resp.data

    client.post("/posts/create", data={"content": "Unique searchable pinecone phrase", "category": "Culture"})

    # Search by content
    s1 = client.get("/explore?q=pinecone")
    assert b"Unique searchable pinecone phrase" in s1.data

    # Search by username
    s2 = client.get("/explore?q=elenat")
    assert b"Elena Updated" in s2.data

    # Category filter
    s3 = client.get("/explore?category=Culture")
    assert b"Unique searchable pinecone phrase" in s3.data


def test_seed_demo_data_is_idempotent(app):
    with app.app_context():
        first = seed_demo_data()
        second = seed_demo_data()
        assert first["total_users"] == 5
        assert first["total_posts"] == 10
        assert second["created_users"] == 0
        assert second["created_posts"] == 0
        assert second["total_users"] == 5
        assert second["total_posts"] == 10


def test_settings_profile_page_and_single_notification_read(app, client):
    _register_user(client, "Maya Test", "maya", "maya@example.com")
    assert client.get("/settings").status_code == 200
    assert client.get("/u/maya").status_code == 200

    res = client.post(
        "/settings",
        data={"full_name": "Maya Updated", "bio": "Updated from settings"},
        follow_redirects=True,
    )
    assert b"Maya Updated" in res.data

    client.post("/posts/create", data={"content": "Settings check post", "category": "Thoughts"})
    with app.app_context():
        post = Post.query.first()
        post_id = post.id
    assert client.get(f"/posts/{post_id}").status_code == 200

    client.post("/logout", follow_redirects=True)
    _register_user(client, "Leo Reader", "leo", "leo@example.com")
    client.post(f"/posts/{post_id}/like", headers={"X-Requested-With": "XMLHttpRequest"})

    client.post("/logout", follow_redirects=True)
    _login_user(client, "maya")
    with app.app_context():
        maya = User.query.filter_by(username="maya").first()
        notif = Notification.query.filter_by(recipient_id=maya.id).first()
        notif_id = notif.id

    r_single = client.post(
        f"/notifications/{notif_id}/read", headers={"X-Requested-With": "XMLHttpRequest"}
    )
    assert r_single.status_code == 200
    assert r_single.get_json()["is_read"] is True
    assert r_single.get_json()["unread_count"] == 0


def test_csrf_protection_enforced_in_default_config():
    from app import create_app
    from config import Config

    class CsrfTestConfig(Config):
        TESTING = True
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        WTF_CSRF_ENABLED = True

    csrf_app = create_app(CsrfTestConfig)
    csrf_client = csrf_app.test_client()
    resp = csrf_client.post("/login", data={"identifier": "x", "password": "y"})
    assert resp.status_code == 400


def test_repost_and_direct_messages(app, client):
    _register_user(client, "Nina Sender", "nina", "nina@example.com")
    client.post("/posts/create", data={"content": "Repostable idea", "category": "Design"})
    with app.app_context():
        post = Post.query.first()
        post_id = post.id

    client.post("/logout", follow_redirects=True)
    _register_user(client, "Omar Receiver", "omar", "omar@example.com")

    # Repost & un-repost
    rp1 = client.post(f"/posts/{post_id}/repost", headers={"X-Requested-With": "XMLHttpRequest"})
    assert rp1.status_code == 200
    assert rp1.get_json()["reposted"] is True
    assert rp1.get_json()["reposts_count"] == 1

    rp2 = client.post(f"/posts/{post_id}/repost", headers={"X-Requested-With": "XMLHttpRequest"})
    assert rp2.get_json()["reposted"] is False
    assert rp2.get_json()["reposts_count"] == 0

    # Send direct message to Nina
    msg_resp = client.post(
        "/messages/send",
        data={"recipient": "nina", "body": "Hello Nina, loved your post!"},
        follow_redirects=True,
    )
    assert msg_resp.status_code == 200
    assert b"Hello Nina, loved your post!" in msg_resp.data

    # Nina opens inbox and sees Omar's message
    client.post("/logout", follow_redirects=True)
    _login_user(client, "nina")
    inbox = client.get("/messages?user=omar")
    assert inbox.status_code == 200
    assert b"Hello Nina, loved your post!" in inbox.data

