from unittest.mock import Mock

import pytest


# ---------------------------------------------------------
# Health routes
# ---------------------------------------------------------

def test_health_returns_configured_profile(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {
        "status": "ok",
        "profile": "TEST",
        "writes_enabled": True,
    }


def test_database_health_returns_database_identity(client, monkeypatch):
    query_mock = Mock(return_value={
        "SESSION_USER": "PLACEMENT_TEST",
        "CONTAINER_NAME": "FREEPDB1",
    })

    monkeypatch.setattr(
        "app.routes.health.query_one",
        query_mock,
    )

    response = client.get("/health/db")

    assert response.status_code == 200
    assert response.get_json() == {
        "status": "ok",
        "database": {
            "SESSION_USER": "PLACEMENT_TEST",
            "CONTAINER_NAME": "FREEPDB1",
        },
    }
    query_mock.assert_called_once()


def test_database_health_returns_503_when_query_fails(client, monkeypatch):
    monkeypatch.setattr(
        "app.routes.health.query_one",
        Mock(side_effect=RuntimeError("Simulated database failure")),
    )

    response = client.get("/health/db")

    assert response.status_code == 503
    assert response.get_json()["status"] == "error"


# ---------------------------------------------------------
# Home route
# ---------------------------------------------------------

def test_home_returns_503_when_dashboard_service_fails(
    client,
    monkeypatch,
):
    monkeypatch.setattr(
        "app.routes.home.get_home_dashboard",
        Mock(side_effect=RuntimeError("Simulated dashboard failure")),
    )

    response = client.get("/")

    assert response.status_code == 503
    assert b"The dashboard could not be loaded" in response.data


# ---------------------------------------------------------
# Job routes
# ---------------------------------------------------------

def test_jobs_list_renders_successfully(client, monkeypatch):
    students_mock = Mock(return_value=[])
    jobs_mock = Mock(return_value=[])

    monkeypatch.setattr(
        "app.routes.jobs.list_students",
        students_mock,
    )
    monkeypatch.setattr(
        "app.routes.jobs.list_jobs",
        jobs_mock,
    )

    response = client.get("/jobs?student_id=S001")

    assert response.status_code == 200
    students_mock.assert_called_once()
    jobs_mock.assert_called_once_with("S001")


def test_missing_job_returns_404(client, monkeypatch):
    get_job_mock = Mock(return_value=None)

    monkeypatch.setattr(
        "app.routes.jobs.get_job",
        get_job_mock,
    )

    response = client.get("/jobs/J999?student_id=S001")

    assert response.status_code == 404
    get_job_mock.assert_called_once_with("J999", "S001")


def test_job_application_calls_application_service(
    client,
    monkeypatch,
):
    create_mock = Mock(return_value=1234)

    monkeypatch.setattr(
        "app.routes.jobs.create_application",
        create_mock,
    )

    response = client.post(
        "/jobs/J001/apply?student_id=S001"
    )

    assert response.status_code == 302
    assert "/applications?student_id=S001" in response.headers["Location"]
    create_mock.assert_called_once_with("S001", "J001")


# ---------------------------------------------------------
# Application listing
# ---------------------------------------------------------

def test_applications_list_renders_successfully(client, monkeypatch):
    list_mock = Mock(return_value=[])

    monkeypatch.setattr(
        "app.routes.applications.list_applications",
        list_mock,
    )

    response = client.get("/applications?student_id=S001")

    assert response.status_code == 200
    list_mock.assert_called_once_with("S001")


# ---------------------------------------------------------
# Recruitment-round results
# ---------------------------------------------------------

def test_invalid_round_id_does_not_call_service(
    client,
    monkeypatch,
):
    record_mock = Mock()

    monkeypatch.setattr(
        "app.routes.applications.record_result",
        record_mock,
    )

    response = client.post(
        "/applications/1011/results?student_id=S001",
        data={
            "round_id": "not-a-number",
            "result": "SELECTED",
        },
    )

    assert response.status_code == 302
    record_mock.assert_not_called()


def test_valid_round_result_calls_service(client, monkeypatch):
    record_mock = Mock()

    monkeypatch.setattr(
        "app.routes.applications.record_result",
        record_mock,
    )

    response = client.post(
        "/applications/1011/results?student_id=S001",
        data={
            "round_id": "2",
            "result": "SELECTED",
        },
    )

    assert response.status_code == 302
    record_mock.assert_called_once_with(1011, 2, "SELECTED")


# ---------------------------------------------------------
# Offer creation
# ---------------------------------------------------------

def test_missing_offer_salary_does_not_call_service(
    client,
    monkeypatch,
):
    offer_mock = Mock()

    monkeypatch.setattr(
        "app.routes.applications.make_offer",
        offer_mock,
    )

    response = client.post(
        "/applications/1011/offers?student_id=S001",
        data={"salary_lpa": ""},
    )

    assert response.status_code == 302
    offer_mock.assert_not_called()


def test_valid_offer_creation_calls_service(client, monkeypatch):
    offer_mock = Mock(return_value=2010)

    monkeypatch.setattr(
        "app.routes.applications.make_offer",
        offer_mock,
    )

    response = client.post(
        "/applications/1011/offers?student_id=S001",
        data={"salary_lpa": "8.0"},
    )

    assert response.status_code == 302
    offer_mock.assert_called_once_with(1011, 8.0)


# ---------------------------------------------------------
# Offer acceptance and rejection
# ---------------------------------------------------------

@pytest.mark.parametrize("decision", ["ACCEPTED", "REJECTED"])
def test_offer_response_calls_service(
    client,
    monkeypatch,
    decision,
):
    response_mock = Mock()

    monkeypatch.setattr(
        "app.routes.applications.respond_to_offer",
        response_mock,
    )

    response = client.post(
        "/applications/offers/2010/respond?student_id=S001",
        data={"decision": decision},
    )

    assert response.status_code == 302
    response_mock.assert_called_once_with(2010, decision)
