/*
  02_database_engine.sql
  Purpose: install seven views, PKG_PLACEMENT, and three triggers in TEST.
  Derived from original source SHA-256: CE462C72F524AB2BF68D8073B18642B28C6FA31142DF51817FB9EDDE4EE07796

  This file intentionally excludes executable validation fixtures, benchmarks,
  index drop/recreate experiments, and top-level test DML from the original file.
  The changes below enforce OPEN-job applications (-20015), normalise duplicate
  application races (-20003), and use OPEN skill-bearing job demand for cohort
  denominator metrics while exposing INCLUDED_STUDENTS.

  SQL*Plus script. Only PLACEMENT_TEST in FREEPDB1, with CURRENT_SCHEMA matching
  the session user and no DBA/PDB_DBA role, is permitted.
*/

SET SERVEROUTPUT ON
SET DEFINE OFF
SET SQLBLANKLINES ON
SET TIMING ON
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK
WHENEVER OSERROR EXIT 1 ROLLBACK

/* INSTALL guard: must execute before CREATE OR REPLACE statements. */
DECLARE
    l_session_user   VARCHAR2(128) := SYS_CONTEXT('USERENV', 'SESSION_USER');
    l_current_schema VARCHAR2(128) := SYS_CONTEXT('USERENV', 'CURRENT_SCHEMA');
    l_container      VARCHAR2(128) := SYS_CONTEXT('USERENV', 'CON_NAME');
    l_forbidden_roles PLS_INTEGER;
BEGIN
    IF l_session_user <> 'PLACEMENT_TEST' THEN
        RAISE_APPLICATION_ERROR(-20950, 'STOP: INSTALL scripts require PLACEMENT_TEST.');
    END IF;

    IF l_current_schema <> l_session_user THEN
        RAISE_APPLICATION_ERROR(-20951, 'STOP: CURRENT_SCHEMA must equal SESSION_USER.');
    END IF;

    IF l_container <> 'FREEPDB1' THEN
        RAISE_APPLICATION_ERROR(-20952, 'STOP: INSTALL scripts require FREEPDB1.');
    END IF;

    SELECT COUNT(*)
      INTO l_forbidden_roles
      FROM SESSION_ROLES
     WHERE ROLE IN ('DBA', 'PDB_DBA');

    IF l_forbidden_roles <> 0 THEN
        RAISE_APPLICATION_ERROR(-20953, 'STOP: INSTALL scripts must not run with DBA/PDB_DBA roles.');
    END IF;

    DBMS_OUTPUT.PUT_LINE('PASS - INSTALL guard: PLACEMENT_TEST @ FREEPDB1.');
END;
/

PROMPT Installing database views, PKG_PLACEMENT, and triggers in TEST.
PROMPT This script contains object definitions only; no test fixtures or benchmarks.

/* Eligibility: all hard rules evaluated, all failures returned. */
CREATE OR REPLACE VIEW V_ELIGIBILITY AS
SELECT
    s.STUDENT_ID,
    s.NAME AS STUDENT_NAME,
    j.JOB_ID,
    jr.ROLE_NAME,
    e.MIN_CGPA,
    e.MAX_BACKLOGS,
    e.GRAD_YEAR,
    e.MIN_TENTH_PCT,
    e.MIN_TWELFTH_PCT,
    CASE
        WHEN (e.MIN_CGPA IS NULL OR s.CGPA >= e.MIN_CGPA)
         AND (e.MAX_BACKLOGS IS NULL OR s.BACKLOGS <= e.MAX_BACKLOGS)
         AND (
              NOT EXISTS (SELECT 1 FROM JOB_ELIGIBLE_PROGRAM ep WHERE ep.JOB_ID = j.JOB_ID)
              OR EXISTS (
                    SELECT 1 FROM JOB_ELIGIBLE_PROGRAM ep
                    WHERE ep.JOB_ID = j.JOB_ID AND ep.PROGRAM_ID = s.PROGRAM_ID
              )
         )
         AND (e.GRAD_YEAR IS NULL OR s.GRAD_YEAR = e.GRAD_YEAR)
         AND (e.MIN_TENTH_PCT IS NULL OR (s.TENTH_PCT IS NOT NULL AND s.TENTH_PCT >= e.MIN_TENTH_PCT))
         AND (e.MIN_TWELFTH_PCT IS NULL OR (s.TWELFTH_PCT IS NOT NULL AND s.TWELFTH_PCT >= e.MIN_TWELFTH_PCT))
        THEN 'ELIGIBLE'
        ELSE 'NOT ELIGIBLE'
    END AS ELIGIBILITY_STATUS,
    TRIM(BOTH ';' FROM
        CASE WHEN e.MIN_CGPA IS NOT NULL AND s.CGPA < e.MIN_CGPA THEN 'CGPA_LOW;' ELSE '' END ||
        CASE WHEN e.MAX_BACKLOGS IS NOT NULL AND s.BACKLOGS > e.MAX_BACKLOGS THEN 'BACKLOGS_HIGH;' ELSE '' END ||
        CASE WHEN EXISTS (SELECT 1 FROM JOB_ELIGIBLE_PROGRAM ep WHERE ep.JOB_ID=j.JOB_ID)
                  AND NOT EXISTS (SELECT 1 FROM JOB_ELIGIBLE_PROGRAM ep WHERE ep.JOB_ID=j.JOB_ID AND ep.PROGRAM_ID=s.PROGRAM_ID)
             THEN 'PROGRAM_NOT_ELIGIBLE;' ELSE '' END ||
        CASE WHEN e.GRAD_YEAR IS NOT NULL AND s.GRAD_YEAR <> e.GRAD_YEAR THEN 'GRAD_YEAR_MISMATCH;' ELSE '' END ||
        CASE WHEN e.MIN_TENTH_PCT IS NOT NULL AND (s.TENTH_PCT IS NULL OR s.TENTH_PCT < e.MIN_TENTH_PCT) THEN 'TENTH_LOW;' ELSE '' END ||
        CASE WHEN e.MIN_TWELFTH_PCT IS NOT NULL AND (s.TWELFTH_PCT IS NULL OR s.TWELFTH_PCT < e.MIN_TWELFTH_PCT) THEN 'TWELFTH_LOW;' ELSE '' END
    ) AS REASON_CODES
FROM STUDENT s
CROSS JOIN JOB j
JOIN JOB_ROLE jr ON jr.ROLE_ID = j.ROLE_ID
JOIN JOB_ELIGIBILITY e ON e.JOB_ID = j.JOB_ID;

/* Skill match: Intermediate/Advanced = 1.0, Beginner = 0.5, Missing = 0. */
CREATE OR REPLACE VIEW V_SKILL_MATCH AS
SELECT
    s.STUDENT_ID,
    j.JOB_ID,
    COUNT(js.SKILL_ID) AS REQUIRED_SKILL_COUNT,
    NVL(SUM(CASE
        WHEN ss.PROFICIENCY IN ('ADVANCED','INTERMEDIATE') THEN 1
        WHEN ss.PROFICIENCY = 'BEGINNER' THEN 0.5
        ELSE 0
    END),0) AS MATCHED_CREDIT_SUM,
    CASE WHEN COUNT(js.SKILL_ID)=0 THEN NULL
         ELSE ROUND(100*NVL(SUM(CASE
            WHEN ss.PROFICIENCY IN ('ADVANCED','INTERMEDIATE') THEN 1
            WHEN ss.PROFICIENCY = 'BEGINNER' THEN 0.5
            ELSE 0
         END),0)/COUNT(js.SKILL_ID),2)
    END AS SKILL_MATCH
FROM STUDENT s
CROSS JOIN JOB j
LEFT JOIN JOB_SKILL js ON js.JOB_ID=j.JOB_ID
LEFT JOIN STUDENT_SKILL ss ON ss.STUDENT_ID=s.STUDENT_ID AND ss.SKILL_ID=js.SKILL_ID
GROUP BY s.STUDENT_ID,j.JOB_ID;

/* Fit includes project + certification evidence. */
CREATE OR REPLACE VIEW V_FIT AS
WITH EVIDENCE AS (
    SELECT DISTINCT sp.STUDENT_ID, ps.SKILL_ID
    FROM STUDENT_PROJECT sp
    JOIN PROJECT_SKILL ps ON ps.PROJECT_ID=sp.PROJECT_ID
    UNION
    SELECT DISTINCT sc.STUDENT_ID, sc.SKILL_ID
    FROM STUDENT_CERTIFICATION sc
    WHERE sc.SKILL_ID IS NOT NULL
),
EV AS (
    SELECT s.STUDENT_ID, j.JOB_ID,
           CASE WHEN COUNT(js.SKILL_ID)=0 THEN 0
                ELSE ROUND(100*COUNT(DISTINCT CASE WHEN e.STUDENT_ID IS NOT NULL THEN js.SKILL_ID END)/COUNT(js.SKILL_ID),2)
           END AS EVIDENCE_SUPPORT
    FROM STUDENT s
    CROSS JOIN JOB j
    LEFT JOIN JOB_SKILL js ON js.JOB_ID=j.JOB_ID
    LEFT JOIN EVIDENCE e ON e.STUDENT_ID=s.STUDENT_ID AND e.SKILL_ID=js.SKILL_ID
    GROUP BY s.STUDENT_ID,j.JOB_ID
),
PM AS (
    SELECT s.STUDENT_ID, j.JOB_ID,
           CASE WHEN EXISTS (SELECT 1 FROM STUDENT_PREF_ROLE pr WHERE pr.STUDENT_ID=s.STUDENT_ID) THEN 1 ELSE 0 END AS ROLE_CHECK,
           CASE WHEN EXISTS (SELECT 1 FROM STUDENT_PREF_ROLE pr WHERE pr.STUDENT_ID=s.STUDENT_ID AND pr.ROLE_ID=j.ROLE_ID) THEN 1 ELSE 0 END AS ROLE_OK,
           CASE WHEN EXISTS (SELECT 1 FROM STUDENT_PREF_LOCATION pl WHERE pl.STUDENT_ID=s.STUDENT_ID)
                     AND j.LOCATION_ID <> (SELECT MIN(l.LOCATION_ID) FROM LOCATION l WHERE LOWER(l.CITY)='unspecified')
                THEN 1 ELSE 0 END AS LOC_CHECK,
           CASE WHEN EXISTS (SELECT 1 FROM STUDENT_PREF_LOCATION pl WHERE pl.STUDENT_ID=s.STUDENT_ID AND pl.LOCATION_ID=j.LOCATION_ID)
                     AND j.LOCATION_ID <> (SELECT MIN(l.LOCATION_ID) FROM LOCATION l WHERE LOWER(l.CITY)='unspecified')
                THEN 1 ELSE 0 END AS LOC_OK,
           CASE WHEN s.MIN_SALARY_LPA IS NOT NULL AND j.SALARY_MAX_LPA IS NOT NULL THEN 1 ELSE 0 END AS SAL_CHECK,
           CASE WHEN s.MIN_SALARY_LPA IS NOT NULL AND j.SALARY_MAX_LPA IS NOT NULL AND j.SALARY_MAX_LPA >= s.MIN_SALARY_LPA THEN 1 ELSE 0 END AS SAL_OK
    FROM STUDENT s CROSS JOIN JOB j
),
P AS (
    SELECT STUDENT_ID, JOB_ID,
           ROLE_CHECK+LOC_CHECK+SAL_CHECK AS CHECKABLE,
           ROLE_OK+LOC_OK+SAL_OK AS SATISFIED,
           CASE WHEN ROLE_CHECK+LOC_CHECK+SAL_CHECK=0 THEN NULL
                ELSE ROUND(100*(ROLE_OK+LOC_OK+SAL_OK)/(ROLE_CHECK+LOC_CHECK+SAL_CHECK),2)
           END AS PREFERENCE_MATCH
    FROM PM
)
SELECT e.STUDENT_ID,e.STUDENT_NAME,e.JOB_ID,e.ROLE_NAME,
       e.ELIGIBILITY_STATUS,e.REASON_CODES,
       sm.REQUIRED_SKILL_COUNT,sm.MATCHED_CREDIT_SUM,sm.SKILL_MATCH,
       ev.EVIDENCE_SUPPORT,p.PREFERENCE_MATCH,
       CASE
         WHEN e.ELIGIBILITY_STATUS <> 'ELIGIBLE' THEN NULL
         WHEN sm.REQUIRED_SKILL_COUNT=0 THEN NULL
         WHEN p.PREFERENCE_MATCH IS NULL THEN ROUND((0.60*sm.SKILL_MATCH+0.20*ev.EVIDENCE_SUPPORT)/0.80,2)
         ELSE ROUND(0.60*sm.SKILL_MATCH+0.20*ev.EVIDENCE_SUPPORT+0.20*p.PREFERENCE_MATCH,2)
       END AS FIT_INDEX,
       CASE
         WHEN e.ELIGIBILITY_STATUS <> 'ELIGIBLE' OR sm.REQUIRED_SKILL_COUNT=0 THEN NULL
         WHEN p.PREFERENCE_MATCH IS NULL AND ROUND((0.60*sm.SKILL_MATCH+0.20*ev.EVIDENCE_SUPPORT)/0.80,2) >= 75 THEN 'Strong'
         WHEN p.PREFERENCE_MATCH IS NULL AND ROUND((0.60*sm.SKILL_MATCH+0.20*ev.EVIDENCE_SUPPORT)/0.80,2) >= 50 THEN 'Moderate'
         WHEN p.PREFERENCE_MATCH IS NULL THEN 'Weak'
         WHEN ROUND(0.60*sm.SKILL_MATCH+0.20*ev.EVIDENCE_SUPPORT+0.20*p.PREFERENCE_MATCH,2) >= 75 THEN 'Strong'
         WHEN ROUND(0.60*sm.SKILL_MATCH+0.20*ev.EVIDENCE_SUPPORT+0.20*p.PREFERENCE_MATCH,2) >= 50 THEN 'Moderate'
         ELSE 'Weak'
       END AS FIT_BAND
FROM V_ELIGIBILITY e
JOIN V_SKILL_MATCH sm ON sm.STUDENT_ID=e.STUDENT_ID AND sm.JOB_ID=e.JOB_ID
JOIN EV ev ON ev.STUDENT_ID=e.STUDENT_ID AND ev.JOB_ID=e.JOB_ID
JOIN P p ON p.STUDENT_ID=e.STUDENT_ID AND p.JOB_ID=e.JOB_ID;

CREATE OR REPLACE VIEW V_SKILL_GAP AS
SELECT e.STUDENT_ID,e.JOB_ID,js.SKILL_ID,sk.CANONICAL_NAME,
       ss.PROFICIENCY,
       CASE WHEN ss.STUDENT_ID IS NULL THEN 'MISSING' ELSE 'PARTIAL' END AS GAP_TYPE
FROM V_ELIGIBILITY e
JOIN JOB_SKILL js ON js.JOB_ID=e.JOB_ID
JOIN SKILL sk ON sk.SKILL_ID=js.SKILL_ID
LEFT JOIN STUDENT_SKILL ss ON ss.STUDENT_ID=e.STUDENT_ID AND ss.SKILL_ID=js.SKILL_ID
WHERE e.ELIGIBILITY_STATUS='ELIGIBLE'
  AND (ss.STUDENT_ID IS NULL OR ss.PROFICIENCY='BEGINNER');

/* Cohort gap: eligible + preferred-role target pairs only. */
/*
  Cohort skill gap: eligible, preferred-role, OPEN job pairs only.
  The denominator is distinct students represented in skill-bearing DEMAND.
  INCLUDED_STUDENTS is exposed as the final output column for the dashboard.
*/
CREATE OR REPLACE VIEW V_COHORT_GAP AS
WITH TARGET_PAIRS AS (
    SELECT DISTINCT e.STUDENT_ID, e.JOB_ID
    FROM V_ELIGIBILITY e
    JOIN JOB j ON j.JOB_ID = e.JOB_ID
    JOIN STUDENT_PREF_ROLE pr
      ON pr.STUDENT_ID = e.STUDENT_ID
     AND pr.ROLE_ID = j.ROLE_ID
    WHERE e.ELIGIBILITY_STATUS = 'ELIGIBLE'
      AND j.STATUS = 'OPEN'
),
DEMAND AS (
    SELECT tp.STUDENT_ID, tp.JOB_ID, js.SKILL_ID
    FROM TARGET_PAIRS tp
    JOIN JOB_SKILL js ON js.JOB_ID = tp.JOB_ID
),
UNMET AS (
    SELECT DISTINCT d.STUDENT_ID, d.JOB_ID, d.SKILL_ID
    FROM DEMAND d
    LEFT JOIN STUDENT_SKILL ss
      ON ss.STUDENT_ID = d.STUDENT_ID
     AND ss.SKILL_ID = d.SKILL_ID
    WHERE ss.STUDENT_ID IS NULL OR ss.PROFICIENCY = 'BEGINNER'
),
D AS (
    SELECT SKILL_ID, COUNT(*) AS DEMAND_PAIRS
    FROM DEMAND
    GROUP BY SKILL_ID
),
U AS (
    SELECT SKILL_ID, COUNT(*) AS UNMET_PAIRS
    FROM UNMET
    GROUP BY SKILL_ID
),
SA AS (
    SELECT SKILL_ID, COUNT(DISTINCT STUDENT_ID) AS STUDENTS_AFFECTED
    FROM UNMET
    GROUP BY SKILL_ID
),
N AS (
    SELECT COUNT(DISTINCT STUDENT_ID) AS INCLUDED_STUDENTS
    FROM DEMAND
)
SELECT
    sk.SKILL_ID,
    sk.CANONICAL_NAME AS SKILL,
    d.DEMAND_PAIRS,
    NVL(u.UNMET_PAIRS, 0) AS UNMET_PAIRS,
    ROUND(100 * NVL(u.UNMET_PAIRS, 0) / NULLIF(d.DEMAND_PAIRS, 0), 2) AS GAP_RATE,
    NVL(sa.STUDENTS_AFFECTED, 0) AS STUDENTS_AFFECTED_COUNT,
    ROUND(100 * NVL(sa.STUDENTS_AFFECTED, 0) / NULLIF(n.INCLUDED_STUDENTS, 0), 2) AS STUDENTS_AFFECTED_PCT,
    n.INCLUDED_STUDENTS AS INCLUDED_STUDENTS
FROM D d
JOIN SKILL sk ON sk.SKILL_ID = d.SKILL_ID
LEFT JOIN U u ON u.SKILL_ID = d.SKILL_ID
LEFT JOIN SA sa ON sa.SKILL_ID = d.SKILL_ID
CROSS JOIN N n;

CREATE OR REPLACE VIEW V_STUDENT_COMPLETENESS AS
SELECT s.STUDENT_ID,
       (CASE WHEN (SELECT COUNT(*) FROM STUDENT_SKILL ss WHERE ss.STUDENT_ID=s.STUDENT_ID) >= 3 THEN 1 ELSE 0 END
       +CASE WHEN EXISTS (SELECT 1 FROM STUDENT_PROJECT p WHERE p.STUDENT_ID=s.STUDENT_ID) THEN 1 ELSE 0 END
       +CASE WHEN EXISTS (SELECT 1 FROM STUDENT_CERTIFICATION c WHERE c.STUDENT_ID=s.STUDENT_ID) THEN 1 ELSE 0 END
       +CASE WHEN EXISTS (SELECT 1 FROM STUDENT_PREF_ROLE r WHERE r.STUDENT_ID=s.STUDENT_ID) THEN 1 ELSE 0 END) AS COMPLETENESS_POINTS
FROM STUDENT s;

CREATE OR REPLACE VIEW V_PLACEMENT_SUMMARY AS
SELECT
  COUNT(DISTINCT a.APPLICATION_ID) AS APPLICATIONS,
  COUNT(DISTINCT CASE WHEN a.STATUS='SELECTED' THEN a.APPLICATION_ID END) AS SELECTED_APPLICATIONS,
  COUNT(DISTINCT CASE WHEN o.STATUS='ACCEPTED' THEN o.OFFER_ID END) AS ACCEPTED_OFFERS,
  COUNT(DISTINCT CASE WHEN o.STATUS='ACCEPTED' THEN a.STUDENT_ID END) AS PLACED_STUDENTS
FROM APPLICATION a
LEFT JOIN OFFER o ON o.APPLICATION_ID=a.APPLICATION_ID;

PROMPT [B] PASS - final derived views created.

PROMPT ================================================================
PROMPT C. FINAL PACKAGE (core procedure bodies)
PROMPT ================================================================

CREATE OR REPLACE PACKAGE PKG_PLACEMENT AS
  PROCEDURE SP_APPLY(p_student_id IN STUDENT.STUDENT_ID%TYPE,
                     p_job_id IN JOB.JOB_ID%TYPE,
                     p_application_id OUT APPLICATION.APPLICATION_ID%TYPE);
  PROCEDURE SP_RECORD_RESULT(p_application_id IN APPLICATION.APPLICATION_ID%TYPE,
                             p_round_id IN RECRUITMENT_ROUND.ROUND_ID%TYPE,
                             p_result IN VARCHAR2);
  PROCEDURE SP_MAKE_OFFER(p_application_id IN APPLICATION.APPLICATION_ID%TYPE,
                          p_ctc_lpa IN OFFER.CTC_LPA%TYPE,
                          p_offer_id OUT OFFER.OFFER_ID%TYPE);
  PROCEDURE SP_RESPOND_OFFER(p_offer_id IN OFFER.OFFER_ID%TYPE,
                             p_decision IN VARCHAR2);
END PKG_PLACEMENT;
/

CREATE OR REPLACE PACKAGE BODY PKG_PLACEMENT AS

  PROCEDURE SP_APPLY(p_student_id IN STUDENT.STUDENT_ID%TYPE,
                     p_job_id IN JOB.JOB_ID%TYPE,
                     p_application_id OUT APPLICATION.APPLICATION_ID%TYPE) IS
    v_elig V_ELIGIBILITY.ELIGIBILITY_STATUS%TYPE;
    v_job_status JOB.STATUS%TYPE;
    v_exists NUMBER;
    v_accepted NUMBER;
    v_locked_student STUDENT.STUDENT_ID%TYPE;
  BEGIN
    SAVEPOINT APPLY_SP;

    /*
      Serialize application creation with offer responses and offer creation
      for this student. The shared lock order begins with STUDENT.
    */
    SELECT STUDENT_ID
      INTO v_locked_student
      FROM STUDENT
     WHERE STUDENT_ID = p_student_id
     FOR UPDATE;

    SELECT STATUS INTO v_job_status
    FROM JOB
    WHERE JOB_ID = p_job_id;

    IF v_job_status <> 'OPEN' THEN
      RAISE_APPLICATION_ERROR(-20015, 'Job is not open for applications');
    END IF;

    SELECT ELIGIBILITY_STATUS INTO v_elig
    FROM V_ELIGIBILITY
    WHERE STUDENT_ID = p_student_id AND JOB_ID = p_job_id;

    IF v_elig <> 'ELIGIBLE' THEN
      RAISE_APPLICATION_ERROR(-20002, 'Student is not eligible for this job');
    END IF;

    SELECT COUNT(*) INTO v_exists
    FROM APPLICATION
    WHERE STUDENT_ID = p_student_id AND JOB_ID = p_job_id;

    IF v_exists > 0 THEN
      RAISE_APPLICATION_ERROR(-20003, 'Duplicate application is not allowed');
    END IF;

    SELECT COUNT(*) INTO v_accepted
    FROM APPLICATION a
    JOIN OFFER o ON o.APPLICATION_ID = a.APPLICATION_ID
    WHERE a.STUDENT_ID = p_student_id AND o.STATUS = 'ACCEPTED';

    IF v_accepted > 0 THEN
      RAISE_APPLICATION_ERROR(-20004, 'Student already has an accepted offer');
    END IF;

    SELECT APPLICATION_SEQ.NEXTVAL INTO p_application_id FROM DUAL;

    INSERT INTO APPLICATION(APPLICATION_ID, STUDENT_ID, JOB_ID, APPLIED_ON, STATUS)
    VALUES (p_application_id, p_student_id, p_job_id, SYSDATE, 'APPLIED');
  EXCEPTION
    WHEN DUP_VAL_ON_INDEX THEN
      ROLLBACK TO APPLY_SP;
      SELECT COUNT(*) INTO v_exists
      FROM APPLICATION
      WHERE STUDENT_ID = p_student_id AND JOB_ID = p_job_id;
      IF v_exists > 0 THEN
        RAISE_APPLICATION_ERROR(-20003, 'Duplicate application is not allowed');
      ELSE
        RAISE;
      END IF;
    WHEN NO_DATA_FOUND THEN
      ROLLBACK TO APPLY_SP;
      RAISE_APPLICATION_ERROR(-20001, 'Student or job does not exist');
    WHEN OTHERS THEN
      ROLLBACK TO APPLY_SP;
      RAISE;
  END;

  PROCEDURE SP_RECORD_RESULT(p_application_id IN APPLICATION.APPLICATION_ID%TYPE,
                             p_round_id IN RECRUITMENT_ROUND.ROUND_ID%TYPE,
                             p_result IN VARCHAR2) IS
    v_status APPLICATION.STATUS%TYPE;
    v_job_application JOB.JOB_ID%TYPE;
    v_job_round JOB.JOB_ID%TYPE;
    v_round_no RECRUITMENT_ROUND.ROUND_NO%TYPE;
    v_max_round_no RECRUITMENT_ROUND.ROUND_NO%TYPE;
    v_prior_unpassed NUMBER;
    v_existing_result NUMBER;
    v_result VARCHAR2(20);
  BEGIN
    /* Normalize and validate input explicitly, including NULL/blank values. */
    v_result := UPPER(TRIM(p_result));

    IF v_result IS NULL OR v_result NOT IN ('SELECTED','REJECTED') THEN
      RAISE_APPLICATION_ERROR(-20005,
        'Result must be SELECTED or REJECTED');
    END IF;

    /* Lock the application so round results for the same application serialize. */
    SELECT a.STATUS, a.JOB_ID, r.JOB_ID, r.ROUND_NO
      INTO v_status, v_job_application, v_job_round, v_round_no
      FROM APPLICATION a
      JOIN RECRUITMENT_ROUND r ON r.ROUND_ID = p_round_id
     WHERE a.APPLICATION_ID = p_application_id
     FOR UPDATE OF a.STATUS;

    IF v_job_application <> v_job_round THEN
      RAISE_APPLICATION_ERROR(-20013,
        'Round does not belong to the application job');
    END IF;

    IF v_status <> 'APPLIED' THEN
      RAISE_APPLICATION_ERROR(-20006,
        'Only APPLIED applications can receive a recruitment result');
    END IF;

    /* A round can receive only one result for a given application. */
    SELECT COUNT(*)
      INTO v_existing_result
      FROM ROUND_RESULT
     WHERE APPLICATION_ID = p_application_id
       AND ROUND_ID = p_round_id;

    IF v_existing_result > 0 THEN
      RAISE_APPLICATION_ERROR(-20017,
        'A result already exists for this application and round');
    END IF;

    /* Enforce the sequence: every earlier round must have been passed. */
    SELECT COUNT(*)
      INTO v_prior_unpassed
      FROM RECRUITMENT_ROUND r
     WHERE r.JOB_ID = v_job_application
       AND r.ROUND_NO < v_round_no
       AND NOT EXISTS (
             SELECT 1
               FROM ROUND_RESULT rr
              WHERE rr.APPLICATION_ID = p_application_id
                AND rr.ROUND_ID = r.ROUND_ID
                AND rr.RESULT = 'SELECTED'
           );

    IF v_prior_unpassed > 0 THEN
      RAISE_APPLICATION_ERROR(-20016,
        'Earlier recruitment rounds must be passed before this round');
    END IF;

    SELECT MAX(ROUND_NO)
      INTO v_max_round_no
      FROM RECRUITMENT_ROUND
     WHERE JOB_ID = v_job_application;

    INSERT INTO ROUND_RESULT(APPLICATION_ID, ROUND_ID, RESULT, RESULT_DATE)
    VALUES (p_application_id, p_round_id, v_result, SYSDATE);

    IF v_result = 'REJECTED' THEN
      /* Rejection at any round ends the application. */
      UPDATE APPLICATION
         SET STATUS = 'REJECTED'
       WHERE APPLICATION_ID = p_application_id;
    ELSIF v_round_no = v_max_round_no THEN
      /* Only selection in the final configured round makes the application SELECTED. */
      UPDATE APPLICATION
         SET STATUS = 'SELECTED'
       WHERE APPLICATION_ID = p_application_id;
    ELSE
      /* Keep status APPLIED after a passed intermediate round so the next round can be recorded. */
      NULL;
    END IF;
  EXCEPTION
    WHEN NO_DATA_FOUND THEN
      RAISE_APPLICATION_ERROR(-20001,
        'Application or round does not exist');
  END;

  PROCEDURE SP_MAKE_OFFER(p_application_id IN APPLICATION.APPLICATION_ID%TYPE,
                          p_ctc_lpa IN OFFER.CTC_LPA%TYPE,
                          p_offer_id OUT OFFER.OFFER_ID%TYPE) IS
    v_status APPLICATION.STATUS%TYPE;
    v_student APPLICATION.STUDENT_ID%TYPE;
    v_initial_student STUDENT.STUDENT_ID%TYPE;
    v_existing NUMBER;
    v_accepted NUMBER;
  BEGIN
    SAVEPOINT OFFER_SP;

    /*
      Read the owning student, then lock STUDENT before locking APPLICATION.
      This uses the same student-first lock order as SP_RESPOND_OFFER and
      SP_APPLY, preventing races with accepted offers and new applications.
    */
    SELECT STUDENT_ID
      INTO v_initial_student
      FROM APPLICATION
     WHERE APPLICATION_ID = p_application_id;

    SELECT STUDENT_ID
      INTO v_student
      FROM STUDENT
     WHERE STUDENT_ID = v_initial_student
     FOR UPDATE;

    SELECT STATUS, STUDENT_ID
      INTO v_status, v_student
      FROM APPLICATION
     WHERE APPLICATION_ID = p_application_id
     FOR UPDATE;

    IF v_student <> v_initial_student THEN
      RAISE_APPLICATION_ERROR(
        -20018,
        'Application owner changed during offer creation; retry the operation'
      );
    END IF;

    IF v_status <> 'SELECTED' THEN
      RAISE_APPLICATION_ERROR(-20007,'Only SELECTED applications can receive an offer');
    END IF;
    IF p_ctc_lpa IS NULL OR p_ctc_lpa < 0 THEN
      RAISE_APPLICATION_ERROR(-20008,'Offer salary must be provided and cannot be negative');
    END IF;
    SELECT COUNT(*) INTO v_existing FROM OFFER WHERE APPLICATION_ID=p_application_id;
    IF v_existing>0 THEN
      RAISE_APPLICATION_ERROR(-20009,'An offer already exists for this application');
    END IF;
    SELECT COUNT(*) INTO v_accepted
    FROM APPLICATION a JOIN OFFER o ON o.APPLICATION_ID=a.APPLICATION_ID
    WHERE a.STUDENT_ID=v_student AND o.STATUS='ACCEPTED';
    IF v_accepted>0 THEN
      RAISE_APPLICATION_ERROR(-20004,'Student already has an accepted offer');
    END IF;
    SELECT OFFER_SEQ.NEXTVAL INTO p_offer_id FROM DUAL;
    INSERT INTO OFFER(OFFER_ID,APPLICATION_ID,CTC_LPA,OFFER_DATE,STATUS)
    VALUES(p_offer_id,p_application_id,p_ctc_lpa,SYSDATE,'OFFERED');
  EXCEPTION
    WHEN NO_DATA_FOUND THEN
      ROLLBACK TO OFFER_SP;
      RAISE_APPLICATION_ERROR(-20001,'Application does not exist');
    WHEN OTHERS THEN
      ROLLBACK TO OFFER_SP;
      RAISE;
  END;

  PROCEDURE SP_RESPOND_OFFER(p_offer_id IN OFFER.OFFER_ID%TYPE,
                             p_decision IN VARCHAR2) IS
    v_status OFFER.STATUS%TYPE;
    v_app APPLICATION.APPLICATION_ID%TYPE;
    v_student STUDENT.STUDENT_ID%TYPE;
    v_already NUMBER;
    v_decision VARCHAR2(20);
  BEGIN
    IF p_offer_id IS NULL THEN
      RAISE_APPLICATION_ERROR(-20001, 'Offer does not exist');
    END IF;

    v_decision := UPPER(TRIM(p_decision));
    IF v_decision IS NULL OR v_decision NOT IN ('ACCEPTED','REJECTED') THEN
      RAISE_APPLICATION_ERROR(-20010, 'Offer decision must be ACCEPTED or REJECTED');
    END IF;

    /* Identify the student before acquiring locks. */
    SELECT a.STUDENT_ID
      INTO v_student
    FROM OFFER o
    JOIN APPLICATION a ON a.APPLICATION_ID = o.APPLICATION_ID
    WHERE o.OFFER_ID = p_offer_id;

    /* Serialize offer responses for this student. */
    SELECT s.STUDENT_ID
      INTO v_student
    FROM STUDENT s
    WHERE s.STUDENT_ID = v_student
    FOR UPDATE;

    /* Re-read and lock the offer after obtaining the student lock.
       Never rely on a status read before waiting for a lock. */
    SELECT o.STATUS, o.APPLICATION_ID
      INTO v_status, v_app
    FROM OFFER o
    WHERE o.OFFER_ID = p_offer_id
    FOR UPDATE;

    IF v_status <> 'OFFERED' THEN
      RAISE_APPLICATION_ERROR(-20011, 'Only OFFERED offers can receive a response');
    END IF;

    SELECT COUNT(*)
      INTO v_already
    FROM APPLICATION a
    JOIN OFFER o ON o.APPLICATION_ID = a.APPLICATION_ID
    WHERE a.STUDENT_ID = v_student
      AND o.STATUS = 'ACCEPTED'
      AND o.OFFER_ID <> p_offer_id;

    IF v_already > 0 AND v_decision = 'ACCEPTED' THEN
      RAISE_APPLICATION_ERROR(-20014, 'Student already has another accepted offer');
    END IF;

    /* Defensive condition: the offer must still be OFFERED. */
    UPDATE OFFER
       SET STATUS = v_decision
     WHERE OFFER_ID = p_offer_id
       AND STATUS = 'OFFERED';

    IF SQL%ROWCOUNT <> 1 THEN
      RAISE_APPLICATION_ERROR(-20011, 'Only OFFERED offers can receive a response');
    END IF;

    IF v_decision = 'REJECTED' THEN
      UPDATE APPLICATION
         SET STATUS = 'REJECTED'
       WHERE APPLICATION_ID = v_app;
    ELSE
      /*
        TRG_OFFER_ACCEPT marks this application's status ACCEPTED and
        withdraws the student's other active applications. Close the
        corresponding competing offer records here, after that trigger runs.
        The row-level trigger does not update OFFER itself, avoiding a
        mutating-table operation.
      */
      UPDATE OFFER
         SET STATUS = 'WITHDRAWN'
       WHERE STATUS = 'OFFERED'
         AND OFFER_ID <> p_offer_id
         AND APPLICATION_ID IN (
           SELECT APPLICATION_ID
           FROM APPLICATION
           WHERE STUDENT_ID = v_student
         );
    END IF;
  EXCEPTION
    WHEN NO_DATA_FOUND THEN
      RAISE_APPLICATION_ERROR(-20001, 'Offer does not exist');
  END;
END PKG_PLACEMENT;
/

PROMPT ================================================================
PROMPT D. TRIGGERS
PROMPT ================================================================

CREATE OR REPLACE TRIGGER TRG_STUDENT_VALIDATE
BEFORE INSERT OR UPDATE OF SEMESTER,PROGRAM_ID ON STUDENT
FOR EACH ROW
DECLARE v_duration PROGRAM.DURATION_SEMESTERS%TYPE;
BEGIN
  SELECT DURATION_SEMESTERS INTO v_duration FROM PROGRAM WHERE PROGRAM_ID=:NEW.PROGRAM_ID;
  IF :NEW.SEMESTER<1 OR :NEW.SEMESTER>v_duration THEN
    RAISE_APPLICATION_ERROR(-20020,'Semester exceeds program duration');
  END IF;
EXCEPTION
  WHEN NO_DATA_FOUND THEN
    RAISE_APPLICATION_ERROR(-20021,'Program does not exist');
END;
/

CREATE OR REPLACE TRIGGER TRG_ROUND_RESULT_CHECK
BEFORE INSERT OR UPDATE OF APPLICATION_ID,ROUND_ID ON ROUND_RESULT
FOR EACH ROW
DECLARE v_app_job JOB.JOB_ID%TYPE; v_round_job JOB.JOB_ID%TYPE;
BEGIN
  SELECT JOB_ID INTO v_app_job FROM APPLICATION WHERE APPLICATION_ID=:NEW.APPLICATION_ID;
  SELECT JOB_ID INTO v_round_job FROM RECRUITMENT_ROUND WHERE ROUND_ID=:NEW.ROUND_ID;
  IF v_app_job<>v_round_job THEN
    RAISE_APPLICATION_ERROR(-20022,'Recruitment round does not belong to application job');
  END IF;
EXCEPTION
  WHEN NO_DATA_FOUND THEN
    RAISE_APPLICATION_ERROR(-20023,'Application or recruitment round does not exist');
END;
/

CREATE OR REPLACE TRIGGER TRG_OFFER_ACCEPT
AFTER UPDATE OF STATUS ON OFFER
FOR EACH ROW
WHEN (NEW.STATUS='ACCEPTED')
BEGIN
  UPDATE APPLICATION SET STATUS='ACCEPTED' WHERE APPLICATION_ID=:NEW.APPLICATION_ID;
  UPDATE APPLICATION
  SET STATUS='WITHDRAWN'
  WHERE STUDENT_ID=(SELECT STUDENT_ID FROM APPLICATION WHERE APPLICATION_ID=:NEW.APPLICATION_ID)
    AND APPLICATION_ID<>:NEW.APPLICATION_ID
    AND STATUS IN ('APPLIED','SELECTED');
END;
/

PROMPT [D] PASS - final package/triggers compiled if no Oracle errors appear.
