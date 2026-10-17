"""Application factory for the Placement Insight academic prototype."""
from __future__ import annotations

import logging
import os
from pathlib import Path

from dotenv import dotenv_values
from flask import Flask
from flask_wtf.csrf import CSRFProtect

from app.config import Settings
from app.db import close_db
from app.errors import register_error_handlers

csrf = CSRFProtect()


def create_app(test_config: dict | None = None) -> Flask:
    base_dir = Path(__file__).resolve().parents[1]

    # Preserve the process environment without modifying it.
    process_env = os.environ.copy()

    # Read .env separately instead of loading its values into os.environ.
    # This prevents a DEMO approval token in .env from being treated as
    # an explicitly supplied process-environment approval token.
    dotenv_config = {
        key: value
        for key, value in dotenv_values(base_dir / ".env").items()
        if value is not None
    }

    # Actual process environment variables take precedence over .env values.
    config_env = {
        **dotenv_config,
        **process_env,
    }

    settings = Settings.from_env(
        config_env,
        process_env=process_env,
    )

    app = Flask(__name__)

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

    app.logger.setLevel(getattr(logging, settings.log_level))

    # Initialize CSRF protection and database connection cleanup.
    csrf.init_app(app)
    app.teardown_appcontext(close_db)

    register_error_handlers(app)

    # Import blueprints after the Flask application is created.
    from app.routes.applications import bp as applications_bp
    from app.routes.health import bp as health_bp
    from app.routes.home import bp as home_bp
    from app.routes.jobs import bp as jobs_bp
    from app.routes.placement import bp as placement_bp
    from app.routes.students import bp as students_bp

    # Register application routes.
    app.register_blueprint(home_bp)
    app.register_blueprint(health_bp)
    app.register_blueprint(jobs_bp)
    app.register_blueprint(students_bp)
    app.register_blueprint(applications_bp)
    app.register_blueprint(placement_bp)

    # Make database profile information available to templates.
    @app.context_processor
    def template_settings():
        return {
            "database_banner": settings.banner,
            "database_profile": settings.profile,
            "writes_enabled": settings.writes_enabled,
        }

    return app