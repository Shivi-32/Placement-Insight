SET SERVEROUTPUT ON
SET DEFINE OFF

WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK

/*
  SAFETY GUARD PROBE
  Performs no DDL or DML.
  Intended only to test the deployment guard.
*/

DECLARE
    l_session_user    VARCHAR2(128);
    l_current_schema  VARCHAR2(128);
    l_container       VARCHAR2(128);
    l_forbidden_roles PLS_INTEGER;
BEGIN
    l_session_user :=
        SYS_CONTEXT('USERENV', 'SESSION_USER');

    l_current_schema :=
        SYS_CONTEXT('USERENV', 'CURRENT_SCHEMA');

    l_container :=
        SYS_CONTEXT('USERENV', 'CON_NAME');

    IF l_session_user <> 'PLACEMENT_TEST' THEN
        RAISE_APPLICATION_ERROR(
            -20950,
            'STOP: Expected PLACEMENT_TEST.'
        );
    END IF;

    IF l_current_schema <> l_session_user THEN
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
      INTO l_forbidden_roles
      FROM SESSION_ROLES
     WHERE ROLE IN ('DBA', 'PDB_DBA');

    IF l_forbidden_roles <> 0 THEN
        RAISE_APPLICATION_ERROR(
            -20953,
            'STOP: DBA/PDB_DBA roles are not permitted.'
        );
    END IF;

    DBMS_OUTPUT.PUT_LINE(
        'PASS - Guard accepted PLACEMENT_TEST @ FREEPDB1.'
    );
END;
/

SELECT
    USER AS SESSION_USER,
    SYS_CONTEXT('USERENV', 'CURRENT_SCHEMA') AS CURRENT_SCHEMA,
    SYS_CONTEXT('USERENV', 'CON_NAME') AS CONTAINER_NAME
FROM DUAL;