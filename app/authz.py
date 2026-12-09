"""Server-side role and student-scope authorization."""

from functools import wraps
from urllib.parse import urlsplit

from flask import Response, abort, current_app, flash, redirect, request, url_for
from flask_login import current_user, login_required


ROLE_LABELS = {
    "STUDENT": "student",
    "PLACEMENT_OFFICER": "placement officer",
}


def _safe_referrer() -> str | None:
    """Return a same-host return path, never an external redirect target."""
    referrer = request.referrer
    if not referrer:
        return None

    parts = urlsplit(referrer)
    if parts.scheme and parts.scheme not in {"http", "https"}:
        return None
    if parts.netloc and parts.netloc.lower() != request.host.lower():
        return None
    if not parts.netloc and parts.path.startswith("//"):
        return None

    path = parts.path or "/"
    if not path.startswith("/") or path.startswith("//"):
        return None
    # Avoid redirect loops if the denied endpoint itself was the referrer.
    if path == request.path:
        return None

    return path + (f"?{parts.query}" if parts.query else "")


def _role_home_url() -> str:
    """Choose a useful in-app destination for the signed-in role."""
    role = getattr(current_user, "role", None)
    if role == "STUDENT":
        student_id = getattr(current_user, "student_id", None)
        if student_id:
            return url_for("students.dashboard", student_id=student_id)
        return url_for("jobs.index")
    if role == "PLACEMENT_OFFICER":
        return url_for("home.index")
    return url_for("home.index")


def deny_access(message: str) -> Response:
    """Deny the operation and show a role-aware flash message in the app.

    Normal browser navigations are redirected to a same-site referrer (or the
    user's own workspace) so the existing global flash component displays the
    message without a standalone Forbidden page. Non-HTML clients retain a 403.
    """
    if request.accept_mimetypes.best == "text/html":
        flash(message, "error")
        return redirect(_safe_referrer() or _role_home_url())
    abort(403, description=message)


def _role_denial_message(allowed_roles: tuple[str, ...], actual_role: str | None) -> str:
    actual_label = ROLE_LABELS.get(actual_role or "", "unrecognized role")
    required = [ROLE_LABELS[role] for role in allowed_roles if role in ROLE_LABELS]

    if len(required) == 1 and required[0] == "student":
        permitted = "students"
    elif len(required) == 1 and required[0] == "placement officer":
        permitted = "placement officers"
    elif required:
        permitted = " and ".join(required) + "s"
    else:
        permitted = "authorized users"

    return (
        f"Access denied: this page or action is available only to {permitted}. "
        f"You are signed in as a {actual_label}."
    )


def roles_required(*allowed_roles: str):
    """Require an authenticated user with an allowed role."""

    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            # Preserve existing mocked route tests.
            # Authentication tests must explicitly disable this setting.
            if current_app.config.get("LOGIN_DISABLED", False):
                return view(*args, **kwargs)

            actual_role = getattr(current_user, "role", None)
            if actual_role not in allowed_roles:
                return deny_access(
                    _role_denial_message(allowed_roles, actual_role)
                )

            return view(*args, **kwargs)

        return wrapped

    return decorator


def require_student_scope(student_id: str) -> Response | None:
    """Allow officers or the student associated with the account."""

    # Used only by existing isolated application tests.
    if current_app.config.get("LOGIN_DISABLED", False):
        return None

    if not current_user.is_authenticated:
        return deny_access("Please sign in to access this student information.")

    if current_user.role == "PLACEMENT_OFFICER":
        return None

    if (
        current_user.role != "STUDENT"
        or current_user.student_id != student_id
    ):
        return deny_access(
            "For privacy, students can view only their own student profile."
        )

    return None
