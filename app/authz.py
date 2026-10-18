"""Server-side role and student-scope authorization."""

from functools import wraps

from flask import abort, current_app
from flask_login import current_user, login_required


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

            if getattr(current_user, "role", None) not in allowed_roles:
                abort(403)

            return view(*args, **kwargs)

        return wrapped

    return decorator


def require_student_scope(student_id: str) -> None:
    """Allow officers or the student associated with the account."""

    # Used only by existing isolated application tests.
    if current_app.config.get("LOGIN_DISABLED", False):
        return

    if not current_user.is_authenticated:
        abort(403)

    if current_user.role == "PLACEMENT_OFFICER":
        return

    if (
        current_user.role != "STUDENT"
        or current_user.student_id != student_id
    ):
        abort(403)