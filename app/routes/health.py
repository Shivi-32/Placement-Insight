from flask import Blueprint, current_app, jsonify
from app.db import query_one

bp = Blueprint("health", __name__)


@bp.get("/health")
def health():
    return jsonify(status="ok", profile=current_app.config["DATABASE_PROFILE"], writes_enabled=current_app.config["WRITES_ENABLED"])


@bp.get("/health/db")
def database_health():
    try:
        row = query_one("SELECT USER AS SESSION_USER, SYS_CONTEXT('USERENV','CON_NAME') AS CONTAINER_NAME FROM DUAL")
        return jsonify(status="ok", database=row)
    except Exception:
        current_app.logger.exception("Oracle health check failed")
        return jsonify(status="error", error="Oracle connection failed"), 503
