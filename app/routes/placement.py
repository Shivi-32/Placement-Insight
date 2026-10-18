"""Placement analytics routes."""

from flask import Blueprint, current_app, flash, render_template

from app.authz import roles_required
from app.services.dashboard_service import get_placement_dashboard

bp = Blueprint("placement", __name__, url_prefix="/placement")


@bp.get("")
@roles_required("PLACEMENT_OFFICER")
def dashboard():
    """Display placement analytics to placement officers."""
    try:
        return render_template(
            "placement/dashboard.html",
            data=get_placement_dashboard(),
        )
    except Exception:
        current_app.logger.exception("Unable to load placement analytics")
        flash(
            "Placement analytics could not be loaded. "
            "Check database connectivity.",
            "error",
        )
        return render_template(
            "placement/dashboard.html",
            data=None,
        ), 503