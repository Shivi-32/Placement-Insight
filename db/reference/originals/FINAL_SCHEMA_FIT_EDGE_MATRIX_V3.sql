/*
  FINAL_SCHEMA_FIT_EDGE_MATRIX_V3.sql
  Purpose: reversible edge-case tests for V_FIT and V_SKILL_GAP.
  Target: PLACEMENT_REBUILD @ FREEPDB1.
  IMPORTANT: run this file with SQL Developer F5 / Run Script.
  All fixture DML and assertions are inside one PL/SQL block to avoid
  SQL*Plus PROMPT/statement parsing surprises. The block rolls back its
  fixture changes before returning successfully. It does not COMMIT.
*/
SET SERVEROUTPUT ON
SET FEEDBACK ON
SET VERIFY OFF
SET DEFINE OFF
SET AUTOCOMMIT OFF
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK
WHENEVER OSERROR EXIT 1 ROLLBACK

SELECT USER AS CURRENT_USER, SYS_CONTEXT('USERENV','CON_NAME') AS CONTAINER_NAME FROM DUAL;

DECLARE
    v_count NUMBER;
    v_num NUMBER;
    v_text VARCHAR2(4000);
    v_skill NUMBER;
    v_evidence NUMBER;
    v_pref NUMBER;
    v_fit NUMBER;
    v_required NUMBER;
    v_band VARCHAR2(20);
    v_salary_min JOB.SALARY_MIN_LPA%TYPE;
    v_salary_max JOB.SALARY_MAX_LPA%TYPE;
    v_location JOB.LOCATION_ID%TYPE;
    v_prof STUDENT_SKILL.PROFICIENCY%TYPE;

    PROCEDURE assert_close(p_label VARCHAR2, p_actual NUMBER, p_expected NUMBER) IS
    BEGIN
        IF p_actual IS NULL OR ABS(p_actual-p_expected)>0.01 THEN
            RAISE_APPLICATION_ERROR(-20980,p_label||': expected '||p_expected||', got '||NVL(TO_CHAR(p_actual),'NULL'));
        END IF;
        DBMS_OUTPUT.PUT_LINE('PASS - '||p_label||' = '||TO_CHAR(p_actual));
    END;

    PROCEDURE assert_count(p_label VARCHAR2, p_actual NUMBER, p_expected NUMBER) IS
    BEGIN
        IF p_actual <> p_expected THEN
            RAISE_APPLICATION_ERROR(-20981,p_label||': expected '||p_expected||', got '||p_actual);
        END IF;
        DBMS_OUTPUT.PUT_LINE('PASS - '||p_label||' = '||TO_CHAR(p_actual));
    END;

BEGIN
    SAVEPOINT FIT_EDGE_MATRIX_V3;

    IF USER <> 'PLACEMENT_REBUILD' OR SYS_CONTEXT('USERENV','CON_NAME') <> 'FREEPDB1' THEN
        RAISE_APPLICATION_ERROR(-20950,'STOP: run as PLACEMENT_REBUILD in FREEPDB1.');
    END IF;

    SELECT COUNT(*) INTO v_count FROM USER_TABLES WHERE TABLE_NAME IN (
        'PROGRAM','LOCATION','JOB_ROLE','FIT_CONFIG','SKILL','SKILL_ALIAS','STUDENT','STUDENT_SKILL',
        'STUDENT_PROJECT','PROJECT_SKILL','STUDENT_CERTIFICATION','STUDENT_PREF_ROLE','STUDENT_PREF_LOCATION',
        'COMPANY','JOB','JOB_SKILL','JOB_ELIGIBILITY','JOB_ELIGIBLE_PROGRAM','APPLICATION',
        'RECRUITMENT_ROUND','ROUND_RESULT','OFFER','HIST_PLACEMENT','MARKET_SKILL_DEMAND');
    assert_count('final schema table count',v_count,24);

    SELECT COUNT(*) INTO v_count FROM STUDENT WHERE STUDENT_ID IN ('S001','S004','S005','S006');
    assert_count('required golden student rows',v_count,4);
    SELECT COUNT(*) INTO v_count FROM JOB WHERE JOB_ID IN ('J001','J002','J003');
    assert_count('required golden job rows',v_count,3);
    SELECT COUNT(*) INTO v_count FROM STUDENT WHERE STUDENT_ID='S007';
    assert_count('S007 absent before test',v_count,0);
    SELECT COUNT(*) INTO v_count FROM STUDENT_PROJECT WHERE PROJECT_ID=990004;
    assert_count('temporary project ID absent before test',v_count,0);
    SELECT COUNT(*) INTO v_count FROM STUDENT_SKILL WHERE (STUDENT_ID='S004' AND SKILL_ID IN (1,2,3)) OR (STUDENT_ID='S006' AND SKILL_ID IN (1,2,3));
    assert_count('original S004/S006 declared skills',v_count,6);
    SELECT PROFICIENCY INTO v_prof FROM STUDENT_SKILL WHERE STUDENT_ID='S004' AND SKILL_ID=3;
    IF v_prof <> 'INTERMEDIATE' THEN RAISE_APPLICATION_ERROR(-20982,'S004 Power BI must be INTERMEDIATE in original seed.'); END IF;
    SELECT COUNT(*) INTO v_count FROM STUDENT_SKILL WHERE STUDENT_ID='S005';
    assert_count('original S005 skills',v_count,0);
    SELECT COUNT(*) INTO v_count FROM STUDENT_PROJECT WHERE STUDENT_ID IN ('S004','S005','S006');
    assert_count('original S004/S005/S006 projects',v_count,0);
    SELECT COUNT(*) INTO v_count FROM STUDENT_CERTIFICATION WHERE STUDENT_ID IN ('S004','S005','S006');
    assert_count('original S004/S005/S006 certifications',v_count,0);
    SELECT COUNT(*) INTO v_count FROM STUDENT_PREF_ROLE WHERE STUDENT_ID='S001' AND ROLE_ID=1;
    assert_count('S001 original role preference',v_count,1);
    SELECT COUNT(*) INTO v_count FROM STUDENT_PREF_LOCATION WHERE STUDENT_ID='S001' AND LOCATION_ID=1;
    assert_count('S001 original location preference',v_count,1);
    SELECT MIN_SALARY_LPA INTO v_num FROM STUDENT WHERE STUDENT_ID='S001';
    assert_close('S001 original minimum salary',v_num,8);
    SELECT COUNT(*) INTO v_count FROM STUDENT_PREF_ROLE WHERE STUDENT_ID='S005';
    assert_count('S005 original role preferences',v_count,0);
    SELECT COUNT(*) INTO v_count FROM STUDENT_PREF_LOCATION WHERE STUDENT_ID='S005';
    assert_count('S005 original location preferences',v_count,0);
    SELECT COUNT(*) INTO v_count FROM STUDENT_PREF_ROLE WHERE STUDENT_ID='S004' AND ROLE_ID=1;
    assert_count('S004 original Data Scientist preference',v_count,1);
    SELECT COUNT(*) INTO v_count FROM STUDENT_PREF_LOCATION WHERE STUDENT_ID='S004' AND LOCATION_ID=1;
    assert_count('S004 original Chennai preference',v_count,1);
    SELECT COUNT(*) INTO v_count FROM STUDENT_PREF_ROLE WHERE STUDENT_ID='S006' AND ROLE_ID=1;
    assert_count('S006 original Data Scientist preference',v_count,1);
    SELECT COUNT(*) INTO v_count FROM STUDENT_PREF_LOCATION WHERE STUDENT_ID='S006' AND LOCATION_ID=1;
    assert_count('S006 original Chennai preference',v_count,1);
    SELECT COUNT(*) INTO v_count FROM JOB_SKILL WHERE JOB_ID='J002';
    assert_count('J002 original required skills',v_count,4);
    SELECT COUNT(*) INTO v_count FROM JOB_SKILL WHERE JOB_ID='J003';
    assert_count('J003 original required skills',v_count,3);
    SELECT SALARY_MIN_LPA,SALARY_MAX_LPA,LOCATION_ID INTO v_salary_min,v_salary_max,v_location FROM JOB WHERE JOB_ID='J002';
    IF v_salary_min<>7 OR v_salary_max<>12 OR v_location<>2 THEN RAISE_APPLICATION_ERROR(-20983,'J002 original salary/location precondition failed.'); END IF;
    SELECT MIN_SALARY_LPA INTO v_num FROM STUDENT WHERE STUDENT_ID='S006';
    IF v_num IS NOT NULL THEN RAISE_APPLICATION_ERROR(-20984,'S006 minimum salary must be NULL in original seed.'); END IF;

    DBMS_OUTPUT.PUT_LINE('--- Original seed preconditions PASS; configuring temporary fixtures. ---');

    /* S004/J001: 2.5/5 skill credit, evidence on 3/5, preferences 100 => fit 62. */
    UPDATE STUDENT_SKILL SET PROFICIENCY='BEGINNER' WHERE STUDENT_ID='S004' AND SKILL_ID=3;
    assert_count('S004 beginner proficiency update',SQL%ROWCOUNT,1);
    INSERT INTO STUDENT_PROJECT(PROJECT_ID,STUDENT_ID,TITLE,DOMAIN,DESCRIPTION)
    VALUES (990004,'S004','Temporary fit edge evidence','Analytics','Temporary evidence fixture; rolled back after assertions.');
    INSERT INTO PROJECT_SKILL(PROJECT_ID,SKILL_ID) VALUES (990004,1);
    INSERT INTO PROJECT_SKILL(PROJECT_ID,SKILL_ID) VALUES (990004,2);
    INSERT INTO PROJECT_SKILL(PROJECT_ID,SKILL_ID) VALUES (990004,3);

    /* S005/J001: 3/5 skills, no evidence, matching checkable preferences => fit 56. */
    INSERT INTO STUDENT_SKILL(STUDENT_ID,SKILL_ID,PROFICIENCY) VALUES ('S005',1,'ADVANCED');
    INSERT INTO STUDENT_SKILL(STUDENT_ID,SKILL_ID,PROFICIENCY) VALUES ('S005',2,'INTERMEDIATE');
    INSERT INTO STUDENT_SKILL(STUDENT_ID,SKILL_ID,PROFICIENCY) VALUES ('S005',3,'INTERMEDIATE');
    INSERT INTO STUDENT_PREF_ROLE(STUDENT_ID,ROLE_ID) VALUES ('S005',1);
    INSERT INTO STUDENT_PREF_LOCATION(STUDENT_ID,LOCATION_ID) VALUES ('S005',1);

    /* S006/J001: no skills; role/location match and salary preference is uncheckable => fit 20. */
    DELETE FROM STUDENT_SKILL WHERE STUDENT_ID='S006';
    assert_count('S006 skills deleted for no-skills test',SQL%ROWCOUNT,3);

    /* J002/J001-style skills and unknown salary: role+location checkable and both match. */
    UPDATE JOB SET LOCATION_ID=1, SALARY_MIN_LPA=NULL, SALARY_MAX_LPA=NULL WHERE JOB_ID='J002';
    assert_count('J002 unknown-salary/location update',SQL%ROWCOUNT,1);
    DELETE FROM JOB_SKILL WHERE JOB_ID='J002';
    assert_count('J002 original required skills removed',SQL%ROWCOUNT,4);
    INSERT INTO JOB_SKILL(JOB_ID,SKILL_ID) VALUES ('J002',1);
    INSERT INTO JOB_SKILL(JOB_ID,SKILL_ID) VALUES ('J002',2);
    INSERT INTO JOB_SKILL(JOB_ID,SKILL_ID) VALUES ('J002',3);
    INSERT INTO JOB_SKILL(JOB_ID,SKILL_ID) VALUES ('J002',4);
    INSERT INTO JOB_SKILL(JOB_ID,SKILL_ID) VALUES ('J002',5);

    /* S001/J002 unknown salary => 60 skill + 60 evidence + 100 preference => 68. */
    SELECT SKILL_MATCH,EVIDENCE_SUPPORT,PREFERENCE_MATCH,FIT_INDEX,FIT_BAND
      INTO v_skill,v_evidence,v_pref,v_fit,v_band
    FROM V_FIT WHERE STUDENT_ID='S001' AND JOB_ID='J002';
    assert_close('S001/J002 skill match with unknown salary',v_skill,60);
    assert_close('S001/J002 evidence support',v_evidence,60);
    assert_close('S001/J002 preference match with salary skipped',v_pref,100);
    assert_close('S001/J002 fit with unknown salary',v_fit,68);
    IF v_band<>'Moderate' THEN RAISE_APPLICATION_ERROR(-20985,'S001/J002 expected Moderate band.'); END IF;
    DBMS_OUTPUT.PUT_LINE('PASS - S001/J002 fit band = Moderate');

    /* S001/J001 no checkable preferences: renormalized fit = 60. */
    DELETE FROM STUDENT_PREF_ROLE WHERE STUDENT_ID='S001';
    DELETE FROM STUDENT_PREF_LOCATION WHERE STUDENT_ID='S001';
    UPDATE STUDENT SET MIN_SALARY_LPA=NULL WHERE STUDENT_ID='S001';
    SELECT SKILL_MATCH,EVIDENCE_SUPPORT,PREFERENCE_MATCH,FIT_INDEX
      INTO v_skill,v_evidence,v_pref,v_fit
    FROM V_FIT WHERE STUDENT_ID='S001' AND JOB_ID='J001';
    assert_close('S001/J001 skill match without preferences',v_skill,60);
    assert_close('S001/J001 evidence support without preferences',v_evidence,60);
    IF v_pref IS NOT NULL THEN RAISE_APPLICATION_ERROR(-20986,'S001/J001 preference match should be NULL, got '||v_pref); END IF;
    DBMS_OUTPUT.PUT_LINE('PASS - S001/J001 preference match = NULL');
    assert_close('S001/J001 fit after preference-weight renormalization',v_fit,60);

    /* J003 zero required skills: fit-related values must be NULL. */
    DELETE FROM JOB_SKILL WHERE JOB_ID='J003';
    assert_count('J003 skills deleted for zero-skill test',SQL%ROWCOUNT,3);
    SELECT REQUIRED_SKILL_COUNT,SKILL_MATCH,FIT_INDEX,FIT_BAND
      INTO v_required,v_skill,v_fit,v_band
    FROM V_FIT WHERE STUDENT_ID='S001' AND JOB_ID='J003';
    IF v_required<>0 OR v_skill IS NOT NULL OR v_fit IS NOT NULL OR v_band IS NOT NULL THEN
        RAISE_APPLICATION_ERROR(-20987,'S001/J003 zero-skill case failed.');
    END IF;
    DBMS_OUTPUT.PUT_LINE('PASS - S001/J003 zero required skills => NULL skill match, fit and band');

    /* Remaining fit assertions. */
    SELECT SKILL_MATCH,EVIDENCE_SUPPORT,PREFERENCE_MATCH,FIT_INDEX,FIT_BAND
      INTO v_skill,v_evidence,v_pref,v_fit,v_band
    FROM V_FIT WHERE STUDENT_ID='S004' AND JOB_ID='J001';
    assert_close('S004/J001 skill match with Beginner',v_skill,50);
    assert_close('S004/J001 evidence support',v_evidence,60);
    assert_close('S004/J001 preference match',v_pref,100);
    assert_close('S004/J001 fit with Beginner',v_fit,62);
    IF v_band<>'Moderate' THEN RAISE_APPLICATION_ERROR(-20988,'S004/J001 expected Moderate band.'); END IF;
    DBMS_OUTPUT.PUT_LINE('PASS - S004/J001 fit band = Moderate');

    SELECT SKILL_MATCH,EVIDENCE_SUPPORT,PREFERENCE_MATCH,FIT_INDEX
      INTO v_skill,v_evidence,v_pref,v_fit
    FROM V_FIT WHERE STUDENT_ID='S005' AND JOB_ID='J001';
    assert_close('S005/J001 skill match with no evidence',v_skill,60);
    assert_close('S005/J001 evidence support with no evidence',v_evidence,0);
    assert_close('S005/J001 preference match',v_pref,100);
    assert_close('S005/J001 fit with no evidence',v_fit,56);

    SELECT SKILL_MATCH,EVIDENCE_SUPPORT,PREFERENCE_MATCH,FIT_INDEX
      INTO v_skill,v_evidence,v_pref,v_fit
    FROM V_FIT WHERE STUDENT_ID='S006' AND JOB_ID='J001';
    assert_close('S006/J001 skill match with no skills',v_skill,0);
    assert_close('S006/J001 evidence support with no skills',v_evidence,0);
    assert_close('S006/J001 preference match',v_pref,100);
    assert_close('S006/J001 fit with no skills',v_fit,20);

    /* Gap assertions: S001=2 missing/0 partial; S004=2 missing/1 partial; S006=5 missing/0 partial. */
    SELECT COUNT(*) INTO v_count FROM V_SKILL_GAP WHERE STUDENT_ID='S001' AND JOB_ID='J001' AND GAP_TYPE='MISSING';
    assert_count('S001/J001 MISSING gaps',v_count,2);
    SELECT COUNT(*) INTO v_count FROM V_SKILL_GAP WHERE STUDENT_ID='S001' AND JOB_ID='J001' AND GAP_TYPE='PARTIAL';
    assert_count('S001/J001 PARTIAL gaps',v_count,0);
    SELECT COUNT(*) INTO v_count FROM V_SKILL_GAP WHERE STUDENT_ID='S004' AND JOB_ID='J001' AND GAP_TYPE='MISSING';
    assert_count('S004/J001 MISSING gaps',v_count,2);
    SELECT COUNT(*) INTO v_count FROM V_SKILL_GAP WHERE STUDENT_ID='S004' AND JOB_ID='J001' AND GAP_TYPE='PARTIAL';
    assert_count('S004/J001 PARTIAL gaps',v_count,1);
    SELECT COUNT(*) INTO v_count FROM V_SKILL_GAP WHERE STUDENT_ID='S006' AND JOB_ID='J001' AND GAP_TYPE='MISSING';
    assert_count('S006/J001 MISSING gaps',v_count,5);
    SELECT COUNT(*) INTO v_count FROM V_SKILL_GAP WHERE STUDENT_ID='S006' AND JOB_ID='J001' AND GAP_TYPE='PARTIAL';
    assert_count('S006/J001 PARTIAL gaps',v_count,0);

    DBMS_OUTPUT.PUT_LINE('--- All fit and skill-gap assertions passed; rolling back temporary fixtures. ---');
    ROLLBACK TO FIT_EDGE_MATRIX_V3;

    /* Verify that original seed rows are restored. */
    SELECT PROFICIENCY INTO v_prof FROM STUDENT_SKILL WHERE STUDENT_ID='S004' AND SKILL_ID=3;
    IF v_prof<>'INTERMEDIATE' THEN RAISE_APPLICATION_ERROR(-20989,'Rollback failed: S004 Power BI proficiency not restored.'); END IF;
    SELECT COUNT(*) INTO v_count FROM STUDENT_SKILL WHERE STUDENT_ID='S005';
    assert_count('rollback check: S005 skills restored',v_count,0);
    SELECT COUNT(*) INTO v_count FROM STUDENT_PREF_ROLE WHERE STUDENT_ID='S005';
    assert_count('rollback check: S005 role preferences restored',v_count,0);
    SELECT COUNT(*) INTO v_count FROM STUDENT_PREF_LOCATION WHERE STUDENT_ID='S005';
    assert_count('rollback check: S005 location preferences restored',v_count,0);
    SELECT COUNT(*) INTO v_count FROM STUDENT_SKILL WHERE STUDENT_ID='S006';
    assert_count('rollback check: S006 skills restored',v_count,3);
    SELECT COUNT(*) INTO v_count FROM STUDENT_PROJECT WHERE PROJECT_ID=990004;
    assert_count('rollback check: temporary project removed',v_count,0);
    SELECT COUNT(*) INTO v_count FROM STUDENT_PREF_ROLE WHERE STUDENT_ID='S001' AND ROLE_ID=1;
    assert_count('rollback check: S001 role preference restored',v_count,1);
    SELECT COUNT(*) INTO v_count FROM STUDENT_PREF_LOCATION WHERE STUDENT_ID='S001' AND LOCATION_ID=1;
    assert_count('rollback check: S001 location preference restored',v_count,1);
    SELECT MIN_SALARY_LPA INTO v_num FROM STUDENT WHERE STUDENT_ID='S001';
    assert_close('rollback check: S001 minimum salary restored',v_num,8);
    SELECT SALARY_MIN_LPA,SALARY_MAX_LPA,LOCATION_ID INTO v_salary_min,v_salary_max,v_location FROM JOB WHERE JOB_ID='J002';
    IF v_salary_min<>7 OR v_salary_max<>12 OR v_location<>2 THEN RAISE_APPLICATION_ERROR(-20990,'Rollback failed: J002 salary/location not restored.'); END IF;
    DBMS_OUTPUT.PUT_LINE('PASS - rollback check: J002 salary/location restored');
    SELECT COUNT(*) INTO v_count FROM JOB_SKILL WHERE JOB_ID='J002';
    assert_count('rollback check: J002 required skills restored',v_count,4);
    SELECT COUNT(*) INTO v_count FROM JOB_SKILL WHERE JOB_ID='J003';
    assert_count('rollback check: J003 required skills restored',v_count,3);
    SELECT COUNT(*) INTO v_count FROM STUDENT WHERE STUDENT_ID='S007';
    assert_count('rollback check: no temporary S007 row',v_count,0);

    DBMS_OUTPUT.PUT_LINE('============================================================');
    DBMS_OUTPUT.PUT_LINE('FIT EDGE-CASE MATRIX V3 COMPLETE - ALL TESTS PASSED');
    DBMS_OUTPUT.PUT_LINE('Temporary test fixtures rolled back; original seed restored.');
    DBMS_OUTPUT.PUT_LINE('============================================================');
EXCEPTION
    WHEN OTHERS THEN
        ROLLBACK TO FIT_EDGE_MATRIX_V3;
        DBMS_OUTPUT.PUT_LINE('FAIL - edge-case matrix aborted; temporary fixtures rolled back.');
        RAISE;
END;
/
