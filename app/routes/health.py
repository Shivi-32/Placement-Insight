"""Application and database health endpoints."""

from flask import Blueprint, current_app, jsonify

from app.db import query_one

bp = Blueprint("health", __name__)


@bp.get("/health")
def health():
    """Return basic application health information."""
    return jsonify(
        status="ok",
        profile=current_app.config["DATABASE_PROFILE"],
        writes_enabled=current_app.config["WRITES_ENABLED"],
    )


@bp.get("/health/db")
def database_health():
    """Check Oracle connectivity without exposing database identity."""
    try:
        query_one("SELECT 1 AS HEALTH_CHECK FROM DUAL")
        return jsonify(status="ok")

    except Exception:
        current_app.logger.exception("Oracle health check failed")
        return jsonify(
            status="error",
            error="Oracle connection failed",
        ), 503