"""Oracle-backed user identities for Placement Insight."""
from __future__ import annotations

from flask_login import UserMixin

from app.db import query_one


class PlacementUser(UserMixin):
    """Authenticated user loaded from APP_ACCOUNT."""

    def __init__(
        self,
        account_id: int,
        username: str,
        role: str,
        student_id: str | None,
        active: bool,
        password_hash: str | None = None,
    ) -> None:
        self.id = str(account_id)
        self.username = username
        self.role = role
        self.student_id = student_id
        self._active = active
        self.password_hash = password_hash

    @property
    def is_active(self) -> bool:
        return self._active


def _user_from_row(row: dict) -> PlacementUser:
    return PlacementUser(
        account_id=int(row["account_id"]),
        username=row["username"],
        role=row["role"],
        student_id=row["student_id"],
        active=row["is_active"] == "Y",
        password_hash=row.get("password_hash"),
    )


def get_user_by_id(account_id: str) -> PlacementUser | None:
    """Load an active account when Flask-Login restores a session."""
    if not account_id or not account_id.isdecimal():
        return None

    row = query_one(
        """
        SELECT ACCOUNT_ID, USERNAME, ROLE, STUDENT_ID,
               IS_ACTIVE
        FROM APP_ACCOUNT
        WHERE ACCOUNT_ID = :account_id
          AND IS_ACTIVE = 'Y'
        """,
        {"account_id": int(account_id)},
    )

    return _user_from_row(row) if row else None


def get_account_for_login(username: str) -> PlacementUser | None:
    """Load an active account, including its password hash."""
    normalized_username = username.strip().lower()

    if not normalized_username:
        return None

    row = query_one(
        """
        SELECT ACCOUNT_ID, USERNAME, PASSWORD_HASH, ROLE,
               STUDENT_ID, IS_ACTIVE
        FROM APP_ACCOUNT
        WHERE USERNAME = :username
          AND IS_ACTIVE = 'Y'
        """,
        {"username": normalized_username},
    )

    return _user_from_row(row) if row else None
