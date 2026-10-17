"""Lazy Oracle connection helpers for Flask requests."""
from __future__ import annotations

from typing import Any, Mapping

import oracledb
from flask import current_app, g


def get_db() -> oracledb.Connection:
    if "oracle_connection" not in g:
        cfg = current_app.config["SETTINGS"]
        dsn = oracledb.makedsn(cfg.oracle_host, cfg.oracle_port, service_name=cfg.oracle_service)
        g.oracle_connection = oracledb.connect(
            user=cfg.oracle_user,
            password=cfg.oracle_password,
            dsn=dsn,
        )
    return g.oracle_connection


def close_db(exception: BaseException | None = None) -> None:
    connection = g.pop("oracle_connection", None)
    if connection is None:
        return
    try:
        # Services explicitly commit successful writes. Never leave an implicit
        # transaction open when a request finishes.
        connection.rollback()
    except Exception:
        current_app.logger.debug("Rollback on connection teardown failed", exc_info=True)
    try:
        connection.close()
    except Exception:
        current_app.logger.debug("Oracle connection close failed", exc_info=True)


def query_all(sql: str, params: Mapping[str, Any] | None = None) -> list[dict[str, Any]]:
    with get_db().cursor() as cur:
        cur.execute(sql, dict(params or {}))
        if cur.description is None:
            return []
        keys = [col[0].lower() for col in cur.description]
        return [dict(zip(keys, row)) for row in cur.fetchall()]


def query_one(sql: str, params: Mapping[str, Any] | None = None) -> dict[str, Any] | None:
    rows = query_all(sql, params)
    return rows[0] if rows else None


def ensure_writes_enabled() -> None:
    if not current_app.config["WRITES_ENABLED"]:
        raise PermissionError("Writes are disabled for this database profile.")
