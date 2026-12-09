"""Landing page and authenticated home dashboard routes."""
from flask import Blueprint, current_app, redirect, render_template, url_for
from flask_login import current_user

from app.services.dashboard_service import get_home_dashboard

bp = Blueprint("home", __name__)


@bp.get("/")
def index():
    """Show portal choices to visitors and route authenticated users appropriately."""
    if not current_user.is_authenticated:
        # Keep isolated legacy route tests independent of authentication.
        # In normal application use, anonymous visitors see the public landing page.
        if not current_app.config.get("LOGIN_DISABLED", False):
            return render_template("landing.html")
    elif (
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
