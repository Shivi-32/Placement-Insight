SET SERVEROUTPUT ON
SET DEFINE OFF
SET SQLBLANKLINES ON
SET LINESIZE 180

WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK

PROMPT
PROMPT ================================================
PROMPT PLACEMENT INSIGHT - ELIGIBILITY TESTS
PROMPT ================================================
PROMPT

DECLARE
    l_user       VARCHAR2(128);
    l_schema     VARCHAR2(128);
    l_container  VARCHAR2(128);
    l_bad_roles  PLS_INTEGER;
BEGIN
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
END;
/

DECLARE
    l_original_cgpa       STUDENT.CGPA%TYPE;
    l_original_backlogs   STUDENT.BACKLOGS%TYPE;
    l_original_grad_year  STUDENT.GRAD_YEAR%TYPE;
    l_original_tenth      STUDENT.TENTH_PCT%TYPE;
    l_original_twelfth    STUDENT.TWELFTH_PCT%TYPE;
    l_original_program    STUDENT.PROGRAM_ID%TYPE;
    l_original_semester   STUDENT.SEMESTER%TYPE;

    l_current_cgpa       STUDENT.CGPA%TYPE;
    l_current_backlogs   STUDENT.BACKLOGS%TYPE;
    l_current_grad_year  STUDENT.GRAD_YEAR%TYPE;
    l_current_tenth      STUDENT.TENTH_PCT%TYPE;
    l_current_twelfth    STUDENT.TWELFTH_PCT%TYPE;
    l_current_program    STUDENT.PROGRAM_ID%TYPE;
    l_current_semester   STUDENT.SEMESTER%TYPE;

    l_actual_status  V_ELIGIBILITY.ELIGIBILITY_STATUS%TYPE;
    l_actual_reason  V_ELIGIBILITY.REASON_CODES%TYPE;

    PROCEDURE assert_eligibility(
        p_label            IN VARCHAR2,
        p_job_id           IN VARCHAR2,
        p_expected_status  IN VARCHAR2,
        p_expected_reason  IN VARCHAR2
    ) IS
    BEGIN
        SELECT ELIGIBILITY_STATUS, REASON_CODES
          INTO l_actual_status, l_actual_reason
          FROM V_ELIGIBILITY
         WHERE STUDENT_ID = 'S002'
           AND JOB_ID = p_job_id;

        IF l_actual_status <> p_expected_status
           OR NVL(l_actual_reason, CHR(1))
              <> NVL(p_expected_reason, CHR(1))
        THEN
            RAISE_APPLICATION_ERROR(
                -20961,
                'FAIL - ' || p_label || ' / ' || p_job_id
                || ': actual status=' || l_actual_status
                || ', actual reason='
                || NVL(l_actual_reason, '<NULL>')
                || ', expected status=' || p_expected_status
                || ', expected reason='
                || NVL(p_expected_reason, '<NULL>')
            );
        END IF;

        DBMS_OUTPUT.PUT_LINE(
            'PASS - ' || p_label || ' / ' || p_job_id
        );
    END assert_eligibility;

BEGIN
    -- Verify the known baseline before making any changes.
    SELECT
        CGPA,
        BACKLOGS,
        GRAD_YEAR,
        TENTH_PCT,
        TWELFTH_PCT,
        PROGRAM_ID,
        SEMESTER
    INTO
        l_original_cgpa,
        l_original_backlogs,
        l_original_grad_year,
        l_original_tenth,
        l_original_twelfth,
        l_original_program,
        l_original_semester
    FROM STUDENT
    WHERE STUDENT_ID = 'S002';

    IF l_original_cgpa <> 8.2
       OR l_original_backlogs <> 0
       OR l_original_grad_year <> 2030
       OR l_original_tenth <> 88
       OR l_original_twelfth <> 87
       OR l_original_program <> 1
       OR l_original_semester <> 3
    THEN
        RAISE_APPLICATION_ERROR(
            -20954,
            'STOP: S002 baseline differs from expected test data.'
        );
    END IF;

    SAVEPOINT eligibility_probe_start;

    BEGIN
        ------------------------------------------------
        -- Test 1: Minimum CGPA
        ------------------------------------------------
        UPDATE STUDENT
           SET CGPA = 6.9
         WHERE STUDENT_ID = 'S002';

        assert_eligibility(
            'CGPA', 'J001', 'NOT ELIGIBLE', 'CGPA_LOW'
        );
        assert_eligibility(
            'CGPA', 'J002', 'NOT ELIGIBLE', 'CGPA_LOW'
        );
        assert_eligibility(
            'CGPA', 'J003', 'ELIGIBLE', NULL
        );

        ROLLBACK TO eligibility_probe_start;

        ------------------------------------------------
        -- Test 2: Maximum backlogs
        ------------------------------------------------
        UPDATE STUDENT
           SET BACKLOGS = 3
         WHERE STUDENT_ID = 'S002';

        assert_eligibility(
            'BACKLOGS', 'J001',
            'NOT ELIGIBLE', 'BACKLOGS_HIGH'
        );
        assert_eligibility(
            'BACKLOGS', 'J002',
            'NOT ELIGIBLE', 'BACKLOGS_HIGH'
        );
        assert_eligibility(
            'BACKLOGS', 'J003', 'ELIGIBLE', NULL
        );

        ROLLBACK TO eligibility_probe_start;

        ------------------------------------------------
        -- Test 3: Graduation year
        ------------------------------------------------
        UPDATE STUDENT
           SET GRAD_YEAR = 2031
         WHERE STUDENT_ID = 'S002';

        assert_eligibility(
            'GRAD_YEAR', 'J001',
            'NOT ELIGIBLE', 'GRAD_YEAR_MISMATCH'
        );
        assert_eligibility(
            'GRAD_YEAR', 'J002',
            'NOT ELIGIBLE', 'GRAD_YEAR_MISMATCH'
        );
        assert_eligibility(
            'GRAD_YEAR', 'J003',
            'NOT ELIGIBLE', 'GRAD_YEAR_MISMATCH'
        );

        ROLLBACK TO eligibility_probe_start;

        ------------------------------------------------
        -- Test 4: Tenth percentage
        ------------------------------------------------
        UPDATE STUDENT
           SET TENTH_PCT = 69
         WHERE STUDENT_ID = 'S002';

        assert_eligibility(
            'TENTH_PCT', 'J001',
            'NOT ELIGIBLE', 'TENTH_LOW'
        );
        assert_eligibility(
            'TENTH_PCT', 'J002',
            'NOT ELIGIBLE', 'TENTH_LOW'
        );
        assert_eligibility(
            'TENTH_PCT', 'J003', 'ELIGIBLE', NULL
        );

        ROLLBACK TO eligibility_probe_start;

        ------------------------------------------------
        -- Test 5: Twelfth percentage
        ------------------------------------------------
        UPDATE STUDENT
           SET TWELFTH_PCT = 72
         WHERE STUDENT_ID = 'S002';

        assert_eligibility(
            'TWELFTH_PCT', 'J001', 'ELIGIBLE', NULL
        );
        assert_eligibility(
            'TWELFTH_PCT', 'J002',
            'NOT ELIGIBLE', 'TWELFTH_LOW'
        );
        assert_eligibility(
            'TWELFTH_PCT', 'J003', 'ELIGIBLE', NULL
        );

        ROLLBACK TO eligibility_probe_start;

        ------------------------------------------------
        -- Test 6: Eligible degree program
        ------------------------------------------------
        UPDATE STUDENT
           SET PROGRAM_ID = 2
         WHERE STUDENT_ID = 'S002';

        assert_eligibility(
            'PROGRAM', 'J001',
            'NOT ELIGIBLE', 'PROGRAM_NOT_ELIGIBLE'
        );
        assert_eligibility(
            'PROGRAM', 'J002',
            'NOT ELIGIBLE', 'PROGRAM_NOT_ELIGIBLE'
        );
        assert_eligibility(
            'PROGRAM', 'J003', 'ELIGIBLE', NULL
        );

        ROLLBACK TO eligibility_probe_start;

        ------------------------------------------------
        -- Verify that the complete baseline is restored.
        ------------------------------------------------
        SELECT
            CGPA,
            BACKLOGS,
            GRAD_YEAR,
            TENTH_PCT,
            TWELFTH_PCT,
            PROGRAM_ID,
            SEMESTER
        INTO
            l_current_cgpa,
            l_current_backlogs,
            l_current_grad_year,
            l_current_tenth,
            l_current_twelfth,
            l_current_program,
            l_current_semester
        FROM STUDENT
        WHERE STUDENT_ID = 'S002';

        IF l_current_cgpa <> l_original_cgpa
           OR l_current_backlogs <> l_original_backlogs
           OR l_current_grad_year <> l_original_grad_year
           OR l_current_tenth <> l_original_tenth
           OR l_current_twelfth <> l_original_twelfth
           OR l_current_program <> l_original_program
           OR l_current_semester <> l_original_semester
        THEN
            RAISE_APPLICATION_ERROR(
                -20962,
                'FAIL - S002 original data was not restored.'
            );
        END IF;

        DBMS_OUTPUT.PUT_LINE(
            'PASS - All six eligibility probes completed.'
        );
        DBMS_OUTPUT.PUT_LINE(
            'PASS - All 18 eligibility assertions succeeded.'
        );
        DBMS_OUTPUT.PUT_LINE(
            'PASS - S002 original values were restored.'
        );

    EXCEPTION
        WHEN OTHERS THEN
            ROLLBACK TO eligibility_probe_start;
            DBMS_OUTPUT.PUT_LINE(
                'FAIL - Eligibility probes aborted; '
                || 'temporary changes rolled back.'
            );
            RAISE;
    END;
END;
/