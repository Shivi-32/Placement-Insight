from app.db import query_all, query_one


def get_placement_summary():
    return query_one("SELECT APPLICATIONS, SELECTED_APPLICATIONS, ACCEPTED_OFFERS, PLACED_STUDENTS FROM V_PLACEMENT_SUMMARY") or {}


def get_cohort_gaps(limit=12):
    rows = query_all("""
        SELECT SKILL_ID, SKILL, DEMAND_PAIRS, UNMET_PAIRS, GAP_RATE,
               STUDENTS_AFFECTED_COUNT, STUDENTS_AFFECTED_PCT, INCLUDED_STUDENTS
        FROM V_COHORT_GAP
        ORDER BY GAP_RATE DESC NULLS LAST, STUDENTS_AFFECTED_COUNT DESC, SKILL
    """)
    return rows[:max(0, min(int(limit), 100))]


def get_completeness_summary():
    return query_all("""
        SELECT s.STUDENT_ID, s.NAME, NVL(c.COMPLETENESS_POINTS,0) AS COMPLETENESS_POINTS
        FROM STUDENT s LEFT JOIN V_STUDENT_COMPLETENESS c ON c.STUDENT_ID=s.STUDENT_ID
        ORDER BY COMPLETENESS_POINTS, s.NAME
    """)
