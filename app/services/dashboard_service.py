from app.services.placement_service import get_cohort_gaps, get_completeness_summary, get_placement_summary
from app.services.student_service import list_students


def get_home_dashboard():
    return {"summary": get_placement_summary(), "students": list_students()}


def get_placement_dashboard():
    return {"summary": get_placement_summary(), "cohort_gaps": get_cohort_gaps(), "completeness": get_completeness_summary()}
