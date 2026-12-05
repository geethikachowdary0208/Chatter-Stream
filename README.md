# Chatter Stream — Lightweight Microblogging Platform

> **A little space for every thought.**

Chatter Stream is a full-stack editorial microblogging platform built with Python, Flask, SQLite, SQLAlchemy, HTML5, CSS3, and Vanilla JavaScript. It combines clean social threads with warm editorial typography and responsive multi-column design.

---

## Features

- **Editorial Landing Page**: Hero showcase with floating post previews, trending conversations, philosophy highlights, platform features, community spotlight, testimonials, interactive FAQ, and footer.
- **Authentication & Security**: Registration with duplicate username/email prevention, login via username or email, Remember Me sessions, Werkzeug password hashing, CSRF protection on all forms and AJAX calls, and protected routes.
- **Three-Column Social Dashboard**:
  - **For You** and **Following** feed tabs.
  - Inline and modal post composer with **280-character live counter**, topic selector, image upload with live preview and remove button.
  - Edit & delete own posts (with confirmation modal and automatic image cleanup).
- **Social Interactions**:
  - Instant AJAX **Like / Unlike** with duplicate prevention.
  - Inline expandable **Comments / Replies** with live creation and deletion.
  - **Follow / Unfollow** creators (blocks self-follow and duplicates).
  - **Bookmarks** reading shelf to save and revisit posts.
  - **Share** button copying direct post permalinks to clipboard.
- **Explore & Search**: Real-time database search across usernames, full names, and post content, plus topic category filters.
- **Profiles & Settings**: Custom profile pages with cover banner, avatar upload, bio, follower/following counts, and edit-own-profile protection.
- **Notifications**: Automatic activity alerts for new followers, post likes, and comments with individual and bulk mark-as-read controls.
- **Responsive Design**: Adapts seamlessly across desktop (`1440px`), laptop (`1024px`), tablet (`768px`), and mobile (`430px` / `375px`) with a sticky mobile bottom navigation bar.

---

## Project Structure

```text
chatter-stream/
├── app/
│   ├── __init__.py          # App factory, extensions, error handlers
│   ├── models.py            # SQLAlchemy models (User, Post, Like, Comment, Follow, Bookmark, Notification)
│   ├── forms.py             # WTForms with validation
│   ├── utils.py             # Image verification, notifications, relative timestamps
│   ├── routes/
│   │   ├── auth.py          # Register, login, logout
│   │   ├── main.py          # Landing, feed, explore, bookmarks, settings, about
│   │   ├── posts.py         # Post CRUD, likes, bookmarks, comments
│   │   ├── users.py         # Profiles, edit profile, follow/unfollow
│   │   └── notifications.py # Activity alerts & read state
│   ├── templates/           # Jinja2 templates & macros
│   └── static/
│       ├── css/style.css    # Editorial design system & responsive rules
│       ├── js/app.js        # Interactive UI & AJAX handlers
│       └── uploads/         # User-uploaded images
├── instance/                # SQLite database directory
├── tests/                   # Pytest automated test suite
├── config.py                # Configuration classes
├── run.py                   # Application entry point
├── seed.py                  # Idempotent demo data seeder
├── requirements.txt
├── .env.example
└── README.md
```

---

## Setup & Installation

1. **Create and activate a virtual environment**

   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

2. **Install dependencies**

   ```powershell
   pip install -r requirements.txt
   ```

3. **Configure environment variables (optional for local dev)**

   Copy `.env.example` to `.env` and update `SECRET_KEY` for production use.

4. **Seed demo data (optional, idempotent)**

   ```powershell
   python seed.py
   ```

5. **Run the application**

   ```powershell
   python run.py
   ```

   Open `http://127.0.0.1:5000` in your browser.

---

## Demo Credentials

After running `python seed.py`, you can sign in with any of the seeded accounts:

| Full Name | Username | Email | Password |
| :--- | :--- | :--- | :--- |
| Elena Vance | `elenavance` | `elena@chatterstream.demo` | `Password123!` |
| Marcus Cole | `marcuscole` | `marcus@chatterstream.demo` | `Password123!` |
| Priya Nair | `priyanair` | `priya@chatterstream.demo` | `Password123!` |
| Julian Mercer | `julianmercer` | `julian@chatterstream.demo` | `Password123!` |
| Sora Takahashi | `soratakahashi` | `sora@chatterstream.demo` | `Password123!` |

---

## Running Automated Tests

```powershell
pytest -v
```
