from unittest.mock import MagicMock, Mock

import pytest

from app.db import ensure_writes_enabled
from app.services import application_service as service


@pytest.fixture
def db_mocks(monkeypatch):
    """Provide mocked Oracle connection and cursor objects."""
    connection = Mock(name="oracle_connection")
    cursor = Mock(name="oracle_cursor")

    cursor_context = MagicMock(name="cursor_context")
    cursor_context.__enter__.return_value = cursor
    cursor_context.__exit__.return_value = False

    connection.cursor.return_value = cursor_context

    ensure_mock = Mock(name="ensure_writes_enabled")
    get_db_mock = Mock(return_value=connection)

    monkeypatch.setattr(
        service,
        "get_db",
        get_db_mock,
    )
    monkeypatch.setattr(
        service,
        "ensure_writes_enabled",
        ensure_mock,
    )

    return {
        "connection": connection,
        "cursor": cursor,
        "ensure": ensure_mock,
        "get_db": get_db_mock,
    }


# ---------------------------------------------------------
# Read operations
# ---------------------------------------------------------

def test_list_applications_passes_student_filter(monkeypatch):
    expected = [{"application_id": 1011}]
    query_mock = Mock(return_value=expected)

    monkeypatch.setattr(
        service,
        "query_all",
        query_mock,
    )

    result = service.list_applications("S001")

    assert result == expected

    sql, params = query_mock.call_args.args

    assert "FROM APPLICATION" in sql
    assert params == {"student_id": "S001"}


def test_list_applications_without_student_filter(monkeypatch):
    query_mock = Mock(return_value=[])

    monkeypatch.setattr(
        service,
        "query_all",
        query_mock,
    )

    result = service.list_applications()

    assert result == []

    _, params = query_mock.call_args.args

    assert params == {"student_id": None}


def test_get_application_rounds_passes_application_id(
    monkeypatch,
):
    expected = [
        {
            "round_id": 1,
            "round_no": 1,
            "round_type": "Aptitude",
        }
    ]
    query_mock = Mock(return_value=expected)

    monkeypatch.setattr(
        service,
        "query_all",
        query_mock,
    )

    result = service.get_application_rounds(1011)

    assert result == expected

    sql, params = query_mock.call_args.args

    assert "RECRUITMENT_ROUND" in sql
    assert params == {"application_id": 1011}


# ---------------------------------------------------------
# Application creation
# ---------------------------------------------------------

def test_create_application_calls_procedure_and_commits(
    db_mocks,
):
    out_id = Mock()
    out_id.getvalue.return_value = 1013
    db_mocks["cursor"].var.return_value = out_id

    result = service.create_application("S003", "J003")

    assert result == 1013

    db_mocks["ensure"].assert_called_once()
    db_mocks["get_db"].assert_called_once()

    db_mocks["cursor"].callproc.assert_called_once_with(
        "PKG_PLACEMENT.SP_APPLY",
        ["S003", "J003", out_id],
    )

    db_mocks["connection"].commit.assert_called_once()
    db_mocks["connection"].rollback.assert_not_called()


def test_create_application_rolls_back_if_id_is_missing(
    db_mocks,
):
    out_id = Mock()
    out_id.getvalue.return_value = None
    db_mocks["cursor"].var.return_value = out_id

    with pytest.raises(
        RuntimeError,
        match="Oracle did not return an application ID",
    ):
        service.create_application("S003", "J003")

    db_mocks["connection"].rollback.assert_called_once()
    db_mocks["connection"].commit.assert_not_called()


# ---------------------------------------------------------
# Recruitment-round result
# ---------------------------------------------------------

def test_record_result_calls_procedure_and_commits(db_mocks):
    service.record_result(1011, 2, "SELECTED")

    db_mocks["cursor"].callproc.assert_called_once_with(
        "PKG_PLACEMENT.SP_RECORD_RESULT",
        [1011, 2, "SELECTED"],
    )

    db_mocks["connection"].commit.assert_called_once()
    db_mocks["connection"].rollback.assert_not_called()


# ---------------------------------------------------------
# Offer creation
# ---------------------------------------------------------

def test_make_offer_calls_procedure_and_commits(db_mocks):
    out_id = Mock()
    out_id.getvalue.return_value = 2010
    db_mocks["cursor"].var.return_value = out_id

    result = service.make_offer(1011, 8.0)

    assert result == 2010

    db_mocks["cursor"].callproc.assert_called_once_with(
        "PKG_PLACEMENT.SP_MAKE_OFFER",
        [1011, 8.0, out_id],
    )

    db_mocks["connection"].commit.assert_called_once()
    db_mocks["connection"].rollback.assert_not_called()


def test_make_offer_rolls_back_if_id_is_missing(db_mocks):
    out_id = Mock()
    out_id.getvalue.return_value = None
    db_mocks["cursor"].var.return_value = out_id

    with pytest.raises(
        RuntimeError,
        match="Oracle did not return an offer ID",
    ):
        service.make_offer(1011, 8.0)

    db_mocks["connection"].rollback.assert_called_once()
    db_mocks["connection"].commit.assert_not_called()


# ---------------------------------------------------------
# Offer response
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "decision",
    ["ACCEPTED", "REJECTED"],
)
def test_respond_to_offer_calls_procedure_and_commits(
    db_mocks,
    decision,
):
    service.respond_to_offer(2010, decision)

    db_mocks["cursor"].callproc.assert_called_once_with(
        "PKG_PLACEMENT.SP_RESPOND_OFFER",
        [2010, decision],
    )

    db_mocks["connection"].commit.assert_called_once()
    db_mocks["connection"].rollback.assert_not_called()


# ---------------------------------------------------------
# Transaction failure handling
# ---------------------------------------------------------

def test_procedure_failure_rolls_back_and_propagates_error(
    db_mocks,
):
    db_mocks["cursor"].callproc.side_effect = RuntimeError(
        "Simulated procedure failure"
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated procedure failure",
    ):
        service.record_result(1011, 2, "SELECTED")

    db_mocks["connection"].rollback.assert_called_once()
    db_mocks["connection"].commit.assert_not_called()


# ---------------------------------------------------------
# Database write protection
# ---------------------------------------------------------

def test_write_protection_blocks_disabled_writes(app):
    app.config["WRITES_ENABLED"] = False

    with app.app_context():
        with pytest.raises(
            PermissionError,
            match="Writes are disabled",
        ):
            ensure_writes_enabled()
