# Optional synthetic cohort seed for `PLACEMENT_TEST`

This is a separate, explicit opt-in variant of the cohort seeder. It targets only
`PLACEMENT_TEST @ FREEPDB1` and leaves the existing `scripts/seed_demo_cohort.py`
(the safer `PLACEMENT_REBUILD` variant) unchanged.

## Important effect on SQL validation

The project’s original TEST database is a golden fixture: `db/deployment/install_status_check.sql`
expects exactly 6 students and 3 jobs, and `tests/sql/eligibility_probe.sql` expects the
original S002 academic baseline (CGPA 8.2, zero backlogs, 2030, etc.). This seed will
replace the S001–S006 student profiles, add S007–S025 and 21 jobs, and configure accounts.
It does not modify any test source files, but these SQL baseline checks will no longer pass
while the seeded data remains in `PLACEMENT_TEST`.

The script does not delete or modify `APPLICATION`, `ROUND_RESULT`, or `OFFER` rows and
checks their counts before committing. It limits student IDs to S001–S025 and refuses to
run when existing S001–S006 rows do not match the known golden fixtures/cohort, or when
other student IDs exist. It only connects to local `localhost:1521/FREEPDB1`, with the
current `.env` selecting `DB_PROFILE=TEST` and `ORACLE_USER=PLACEMENT_TEST`. It refuses to
run with DBA/PDB_DBA session roles.

## Run from PowerShell

First, keep a database backup if you may need to restore the original TEST fixtures. This
changes the local database contents; a repository ZIP is not a database backup.

```powershell
Set-Location "C:\Users\glenn\Placement_Intelligence_DBMS"

$env:TEST_SCHEMA_COHORT_APPROVAL = "I_ACCEPT_TEST_FIXTURE_CHANGE"
try {
    & .\.venv\Scripts\python.exe scripts\seed_demo_cohort_test_schema.py
    if ($LASTEXITCODE -ne 0) {
        throw "Seeding failed. Check the output above."
    }
}
finally {
    Remove-Item Env:TEST_SCHEMA_COHORT_APPROVAL -ErrorAction SilentlyContinue
}
```

The program securely prompts for the Oracle `PLACEMENT_TEST` password and the shared
student password (minimum 12 characters). Do not paste either password into chat.

After it reports success, `.env` remains configured for TEST, so the Flask site continues
using `PLACEMENT_TEST`. The badge will remain `TEST DATABASE - WRITES ENABLED`. This seed
is not reversible by rerunning the Python tests. To return to the original golden fixture,
restore a database backup or deliberately rebuild/reseed the TEST schema using the reviewed
SQL deployment procedure; do not execute destructive scripts casually.
