# Placement Insight
### Explainable Student–Job Fit and Skill-Gap Intelligence

Placement Insight is an Oracle-backed college placement decision-support system that helps students understand their suitability for job opportunities and helps placement teams analyse recruitment outcomes and cohort skill gaps.

The application combines a Flask web interface with Oracle Database views, PL/SQL procedures, and database-driven business rules to provide explainable student–job matching and placement workflow management.

The project is an academic prototype intended for local development, testing, and demonstration.

---

## 1. Project Objectives

The primary objective is to move beyond displaying job listings and provide explainable information about student eligibility, job fit, skill gaps, and recruitment progress.

The system aims to:

- Evaluate student eligibility against job-specific requirements.
- Calculate and display student–job fit using database-defined rules.
- Identify matched, partially matched, and missing skills.
- Display student profiles containing academic information, skills, projects, and certifications.
- Manage job applications and recruitment-round results.
- Record job offers and student acceptance or rejection decisions.
- Analyse placement outcomes and cohort-level skill gaps.
- Provide consistent business-rule enforcement through Oracle PL/SQL.

The fit index is a rule-based assessment. It is not a probability of receiving an interview invitation or job offer.

---

## 2. Key Features

### Student–Job Matching

The application displays open job opportunities and their matching information for a selected student.

Matching information includes:

- Eligibility status and reason codes.
- Required-skill match.
- Evidence support.
- Preference match.
- Overall fit index and fit band.

The interface separates eligibility from fit. A student can have a measurable fit score without satisfying every mandatory eligibility requirement.

### Student Profiles

The student dashboard displays:

- Academic details and graduation year.
- Program and semester information.
- Skills and proficiency levels.
- Projects and associated skills.
- Certifications.
- Profile-completeness information.
- Job eligibility and fit information.

### Skill-Gap Analysis

The job-detail page explains the relationship between a student's recorded skills and a job's required skills.

The placement analytics dashboard presents cohort skill-gap statistics, including demand pairs, unmet pairs, gap rates, and affected-student counts.

These statistics describe the database's current eligible student/job demand pairs. They should not be interpreted as market-wide employment statistics.

### Recruitment Workflow

The application supports the following workflow:

1. Submit a job application.
2. Record recruitment-round results.
3. Advance applications through configured recruitment rounds.
4. Create an offer for an application that has reached the selected status.
5. Record an offer acceptance or rejection.
6. Update competing applications and offers according to the database business rules.

The authoritative recruitment rules are implemented in Oracle PL/SQL rather than relying solely on frontend behavior.

### Placement Analytics

The placement dashboard displays:

- Total applications.
- Selected applications.
- Accepted offers.
- Placed students.
- Cohort skill gaps.
- Student-profile completeness.

### Database Safety

The application includes configuration validation, explicit transaction handling, safe error messages, CSRF protection, and database-profile safeguards.

These protections do not replace authentication and authorization, which have not yet been implemented.

---

## 3. Technology Stack

| Component | Technology |
|---|---|
| Backend | Python |
| Web framework | Flask |
| Database | Oracle Database |
| Database programming | SQL and PL/SQL |
| Database driver | python-oracledb |
| Frontend | HTML, CSS, JavaScript |
| Configuration | Environment variables and python-dotenv |
| Form security | Flask-WTF CSRF protection |
| Automated testing | pytest |
| Database validation | SQL*Plus validation scripts |

---

## 4. Architecture Overview

The project separates the web interface, application services, and database business logic.

The general request flow is:

```text
User
 |
 v
Flask Web Interface
 |
 v
Flask Routes
 |
 v
Application Service Layer
 |
 v
Oracle Database
 |
 +-- Tables and Constraints
 |
 +-- Analytical Views
 |    |
 |    +-- Eligibility
 |    +-- Skill Matching
 |    +-- Student–Job Fit
 |    +-- Cohort Skill Gaps
 |    +-- Placement Summary
 |
 +-- PL/SQL Package
      |
      +-- Application Submission
      +-- Recruitment Results
      +-- Offer Creation
      +-- Offer Acceptance / Rejection
 |
 v
Results Returned to Flask
 |
 v
Rendered Web Pages
```

### Application Layer

The Flask application handles HTTP requests, renders templates, validates basic form inputs, and invokes the service layer.

### Service Layer

The service modules retrieve database information and invoke stored procedures for write operations.

Write operations explicitly commit successful transactions and roll back failed transactions.

### Database Layer

Oracle stores the student, job, skill, application, recruitment, and offer information.

Database views calculate eligibility, fit, and analytics. PL/SQL procedures enforce recruitment workflow rules and coordinate operations that may occur concurrently.

The Flask application does not automatically execute database deployment scripts.

---

## 5. Repository Structure

The principal project files are organised as follows:

```text
Placement_Intelligence_DBMS/
|
+-- app/
|   |
|   +-- __init__.py
|   +-- config.py
|   +-- db.py
|   +-- errors.py
|   |
|   +-- routes/
|   |   +-- home.py
|   |   +-- health.py
|   |   +-- jobs.py
|   |   +-- students.py
|   |   +-- applications.py
|   |   +-- placement.py
|   |
|   +-- services/
|   |   +-- application_service.py
|   |   +-- dashboard_service.py
|   |   +-- job_service.py
|   |   +-- placement_service.py
|   |   +-- student_service.py
|   |
|   +-- templates/
|   |   +-- home.html
|   |   +-- base.html
|   |   +-- jobs/
|   |   +-- students/
|   |   +-- applications/
|   |   +-- placement/
|   |   +-- errors/
|   |
|   +-- static/
|       +-- css/
|       +-- js/
|
+-- db/
|   +-- deployment/
|       +-- 01_schema_and_golden_seed.sql
|       +-- 02_database_engine.sql
|
+-- tests/
|   +-- python/
|   |   +-- conftest.py
|   |   +-- test_config.py
|   |   +-- test_app_factory_security.py
|   |   +-- test_routes.py
|   |   +-- test_application_service.py
|   |   +-- test_analytics_services.py
|   |
|   +-- sql/
|       +-- guard_probe.sql
|       +-- analytics_validation.sql
|       +-- eligibility_probe.sql
|       +-- workflow_probe.sql
|
+-- requirements.txt
+-- requirements-dev.txt
+-- run.py
+-- README.md
+-- .env.example
```

The tree above highlights the principal application, deployment, and test files. Other files may also be present in the repository.

---

## 6. Prerequisites

Before running the application, ensure that the following are available:

- Python with `venv` support.
- Oracle Database running locally.
- A configured Oracle service and application schema.
- Access to the project repository.
- SQL*Plus, if you intend to run the SQL validation scripts.
- PowerShell on Windows, for the commands in this guide.

For the current local setup, the Oracle connection uses:

| Setting | Development value |
|---|---|
| Host | `localhost` |
| Port | `1521` |
| Service | `FREEPDB1` |
| Development profile | `TEST` |
| Development schema | `PLACEMENT_TEST` |

The `PLACEMENT_TEST` schema must already be configured with the required tables, seed data, views, package, and triggers before the application can perform its database-backed operations.

The project configuration also recognises the `DEMO` profile, which uses the `PLACEMENT_REBUILD` schema.

---

## 7. Database Safety

**Read this section before executing any SQL deployment script.**

The project contains deployment scripts that create database objects and seed records.

In particular:

`db/deployment/01_schema_and_golden_seed.sql`

This is a destructive schema-rebuild script. It drops existing database objects before recreating the schema and seed data.

**Do not execute this script during ordinary testing or development.**

The recommended development workflow is:

- Use the `PLACEMENT_TEST` schema.
- Preserve the separate `PLACEMENT_REBUILD` demonstration schema.
- Run the Python tests without rebuilding the database.
- Use the SQL validation scripts to check the existing TEST schema.
- Review any deployment SQL carefully before executing it.

The application itself does not execute the deployment scripts automatically.

The configuration module validates the selected database profile against the configured Oracle username. Do not bypass those safeguards when changing the database configuration.

---

## 8. Configuration

The application reads database credentials and Flask settings from environment variables and a local `.env` file.

### Step 1: Create the local environment file

Open PowerShell in the repository root:

```powershell
cd C:\Users\glenn\Placement_Intelligence_DBMS
```

If `.env` does not already exist, copy the example:

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
} else {
    Write-Host ".env already exists. Leaving it unchanged."
}
```

Open the file:

```powershell
notepad .env
```

If the file already exists, update only the settings that need to change. Do not overwrite working credentials or other local configuration unnecessarily.

### Step 2: Configure the TEST profile

Use the following values for the local development profile:

```dotenv
DB_PROFILE=TEST

ORACLE_USER=PLACEMENT_TEST
ORACLE_PASSWORD=YOUR_REAL_TEST_DATABASE_PASSWORD
ORACLE_HOST=localhost
ORACLE_PORT=1521
ORACLE_SERVICE=freepdb1

FLASK_SECRET_KEY=REPLACE_WITH_A_RANDOM_SECRET_OF_AT_LEAST_32_CHARACTERS

LOG_LEVEL=INFO
```

Replace the password and Flask secret placeholders with appropriate values before running the application.

Do not use the example placeholders as real credentials.

You can generate a random Flask secret locally using:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Copy the generated value into your local `.env` file.

**Never paste database passwords or Flask secrets into chat, and never commit `.env` to Git.**

### Step 3: Understand the database profiles

#### TEST

The TEST profile uses the `PLACEMENT_TEST` Oracle account and enables database writes for local development and testing.

#### DEMO

The DEMO profile uses the `PLACEMENT_REBUILD` Oracle account.

DEMO writes are disabled by default. Enabling them requires the application's designated approval token to be supplied through the actual process environment.

Putting the approval token only in `.env` must not enable DEMO writes.

Do not store real student information in an insecure development environment.

---

## 9. Install the Dependencies

Create a virtual environment if one does not already exist:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Upgrade pip:

```powershell
python -m pip install --upgrade pip
```

Install the project and development dependencies:

```powershell
python -m pip install -r requirements-dev.txt
```

The development requirements include the runtime requirements and pytest.

If PowerShell reports that script execution is disabled when activating the environment, follow your organisation's or system administrator's guidance for enabling virtual-environment activation.

---

## 10. Run the Application

After configuring the TEST profile and confirming that Oracle is running, start the Flask application:

```powershell
python run.py
```

Open the local application in your browser:

**Home page**

http://127.0.0.1:5000/

### Available Pages

| URL | Purpose |
|---|---|
| `/` | Home dashboard |
| `/health` | Application health and active profile |
| `/health/db` | Oracle connectivity check |
| `/jobs` | Open jobs and student–job fit |
| `/students` | Student directory |
| `/applications` | Applications and recruitment workflow |
| `/placement` | Placement analytics |

The application may return an error when Oracle is unavailable or when the required database objects have not been configured.

For a database connectivity check, open:

http://127.0.0.1:5000/health/db

The health endpoint reports the database identity and container information returned by the current connection.

---

## 11. Python Test Suite

The Python tests cover configuration, application-factory behavior, routes, service-layer behavior, database-call handling, and write safeguards.

Run the complete test suite from the repository root:

```powershell
python -m pytest tests/python -q
```

Run the configuration tests separately:

```powershell
python -m pytest tests/python/test_config.py -q
```

Run the application-factory security regression test separately:

```powershell
python -m pytest tests/python/test_app_factory_security.py -q
```

The application-factory security regression test verifies that a DEMO approval token read from `.env` does not enable DEMO writes, including across repeated application-factory calls when the token is absent from the original process environment.

### Understanding Python Test Coverage

Many route and service tests use mocks to isolate application behavior.

These tests are useful for checking application logic, SQL parameters, procedure calls, and transaction handling without requiring every test to modify the Oracle database.

They do not replace integration testing against a real Oracle instance.

---

## 12. SQL Validation Tests

The repository includes SQL scripts that validate important database behavior against the TEST schema.

Run these scripts only after confirming that your SQL*Plus connection points to:

- Oracle username: `PLACEMENT_TEST`
- Service: `FREEPDB1`

From the repository root, connect to Oracle and execute each script individually.

For example:

```powershell
sqlplus PLACEMENT_TEST@//localhost:1521/FREEPDB1 @tests/sql/guard_probe.sql
```

SQL*Plus will prompt for the database password.

### Available SQL Validation Scripts

| Script | Purpose |
|---|---|
| `tests/sql/guard_probe.sql` | Checks that the session uses the permitted TEST schema and container. |
| `tests/sql/analytics_validation.sql` | Independently checks skill-match, eligibility, fit, and cohort-gap calculations. |
| `tests/sql/eligibility_probe.sql` | Tests eligibility rules using temporary updates and verifies that original student values are restored. |
| `tests/sql/workflow_probe.sql` | Exercises application, recruitment-result, offer-creation, acceptance, and rejection workflows using temporary records that the script rolls back. |

Run the analytics validation script with:

```powershell
sqlplus PLACEMENT_TEST@//localhost:1521/FREEPDB1 @tests/sql/analytics_validation.sql
```

Run the eligibility validation script with:

```powershell
sqlplus PLACEMENT_TEST@//localhost:1521/FREEPDB1 @tests/sql/eligibility_probe.sql
```

Run the workflow validation script with:

```powershell
sqlplus PLACEMENT_TEST@//localhost:1521/FREEPDB1 @tests/sql/workflow_probe.sql
```

These scripts contain their own safety checks. Do not bypass those checks or execute them against the DEMO schema.

The eligibility and workflow probes temporarily exercise database operations and use rollback-based cleanup. Review a script before modifying its behavior, and inspect its final PASS messages to confirm that its checks completed successfully.

The standard Python test suite does not automatically run these SQL scripts.

---

## 13. Important Business Rules

The following rules are enforced through the database implementation.

### Eligibility

Eligibility is evaluated against job requirements such as:

- Minimum CGPA.
- Maximum allowed backlogs.
- Required degree program.
- Graduation year.
- Minimum 10th-standard percentage.
- Minimum 12th-standard percentage.

The database returns eligibility information and reason codes for failed requirements.

### Skill Matching

Student proficiency is compared against the skills required by a job.

The current implementation distinguishes between matched, partially matched, and missing skills.

In the database skill-match calculation:

- Intermediate and advanced proficiency contribute full matching credit.
- Beginner proficiency contributes partial credit.
- A missing skill record contributes no matching credit.

### Explainable Fit

The fit calculation combines skill match, evidence support, and preference match according to the database's configured rules.

The displayed fit band summarises the resulting score.

Eligibility remains a separate decision from fit.

### Recruitment Workflow

Recruitment-round results are processed by Oracle PL/SQL procedures.

Earlier rounds must be passed before results can be recorded for later rounds. An application becomes selected only after passing the final configured round.

Offers can be created only when the application reaches the required status.

Offer responses update the corresponding application and enforce the rule that a student cannot accept competing offers.

These rules are intended to remain consistent even when concurrent operations target the same student.

---

## 14. Security and Current Limitations

This project is an academic prototype and is not production-ready.

**Authentication and role-based authorization have not yet been implemented.**

Before using the application in a real college placement environment, the following capabilities must be addressed:

- User authentication.
- Student-specific access controls.
- Placement-officer permissions.
- Authorization for recruitment-result and offer-management operations.
- Appropriate protection and handling of personal student information.
- Production-ready deployment configuration.
- HTTPS and secure session-cookie configuration.
- Operational monitoring, backup, and recovery procedures.

The current application uses seeded student IDs as selectors. Selecting a student ID is not proof of identity or authorization.

CSRF protection helps guard state-changing forms against cross-site request forgery, but it does not replace authentication or authorization.

The application is configured for local HTTP development. Do not expose it to a public or institutional network or use it with real student records until the necessary safeguards are implemented.

---

## 15. Troubleshooting

### Oracle connection failed

Check that:

- Oracle Database is running.
- The configured host and port are correct.
- `FREEPDB1` is available.
- The `ORACLE_USER` and `ORACLE_PASSWORD` values are correct.
- The selected database profile matches the Oracle username.
- The required schema objects have been deployed.

Check the local application log for diagnostic information.

### Configuration validation failed

Check the required variables in `.env`.

Verify that:

- `DB_PROFILE` is either `TEST` or `DEMO`.
- `ORACLE_USER` matches the selected profile.
- The Oracle port is numeric and within the valid range.
- The database password is not an example placeholder.
- `FLASK_SECRET_KEY` is a suitable non-placeholder value of at least 32 characters.
- `LOG_LEVEL` uses a supported value.

Do not bypass configuration validation just to make the application start.

### Python dependencies are missing

Activate the virtual environment and install the development requirements:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

### Tests fail

Run the failing test separately to inspect its output:

```powershell
python -m pytest tests/python/test_config.py -q
```

Then rerun the full Python test suite:

```powershell
python -m pytest tests/python -q
```

If a failure depends on Oracle state, verify that the database is available and that the session uses the TEST profile.

Do not solve ordinary test failures by rebuilding the schema without first investigating the cause.

### SQL validation reports a database-guard failure

Stop and inspect the current Oracle session.

Do not disable the safety guard or run the validation script against `PLACEMENT_REBUILD`.

---

## 16. Development Guidelines

When extending the project:

- Keep eligibility, fit, and recruitment business rules consistent with the Oracle implementation.
- Use parameterized SQL.
- Keep database operations in the service layer rather than duplicating them across routes.
- Use explicit transaction commits for successful writes and rollbacks when writes fail.
- Preserve the TEST/DEMO configuration safeguards.
- Add Python regression tests when modifying application behavior.
- Add SQL validation for important database calculations and workflow rules.
- Review database deployment scripts before executing them.
- Do not commit passwords, tokens, or the local `.env` file.
- Preserve existing database records unless a controlled test explicitly creates and cleans up temporary data.

---

## 17. Project Status

Placement Insight provides an integrated prototype for explainable student–job matching, eligibility assessment, skill-gap analysis, and placement workflow management.

The project includes:

- A Flask application and template-based interface.
- Oracle-backed analytical queries.
- PL/SQL-driven application and offer workflows.
- Automated Python regression tests.
- SQL validation scripts for key analytics and workflow behavior.
- TEST/DEMO database-profile safeguards.

The existing tests provide evidence for the behaviors they cover, but the project still requires additional work before production deployment, particularly authentication, authorization, broader integration testing, and operational hardening.

---

## License and Usage

This is an academic project. Add the appropriate license and attribution information if the repository will be distributed publicly.