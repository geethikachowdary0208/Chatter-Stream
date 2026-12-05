import os
from datetime import datetime
from flask import Flask, render_template
from flask_login import LoginManager, current_user
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import event
from sqlalchemy.engine import Engine

from config import Config
from app.models import User, db
from app.utils import POST_CATEGORIES, time_ago

login_manager = LoginManager()
csrf = CSRFProtect()

login_manager.login_view = "auth.login"
login_manager.login_message = "Please sign in to access that page."
login_manager.login_message_category = "info"


@login_manager.user_loader
def load_user(user_id: str):
    return db.session.get(User, int(user_id))


@event.listens_for(Engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    """Ensure SQLite enforces foreign key constraints."""
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    except Exception:
        pass
    finally:
        cursor.close()


def create_app(config_class=Config) -> Flask:
    """Application factory for Chatter Stream."""
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Register Jinja helpers
    app.jinja_env.filters["time_ago"] = time_ago

    @app.context_processor
    def inject_globals():
        from app.models import Message

        unread = 0
        unread_messages = 0
        if current_user.is_authenticated:
            unread = current_user.unread_notifications_count
            unread_messages = Message.query.filter_by(
                recipient_id=current_user.id, is_read=False
            ).count()

        css_path = os.path.join(app.root_path, "static", "css", "style.css")
        try:
            asset_version = int(os.path.getmtime(css_path))
        except OSError:
            asset_version = 3

        return {
            "unread_notifications_count": unread,
            "unread_messages_count": unread_messages,
            "current_year": datetime.now().year,
            "post_categories": POST_CATEGORIES,
            "asset_version": asset_version,
        }

    # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.main import main_bp
    from app.routes.posts import posts_bp
    from app.routes.users import users_bp
    from app.routes.notifications import notifications_bp
    from app.routes.messages import messages_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(posts_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(messages_bp)

    # Safe database table creation (never drops existing user data)
    with app.app_context():
        db.create_all()

    # Error handlers
    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(413)
    def request_entity_too_large(error):
        return render_template("errors/413.html"), 413

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    return app
