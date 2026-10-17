from unittest.mock import Mock

from app.services import dashboard_service
from app.services import job_service
from app.services import placement_service
from app.services import student_service


# =========================================================
# JOB SERVICE
# =========================================================

def test_list_jobs_passes_student_id(monkeypatch):
    expected = [{"job_id": "J001", "fit_index": 68}]
    query_mock = Mock(return_value=expected)

    monkeypatch.setattr(job_service, "query_all", query_mock)

    result = job_service.list_jobs("S001")

    assert result == expected

    sql, params = query_mock.call_args.args

    assert "V_FIT" in sql
    assert "WHERE j.STATUS='OPEN'" in sql
    assert params == {"student_id": "S001"}


def test_get_job_passes_job_and_student_ids(monkeypatch):
    expected = {"job_id": "J001", "title": "Junior Data Scientist"}
    query_mock = Mock(return_value=expected)

    monkeypatch.setattr(job_service, "query_one", query_mock)

    result = job_service.get_job("J001", "S001")

    assert result == expected

    sql, params = query_mock.call_args.args

    assert "V_FIT" in sql
    assert params == {
        "job_id": "J001",
        "student_id": "S001",
    }


def test_get_job_skills_passes_job_and_student_ids(monkeypatch):
    expected = [
        {
            "skill_id": 1,
            "canonical_name": "Python",
            "skill_status": "MATCHED",
        }
    ]
    query_mock = Mock(return_value=expected)

    monkeypatch.setattr(job_service, "query_all", query_mock)

    result = job_service.get_job_skills("J001", "S001")

    assert result == expected

    sql, params = query_mock.call_args.args

    assert "JOB_SKILL" in sql
    assert "STUDENT_SKILL" in sql
    assert params == {
        "job_id": "J001",
        "student_id": "S001",
    }


# =========================================================
# PLACEMENT SERVICE
# =========================================================

def test_get_placement_summary_returns_query_result(monkeypatch):
    expected = {
        "applications": 10,
        "selected_applications": 3,
        "accepted_offers": 2,
        "placed_students": 2,
    }
    query_mock = Mock(return_value=expected)

    monkeypatch.setattr(placement_service, "query_one", query_mock)

    result = placement_service.get_placement_summary()

    assert result == expected

    sql = query_mock.call_args.args[0]
    assert "V_PLACEMENT_SUMMARY" in sql


def test_get_placement_summary_returns_empty_dict_when_missing(
    monkeypatch,
):
    monkeypatch.setattr(
        placement_service,
        "query_one",
        Mock(return_value=None),
    )

    assert placement_service.get_placement_summary() == {}


def test_get_cohort_gaps_respects_requested_limit(monkeypatch):
    rows = [{"skill": f"Skill {i}"} for i in range(5)]
    query_mock = Mock(return_value=rows)

    monkeypatch.setattr(placement_service, "query_all", query_mock)

    result = placement_service.get_cohort_gaps(limit=3)

    assert result == rows[:3]

    sql = query_mock.call_args.args[0]
    assert "V_COHORT_GAP" in sql
    assert "GAP_RATE DESC" in sql


def test_get_cohort_gaps_negative_limit_returns_empty_list(
    monkeypatch,
):
    rows = [{"skill": f"Skill {i}"} for i in range(5)]

    monkeypatch.setattr(
        placement_service,
        "query_all",
        Mock(return_value=rows),
    )

    assert placement_service.get_cohort_gaps(limit=-1) == []


def test_get_cohort_gaps_caps_limit_at_100(monkeypatch):
    rows = [{"skill": f"Skill {i}"} for i in range(105)]

    monkeypatch.setattr(
        placement_service,
        "query_all",
        Mock(return_value=rows),
    )

    result = placement_service.get_cohort_gaps(limit=500)

    assert len(result) == 100


def test_get_completeness_summary_returns_query_results(monkeypatch):
    expected = [
        {
            "student_id": "S001",
            "name": "Golden Student",
            "completeness_points": 80,
        }
    ]
    query_mock = Mock(return_value=expected)

    monkeypatch.setattr(placement_service, "query_all", query_mock)

    result = placement_service.get_completeness_summary()

    assert result == expected

    sql = query_mock.call_args.args[0]
    assert "V_STUDENT_COMPLETENESS" in sql


# =========================================================
# STUDENT SERVICE
# =========================================================

def test_list_students_returns_query_results(monkeypatch):
    expected = [{"student_id": "S001", "name": "Golden Student"}]
    query_mock = Mock(return_value=expected)

    monkeypatch.setattr(student_service, "query_all", query_mock)

    result = student_service.list_students()

    assert result == expected

    sql = query_mock.call_args.args[0]
    assert "FROM STUDENT s" in sql
    assert "V_STUDENT_COMPLETENESS" in sql


def test_get_student_passes_student_id(monkeypatch):
    expected = {"student_id": "S001", "name": "Golden Student"}
    query_mock = Mock(return_value=expected)

    monkeypatch.setattr(student_service, "query_one", query_mock)

    result = student_service.get_student("S001")

    assert result == expected

    sql, params = query_mock.call_args.args

    assert "WHERE s.STUDENT_ID=:student_id" in sql
    assert params == {"student_id": "S001"}


def test_get_student_skills_passes_student_id(monkeypatch):
    expected = [{"canonical_name": "Python", "proficiency": "ADVANCED"}]
    query_mock = Mock(return_value=expected)

    monkeypatch.setattr(student_service, "query_all", query_mock)

    result = student_service.get_student_skills("S001")

    assert result == expected

    sql, params = query_mock.call_args.args

    assert "STUDENT_SKILL" in sql
    assert params == {"student_id": "S001"}


def test_get_student_projects_passes_student_id(monkeypatch):
    expected = [{"project_id": 1, "title": "Analytics Project"}]
    query_mock = Mock(return_value=expected)

    monkeypatch.setattr(student_service, "query_all", query_mock)

    result = student_service.get_student_projects("S001")

    assert result == expected

    sql, params = query_mock.call_args.args

    assert "STUDENT_PROJECT" in sql
    assert "PROJECT_SKILL" in sql
    assert params == {"student_id": "S001"}


def test_get_student_certifications_passes_student_id(monkeypatch):
    expected = [{"cert_name": "Data Science Certificate"}]
    query_mock = Mock(return_value=expected)

    monkeypatch.setattr(student_service, "query_all", query_mock)

    result = student_service.get_student_certifications("S001")

    assert result == expected

    sql, params = query_mock.call_args.args

    assert "STUDENT_CERTIFICATION" in sql
    assert params == {"student_id": "S001"}


# =========================================================
# DASHBOARD SERVICE
# =========================================================

def test_home_dashboard_combines_summary_and_students(monkeypatch):
    summary = {"applications": 10}
    students = [{"student_id": "S001"}]

    summary_mock = Mock(return_value=summary)
    students_mock = Mock(return_value=students)

    monkeypatch.setattr(
        dashboard_service,
        "get_placement_summary",
        summary_mock,
    )
    monkeypatch.setattr(
        dashboard_service,
        "list_students",
        students_mock,
    )

    result = dashboard_service.get_home_dashboard()

    assert result == {
        "summary": summary,
        "students": students,
    }

    summary_mock.assert_called_once_with()
    students_mock.assert_called_once_with()


def test_placement_dashboard_combines_analytics(monkeypatch):
    summary = {"applications": 10}
    gaps = [{"skill": "Machine Learning", "gap_rate": 100}]
    completeness = [{"student_id": "S001", "completeness_points": 80}]

    summary_mock = Mock(return_value=summary)
    gaps_mock = Mock(return_value=gaps)
    completeness_mock = Mock(return_value=completeness)

    monkeypatch.setattr(
        dashboard_service,
        "get_placement_summary",
        summary_mock,
    )
    monkeypatch.setattr(
        dashboard_service,
        "get_cohort_gaps",
        gaps_mock,
    )
    monkeypatch.setattr(
        dashboard_service,
        "get_completeness_summary",
        completeness_mock,
    )

    result = dashboard_service.get_placement_dashboard()

    assert result == {
        "summary": summary,
        "cohort_gaps": gaps,
        "completeness": completeness,
    }

    summary_mock.assert_called_once_with()
    gaps_mock.assert_called_once_with()
    completeness_mock.assert_called_once_with()
