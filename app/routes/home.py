from flask import Blueprint, current_app, render_template
from app.services.dashboard_service import get_home_dashboard

bp = Blueprint("home", __name__)


@bp.get("/")
def index():
    try:
        return render_template("home.html", data=get_home_dashboard(), db_error=None)
    except Exception:
        current_app.logger.exception("Unable to load home dashboard")
        return render_template("home.html", data=None, db_error="The dashboard could not be loaded. Check /health/db and the local application log."), 503
