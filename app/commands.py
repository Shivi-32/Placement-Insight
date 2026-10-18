"""Administrative commands for Placement Insight accounts."""

import click
import oracledb

from flask import current_app
from werkzeug.security import generate_password_hash

from app.db import get_db, query_one


@click.command("create-account")
@click.option("--username", prompt="Username")
@click.option(
    "--role",
    type=click.Choice(
        ["STUDENT", "PLACEMENT_OFFICER"],
        case_sensitive=False,
    ),
    prompt="Role",
)
@click.option(
    "--student-id",
    default=None,
    help="Required for STUDENT accounts; omit for officers.",
)
def create_account_command(username, role, student_id):
    """Create an active account in the local test database."""

    settings = current_app.config["SETTINGS"]

    # Fail closed unless this is the intended local test database.
    allowed_hosts = {"localhost", "127.0.0.1", "::1"}

    if (
        str(settings.profile).upper() != "TEST"
        or str(settings.oracle_user).upper() != "PLACEMENT_TEST"
        or str(settings.oracle_service).upper() != "FREEPDB1"
        or str(settings.oracle_host).lower() not in allowed_hosts
        or not current_app.config.get("WRITES_ENABLED", False)
    ):
        raise click.ClickException(
            "Account creation is permitted only in the local "
            "PLACEMENT_TEST / FREEPDB1 environment with writes enabled."
        )

    username = (username or "").strip().lower()
    role = (role or "").strip().upper()
    student_id = (student_id or "").strip().upper() or None

    if (
        not username
        or len(username) > 254
        or any(character.isspace() for character in username)
    ):
        raise click.ClickException(
            "Enter a valid username without whitespace."
        )

    if role not in {"STUDENT", "PLACEMENT_OFFICER"}:
        raise click.ClickException("Invalid account role.")

    if role == "STUDENT":
        if not student_id:
            student_id = click.prompt("Student ID").strip().upper()

        if not student_id:
            raise click.ClickException(
                "Student accounts must be linked to a student ID."
            )

    elif student_id is not None:
        raise click.ClickException(
            "Placement officer accounts must not have a student ID."
        )

    # Check for duplicates before asking the operator to enter a password.
    if query_one(
        """
        SELECT ACCOUNT_ID
        FROM APP_ACCOUNT
        WHERE USERNAME = :username
        """,
        {"username": username},
    ):
        raise click.ClickException(
            "That username already exists."
        )

    if role == "STUDENT":
        if not query_one(
            """
            SELECT STUDENT_ID
            FROM STUDENT
            WHERE STUDENT_ID = :student_id
            """,
            {"student_id": student_id},
        ):
            raise click.ClickException(
                "The specified student ID does not exist."
            )

        if query_one(
            """
            SELECT ACCOUNT_ID
            FROM APP_ACCOUNT
            WHERE STUDENT_ID = :student_id
            """,
            {"student_id": student_id},
        ):
            raise click.ClickException(
                "That student already has an account."
            )

    password = click.prompt(
        "Password (minimum 12 characters)",
        hide_input=True,
        confirmation_prompt=True,
    )

    if len(password) < 12:
        raise click.ClickException(
            "Password must contain at least 12 characters."
        )

    password_hash = generate_password_hash(password)

    connection = get_db()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO APP_ACCOUNT (
                    USERNAME,
                    PASSWORD_HASH,
                    ROLE,
                    STUDENT_ID,
                    IS_ACTIVE
                )
                VALUES (
                    :username,
                    :password_hash,
                    :role,
                    :student_id,
                    'Y'
                )
                """,
                {
                    "username": username,
                    "password_hash": password_hash,
                    "role": role,
                    "student_id": student_id,
                },
            )

        connection.commit()

    except oracledb.IntegrityError as exc:
        connection.rollback()
        raise click.ClickException(
            "Account creation failed because a database constraint "
            "was violated. Check whether the username or student link "
            "already exists."
        ) from exc

    except Exception as exc:
        connection.rollback()
        current_app.logger.exception(
            "Account creation failed."
        )
        raise click.ClickException(
            "Account creation failed. No changes were committed."
        ) from exc

    click.echo("Account created successfully.")
    click.echo(f"Username: {username}")
    click.echo(f"Role: {role}")

    if student_id:
        click.echo(f"Linked student: {student_id}")