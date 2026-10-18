"""Home dashboard routes."""

from flask import (
    Blueprint,
    current_app,
    redirect,
    render_template,
    url_for,
)
from flask_login import current_user

from app.authz import roles_required
from app.services.dashboard_service import get_home_dashboard

bp = Blueprint("home", __name__)


@bp.get("/")
@roles_required("STUDENT", "PLACEMENT_OFFICER")
def index():
    """Route users to the dashboard appropriate for their role."""

    # Keep existing isolated route tests independent of authentication.
    # Normal application requests must use the authenticated user's role.
    if (
        not current_app.config.get("LOGIN_DISABLED", False)
        and current_user.role == "STUDENT"
    ):
        return redirect(
            url_for(
                "students.dashboard",
                student_id=current_user.student_id,
            )
        )

    try:
        return render_template(
            "home.html",
            data=get_home_dashboard(),
            db_error=None,
        )

    except Exception:
        current_app.logger.exception("Unable to load home dashboard")

        return render_template(
            "home.html",
            data=None,
            db_error=(
                "The dashboard could not be loaded. "
                "Check database connectivity and the local application log."
            ),
        ), 503