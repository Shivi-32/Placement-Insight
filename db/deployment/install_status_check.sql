/*
  install_status_check.sql
  Purpose: read-only verification after 01_schema_and_golden_seed.sql and
  02_database_engine.sql have completed successfully.

  Allowed target: PLACEMENT_TEST @ FREEPDB1, CURRENT_SCHEMA=PLACEMENT_TEST,
  with neither DBA nor PDB_DBA enabled. This script performs no DDL or DML.
*/

SET SERVEROUTPUT ON
SET DEFINE OFF
SET PAGESIZE 100
SET LINESIZE 180
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK
WHENEVER OSERROR EXIT 1 ROLLBACK

/* Begin a read-only transaction before validating the session. */
SET TRANSACTION READ ONLY;

/* Verify the session before reporting database status. */
DECLARE
    l_session_user   VARCHAR2(128) := SYS_CONTEXT('USERENV', 'SESSION_USER');
    l_current_schema VARCHAR2(128) := SYS_CONTEXT('USERENV', 'CURRENT_SCHEMA');
    l_container      VARCHAR2(128) := SYS_CONTEXT('USERENV', 'CON_NAME');
    l_forbidden_roles PLS_INTEGER;
BEGIN
    IF l_session_user <> 'PLACEMENT_TEST' THEN
        RAISE_APPLICATION_ERROR(-20960, 'STOP: status check requires PLACEMENT_TEST.');
    END IF;

    IF l_current_schema <> l_session_user THEN
        RAISE_APPLICATION_ERROR(-20961, 'STOP: CURRENT_SCHEMA must equal SESSION_USER.');
    END IF;

    IF l_container <> 'FREEPDB1' THEN
        RAISE_APPLICATION_ERROR(-20962, 'STOP: status check requires FREEPDB1.');
    END IF;

    SELECT COUNT(*)
      INTO l_forbidden_roles
      FROM SESSION_ROLES
     WHERE ROLE IN ('DBA', 'PDB_DBA');

    IF l_forbidden_roles <> 0 THEN
        RAISE_APPLICATION_ERROR(-20963, 'STOP: status check must not run with DBA/PDB_DBA roles.');
    END IF;

    DBMS_OUTPUT.PUT_LINE('PASS - READONLY guard: PLACEMENT_TEST @ FREEPDB1.');
END;
/

DECLARE
    l_count PLS_INTEGER;

    PROCEDURE assert_count(
        p_label    IN VARCHAR2,
        p_actual   IN PLS_INTEGER,
        p_expected IN PLS_INTEGER
    ) IS
    BEGIN
        IF p_actual <> p_expected THEN
            RAISE_APPLICATION_ERROR(
                -20970,
                p_label || ': expected ' || p_expected || ', found ' || p_actual
            );
        END IF;
        DBMS_OUTPUT.PUT_LINE('PASS - ' || p_label || ' = ' || p_actual);
    END assert_count;
BEGIN
    SELECT COUNT(*) INTO l_count FROM USER_TABLES;
    assert_count('total tables', l_count, 24);

    SELECT COUNT(*) INTO l_count FROM USER_SEQUENCES;
    assert_count('total sequences', l_count, 2);

    SELECT COUNT(*) INTO l_count
    FROM USER_VIEWS
    WHERE VIEW_NAME IN (
        'V_ELIGIBILITY', 'V_SKILL_MATCH', 'V_FIT', 'V_SKILL_GAP',
        'V_COHORT_GAP', 'V_STUDENT_COMPLETENESS', 'V_PLACEMENT_SUMMARY'
    );
    assert_count('expected views', l_count, 7);

    SELECT COUNT(*) INTO l_count
    FROM USER_OBJECTS
    WHERE OBJECT_NAME = 'PKG_PLACEMENT'
      AND OBJECT_TYPE IN ('PACKAGE', 'PACKAGE BODY')
      AND STATUS = 'VALID';
    assert_count('valid package specification and body', l_count, 2);

    SELECT COUNT(*) INTO l_count
    FROM USER_TRIGGERS
    WHERE TRIGGER_NAME IN (
        'TRG_STUDENT_VALIDATE', 'TRG_ROUND_RESULT_CHECK', 'TRG_OFFER_ACCEPT'
    ) AND STATUS = 'ENABLED';
    assert_count('expected enabled triggers', l_count, 3);

    SELECT COUNT(*) INTO l_count
    FROM USER_OBJECTS
    WHERE OBJECT_TYPE IN ('VIEW', 'PACKAGE', 'PACKAGE BODY', 'TRIGGER')
      AND STATUS <> 'VALID';
    assert_count('invalid views/packages/triggers', l_count, 0);

    SELECT COUNT(*) INTO l_count FROM USER_ERRORS;
    assert_count('compilation errors', l_count, 0);

    SELECT COUNT(*) INTO l_count FROM STUDENT;
    assert_count('golden students', l_count, 6);

    SELECT COUNT(*) INTO l_count FROM JOB;
    assert_count('golden jobs', l_count, 3);

    SELECT COUNT(*) INTO l_count FROM FIT_CONFIG;
    assert_count('fit configuration rows', l_count, 8);

    DBMS_OUTPUT.PUT_LINE('PASS - installation status checks completed.');
END;
/

PROMPT === TABLE INVENTORY ===
SELECT TABLE_NAME
FROM USER_TABLES
ORDER BY TABLE_NAME;

PROMPT === REQUIRED OBJECT STATUS ===
SELECT OBJECT_TYPE, OBJECT_NAME, STATUS
FROM USER_OBJECTS
WHERE OBJECT_NAME IN (
    'V_ELIGIBILITY', 'V_SKILL_MATCH', 'V_FIT', 'V_SKILL_GAP',
    'V_COHORT_GAP', 'V_STUDENT_COMPLETENESS', 'V_PLACEMENT_SUMMARY',
    'PKG_PLACEMENT', 'TRG_STUDENT_VALIDATE', 'TRG_ROUND_RESULT_CHECK',
    'TRG_OFFER_ACCEPT'
)
ORDER BY OBJECT_TYPE, OBJECT_NAME;

PROMPT === COHORT OUTPUT CONTRACT ===
SELECT COLUMN_ID, COLUMN_NAME, DATA_TYPE
FROM USER_TAB_COLUMNS
WHERE TABLE_NAME = 'V_COHORT_GAP'
ORDER BY COLUMN_ID;

ROLLBACK;
PROMPT PASS - read-only installation status check finished.
