import pytest

from app import create_app


@pytest.fixture()
def app():
    """Create a Flask application configured for isolated route tests."""
    test_app = create_app({
        "TESTING": True,
        "LOGIN_DISABLED": True,
        "WTF_CSRF_ENABLED": False,
        "SECRET_KEY": "pytest-only-secret",
        "DATABASE_PROFILE": "TEST",
        "DATABASE_BANNER": "TEST DATABASE",
        "WRITES_ENABLED": True,
    })

    yield test_app


@pytest.fixture()
def client(app):
    """Provide Flask's test client without starting a web server."""
    return app.test_client()