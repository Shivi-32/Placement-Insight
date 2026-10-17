import oracledb
from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from app.errors import oracle_user_message
from app.services.application_service import get_application_rounds, list_applications, make_offer, record_result, respond_to_offer

bp = Blueprint("applications", __name__, url_prefix="/applications")


def student_filter():
    return (request.values.get("student_id") or "").strip().upper() or None


@bp.get("")
def index():
    student_id = student_filter()
    try:
        apps = list_applications(student_id)
        rounds = {a["application_id"]: get_application_rounds(a["application_id"]) for a in apps}
        return render_template("applications/list.html", applications=apps, rounds=rounds, student_id=student_id or "")
    except Exception:
        current_app.logger.exception("Unable to load applications")
        flash("Applications could not be loaded.", "error")
        return render_template("applications/list.html", applications=[], rounds={}, student_id=student_id or ""), 503


@bp.post("/<int:application_id>/results")
def submit_result(application_id):
    student_id = student_filter()
    try:
        round_text = (request.form.get("round_id") or "").strip()
        result = (request.form.get("result") or "").strip()
        if not round_text.isdecimal():
            raise ValueError("Choose a valid recruitment round.")
        record_result(application_id, int(round_text), result)
        flash("Recruitment result recorded.", "success")
    except (oracledb.DatabaseError, PermissionError, ValueError, RuntimeError) as exc:
        flash(oracle_user_message(exc), "error")
    return redirect(url_for("applications.index", student_id=student_id or ""))


@bp.post("/<int:application_id>/offers")
def submit_offer(application_id):
    student_id = student_filter()
    try:
        salary_text = (request.form.get("salary_lpa") or "").strip()
        if not salary_text:
            raise ValueError("Enter an offer salary in LPA.")
        offer_id = make_offer(application_id, float(salary_text))
        flash(f"Offer created (ID {offer_id}).", "success")
    except (oracledb.DatabaseError, PermissionError, ValueError, RuntimeError) as exc:
        flash(oracle_user_message(exc), "error")
    return redirect(url_for("applications.index", student_id=student_id or ""))


@bp.post("/offers/<int:offer_id>/respond")
def respond(offer_id):
    student_id = student_filter()
    try:
        respond_to_offer(offer_id, (request.form.get("decision") or "").strip())
        flash("Offer response recorded.", "success")
    except (oracledb.DatabaseError, PermissionError, ValueError, RuntimeError) as exc:
        flash(oracle_user_message(exc), "error")
    return redirect(url_for("applications.index", student_id=student_id or ""))
