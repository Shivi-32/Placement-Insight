"""Authentication and authorization regression tests."""

import pytest

from werkzeug.security import generate_password_hash

from app import create_app
from app.authentication import PlacementUser


TEST_PASSWORD = "test-only-password"


@pytest.fixture()
def auth_environment(monkeypatch):
    """Create an isolated test app with authentication enabled."""

    app = create_app({
        "TESTING": True,
        "LOGIN_DISABLED": False,
        "WTF_CSRF_ENABLED": False,
        "SECRET_KEY": "auth-test-only-secret",
        "DATABASE_PROFILE": "TEST",
        "DATABASE_BANNER": "TEST DATABASE",
        "WRITES_ENABLED": True,
    })

    users = {
        "1": PlacementUser(
            account_id=1,
            username="student_test",
            role="STUDENT",
            student_id="S001",
            active=True,
            password_hash=generate_password_hash(TEST_PASSWORD),
        ),
        "2": PlacementUser(
            account_id=2,
            username="officer_test",
            role="PLACEMENT_OFFICER",
            student_id=None,
            active=True,
            password_hash=generate_password_hash(TEST_PASSWORD),
        ),
    }

    # Restore users from Flask-Login's session without querying Oracle.
    monkeypatch.setattr(
        app.login_manager,
        "_user_callback",
        lambda account_id: users.get(str(account_id)),
    )

    return app, users


@pytest.fixture()
def auth_client(auth_environment):
    app, users = auth_environment
    return app.test_client(), users


def sign_in(client, monkeypatch, user):
    """Authenticate a test user through the real login route."""

    monkeypatch.setattr(
        "app.routes.auth.get_account_for_login",
        lambda username: user
        if username == user.username
        else None,
    )

    response = client.post(
        "/auth/login",
        data={
            "username": user.username,
            "password": TEST_PASSWORD,
        },
    )

    assert response.status_code == 302
    return response


def test_unauthenticated_user_is_redirected_to_login(auth_client):
    client, _ = auth_client

    response = client.get("/jobs")

    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_student_cannot_record_interview_results(
    auth_client,
    monkeypatch,
):
    client, users = auth_client

    sign_in(client, monkeypatch, users["1"])

    response = client.post(
        "/applications/1001/results",
        data={
            "round_id": "1",
            "result": "PASSED",
        },
    )

    assert response.status_code == 403


def test_student_cannot_create_an_offer(
    auth_client,
    monkeypatch,
):
    client, users = auth_client

    sign_in(client, monkeypatch, users["1"])

    response = client.post(
        "/applications/1001/offers",
        data={"salary_lpa": "7.5"},
    )

    assert response.status_code == 403


def test_student_cannot_respond_to_another_students_offer(
    auth_client,
    monkeypatch,
):
    client, users = auth_client

    sign_in(client, monkeypatch, users["1"])

    monkeypatch.setattr(
        "app.routes.applications.get_offer_student_id",
        lambda offer_id: "S002",
    )

    response = client.post(
        "/applications/offers/2001/respond",
        data={"decision": "ACCEPTED"},
    )

    assert response.status_code == 403


def test_student_can_respond_to_their_own_offer(
    auth_client,
    monkeypatch,
):
    client, users = auth_client
    client, _ = auth_client

    sign_in(client, monkeypatch, users["1"])

    owner_lookup = lambda offer_id: "S001"
    response_handler = lambda offer_id, decision: None

    monkeypatch.setattr(
        "app.routes.applications.get_offer_student_id",
        owner_lookup,
    )
    monkeypatch.setattr(
        "app.routes.applications.respond_to_offer",
        response_handler,
    )

    response = client.post(
        "/applications/offers/2001/respond",
        data={"decision": "ACCEPTED"},
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/applications?student_id=S001")


def test_student_cannot_choose_another_student_for_job_fit(
    auth_client,
    monkeypatch,
):
    client, users = auth_client
    sign_in(client, monkeypatch, users["1"])

    captured = {}

    def fake_list_jobs(student_id):
        captured["student_id"] = student_id
        return []

    monkeypatch.setattr("app.routes.jobs.list_jobs", fake_list_jobs)

    response = client.get("/jobs?student_id=S002")

    assert response.status_code == 200
    assert captured["student_id"] == "S001"


def test_student_application_filter_uses_their_own_id(
    auth_client,
    monkeypatch,
):
    client, users = auth_client
    sign_in(client, monkeypatch, users["1"])

    captured = {}

    def fake_list_applications(student_id=None):
        captured["student_id"] = student_id
        return []

    monkeypatch.setattr(
        "app.routes.applications.list_applications",
        fake_list_applications,
    )

    response = client.get("/applications?student_id=S002")

    assert response.status_code == 200
    assert captured["student_id"] == "S001"


def test_student_cannot_access_placement_analytics(
    auth_client,
    monkeypatch,
):
    client, users = auth_client
    sign_in(client, monkeypatch, users["1"])

    response = client.get("/placement")

    assert response.status_code == 403


def test_placement_officer_can_access_placement_analytics(
    auth_client,
    monkeypatch,
):
    client, users = auth_client
    sign_in(client, monkeypatch, users["2"])

    monkeypatch.setattr(
        "app.routes.placement.get_placement_dashboard",
        lambda: {},
    )

    response = client.get("/placement")

    assert response.status_code == 200
def test_inactive_accounts_are_excluded_from_login_lookup(monkeypatch):
    """The Oracle login lookup must return active accounts only."""
    from app.authentication import get_account_for_login

    captured = {}

    def fake_query_one(sql, params):
        captured["sql"] = sql
        captured["params"] = params
        return None

    monkeypatch.setattr(
        "app.authentication.query_one",
        fake_query_one,
    )

    user = get_account_for_login("Disabled_User")

    assert user is None
    assert "IS_ACTIVE = 'Y'" in " ".join(
        captured["sql"].upper().split()
    )
    assert captured["params"] == {"username": "disabled_user"}


def test_invalid_password_is_rejected(auth_client, monkeypatch):
    """A valid username must not authenticate with the wrong password."""
    client, users = auth_client

    monkeypatch.setattr(
        "app.routes.auth.get_account_for_login",
        lambda username: users["1"] if username == "student_test" else None,
    )

    response = client.post(
        "/auth/login",
        data={
            "username": "student_test",
            "password": "definitely-the-wrong-password",
        },
    )

    assert response.status_code == 401
    assert b"Invalid username or password" in response.data


def test_logout_clears_authenticated_session(auth_client, monkeypatch):
    """After logout, protected routes require authentication again."""
    client, users = auth_client

    sign_in(client, monkeypatch, users["1"])

    logout_response = client.post("/auth/logout")

    assert logout_response.status_code == 302
    assert "/auth/login" in logout_response.headers["Location"]

    protected_response = client.get("/jobs")

    assert protected_response.status_code == 302
    assert "/auth/login" in protected_response.headers["Location"]


def test_external_login_redirect_is_rejected(auth_client, monkeypatch):
    """A successful login must not redirect to an external website."""
    client, users = auth_client

    monkeypatch.setattr(
        "app.routes.auth.get_account_for_login",
        lambda username: users["1"] if username == "student_test" else None,
    )

    response = client.post(
        "/auth/login?next=https://attacker.example/steal-session",
        data={
            "username": "student_test",
            "password": TEST_PASSWORD,
        },
    )

    assert response.status_code == 302
    assert response.headers["Location"] == "/jobs"


def test_login_requires_csrf_token():
    """Login POST requests must be protected against CSRF."""
    app = create_app({
        "TESTING": True,
        "LOGIN_DISABLED": False,
        "WTF_CSRF_ENABLED": True,
        "SECRET_KEY": "csrf-test-only-secret",
        "DATABASE_PROFILE": "TEST",
        "DATABASE_BANNER": "TEST DATABASE",
        "WRITES_ENABLED": True,
    })

    client = app.test_client()

    response = client.post(
        "/auth/login",
        data={
            "username": "student_test",
            "password": TEST_PASSWORD,
        },
    )

    assert response.status_code == 400