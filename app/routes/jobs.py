import oracledb

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user

from app.authz import roles_required
from app.errors import oracle_user_message
from app.services.application_service import create_application
from app.services.job_service import get_job, get_job_skills, list_jobs
from app.services.student_service import list_students

bp = Blueprint("jobs", __name__, url_prefix="/jobs")


def selected_student():
    """Use the authenticated student's ID; permit filters for officers."""
    if current_user.is_authenticated:
        if current_user.role == "STUDENT":
            return current_user.student_id

    # Preserve the existing isolated route tests.
    if current_app.config.get("LOGIN_DISABLED", False):
        return (
            request.values.get("student_id") or "S001"
        ).strip().upper()

    return (request.values.get("student_id") or "S001").strip().upper()


@bp.get("")
@roles_required("STUDENT", "PLACEMENT_OFFICER")
def index():
    student_id = selected_student()

    try:
        # Students must not receive the complete student directory.
        if (
            current_user.is_authenticated
            and current_user.role == "STUDENT"
        ):
            students = []
        else:
            students = list_students()

        valid_ids = {s["student_id"] for s in students}

        if valid_ids and student_id not in valid_ids:
            student_id = (
                "S001" if "S001" in valid_ids else sorted(valid_ids)[0]
            )
            flash(
                "Unknown student selected; showing an available profile instead.",
                "warning",
            )

        return render_template(
            "jobs/list.html",
            jobs=list_jobs(student_id),
            students=students,
            student_id=student_id,
        )

    except Exception:
        current_app.logger.exception("Unable to load jobs")
        flash(
            "Jobs could not be loaded. Check database connectivity.",
            "error",
        )
        return render_template(
            "jobs/list.html",
            jobs=[],
            students=[],
            student_id=student_id,
        ), 503


@bp.get("/<job_id>")
@roles_required("STUDENT", "PLACEMENT_OFFICER")
def detail(job_id):
    student_id = selected_student()

    try:
        job = get_job(job_id.upper(), student_id)

        if job is None:
            return render_template("errors/404.html"), 404

        students = (
            []
            if (
                current_user.is_authenticated
                and current_user.role == "STUDENT"
            )
            else list_students()
        )

        return render_template(
            "jobs/detail.html",
            job=job,
            skills=get_job_skills(job_id.upper(), student_id),
            students=students,
            student_id=student_id,
        )

    except Exception:
        current_app.logger.exception("Unable to load job details")
        flash("Job details could not be loaded.", "error")
        return redirect(
            url_for("jobs.index", student_id=student_id)
        )


@bp.post("/<job_id>/apply")
@roles_required("STUDENT")
def apply(job_id):
    student_id = selected_student()

    try:
        application_id = create_application(
            student_id,
            job_id.upper(),
        )
        flash(
            f"Application submitted (ID {application_id}).",
            "success",
        )
        return redirect(
            url_for("applications.index", student_id=student_id)
        )

    except (
        oracledb.DatabaseError,
        PermissionError,
        ValueError,
        RuntimeError,
    ) as exc:
        flash(oracle_user_message(exc), "error")
        return redirect(
            url_for(
                "jobs.detail",
                job_id=job_id.upper(),
                student_id=student_id,
            )
        )