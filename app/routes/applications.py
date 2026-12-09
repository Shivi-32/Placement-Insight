import oracledb

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user

from app.authz import deny_access, roles_required
from app.errors import oracle_user_message
from app.services.application_service import (
    get_application_rounds,
    get_offer_student_id,
    list_applications,
    make_offer,
    record_result,
    respond_to_offer,
)

bp = Blueprint(
    "applications",
    __name__,
    url_prefix="/applications",
)


def student_filter():
    """Force students to their own records; allow officers to filter."""
    if current_user.is_authenticated:
        if current_user.role == "STUDENT":
            return current_user.student_id

    # Preserve existing isolated route tests.
    if current_app.config.get("LOGIN_DISABLED", False):
        return (
            request.values.get("student_id") or ""
        ).strip().upper() or None

    return (request.values.get("student_id") or "").strip().upper() or None


@bp.get("")
@roles_required("STUDENT", "PLACEMENT_OFFICER")
def index():
    student_id = student_filter()

    try:
        apps = list_applications(student_id)

        rounds = {
            a["application_id"]: get_application_rounds(
                a["application_id"]
            )
            for a in apps
        }

        return render_template(
            "applications/list.html",
            applications=apps,
            rounds=rounds,
            student_id=student_id or "",
        )

    except Exception:
        current_app.logger.exception("Unable to load applications")
        flash("Applications could not be loaded.", "error")

        return render_template(
            "applications/list.html",
            applications=[],
            rounds={},
            student_id=student_id or "",
        ), 503


@bp.post("/<int:application_id>/results")
@roles_required("PLACEMENT_OFFICER")
def submit_result(application_id):
    student_id = student_filter()

    try:
        round_text = (request.form.get("round_id") or "").strip()
        result = (request.form.get("result") or "").strip()

        if not round_text.isdecimal():
            raise ValueError("Choose a valid recruitment round.")

        record_result(
            application_id,
            int(round_text),
            result,
        )
        flash("Recruitment result recorded.", "success")

    except (
        oracledb.DatabaseError,
        PermissionError,
        ValueError,
        RuntimeError,
    ) as exc:
        flash(oracle_user_message(exc), "error")

    return redirect(
        url_for("applications.index", student_id=student_id or "")
    )


@bp.post("/<int:application_id>/offers")
@roles_required("PLACEMENT_OFFICER")
def submit_offer(application_id):
    student_id = student_filter()

    try:
        salary_text = (request.form.get("salary_lpa") or "").strip()

        if not salary_text:
            raise ValueError("Enter an offer salary in LPA.")

        offer_id = make_offer(
            application_id,
            float(salary_text),
        )
        flash(f"Offer created (ID {offer_id}).", "success")

    except (
        oracledb.DatabaseError,
        PermissionError,
        ValueError,
        RuntimeError,
    ) as exc:
        flash(oracle_user_message(exc), "error")

    return redirect(
        url_for("applications.index", student_id=student_id or "")
    )


@bp.post("/offers/<int:offer_id>/respond")
@roles_required("STUDENT")
def respond(offer_id):
    student_id = student_filter()

    # In normal application operation, verify ownership before changing
    # an offer. LOGIN_DISABLED is used only by the existing test fixture.
    if (
        current_user.is_authenticated
        and current_user.role == "STUDENT"
    ):
        offer_student_id = get_offer_student_id(offer_id)

        if offer_student_id is None:
            abort(404)

        if offer_student_id != current_user.student_id:
            return deny_access(
                "For privacy, you can respond only to offers linked to your own student account."
            )

    try:
        decision = (request.form.get("decision") or "").strip()

        if decision not in {"ACCEPTED", "REJECTED"}:
            raise ValueError("Choose ACCEPTED or REJECTED.")

        respond_to_offer(offer_id, decision)
        flash("Offer response recorded.", "success")

    except (
        oracledb.DatabaseError,
        PermissionError,
        ValueError,
        RuntimeError,
    ) as exc:
        flash(oracle_user_message(exc), "error")

    return redirect(
        url_for("applications.index", student_id=student_id or "")
    )