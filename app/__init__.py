"""Application factory."""

import os

from flask import Flask

from .config import Config
from .extensions import csrf, db, login_manager, migrate


def create_app(config_class: type = Config) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Import models để Alembic autogenerate nhìn thấy metadata
    from . import models

    @login_manager.user_loader
    def load_user(user_id: str):
        try:
            return db.session.get(models.User, int(user_id))
        except (TypeError, ValueError):
            return None

    from .api import bp as api_bp
    from .auth import bp as auth_bp
    from .budgets import bp as budgets_bp
    from .categories import bp as categories_bp
    from .cli import register_cli
    from .main import bp as main_bp
    from .recurring import bp as recurring_bp
    from .reports import bp as reports_bp
    from .transactions import bp as transactions_bp
    from .utils import vnd

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(categories_bp)
    app.register_blueprint(transactions_bp)
    app.register_blueprint(budgets_bp)
    app.register_blueprint(recurring_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(api_bp)

    app.add_template_filter(vnd, "vnd")
    register_cli(app)

    @app.after_request
    def prevent_authenticated_caching(response):
        """Không cho trình duyệt cache trang HTML: logout xong Back không lộ dữ liệu."""
        if response.mimetype == "text/html":
            response.headers["Cache-Control"] = (
                "no-store, no-cache, must-revalidate, max-age=0"
            )
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
        return response

    return app
