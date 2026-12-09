"""Shared authentication logic with dedicated student and officer portals."""
from urllib.parse import urlsplit

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_login import current_user, login_user, logout_user
from werkzeug.security import check_password_hash

from app.authentication import get_account_for_login

# Keep the existing auth.login and auth.logout endpoint names so existing
# templates, protected-route redirects, and tests remain compatible.
bp = Blueprint("auth", __name__)


def _default_destination() -> str:
    if current_user.role == "STUDENT":
        return url_for("jobs.index")
    return url_for("home.index")


def _safe_local_destination(candidate: str | None) -> str | None:
    """Reject external and protocol-relative redirects."""
    if not candidate:
        return None

    parsed = urlsplit(candidate)
    if (
        parsed.scheme
        or parsed.netloc
        or not candidate.startswith("/")
        or candidate.startswith("//")
        or "\\" in candidate
    ):
        return None
    return candidate


def _login_page(expected_role: str | None, status: int = 200):
    if expected_role == "STUDENT":
        title = "Student Login"
        subtitle = "Sign in to explore jobs, understand your fit, and track your applications."
    elif expected_role == "PLACEMENT_OFFICER":
        title = "Placement Officer Login"
        subtitle = "Sign in to manage student applications, recruitment progress, and placement analytics."
    else:
        title = "Sign in"
        subtitle = "Sign in to access your Placement Insight workspace."

    return render_template(
        "auth/login.html",
        expected_role=expected_role,
        login_title=title,
        login_subtitle=subtitle,
    ), status


def _handle_login(expected_role: str | None = None):
    if current_user.is_authenticated:
        return redirect(_default_destination())

    if request.method == "POST":
        username = (request.form.get("username") or "").strip().lower()
        password = request.form.get("password") or ""

        if not username or not password:
            flash("Enter your username and password.", "error")
            return _login_page(expected_role, 400)

        try:
            user = get_account_for_login(username)
        except Exception:
            current_app.logger.exception("Authentication lookup failed")
            flash("Login is temporarily unavailable. Please try again.", "error")
            return _login_page(expected_role, 503)

        password_valid = user is not None and check_password_hash(
            user.password_hash or "",
            password,
        )
        role_valid = (
            expected_role is None
            or (user is not None and user.role == expected_role)
        )

        # Use the same response for invalid credentials and wrong-portal role
        # attempts. Do not create a session unless both checks pass.
        if not password_valid or not role_valid:
            flash("Invalid username or password for this portal.", "error")
            return _login_page(expected_role, 401)

        # Start a fresh session after successful authentication.
        session.clear()
        login_user(user, fresh=True)

        next_url = _safe_local_destination(
            request.form.get("next") or request.args.get("next")
        )
        flash("You have signed in successfully.", "success")
        return redirect(next_url or _default_destination())

    return _login_page(expected_role)


@bp.route("/auth/login", methods=["GET", "POST"])
def login():
    """Legacy shared login route retained for compatibility."""
    return _handle_login()


@bp.route("/student/login", methods=["GET", "POST"])
def student_login():
    """Student portal: authenticate student accounts only."""
    return _handle_login("STUDENT")


@bp.route("/officer/login", methods=["GET", "POST"])
def officer_login():
    """Placement-officer portal: authenticate officer accounts only."""
    return _handle_login("PLACEMENT_OFFICER")


@bp.post("/auth/logout")
def logout():
    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))

    logout_user()
    flash("You have signed out.", "success")
    return redirect(url_for("auth.login"))
