from app.db import query_all, query_one

_JOB_SELECT = """
    SELECT j.JOB_ID, j.TITLE, c.CANONICAL_NAME AS COMPANY_NAME, c.INDUSTRY,
           jr.ROLE_NAME, l.CITY, l.STATE, l.COUNTRY, j.SALARY_MIN_LPA,
           j.SALARY_MAX_LPA, j.POSTED_DATE, j.STATUS,
           f.ELIGIBILITY_STATUS, f.REASON_CODES, f.REQUIRED_SKILL_COUNT,
           f.SKILL_MATCH, f.EVIDENCE_SUPPORT, f.PREFERENCE_MATCH, f.FIT_INDEX, f.FIT_BAND
    FROM JOB j JOIN COMPANY c ON c.COMPANY_ID=j.COMPANY_ID
    JOIN JOB_ROLE jr ON jr.ROLE_ID=j.ROLE_ID
    JOIN LOCATION l ON l.LOCATION_ID=j.LOCATION_ID
    LEFT JOIN V_FIT f ON f.JOB_ID=j.JOB_ID AND f.STUDENT_ID=:student_id
"""


def list_jobs(student_id):
    return query_all(_JOB_SELECT + """
        WHERE j.STATUS='OPEN'
        ORDER BY CASE WHEN f.ELIGIBILITY_STATUS='ELIGIBLE' THEN 0 ELSE 1 END,
                 f.FIT_INDEX DESC NULLS LAST, j.TITLE
    """, {"student_id": student_id})


def get_job(job_id, student_id):
    return query_one(_JOB_SELECT + " WHERE j.JOB_ID=:job_id", {"job_id": job_id, "student_id": student_id})


def get_job_skills(job_id, student_id):
    return query_all("""
        SELECT sk.SKILL_ID, sk.CANONICAL_NAME, sk.CATEGORY, ss.PROFICIENCY,
               CASE WHEN ss.PROFICIENCY IN ('INTERMEDIATE','ADVANCED') THEN 'MATCHED'
                    WHEN ss.PROFICIENCY='BEGINNER' THEN 'PARTIAL'
                    ELSE 'MISSING' END AS SKILL_STATUS
        FROM JOB_SKILL js JOIN SKILL sk ON sk.SKILL_ID=js.SKILL_ID
        LEFT JOIN STUDENT_SKILL ss ON ss.SKILL_ID=js.SKILL_ID AND ss.STUDENT_ID=:student_id
        WHERE js.JOB_ID=:job_id ORDER BY sk.CANONICAL_NAME
    """, {"job_id": job_id, "student_id": student_id})
