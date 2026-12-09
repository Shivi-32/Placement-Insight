# Placement Insight

Placement Insight brings campus recruitment information into one place. Students can check whether they meet a role's requirements, see how their recorded skills and experience compare with the job, and follow their applications. Placement teams can review candidates, manage recruitment rounds and offers, and look for skill gaps across a cohort.

The application is built with Flask and Oracle Database. Most of the eligibility, fit and recruitment rules live in the database, rather than being repeated across application pages.

> **Current status:** Placement Insight is a locally run prototype. Its demonstration records are synthetic, and its Fit Index is a rule-based measure—not a machine-learning prediction or a probability of getting hired.

## Features

### Student workspace

- View academic details, skills, projects, certifications and preferences.
- Browse job openings and check mandatory eligibility conditions.
- See a job-fit breakdown and identify missing or partially covered skills.
- Submit applications, track their status and respond to offers.

### Placement team workspace

- Browse student profiles and review student–job fit.
- Check eligibility results and the reasons behind them.
- Review applications and record recruitment-round results.
- Create offers and view placement and cohort-level summaries.

### Database and access controls

- Separate student and placement-officer roles, with student-record ownership checks.
- Oracle views for eligibility, skill match, fit, skill gaps and placement summaries.
- PL/SQL procedures for applications, recruitment results, offers and offer responses.
- Relational constraints and triggers to protect data relationships and recruitment state changes.

## How the Fit Index is calculated

The system checks mandatory eligibility before calculating job fit. A student who does not meet a job's mandatory conditions receives an eligibility result with reason codes; the system does not assign that student–job pair a Fit Index.

For an eligible pair, the Fit Index combines three components:

| Component | Weight |
| --- | ---: |
| Required-skill match | 60% |
| Project and certification evidence | 20% |
| Role and location preferences | 20% |

Intermediate and Advanced proficiency receive full credit for a required skill. Beginner proficiency receives half credit, while a skill that is not recorded receives no credit. When preference information cannot be evaluated, the available skill and evidence weights are scaled proportionally. A job with no required skills has no Fit Index.

The displayed bands are Strong (75 and above), Moderate (50 to below 75) and Weak (below 50). These are project-defined categories; they have not been validated as hiring thresholds.

## Built with

- **Database:** Oracle AI Database 26ai Free, SQL and PL/SQL
- **Application:** Python, Flask and `python-oracledb`
- **Interface:** Jinja2, HTML, CSS and JavaScript
- **Authentication and security:** Flask-Login, Flask-WTF and Werkzeug password hashing
- **Configuration and testing:** `python-dotenv` and `pytest`

## Run locally

### Requirements

- Python installed on your machine
- An Oracle Database instance with the Placement Insight schema installed
- Git

### 1. Clone the repository

```bash
git clone https://github.com/Shivi-32/Placement-Insight.git
cd Placement-Insight
```

### 2. Create a virtual environment and install packages

In Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

### 3. Configure the database connection

```powershell
Copy-Item .env.example .env
```

Open `.env` and enter the connection details for your Oracle instance and the local application settings. Keep `.env` on your machine: do not commit database passwords, secret keys or real student information.

### 4. Create the database objects

The deployment scripts are in `db/deployment/`. Run them, in order, against a dedicated development or test schema:

1. `01_schema_and_golden_seed.sql`
2. `02_database_engine.sql`
3. `03_authentication.sql`

Read the deployment and seeding notes before running these scripts. In particular, do not run setup or seed scripts against a database whose existing data you need to preserve. The demonstration cohort instructions are in `docs/DEMO_COHORT_SETUP.md` and `docs/TEST_SCHEMA_COHORT_SEED_WARNING.md`.

### 5. Start the application

```powershell
python run.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser.

## Tests

Run the Python tests from the project directory:

```powershell
python -m pytest tests\python -q
```

The latest recorded run completed with **74 passing Python tests**. SQL validation scripts are kept separately in `tests/sql/`. Some of those checks were run against the original test fixture and have not yet been rerun against the expanded 25-student demonstration cohort, so check their assumptions and target schema before using them.

## Project structure

```text
Placement-Insight/
├── app/          # Flask routes, services, templates and static files
├── db/           # Oracle schema, views, PL/SQL and authentication scripts
├── docs/         # Setup notes and demonstration-data documentation
├── ingestion/    # Data-ingestion components
├── scripts/      # Demonstration-data utilities
├── tests/        # Python tests and SQL validation scripts
├── .env.example  # Example local configuration
├── run.py        # Application entry point
└── requirements.txt
```

## Limitations and future work

- The 25-student demonstration cohort, job postings and evidence records are synthetic. They are for testing and demonstration, not a representative view of a university or the job market.
- The Fit Index uses fixed, explainable rules. It has not been trained or evaluated against historical hiring outcomes.
- Results depend on the information recorded in student profiles. The application does not independently test practical skills.
- Live job-portal integration, general-purpose resume parsing, public self-registration and a learned ranking model are not part of the current version.
- The application is intended for local use. A real institutional deployment would need additional work on hosting, account recovery, security, privacy, backups and monitoring.

Future work includes refreshing the SQL validation suite for the expanded dataset, adding a reviewed import process for institutional and employer data, and evaluating the Fit Index weights against a suitable validation dataset.
