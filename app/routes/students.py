from flask import Blueprint, current_app, flash, render_template
from app.services.job_service import list_jobs
from app.services.student_service import get_student, get_student_certifications, get_student_projects, get_student_skills, list_students

bp = Blueprint("students", __name__, url_prefix="/students")


@bp.get("")
def index():
    try:
        return render_template("students/list.html", students=list_students())
    except Exception:
        current_app.logger.exception("Unable to load students")
        flash("Student list could not be loaded.", "error")
        return render_template("students/list.html", students=[]), 503


@bp.get("/<student_id>")
def dashboard(student_id):
    student_id = student_id.upper()
    try:
        student = get_student(student_id)
        if student is None:
            return render_template("errors/404.html"), 404
        return render_template("students/dashboard.html", student=student,
            skills=get_student_skills(student_id), projects=get_student_projects(student_id),
            certifications=get_student_certifications(student_id), jobs=list_jobs(student_id))
    except Exception:
        current_app.logger.exception("Unable to load student dashboard")
        flash("Student dashboard could not be loaded.", "error")
        return render_template("students/dashboard.html", student=None, skills=[], projects=[], certifications=[], jobs=[]), 503
