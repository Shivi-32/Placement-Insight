from app.db import query_all, query_one


def list_students():
    return query_all("""
        SELECT s.STUDENT_ID, s.REG_NO, s.NAME, s.EMAIL, p.PROGRAM_NAME,
               s.GRAD_YEAR, s.SEMESTER, s.CGPA,
               NVL(c.COMPLETENESS_POINTS, 0) AS COMPLETENESS_POINTS
        FROM STUDENT s JOIN PROGRAM p ON p.PROGRAM_ID=s.PROGRAM_ID
        LEFT JOIN V_STUDENT_COMPLETENESS c ON c.STUDENT_ID=s.STUDENT_ID
        ORDER BY s.NAME
    """)


def get_student(student_id):
    return query_one("""
        SELECT s.STUDENT_ID, s.REG_NO, s.NAME, s.EMAIL, p.PROGRAM_NAME,
               s.GRAD_YEAR, s.SEMESTER, s.CGPA, s.BACKLOGS, s.TENTH_PCT,
               s.TWELFTH_PCT, s.MIN_SALARY_LPA, s.RESUME_URL,
               NVL(c.COMPLETENESS_POINTS, 0) AS COMPLETENESS_POINTS
        FROM STUDENT s JOIN PROGRAM p ON p.PROGRAM_ID=s.PROGRAM_ID
        LEFT JOIN V_STUDENT_COMPLETENESS c ON c.STUDENT_ID=s.STUDENT_ID
        WHERE s.STUDENT_ID=:student_id
    """, {"student_id": student_id})


def get_student_skills(student_id):
    return query_all("""
        SELECT sk.SKILL_ID, sk.CANONICAL_NAME, sk.CATEGORY, ss.PROFICIENCY
        FROM STUDENT_SKILL ss JOIN SKILL sk ON sk.SKILL_ID=ss.SKILL_ID
        WHERE ss.STUDENT_ID=:student_id ORDER BY sk.CANONICAL_NAME
    """, {"student_id": student_id})


def get_student_projects(student_id):
    return query_all("""
        SELECT sp.PROJECT_ID, sp.TITLE, sp.DOMAIN, sp.DESCRIPTION,
               LISTAGG(sk.CANONICAL_NAME, ', ') WITHIN GROUP (ORDER BY sk.CANONICAL_NAME) AS SKILLS
        FROM STUDENT_PROJECT sp
        LEFT JOIN PROJECT_SKILL ps ON ps.PROJECT_ID=sp.PROJECT_ID
        LEFT JOIN SKILL sk ON sk.SKILL_ID=ps.SKILL_ID
        WHERE sp.STUDENT_ID=:student_id
        GROUP BY sp.PROJECT_ID, sp.TITLE, sp.DOMAIN, sp.DESCRIPTION
        ORDER BY sp.TITLE
    """, {"student_id": student_id})


def get_student_certifications(student_id):
    return query_all("""
        SELECT c.CERT_ID, c.CERT_NAME, c.ISSUER, c.CERT_YEAR,
               sk.CANONICAL_NAME AS SKILL_NAME
        FROM STUDENT_CERTIFICATION c LEFT JOIN SKILL sk ON sk.SKILL_ID=c.SKILL_ID
        WHERE c.STUDENT_ID=:student_id ORDER BY c.CERT_YEAR DESC, c.CERT_NAME
    """, {"student_id": student_id})
