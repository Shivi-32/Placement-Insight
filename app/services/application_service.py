import oracledb
from app.db import ensure_writes_enabled, get_db, query_all, query_one


def list_applications(student_id=None):
    return query_all("""
        SELECT a.APPLICATION_ID, a.STUDENT_ID, s.NAME AS STUDENT_NAME,
               a.JOB_ID, j.TITLE AS JOB_TITLE, c.CANONICAL_NAME AS COMPANY_NAME,
               a.APPLIED_ON, a.STATUS AS APPLICATION_STATUS,
               o.OFFER_ID, o.CTC_LPA, o.OFFER_DATE, o.STATUS AS OFFER_STATUS
        FROM APPLICATION a JOIN STUDENT s ON s.STUDENT_ID=a.STUDENT_ID
        JOIN JOB j ON j.JOB_ID=a.JOB_ID JOIN COMPANY c ON c.COMPANY_ID=j.COMPANY_ID
        LEFT JOIN OFFER o ON o.APPLICATION_ID=a.APPLICATION_ID
        WHERE (:student_id IS NULL OR a.STUDENT_ID=:student_id)
        ORDER BY a.APPLIED_ON DESC, a.APPLICATION_ID DESC
    """, {"student_id": student_id or None})

def get_application_student_id(application_id):
    """Return the student linked to an application, or None if missing."""
    row = query_one(
        """
        SELECT STUDENT_ID
        FROM APPLICATION
        WHERE APPLICATION_ID = :application_id
        """,
        {"application_id": application_id},
    )
    return row["student_id"] if row else None


def get_offer_student_id(offer_id):
    """Return the student who owns an offer, or None if missing."""
    row = query_one(
        """
        SELECT a.STUDENT_ID
        FROM OFFER o
        JOIN APPLICATION a
          ON a.APPLICATION_ID = o.APPLICATION_ID
        WHERE o.OFFER_ID = :offer_id
        """,
        {"offer_id": offer_id},
    )
    return row["student_id"] if row else None

def get_application_rounds(application_id):
    return query_all("""
        SELECT r.ROUND_ID, r.ROUND_NO, r.ROUND_TYPE, rr.RESULT, rr.RESULT_DATE
        FROM APPLICATION a JOIN RECRUITMENT_ROUND r ON r.JOB_ID=a.JOB_ID
        LEFT JOIN ROUND_RESULT rr ON rr.APPLICATION_ID=a.APPLICATION_ID AND rr.ROUND_ID=r.ROUND_ID
        WHERE a.APPLICATION_ID=:application_id ORDER BY r.ROUND_NO
    """, {"application_id": application_id})


def _run_write(action):
    conn = get_db()
    try:
        result = action(conn)
        conn.commit()
        return result
    except Exception:
        conn.rollback()
        raise


def create_application(student_id, job_id):
    ensure_writes_enabled()
    def action(conn):
        with conn.cursor() as cur:
            out_id = cur.var(oracledb.DB_TYPE_NUMBER)
            cur.callproc("PKG_PLACEMENT.SP_APPLY", [student_id, job_id, out_id])
            value = out_id.getvalue()
            if value is None:
                raise RuntimeError("Oracle did not return an application ID.")
            return int(value)
    return _run_write(action)


def record_result(application_id, round_id, result):
    ensure_writes_enabled()
    def action(conn):
        with conn.cursor() as cur:
            cur.callproc("PKG_PLACEMENT.SP_RECORD_RESULT", [application_id, round_id, result])
    _run_write(action)


def make_offer(application_id, salary_lpa):
    ensure_writes_enabled()
    def action(conn):
        with conn.cursor() as cur:
            out_id = cur.var(oracledb.DB_TYPE_NUMBER)
            cur.callproc("PKG_PLACEMENT.SP_MAKE_OFFER", [application_id, salary_lpa, out_id])
            value = out_id.getvalue()
            if value is None:
                raise RuntimeError("Oracle did not return an offer ID.")
            return int(value)
    return _run_write(action)


def respond_to_offer(offer_id, decision):
    ensure_writes_enabled()
    def action(conn):
        with conn.cursor() as cur:
            cur.callproc("PKG_PLACEMENT.SP_RESPOND_OFFER", [offer_id, decision])
    _run_write(action)
