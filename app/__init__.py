"""Application factory for the Placement Insight academic prototype."""
from __future__ import annotations

import logging
import os
from pathlib import Path

from dotenv import dotenv_values
from flask import Flask
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect

from app.authz import roles_required, require_student_scope
from app.authentication import get_user_by_id
from app.config import Settings
from app.db import close_db
from app.errors import register_error_handlers


# ---------------------------------------------------------
# Flask extensions
# ---------------------------------------------------------

csrf = CSRFProtect()

login_manager = LoginManager()
login_manager.session_protection = "strong"


# ---------------------------------------------------------
# Flask-Login user loader
# ---------------------------------------------------------

@login_manager.user_loader
def load_user(user_id: str):
    """Reload the authenticated user from the Oracle database."""
    try:
        return get_user_by_id(user_id)
    except Exception:
        # If the account cannot be loaded, do not restore the session.
        logging.getLogger(__name__).exception(
            "Unable to reload authenticated user."
        )
        return None


# ---------------------------------------------------------
# Application factory
# ---------------------------------------------------------

def create_app(test_config: dict | None = None) -> Flask:
    base_dir = Path(__file__).resolve().parents[1]

    # Preserve the original process environment.
    process_env = os.environ.copy()

    # Read .env without modifying the process environment.
    dotenv_config = {
        key: value
        for key, value in dotenv_values(base_dir / ".env").items()
        if value is not None
    }

    # Real process environment variables take precedence.
    config_env = {
        **dotenv_config,
        **process_env,
    }

    settings = Settings.from_env(
        config_env,
        process_env=process_env,
    )

    app = Flask(__name__)

    # -----------------------------------------------------
    # Application configuration
    # -----------------------------------------------------

    app.config.from_mapping(
        SECRET_KEY=settings.secret_key,
        SETTINGS=settings,
        DATABASE_PROFILE=settings.profile,
        DATABASE_BANNER=settings.banner,
        WRITES_ENABLED=settings.writes_enabled,
        MAX_CONTENT_LENGTH=1 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=False,  # Local HTTP development only.
    )

    if test_config:
        app.config.update(test_config)

    app.logger.setLevel(
        getattr(logging, settings.log_level)
    )

    # -----------------------------------------------------
    # Initialize extensions
    # -----------------------------------------------------

    csrf.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please sign in to continue."
    login_manager.login_message_category = "warning"
    login_manager.init_app(app)

    # Close Oracle connections after each application context.
    app.teardown_appcontext(close_db)

    # Register common error handlers.
    register_error_handlers(app)

    # -----------------------------------------------------
    # Import blueprints
    # -----------------------------------------------------

    from app.routes.auth import bp as auth_bp
    from app.routes.applications import bp as applications_bp
    from app.routes.health import bp as health_bp
    from app.routes.home import bp as home_bp
    from app.routes.jobs import bp as jobs_bp
    from app.routes.placement import bp as placement_bp
    from app.routes.students import bp as students_bp

    # -----------------------------------------------------
    # Register blueprints
    # -----------------------------------------------------

    app.register_blueprint(auth_bp)
    app.register_blueprint(home_bp)
    app.register_blueprint(health_bp)
    app.register_blueprint(jobs_bp)
    app.register_blueprint(students_bp)
    app.register_blueprint(applications_bp)
    app.register_blueprint(placement_bp)

    # -----------------------------------------------------
    # Template context
    # -----------------------------------------------------

    @app.context_processor
    def template_settings():
        return {
            "database_banner": settings.banner,
            "database_profile": settings.profile,
            "writes_enabled": settings.writes_enabled,
        }
    from app.commands import create_account_command
    app.cli.add_command(create_account_command)
    return app