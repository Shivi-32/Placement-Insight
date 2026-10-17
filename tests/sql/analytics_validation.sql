SET SERVEROUTPUT ON
SET DEFINE OFF
SET SQLBLANKLINES ON
SET LINESIZE 220
SET PAGESIZE 100

WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK

PROMPT
PROMPT ================================================
PROMPT PLACEMENT INSIGHT - ANALYTICS VALIDATION
PROMPT ================================================
PROMPT

-- Safety guard: allow only the intended TEST schema.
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
        RAISE_APPLICATION_ERROR(
            -20950,
            'STOP: Expected PLACEMENT_TEST.'
        );
    END IF;

    IF l_schema <> l_user THEN
        RAISE_APPLICATION_ERROR(
            -20951,
            'STOP: CURRENT_SCHEMA must match SESSION_USER.'
        );
    END IF;

    IF l_container <> 'FREEPDB1' THEN
        RAISE_APPLICATION_ERROR(
            -20952,
            'STOP: Expected FREEPDB1.'
        );
    END IF;

    SELECT COUNT(*)
      INTO l_bad_roles
      FROM SESSION_ROLES
     WHERE ROLE IN ('DBA', 'PDB_DBA');

    IF l_bad_roles <> 0 THEN
        RAISE_APPLICATION_ERROR(
            -20953,
            'STOP: DBA/PDB_DBA roles are not permitted.'
        );
    END IF;

    DBMS_OUTPUT.PUT_LINE(
        'PASS - Database guard: PLACEMENT_TEST @ FREEPDB1.'
    );
END;
/

DECLARE
    l_skill_mismatches       PLS_INTEGER := 0;
    l_eligibility_mismatches PLS_INTEGER := 0;
    l_fit_mismatches         PLS_INTEGER := 0;
    l_gap_mismatches         PLS_INTEGER := 0;

    l_skill_rows             PLS_INTEGER := 0;
    l_eligibility_rows       PLS_INTEGER := 0;
    l_fit_rows               PLS_INTEGER := 0;
    l_gap_rows               PLS_INTEGER := 0;

BEGIN
    ----------------------------------------------------
    -- 1. Validate V_SKILL_MATCH against base tables.
    ----------------------------------------------------
    WITH RAW_SKILL_MATCH AS (
        SELECT
            s.STUDENT_ID,
            j.JOB_ID,
            COUNT(js.SKILL_ID) AS REQUIRED_SKILL_COUNT,
            NVL(
                SUM(
                    CASE
                        WHEN ss.PROFICIENCY IN (
                            'ADVANCED', 'INTERMEDIATE'
                        ) THEN 1
                        WHEN ss.PROFICIENCY = 'BEGINNER' THEN 0.5
                        ELSE 0
                    END
                ),
                0
            ) AS MATCHED_CREDIT_SUM
        FROM STUDENT s
        CROSS JOIN JOB j
        LEFT JOIN JOB_SKILL js
            ON js.JOB_ID = j.JOB_ID
        LEFT JOIN STUDENT_SKILL ss
            ON ss.STUDENT_ID = s.STUDENT_ID
           AND ss.SKILL_ID = js.SKILL_ID
        GROUP BY s.STUDENT_ID, j.JOB_ID
    )
    SELECT COUNT(*)
      INTO l_skill_mismatches
      FROM RAW_SKILL_MATCH r
      FULL OUTER JOIN V_SKILL_MATCH v
        ON v.STUDENT_ID = r.STUDENT_ID
       AND v.JOB_ID = r.JOB_ID
     WHERE r.STUDENT_ID IS NULL
        OR v.STUDENT_ID IS NULL
        OR r.REQUIRED_SKILL_COUNT <> v.REQUIRED_SKILL_COUNT
        OR r.MATCHED_CREDIT_SUM <> v.MATCHED_CREDIT_SUM
        OR (
            r.REQUIRED_SKILL_COUNT = 0
            AND v.SKILL_MATCH IS NOT NULL
        )
        OR (
            r.REQUIRED_SKILL_COUNT > 0
            AND (
                v.SKILL_MATCH IS NULL
                OR v.SKILL_MATCH <> ROUND(
                    100 * r.MATCHED_CREDIT_SUM
                    / NULLIF(r.REQUIRED_SKILL_COUNT, 0),
                    2
                )
            )
        );

    SELECT COUNT(*)
      INTO l_skill_rows
      FROM V_SKILL_MATCH;

    ----------------------------------------------------
    -- 2. Validate V_ELIGIBILITY and REASON_CODES.
    ----------------------------------------------------
    WITH RAW_ELIGIBILITY AS (
        SELECT
            s.STUDENT_ID,
            j.JOB_ID,
            CASE
                WHEN (
                    e.MIN_CGPA IS NULL
                    OR s.CGPA >= e.MIN_CGPA
                )
                 AND (
                    e.MAX_BACKLOGS IS NULL
                    OR s.BACKLOGS <= e.MAX_BACKLOGS
                )
                 AND (
                    NOT EXISTS (
                        SELECT 1
                        FROM JOB_ELIGIBLE_PROGRAM ep
                        WHERE ep.JOB_ID = j.JOB_ID
                    )
                    OR EXISTS (
                        SELECT 1
                        FROM JOB_ELIGIBLE_PROGRAM ep
                        WHERE ep.JOB_ID = j.JOB_ID
                          AND ep.PROGRAM_ID = s.PROGRAM_ID
                    )
                )
                 AND (
                    e.GRAD_YEAR IS NULL
                    OR s.GRAD_YEAR = e.GRAD_YEAR
                )
                 AND (
                    e.MIN_TENTH_PCT IS NULL
                    OR (
                        s.TENTH_PCT IS NOT NULL
                        AND s.TENTH_PCT >= e.MIN_TENTH_PCT
                    )
                )
                 AND (
                    e.MIN_TWELFTH_PCT IS NULL
                    OR (
                        s.TWELFTH_PCT IS NOT NULL
                        AND s.TWELFTH_PCT >= e.MIN_TWELFTH_PCT
                    )
                )
                THEN 'ELIGIBLE'
                ELSE 'NOT ELIGIBLE'
            END AS EXPECTED_STATUS,

            TRIM(
                BOTH ';' FROM
                    CASE
                        WHEN e.MIN_CGPA IS NOT NULL
                         AND s.CGPA < e.MIN_CGPA
                        THEN 'CGPA_LOW;'
                        ELSE ''
                    END
                    ||
                    CASE
                        WHEN e.MAX_BACKLOGS IS NOT NULL
                         AND s.BACKLOGS > e.MAX_BACKLOGS
                        THEN 'BACKLOGS_HIGH;'
                        ELSE ''
                    END
                    ||
                    CASE
                        WHEN EXISTS (
                            SELECT 1
                            FROM JOB_ELIGIBLE_PROGRAM ep
                            WHERE ep.JOB_ID = j.JOB_ID
                        )
                         AND NOT EXISTS (
                            SELECT 1
                            FROM JOB_ELIGIBLE_PROGRAM ep
                            WHERE ep.JOB_ID = j.JOB_ID
                              AND ep.PROGRAM_ID = s.PROGRAM_ID
                        )
                        THEN 'PROGRAM_NOT_ELIGIBLE;'
                        ELSE ''
                    END
                    ||
                    CASE
                        WHEN e.GRAD_YEAR IS NOT NULL
                         AND s.GRAD_YEAR <> e.GRAD_YEAR
                        THEN 'GRAD_YEAR_MISMATCH;'
                        ELSE ''
                    END
                    ||
                    CASE
                        WHEN e.MIN_TENTH_PCT IS NOT NULL
                         AND s.TENTH_PCT < e.MIN_TENTH_PCT
                        THEN 'TENTH_LOW;'
                        ELSE ''
                    END
                    ||
                    CASE
                        WHEN e.MIN_TWELFTH_PCT IS NOT NULL
                         AND s.TWELFTH_PCT < e.MIN_TWELFTH_PCT
                        THEN 'TWELFTH_LOW;'
                        ELSE ''
                    END
            ) AS EXPECTED_REASON_CODES

        FROM STUDENT s
        CROSS JOIN JOB j
        JOIN JOB_ROLE jr
            ON jr.ROLE_ID = j.ROLE_ID
        JOIN JOB_ELIGIBILITY e
            ON e.JOB_ID = j.JOB_ID
    )
    SELECT COUNT(*)
      INTO l_eligibility_mismatches
      FROM RAW_ELIGIBILITY r
      FULL OUTER JOIN V_ELIGIBILITY v
        ON v.STUDENT_ID = r.STUDENT_ID
       AND v.JOB_ID = r.JOB_ID
     WHERE r.STUDENT_ID IS NULL
        OR v.STUDENT_ID IS NULL
        OR DECODE(
            r.EXPECTED_STATUS,
            v.ELIGIBILITY_STATUS,
            0,
            1
        ) = 1
        OR DECODE(
            r.EXPECTED_REASON_CODES,
            v.REASON_CODES,
            0,
            1
        ) = 1;

    SELECT COUNT(*)
      INTO l_eligibility_rows
      FROM V_ELIGIBILITY;

    ----------------------------------------------------
    -- 3. Validate V_FIT formula and fit-band thresholds.
    ----------------------------------------------------
    WITH FIT_CHECK AS (
        SELECT
            f.STUDENT_ID,
            f.JOB_ID,
            f.FIT_INDEX AS ACTUAL_FIT_INDEX,
            f.FIT_BAND AS ACTUAL_FIT_BAND,
            f.ELIGIBILITY_STATUS,
            f.REQUIRED_SKILL_COUNT,
            f.SKILL_MATCH,
            f.EVIDENCE_SUPPORT,
            f.PREFERENCE_MATCH,

            e.ELIGIBILITY_STATUS AS SOURCE_ELIGIBILITY,
            sm.REQUIRED_SKILL_COUNT AS SOURCE_REQUIRED_COUNT,
            sm.SKILL_MATCH AS SOURCE_SKILL_MATCH,

            CASE
                WHEN f.ELIGIBILITY_STATUS <> 'ELIGIBLE'
                  OR f.REQUIRED_SKILL_COUNT = 0
                THEN NULL

                WHEN f.PREFERENCE_MATCH IS NULL
                THEN ROUND(
                    (
                        0.60 * f.SKILL_MATCH
                        + 0.20 * f.EVIDENCE_SUPPORT
                    ) / 0.80,
                    2
                )

                ELSE ROUND(
                    0.60 * f.SKILL_MATCH
                    + 0.20 * f.EVIDENCE_SUPPORT
                    + 0.20 * f.PREFERENCE_MATCH,
                    2
                )
            END AS EXPECTED_FIT_INDEX,

            CASE
                WHEN f.ELIGIBILITY_STATUS <> 'ELIGIBLE'
                  OR f.REQUIRED_SKILL_COUNT = 0
                THEN NULL

                WHEN f.PREFERENCE_MATCH IS NULL
                 AND ROUND(
                    (
                        0.60 * f.SKILL_MATCH
                        + 0.20 * f.EVIDENCE_SUPPORT
                    ) / 0.80,
                    2
                 ) >= 75
                THEN 'Strong'

                WHEN f.PREFERENCE_MATCH IS NULL
                 AND ROUND(
                    (
                        0.60 * f.SKILL_MATCH
                        + 0.20 * f.EVIDENCE_SUPPORT
                    ) / 0.80,
                    2
                 ) >= 50
                THEN 'Moderate'

                WHEN f.PREFERENCE_MATCH IS NULL
                THEN 'Weak'

                WHEN ROUND(
                    0.60 * f.SKILL_MATCH
                    + 0.20 * f.EVIDENCE_SUPPORT
                    + 0.20 * f.PREFERENCE_MATCH,
                    2
                ) >= 75
                THEN 'Strong'

                WHEN ROUND(
                    0.60 * f.SKILL_MATCH
                    + 0.20 * f.EVIDENCE_SUPPORT
                    + 0.20 * f.PREFERENCE_MATCH,
                    2
                ) >= 50
                THEN 'Moderate'

                ELSE 'Weak'
            END AS EXPECTED_FIT_BAND

        FROM V_FIT f
        JOIN V_ELIGIBILITY e
            ON e.STUDENT_ID = f.STUDENT_ID
           AND e.JOB_ID = f.JOB_ID
        JOIN V_SKILL_MATCH sm
            ON sm.STUDENT_ID = f.STUDENT_ID
           AND sm.JOB_ID = f.JOB_ID
    )
    SELECT COUNT(*)
      INTO l_fit_mismatches
      FROM FIT_CHECK
     WHERE DECODE(
            ACTUAL_FIT_INDEX,
            EXPECTED_FIT_INDEX,
            0,
            1
        ) = 1
        OR DECODE(
            ACTUAL_FIT_BAND,
            EXPECTED_FIT_BAND,
            0,
            1
        ) = 1
        OR DECODE(
            ELIGIBILITY_STATUS,
            SOURCE_ELIGIBILITY,
            0,
            1
        ) = 1
        OR DECODE(
            REQUIRED_SKILL_COUNT,
            SOURCE_REQUIRED_COUNT,
            0,
            1
        ) = 1
        OR DECODE(
            SKILL_MATCH,
            SOURCE_SKILL_MATCH,
            0,
            1
        ) = 1;

    SELECT COUNT(*)
      INTO l_fit_rows
      FROM V_FIT;

    ----------------------------------------------------
    -- 4. Validate V_COHORT_GAP against base tables.
    ----------------------------------------------------
    WITH TARGET_PAIRS AS (
        SELECT DISTINCT
            e.STUDENT_ID,
            e.JOB_ID
        FROM V_ELIGIBILITY e
        JOIN JOB j
            ON j.JOB_ID = e.JOB_ID
        JOIN STUDENT_PREF_ROLE pr
            ON pr.STUDENT_ID = e.STUDENT_ID
           AND pr.ROLE_ID = j.ROLE_ID
        WHERE e.ELIGIBILITY_STATUS = 'ELIGIBLE'
          AND j.STATUS = 'OPEN'
    ),
    DEMAND AS (
        SELECT
            tp.STUDENT_ID,
            tp.JOB_ID,
            js.SKILL_ID
        FROM TARGET_PAIRS tp
        JOIN JOB_SKILL js
            ON js.JOB_ID = tp.JOB_ID
    ),
    UNMET AS (
        SELECT DISTINCT
            d.STUDENT_ID,
            d.JOB_ID,
            d.SKILL_ID
        FROM DEMAND d
        LEFT JOIN STUDENT_SKILL ss
            ON ss.STUDENT_ID = d.STUDENT_ID
           AND ss.SKILL_ID = d.SKILL_ID
        WHERE ss.STUDENT_ID IS NULL
           OR ss.PROFICIENCY = 'BEGINNER'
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
        SELECT
            SKILL_ID,
            COUNT(DISTINCT STUDENT_ID) AS STUDENTS_AFFECTED_COUNT
        FROM UNMET
        GROUP BY SKILL_ID
    ),
    N AS (
        SELECT COUNT(DISTINCT STUDENT_ID) AS INCLUDED_STUDENTS
        FROM DEMAND
    ),
    RAW_GAP AS (
        SELECT
            d.SKILL_ID,
            d.DEMAND_PAIRS,
            NVL(u.UNMET_PAIRS, 0) AS UNMET_PAIRS,
            ROUND(
                100 * NVL(u.UNMET_PAIRS, 0)
                / NULLIF(d.DEMAND_PAIRS, 0),
                2
            ) AS GAP_RATE,
            NVL(sa.STUDENTS_AFFECTED_COUNT, 0)
                AS STUDENTS_AFFECTED_COUNT,
            ROUND(
                100 * NVL(sa.STUDENTS_AFFECTED_COUNT, 0)
                / NULLIF(n.INCLUDED_STUDENTS, 0),
                2
            ) AS STUDENTS_AFFECTED_PCT,
            n.INCLUDED_STUDENTS
        FROM D d
        LEFT JOIN U u
            ON u.SKILL_ID = d.SKILL_ID
        LEFT JOIN SA sa
            ON sa.SKILL_ID = d.SKILL_ID
        CROSS JOIN N n
    )
    SELECT COUNT(*)
      INTO l_gap_mismatches
      FROM RAW_GAP r
      FULL OUTER JOIN V_COHORT_GAP v
        ON v.SKILL_ID = r.SKILL_ID
     WHERE r.SKILL_ID IS NULL
        OR v.SKILL_ID IS NULL
        OR DECODE(
            r.DEMAND_PAIRS,
            v.DEMAND_PAIRS,
            0,
            1
        ) = 1
        OR DECODE(
            r.UNMET_PAIRS,
            v.UNMET_PAIRS,
            0,
            1
        ) = 1
        OR DECODE(
            r.GAP_RATE,
            v.GAP_RATE,
            0,
            1
        ) = 1
        OR DECODE(
            r.STUDENTS_AFFECTED_COUNT,
            v.STUDENTS_AFFECTED_COUNT,
            0,
            1
        ) = 1
        OR DECODE(
            r.STUDENTS_AFFECTED_PCT,
            v.STUDENTS_AFFECTED_PCT,
            0,
            1
        ) = 1
        OR DECODE(
            r.INCLUDED_STUDENTS,
            v.INCLUDED_STUDENTS,
            0,
            1
        ) = 1;

    SELECT COUNT(*)
      INTO l_gap_rows
      FROM V_COHORT_GAP;

    ----------------------------------------------------
    -- Report validation results.
    ----------------------------------------------------
    IF l_skill_mismatches = 0 THEN
        DBMS_OUTPUT.PUT_LINE(
            'PASS - V_SKILL_MATCH: '
            || l_skill_rows || ' rows; 0 mismatches.'
        );
    ELSE
        DBMS_OUTPUT.PUT_LINE(
            'FAIL - V_SKILL_MATCH mismatches: '
            || l_skill_mismatches
        );
    END IF;

    IF l_eligibility_mismatches = 0 THEN
        DBMS_OUTPUT.PUT_LINE(
            'PASS - V_ELIGIBILITY: '
            || l_eligibility_rows || ' rows; 0 mismatches.'
        );
    ELSE
        DBMS_OUTPUT.PUT_LINE(
            'FAIL - V_ELIGIBILITY mismatches: '
            || l_eligibility_mismatches
        );
    END IF;

    IF l_fit_mismatches = 0
       AND l_fit_rows = l_eligibility_rows
    THEN
        DBMS_OUTPUT.PUT_LINE(
            'PASS - V_FIT: '
            || l_fit_rows || ' rows; formulas and source values agree.'
        );
    ELSE
        DBMS_OUTPUT.PUT_LINE(
            'FAIL - V_FIT mismatches: '
            || l_fit_mismatches
            || '; rows: ' || l_fit_rows
            || '; eligibility rows: ' || l_eligibility_rows
        );
    END IF;

    IF l_gap_mismatches = 0 THEN
        DBMS_OUTPUT.PUT_LINE(
            'PASS - V_COHORT_GAP: '
            || l_gap_rows || ' rows; 0 mismatches.'
        );
    ELSE
        DBMS_OUTPUT.PUT_LINE(
            'FAIL - V_COHORT_GAP mismatches: '
            || l_gap_mismatches
        );
    END IF;

    IF l_skill_mismatches <> 0
       OR l_eligibility_mismatches <> 0
       OR l_fit_mismatches <> 0
       OR l_fit_rows <> l_eligibility_rows
       OR l_gap_mismatches <> 0
    THEN
        RAISE_APPLICATION_ERROR(
            -20960,
            'Analytics validation failed. Review the mismatch counts above.'
        );
    END IF;

    DBMS_OUTPUT.PUT_LINE(
        'PASS - All analytics validation checks.'
    );
END;
/
