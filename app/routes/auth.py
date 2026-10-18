"""Login and logout routes."""
from urllib.parse import urlsplit

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_user, logout_user
from werkzeug.security import check_password_hash

from app.authentication import get_account_for_login

bp = Blueprint("auth", __name__, url_prefix="/auth")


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


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(_default_destination())

    if request.method == "POST":
        username = (request.form.get("username") or "").strip().lower()
        password = request.form.get("password") or ""

        if not username or not password:
            flash("Enter your username and password.", "error")
            return render_template("auth/login.html"), 400

        try:
            user = get_account_for_login(username)
        except Exception:
            current_app.logger.exception("Authentication lookup failed")
            flash("Login is temporarily unavailable. Please try again.", "error")
            return render_template("auth/login.html"), 503

        if user is None or not check_password_hash(
            user.password_hash or "",
            password,
        ):
            flash("Invalid username or password.", "error")
            return render_template("auth/login.html"), 401

        # Start a fresh session after successful authentication.
        from flask import session
        session.clear()

        login_user(user, fresh=True)

        next_url = _safe_local_destination(
            request.form.get("next") or request.args.get("next")
        )

        flash("You have signed in successfully.", "success")
        return redirect(next_url or _default_destination())

    return render_template("auth/login.html")


@bp.post("/logout")
def logout():
    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))

    logout_user()
    flash("You have signed out.", "success")
    return redirect(url_for("auth.login"))
