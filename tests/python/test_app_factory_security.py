"""Regression tests for application-factory security configuration."""

import app as app_module


def test_dotenv_demo_approval_does_not_enable_writes_across_factory_calls(
    monkeypatch,
):
    """A DEMO token from .env must not enable writes, even on repeated calls."""

    # Configure a valid DEMO profile using process environment variables.
    monkeypatch.setenv("DB_PROFILE", "DEMO")
    monkeypatch.setenv("ORACLE_USER", "PLACEMENT_REBUILD")
    monkeypatch.setenv(
        "ORACLE_PASSWORD",
        "unit-test-oracle-password",
    )
    monkeypatch.setenv("ORACLE_HOST", "localhost")
    monkeypatch.setenv("ORACLE_PORT", "1521")
    monkeypatch.setenv("ORACLE_SERVICE", "FREEPDB1")
    monkeypatch.setenv(
        "FLASK_SECRET_KEY",
        "unit-test-secret-key-with-more-than-32-characters",
    )
    monkeypatch.setenv("LOG_LEVEL", "INFO")

    # Make sure the approval token is absent from the real process environment.
    monkeypatch.delenv("DEMO_WRITE_APPROVAL", raising=False)

    # Simulate a .env file containing the approval token.
    # Reading this configuration must not enable DEMO writes.
    monkeypatch.setattr(
        app_module,
        "dotenv_values",
        lambda _path: {
            "DEMO_WRITE_APPROVAL": "I_APPROVE_DEMO_WRITES",
        },
    )

    # Call the factory twice to catch accidental environment leakage.
    for _ in range(2):
        application = app_module.create_app(
            {"TESTING": True}
        )

        assert application.config["DATABASE_PROFILE"] == "DEMO"
        assert application.config["WRITES_ENABLED"] is False
        assert (
            application.config["DATABASE_BANNER"]
            == "DEMO DATABASE - READ ONLY"
        )