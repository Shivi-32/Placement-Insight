"""Safe error messages for routes and common Flask errors."""
from __future__ import annotations

import oracledb
from flask import Flask, current_app, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

ORACLE_MESSAGES = {
    20001: "The requested record was not found.",
    20002: "This student does not meet the job eligibility requirements.",
    20003: "An application for this student and job already exists.",
    20004: "This student already has an accepted offer.",
    20005: "Recruitment result must be SELECTED or REJECTED.",
    20006: "This application cannot receive a result in its current status.",
    20007: "Only selected applications can receive offers.",
    20008: "Offer salary must be a non-negative number.",
    20009: "An offer already exists for this application.",
    20010: "Offer decision must be ACCEPTED or REJECTED.",
    20011: "Only an OFFERED offer can receive a response.",
    20013: "The recruitment round belongs to a different job.",
    20014: "This student already has another accepted offer.",
    20015: "This job is not open for applications.",
    20016: "Earlier recruitment rounds must be passed first.",
    20017: "A result already exists for this recruitment round.",
    20018: "The application changed during offer creation. Please retry.",
}


def oracle_user_message(exc: BaseException) -> str:
    if isinstance(exc, PermissionError):
        return "Writes are disabled for this database profile."
    if isinstance(exc, ValueError):
        return str(exc)
    if isinstance(exc, oracledb.DatabaseError) and exc.args:
        code = getattr(exc.args[0], "code", None)
        if code is not None and int(code) in ORACLE_MESSAGES:
            return ORACLE_MESSAGES[int(code)]
    return "The operation could not be completed. Check the local application log."


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(404)
    def not_found(_error):
        if request.accept_mimetypes.best == "application/json":
            return jsonify(error="Not found"), 404
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(error):
        current_app.logger.error("Unhandled request error: %s", error, exc_info=True)
        if request.accept_mimetypes.best == "application/json":
            return jsonify(error="Internal server error"), 500
        return render_template("errors/500.html"), 500

    @app.errorhandler(Exception)
    def unexpected_error(error):
        if isinstance(error, HTTPException):
            return error
        current_app.logger.error("Unhandled exception: %s", error, exc_info=True)
        if request.accept_mimetypes.best == "application/json":
            return jsonify(error="Internal server error"), 500
        return render_template("errors/500.html"), 500
