"""Tests for safe health endpoint responses."""


def test_database_health_does_not_expose_database_identity(
    client,
    monkeypatch,
):
    monkeypatch.setattr(
        "app.routes.health.query_one",
        lambda sql: {"health_check": 1},
    )

    response = client.get("/health/db")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_database_health_returns_generic_error(
    client,
    monkeypatch,
):
    monkeypatch.setattr(
        "app.routes.health.query_one",
        lambda sql: (_ for _ in ()).throw(
            RuntimeError("Internal database diagnostic information")
        ),
    )

    response = client.get("/health/db")

    assert response.status_code == 503
    assert response.get_json() == {
        "status": "error",
        "error": "Oracle connection failed",
    }

    assert b"Internal database diagnostic information" not in response.data