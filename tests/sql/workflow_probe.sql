SET SERVEROUTPUT ON
SET DEFINE OFF
SET SQLBLANKLINES ON
SET LINESIZE 180

WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK

PROMPT
PROMPT ================================================
PROMPT PLACEMENT INSIGHT - WORKFLOW INTEGRATION TEST
PROMPT ================================================
PROMPT

SAVEPOINT workflow_probe_start;

DECLARE
    l_user          VARCHAR2(128);
    l_schema        VARCHAR2(128);
    l_container     VARCHAR2(128);
    l_bad_roles     PLS_INTEGER;

    l_existing_apps PLS_INTEGER;
    l_round_count   PLS_INTEGER;
    l_round_id      RECRUITMENT_ROUND.ROUND_ID%TYPE;
    l_job_status    JOB.STATUS%TYPE;

    l_accept_app_id APPLICATION.APPLICATION_ID%TYPE;
    l_accept_offer_id OFFER.OFFER_ID%TYPE;
    l_reject_app_id APPLICATION.APPLICATION_ID%TYPE;
    l_reject_offer_id OFFER.OFFER_ID%TYPE;

    l_app_status    APPLICATION.STATUS%TYPE;
    l_offer_status  OFFER.STATUS%TYPE;
    l_remaining_apps PLS_INTEGER;
    l_remaining_offers PLS_INTEGER;
    l_remaining_results PLS_INTEGER;

BEGIN
    ----------------------------------------------------
    -- Database safety guard
    ----------------------------------------------------
    l_user := SYS_CONTEXT('USERENV', 'SESSION_USER');
    l_schema := SYS_CONTEXT('USERENV', 'CURRENT_SCHEMA');
    l_container := SYS_CONTEXT('USERENV', 'CON_NAME');

    IF l_user <> 'PLACEMENT_TEST' THEN
        RAISE_APPLICATION_ERROR(-20950,
            'STOP: Expected PLACEMENT_TEST.');
    END IF;

    IF l_schema <> l_user THEN
        RAISE_APPLICATION_ERROR(-20951,
            'STOP: CURRENT_SCHEMA must match SESSION_USER.');
    END IF;

    IF l_container <> 'FREEPDB1' THEN
        RAISE_APPLICATION_ERROR(-20952,
            'STOP: Expected FREEPDB1.');
    END IF;

    SELECT COUNT(*)
      INTO l_bad_roles
      FROM SESSION_ROLES
     WHERE ROLE IN ('DBA', 'PDB_DBA');

    IF l_bad_roles <> 0 THEN
        RAISE_APPLICATION_ERROR(-20953,
            'STOP: DBA/PDB_DBA roles are not permitted.');
    END IF;

    DBMS_OUTPUT.PUT_LINE(
        'PASS - Database guard: PLACEMENT_TEST @ FREEPDB1.'
    );

    ----------------------------------------------------
    -- Ensure our test students have no existing apps.
    -- Never use these students if this check fails.
    ----------------------------------------------------
    SELECT COUNT(*)
      INTO l_existing_apps
      FROM APPLICATION
     WHERE STUDENT_ID IN ('S002', 'S004');

    IF l_existing_apps <> 0 THEN
        RAISE_APPLICATION_ERROR(
            -20964,
            'STOP: S002 or S004 already has an application.'
        );
    END IF;

    ----------------------------------------------------
    -- Confirm J003 is open and has exactly one
    -- configured first recruitment round.
    ----------------------------------------------------
    SELECT STATUS
      INTO l_job_status
      FROM JOB
     WHERE JOB_ID = 'J003';

    IF l_job_status <> 'OPEN' THEN
        RAISE_APPLICATION_ERROR(
            -20965,
            'STOP: J003 is not open.'
        );
    END IF;

    SELECT COUNT(*), MIN(ROUND_ID)
      INTO l_round_count, l_round_id
      FROM RECRUITMENT_ROUND
     WHERE JOB_ID = 'J003'
       AND ROUND_NO = 1;

    IF l_round_count <> 1 THEN
        RAISE_APPLICATION_ERROR(
            -20966,
            'STOP: Expected exactly one first round for J003.'
        );
    END IF;

    ----------------------------------------------------
    -- Scenario A: Application -> selected -> offer
    -- -> acceptance.
    ----------------------------------------------------
    PKG_PLACEMENT.SP_APPLY(
        'S002',
        'J003',
        l_accept_app_id
    );

    PKG_PLACEMENT.SP_RECORD_RESULT(
        l_accept_app_id,
        l_round_id,
        'SELECTED'
    );

    SELECT STATUS
      INTO l_app_status
      FROM APPLICATION
     WHERE APPLICATION_ID = l_accept_app_id;

    IF l_app_status <> 'SELECTED' THEN
        RAISE_APPLICATION_ERROR(
            -20967,
            'FAIL: Application was not selected after its round.'
        );
    END IF;

    PKG_PLACEMENT.SP_MAKE_OFFER(
        l_accept_app_id,
        6.0,
        l_accept_offer_id
    );

    SELECT STATUS
      INTO l_offer_status
      FROM OFFER
     WHERE OFFER_ID = l_accept_offer_id;

    IF l_offer_status <> 'OFFERED' THEN
        RAISE_APPLICATION_ERROR(
            -20968,
            'FAIL: New offer did not start as OFFERED.'
        );
    END IF;

    PKG_PLACEMENT.SP_RESPOND_OFFER(
        l_accept_offer_id,
        'ACCEPTED'
    );

    SELECT STATUS
      INTO l_app_status
      FROM APPLICATION
     WHERE APPLICATION_ID = l_accept_app_id;

    SELECT STATUS
      INTO l_offer_status
      FROM OFFER
     WHERE OFFER_ID = l_accept_offer_id;

    IF l_app_status <> 'ACCEPTED'
       OR l_offer_status <> 'ACCEPTED'
    THEN
        RAISE_APPLICATION_ERROR(
            -20969,
            'FAIL: Acceptance workflow produced unexpected statuses.'
        );
    END IF;

    DBMS_OUTPUT.PUT_LINE(
        'PASS - Acceptance workflow: application and offer ACCEPTED.'
    );

    ----------------------------------------------------
    -- Scenario B: Application -> selected -> offer
    -- -> rejection.
    ----------------------------------------------------
    PKG_PLACEMENT.SP_APPLY(
        'S004',
        'J003',
        l_reject_app_id
    );

    PKG_PLACEMENT.SP_RECORD_RESULT(
        l_reject_app_id,
        l_round_id,
        'SELECTED'
    );

    SELECT STATUS
      INTO l_app_status
      FROM APPLICATION
     WHERE APPLICATION_ID = l_reject_app_id;

    IF l_app_status <> 'SELECTED' THEN
        RAISE_APPLICATION_ERROR(
            -20970,
            'FAIL: Rejection-test application was not selected.'
        );
    END IF;

    PKG_PLACEMENT.SP_MAKE_OFFER(
        l_reject_app_id,
        6.0,
        l_reject_offer_id
    );

    SELECT STATUS
      INTO l_offer_status
      FROM OFFER
     WHERE OFFER_ID = l_reject_offer_id;

    IF l_offer_status <> 'OFFERED' THEN
        RAISE_APPLICATION_ERROR(
            -20971,
            'FAIL: Rejection-test offer did not start as OFFERED.'
        );
    END IF;

    PKG_PLACEMENT.SP_RESPOND_OFFER(
        l_reject_offer_id,
        'REJECTED'
    );

    SELECT STATUS
      INTO l_app_status
      FROM APPLICATION
     WHERE APPLICATION_ID = l_reject_app_id;

    SELECT STATUS
      INTO l_offer_status
      FROM OFFER
     WHERE OFFER_ID = l_reject_offer_id;

    IF l_app_status <> 'REJECTED'
       OR l_offer_status <> 'REJECTED'
    THEN
        RAISE_APPLICATION_ERROR(
            -20972,
            'FAIL: Rejection workflow produced unexpected statuses.'
        );
    END IF;

    DBMS_OUTPUT.PUT_LINE(
        'PASS - Rejection workflow: application and offer REJECTED.'
    );

    ----------------------------------------------------
    -- Roll back every test-created record.
    ----------------------------------------------------
    ROLLBACK TO workflow_probe_start;

    SELECT COUNT(*)
      INTO l_remaining_apps
      FROM APPLICATION
     WHERE STUDENT_ID IN ('S002', 'S004');

    SELECT COUNT(*)
      INTO l_remaining_offers
      FROM OFFER o
      JOIN APPLICATION a
        ON a.APPLICATION_ID = o.APPLICATION_ID
     WHERE a.STUDENT_ID IN ('S002', 'S004');

    SELECT COUNT(*)
      INTO l_remaining_results
      FROM ROUND_RESULT rr
      JOIN APPLICATION a
        ON a.APPLICATION_ID = rr.APPLICATION_ID
     WHERE a.STUDENT_ID IN ('S002', 'S004');

    IF l_remaining_apps <> 0
       OR l_remaining_offers <> 0
       OR l_remaining_results <> 0
    THEN
        RAISE_APPLICATION_ERROR(
            -20973,
            'FAIL: Temporary workflow records remain after rollback.'
        );
    END IF;

    DBMS_OUTPUT.PUT_LINE(
        'PASS - All temporary application, result, and offer records rolled back.'
    );

    DBMS_OUTPUT.PUT_LINE(
        'PASS - Both placement workflow scenarios completed.'
    );

EXCEPTION
    WHEN OTHERS THEN
        ROLLBACK TO workflow_probe_start;

        DBMS_OUTPUT.PUT_LINE(
            'FAIL - Workflow probe aborted; temporary test changes rolled back.'
        );

        RAISE;
END;
/