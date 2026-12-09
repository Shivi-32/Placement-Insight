#!/usr/bin/env python3
"""Seed the synthetic 25-student cohort into the local PLACEMENT_TEST schema.

WARNING: this deliberately replaces the six golden student fixtures, adds 19 students
and 21 jobs, and invalidates SQL checks that expect the original six-student/three-job
baseline. Use only when you explicitly want the TEST schema to hold demo data.
The script never deletes STUDENT/APPLICATION/OFFER rows and never prints secrets.
"""
from __future__ import annotations

import getpass
import os
import re
import sys
from datetime import date
from pathlib import Path

import oracledb
from dotenv import dotenv_values
from werkzeug.security import generate_password_hash

ROOT = Path(__file__).resolve().parents[1]
APPROVAL_TOKEN = "I_ACCEPT_TEST_FIXTURE_CHANGE"
EXPECTED_USER = "PLACEMENT_TEST"
EXPECTED_CONTAINER = "FREEPDB1"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
SEED_SOURCE_PREFIX = "PI_DEMO_COHORT_"
SEED_JOB_PREFIX = "DPI"
SEED_POSTED_DATE = date(2026, 10, 28)

# Canonical name -> category. Existing skill names are reused case-insensitively.
SKILLS = {
    "Python": "Programming", "SQL": "Database", "Power BI": "Visualization",
    "Statistics": "Analytics", "Excel": "Analytics", "Machine Learning": "Data Science",
    "Pandas": "Data Science", "NumPy": "Data Science", "Java": "Programming",
    "Git": "Developer Tools", "REST APIs": "Backend Development", "Spring Boot": "Backend Development",
    "Tableau": "Visualization", "Figma": "Design", "UX Research": "Design",
    "HTML": "Web Development", "CSS": "Web Development", "JavaScript": "Web Development",
    "TypeScript": "Web Development", "React": "Web Development", "Node.js": "Backend Development",
    "Networking": "Infrastructure", "Linux": "Infrastructure", "Cybersecurity": "Security",
    "Selenium": "Quality Engineering", "AWS": "Cloud", "Docker": "DevOps",
    "CI/CD": "DevOps", "Kotlin": "Mobile Development", "Agile": "Product Delivery",
    "Oracle PL/SQL": "Database", "C": "Programming", "Embedded C": "Embedded Systems",
    "ETL": "Data Engineering", "Kubernetes": "DevOps", "C#": "Programming",
    "Unity": "Game Development", "SEO Analytics": "Marketing Analytics", "ITIL": "IT Operations",
    "Salesforce": "Enterprise Systems", "Scripting": "Automation", "Data Modelling": "Data Engineering",
    "API Testing": "Quality Engineering", "Bash": "Infrastructure", "Cloud Security": "Security",
    "Accessibility Testing": "Design",
}

ROLE_FAMILIES = {
    "Data Scientist": "Data Science", "Data Analyst": "Analytics", "Software Engineer": "Software",
    "Frontend Developer": "Software", "Backend Developer": "Software", "Full Stack Developer": "Software",
    "QA Automation Engineer": "Quality Engineering", "Cloud Engineer": "Cloud & Infrastructure",
    "DevOps Engineer": "Cloud & Infrastructure", "Cybersecurity Analyst": "Security",
    "Business Analyst": "Business & Product", "UI/UX Designer": "Design",
    "Mobile App Developer": "Software", "Database Administrator": "Database",
    "Embedded Systems Engineer": "Embedded Systems", "Network Engineer": "Infrastructure",
    "Data Engineer": "Data Engineering", "Product Analyst": "Business & Product",
    "Game Developer": "Software", "IT Support Analyst": "IT Operations",
    "Analytics Engineer": "Analytics",
}

LOCATIONS = {
    "Chennai": ("Tamil Nadu", "India"), "Bengaluru": ("Karnataka", "India"),
    "Hyderabad": ("Telangana", "India"), "Pune": ("Maharashtra", "India"),
    "Mumbai": ("Maharashtra", "India"), "Coimbatore": ("Tamil Nadu", "India"),
    "Gurugram": ("Haryana", "India"), "Kochi": ("Kerala", "India"),
    "Noida": ("Uttar Pradesh", "India"), "Remote": ("Remote", "India"),
}

# The student names and identifiers are exactly the requested S001-S025 cohort.
STUDENTS = [
    dict(name="Aarav", program=1, grad=2030, semester=3, cgpa=8.83, backlogs=0, tenth=92.4, twelfth=91.2, salary=8.0,
         skills=[("Python","ADVANCED"),("SQL","ADVANCED"),("Power BI","INTERMEDIATE"),("Statistics","INTERMEDIATE"),("Pandas","INTERMEDIATE")],
         project=("Retail Sales Intelligence Dashboard","Analytics","Built a sales reporting dashboard with SQL data preparation, KPI definitions, and interactive Power BI pages.", ["SQL","Power BI","Statistics"]),
         cert=("Applied BI Reporting","Campus Skills Lab","Power BI"), roles=["Data Analyst","Analytics Engineer"], locations=["Chennai","Bengaluru"]),
    dict(name="Amit", program=2, grad=2029, semester=4, cgpa=8.21, backlogs=0, tenth=88.2, twelfth=87.6, salary=7.0,
         skills=[("Java","ADVANCED"),("SQL","INTERMEDIATE"),("Git","INTERMEDIATE"),("REST APIs","INTERMEDIATE"),("Spring Boot","BEGINNER")],
         project=("Inventory Service API","Software Engineering","Created a Java service for inventory records with REST endpoints, validation, and relational persistence.",["Java","Spring Boot","REST APIs","SQL"]),
         cert=("Java Service Development","Software Practice Lab","Java"), roles=["Software Engineer","Backend Developer"], locations=["Bengaluru","Chennai"]),
    dict(name="Arjun", program=1, grad=2030, semester=3, cgpa=9.12, backlogs=0, tenth=94.0, twelfth=93.1, salary=9.0,
         skills=[("Python","ADVANCED"),("Machine Learning","ADVANCED"),("NumPy","INTERMEDIATE"),("Pandas","ADVANCED"),("Statistics","ADVANCED")],
         project=("Customer Churn Risk Study","Data Science","Compared baseline classification models, documented evaluation metrics, and summarized the drivers of customer churn.",["Python","Machine Learning","Pandas","Statistics"]),
         cert=("Applied Machine Learning Foundations","Data Lab Academy","Machine Learning"), roles=["Data Scientist","Data Engineer"], locations=["Bengaluru","Remote"]),
    dict(name="Anya", program=2, grad=2028, semester=6, cgpa=8.47, backlogs=0, tenth=90.5, twelfth=89.2, salary=6.0,
         skills=[("Figma","ADVANCED"),("UX Research","INTERMEDIATE"),("HTML","INTERMEDIATE"),("CSS","INTERMEDIATE"),("JavaScript","BEGINNER")],
         project=("Campus Services UX Case Study","Design","Mapped common student tasks, conducted a small usability review, and prototyped a more accessible service flow.",["Figma","UX Research","HTML","CSS"]),
         cert=("Human-Centred Interface Design","Design Practice Lab","Figma"), roles=["UI/UX Designer","Frontend Developer"], locations=["Chennai","Remote"]),
    dict(name="Dev", program=1, grad=2030, semester=3, cgpa=7.94, backlogs=1, tenth=85.8, twelfth=84.6, salary=6.5,
         skills=[("JavaScript","ADVANCED"),("TypeScript","INTERMEDIATE"),("React","INTERMEDIATE"),("HTML","ADVANCED"),("CSS","ADVANCED"),("Git","INTERMEDIATE")],
         project=("Student Opportunity Board","Web Development","Implemented reusable interface components, responsive job cards, and client-side search states for a student opportunity board.",["JavaScript","React","HTML","CSS"]),
         cert=("Modern Web UI Foundations","Web Skills Lab","React"), roles=["Frontend Developer","Full Stack Developer"], locations=["Chennai","Hyderabad"]),
    dict(name="Diya", program=2, grad=2029, semester=4, cgpa=8.36, backlogs=0, tenth=91.3, twelfth=90.8, salary=7.5,
         skills=[("Networking","INTERMEDIATE"),("Linux","ADVANCED"),("Cybersecurity","INTERMEDIATE"),("Python","INTERMEDIATE"),("Bash","BEGINNER")],
         project=("Security Log Review Toolkit","Security","Created a simple log parsing workflow to flag repeated authentication failures and summarize suspicious event patterns.",["Python","Linux","Cybersecurity"]),
         cert=("Cybersecurity Essentials Lab","Security Practice Lab","Cybersecurity"), roles=["Cybersecurity Analyst","Network Engineer"], locations=["Bengaluru","Chennai"]),
    dict(name="Hari", program=2, grad=2028, semester=5, cgpa=9.28, backlogs=0, tenth=96.0, twelfth=94.5, salary=8.5,
         skills=[("SQL","ADVANCED"),("Tableau","ADVANCED"),("Excel","ADVANCED"),("Statistics","INTERMEDIATE"),("Python","INTERMEDIATE")],
         project=("People Analytics Report","Analytics","Prepared a workforce reporting dataset and built visual summaries for attrition, hiring funnel, and department trends.",["SQL","Tableau","Excel","Statistics"]),
         cert=("Business Intelligence Reporting","Analytics Skills Lab","Tableau"), roles=["Data Analyst","Business Analyst"], locations=["Chennai","Pune"]),
    dict(name="Isha", program=2, grad=2029, semester=3, cgpa=8.68, backlogs=0, tenth=90.0, twelfth=88.9, salary=6.5,
         skills=[("Python","INTERMEDIATE"),("Selenium","ADVANCED"),("SQL","INTERMEDIATE"),("Git","INTERMEDIATE"),("API Testing","INTERMEDIATE")],
         project=("Web Regression Test Suite","Quality Engineering","Automated repeatable browser checks and API test cases for a sample course-registration workflow.",["Python","Selenium","API Testing","SQL"]),
         cert=("Browser Test Automation","Quality Engineering Lab","Selenium"), roles=["QA Automation Engineer","Software Engineer"], locations=["Pune","Remote"]),
    dict(name="Jai", program=1, grad=2030, semester=4, cgpa=7.72, backlogs=1, tenth=87.2, twelfth=85.4, salary=6.0,
         skills=[("AWS","INTERMEDIATE"),("Docker","INTERMEDIATE"),("Linux","ADVANCED"),("Git","INTERMEDIATE"),("CI/CD","BEGINNER")],
         project=("Containerised Web Service","Cloud Infrastructure","Packaged a small web service in a container and documented environment configuration, deployment steps, and runtime checks.",["AWS","Docker","Linux","Git"]),
         cert=("Cloud Infrastructure Foundations","Cloud Practice Lab","AWS"), roles=["Cloud Engineer","DevOps Engineer"], locations=["Bengaluru","Remote"]),
    dict(name="Kabir", program=2, grad=2028, semester=5, cgpa=8.07, backlogs=0, tenth=86.4, twelfth=88.0, salary=7.0,
         skills=[("Java","INTERMEDIATE"),("Spring Boot","ADVANCED"),("REST APIs","ADVANCED"),("SQL","INTERMEDIATE"),("Git","INTERMEDIATE")],
         project=("Order Management Backend","Software Engineering","Designed API endpoints for order status transitions, input checks, and persistence to a relational database.",["Java","Spring Boot","REST APIs","SQL"]),
         cert=("REST API Development","Backend Engineering Lab","Spring Boot"), roles=["Backend Developer","Software Engineer"], locations=["Hyderabad","Bengaluru"]),
    dict(name="Kavya", program=1, grad=2030, semester=3, cgpa=9.41, backlogs=0, tenth=97.1, twelfth=95.8, salary=9.0,
         skills=[("SQL","ADVANCED"),("Excel","ADVANCED"),("Power BI","ADVANCED"),("Statistics","ADVANCED"),("Python","INTERMEDIATE")],
         project=("Product Funnel Analysis","Product Analytics","Measured stage-to-stage conversion in a sample product funnel and presented segment comparisons with actionable caveats.",["SQL","Excel","Power BI","Statistics"]),
         cert=("Product Metrics and Analysis","Analytics Skills Lab","Statistics"), roles=["Product Analyst","Data Analyst"], locations=["Bengaluru","Mumbai"]),
    dict(name="Maya", program=1, grad=2030, semester=4, cgpa=8.54, backlogs=0, tenth=91.8, twelfth=90.2, salary=6.5,
         skills=[("Figma","ADVANCED"),("UX Research","ADVANCED"),("HTML","INTERMEDIATE"),("CSS","INTERMEDIATE"),("Accessibility Testing","BEGINNER")],
         project=("Accessible Student Portal Review","Design","Reviewed navigation, form labelling, contrast, and mobile layouts; documented prototype improvements.",["Figma","UX Research","HTML","CSS"]),
         cert=("Usability and Accessibility","Design Practice Lab","UX Research"), roles=["UI/UX Designer","Frontend Developer"], locations=["Remote","Chennai"]),
    dict(name="Mira", program=2, grad=2029, semester=4, cgpa=7.89, backlogs=0, tenth=89.6, twelfth=87.7, salary=7.0,
         skills=[("Kotlin","INTERMEDIATE"),("REST APIs","INTERMEDIATE"),("Git","INTERMEDIATE"),("SQL","BEGINNER"),("Java","INTERMEDIATE")],
         project=("Campus Events Mobile App","Mobile Development","Prototyped a campus event feed with category filters and an API-backed event detail screen.",["Kotlin","REST APIs","SQL","Git"]),
         cert=("Android Development Foundations","Mobile Engineering Lab","Kotlin"), roles=["Mobile App Developer","Software Engineer"], locations=["Hyderabad","Bengaluru"]),
    dict(name="Neha", program=2, grad=2028, semester=5, cgpa=8.96, backlogs=0, tenth=93.2, twelfth=92.5, salary=8.0,
         skills=[("Excel","ADVANCED"),("SQL","INTERMEDIATE"),("Agile","INTERMEDIATE"),("Tableau","INTERMEDIATE"),("Salesforce","BEGINNER")],
         project=("Requirements-to-Report Tracker","Business Analysis","Converted a sample stakeholder brief into user stories, acceptance criteria, and an operational report.",["Excel","SQL","Agile","Tableau"]),
         cert=("Business Requirements Analysis","Business Skills Lab","Agile"), roles=["Business Analyst","Product Analyst"], locations=["Chennai","Gurugram"]),
    dict(name="Rahul", program=1, grad=2030, semester=3, cgpa=7.63, backlogs=1, tenth=84.3, twelfth=82.9, salary=7.0,
         skills=[("Docker","ADVANCED"),("Kubernetes","INTERMEDIATE"),("Linux","ADVANCED"),("CI/CD","INTERMEDIATE"),("AWS","INTERMEDIATE"),("Bash","INTERMEDIATE")],
         project=("Build-and-Deploy Pipeline","DevOps","Set up a repeatable build pipeline for a containerised service and documented deployment checks and rollback considerations.",["Docker","Linux","CI/CD","AWS"]),
         cert=("Deployment Automation","Platform Engineering Lab","Docker"), roles=["DevOps Engineer","Cloud Engineer"], locations=["Bengaluru","Remote"]),
    dict(name="Rohan", program=2, grad=2029, semester=4, cgpa=9.03, backlogs=0, tenth=94.2, twelfth=92.6, salary=8.5,
         skills=[("JavaScript","ADVANCED"),("React","ADVANCED"),("Node.js","INTERMEDIATE"),("SQL","INTERMEDIATE"),("REST APIs","INTERMEDIATE"),("Git","ADVANCED")],
         project=("Room and Resource Booking App","Full Stack Development","Built a booking workflow with a React interface, API-based operations, and relational data persistence.",["JavaScript","React","Node.js","SQL","REST APIs"]),
         cert=("Full-Stack Application Development","Web Skills Lab","Node.js"), roles=["Full Stack Developer","Frontend Developer"], locations=["Bengaluru","Hyderabad"]),
    dict(name="Riya", program=2, grad=2028, semester=6, cgpa=8.33, backlogs=0, tenth=89.8, twelfth=90.3, salary=6.5,
         skills=[("SQL","ADVANCED"),("Oracle PL/SQL","INTERMEDIATE"),("Linux","INTERMEDIATE"),("Python","BEGINNER"),("Data Modelling","INTERMEDIATE")],
         project=("Database Health Monitor","Database Systems","Designed checks for object availability, row-count trends, and query response summaries in a demonstration database.",["SQL","Oracle PL/SQL","Linux","Data Modelling"]),
         cert=("Oracle Database Foundations","Database Practice Lab","Oracle PL/SQL"), roles=["Database Administrator","Backend Developer"], locations=["Chennai","Pune"]),
    dict(name="Sai", program=2, grad=2029, semester=3, cgpa=7.48, backlogs=1, tenth=83.7, twelfth=81.8, salary=5.5,
         skills=[("C","ADVANCED"),("Embedded C","INTERMEDIATE"),("Networking","BEGINNER"),("Linux","INTERMEDIATE"),("Git","BEGINNER")],
         project=("Sensor Telemetry Prototype","Embedded Systems","Processed sample sensor readings and transmitted device status to a lightweight monitoring interface.",["C","Embedded C","Networking","Linux"]),
         cert=("Embedded C Foundations","Embedded Practice Lab","Embedded C"), roles=["Embedded Systems Engineer","Network Engineer"], locations=["Coimbatore","Chennai"]),
    dict(name="Sam", program=2, grad=2028, semester=6, cgpa=8.14, backlogs=0, tenth=87.9, twelfth=86.3, salary=5.5,
         skills=[("Networking","ADVANCED"),("Linux","INTERMEDIATE"),("Cybersecurity","BEGINNER"),("Bash","INTERMEDIATE"),("Python","BEGINNER")],
         project=("Network Diagnostics Report","Infrastructure","Collected and summarised sample network checks and documented common connectivity troubleshooting steps.",["Networking","Linux","Bash","Python"]),
         cert=("Network Troubleshooting","Network Practice Lab","Networking"), roles=["Network Engineer","IT Support Analyst"], locations=["Chennai","Coimbatore"]),
    dict(name="Sana", program=1, grad=2030, semester=4, cgpa=9.67, backlogs=0, tenth=98.1, twelfth=97.3, salary=9.5,
         skills=[("Python","ADVANCED"),("SQL","ADVANCED"),("ETL","ADVANCED"),("Docker","INTERMEDIATE"),("AWS","INTERMEDIATE"),("Pandas","ADVANCED")],
         project=("Multi-Source Data Pipeline","Data Engineering","Built a repeatable extract-transform-load workflow with validation rules and a concise data-quality summary.",["Python","SQL","ETL","Docker"]),
         cert=("Data Pipeline Engineering","Data Engineering Lab","ETL"), roles=["Data Engineer","Analytics Engineer"], locations=["Bengaluru","Remote"]),
    dict(name="Tara", program=2, grad=2029, semester=4, cgpa=8.59, backlogs=0, tenth=91.0, twelfth=89.7, salary=7.5,
         skills=[("Java","ADVANCED"),("SQL","INTERMEDIATE"),("Git","INTERMEDIATE"),("Spring Boot","INTERMEDIATE"),("REST APIs","INTERMEDIATE")],
         project=("Course Registration API","Software Engineering","Implemented course search and registration endpoints with server-side validation and a relational data model.",["Java","SQL","Spring Boot","REST APIs"]),
         cert=("Java Application Foundations","Software Practice Lab","Java"), roles=["Software Engineer","Backend Developer"], locations=["Chennai","Bengaluru"]),
    dict(name="Veer", program=1, grad=2030, semester=3, cgpa=7.81, backlogs=0, tenth=88.0, twelfth=86.8, salary=7.5,
         skills=[("AWS","INTERMEDIATE"),("Cybersecurity","INTERMEDIATE"),("Cloud Security","BEGINNER"),("Linux","INTERMEDIATE"),("Networking","INTERMEDIATE")],
         project=("Cloud Configuration Audit","Security","Reviewed a sample cloud configuration checklist and recorded least-privilege and exposure findings for remediation.",["AWS","Cybersecurity","Cloud Security","Networking"]),
         cert=("Cloud Security Foundations","Security Practice Lab","Cloud Security"), roles=["Cybersecurity Analyst","Cloud Engineer"], locations=["Bengaluru","Remote"]),
    dict(name="Yash", program=2, grad=2028, semester=5, cgpa=8.72, backlogs=0, tenth=92.8, twelfth=91.5, salary=6.5,
         skills=[("C#","INTERMEDIATE"),("Unity","ADVANCED"),("Git","INTERMEDIATE"),("JavaScript","BEGINNER"),("Scripting","INTERMEDIATE")],
         project=("Interactive Puzzle Game","Game Development","Built a small interactive puzzle prototype with score tracking, reusable scene logic, and clear user feedback.",["C#","Unity","Git","Scripting"]),
         cert=("Interactive Game Development","Interactive Systems Lab","Unity"), roles=["Game Developer","Software Engineer"], locations=["Hyderabad","Remote"]),
    dict(name="Zara", program=2, grad=2029, semester=3, cgpa=9.22, backlogs=0, tenth=95.0, twelfth=94.1, salary=8.0,
         skills=[("Excel","ADVANCED"),("Tableau","INTERMEDIATE"),("SQL","INTERMEDIATE"),("Power BI","INTERMEDIATE"),("SEO Analytics","ADVANCED")],
         project=("Digital Campaign Performance Review","Marketing Analytics","Compared acquisition and engagement metrics across a sample campaign dataset and documented measurement limitations.",["Excel","Tableau","SQL","SEO Analytics"]),
         cert=("Digital Campaign Analytics","Marketing Analytics Lab","SEO Analytics"), roles=["Product Analyst","Business Analyst"], locations=["Mumbai","Remote"]),
    dict(name="Zoey", program=2, grad=2027, semester=7, cgpa=7.96, backlogs=1, tenth=86.8, twelfth=85.1, salary=4.5,
         skills=[("Linux","INTERMEDIATE"),("Networking","INTERMEDIATE"),("ITIL","BEGINNER"),("SQL","BEGINNER"),("Python","BEGINNER")],
         project=("IT Service Desk Trends","IT Operations","Summarised a sample incident log by category, priority, and resolution time to highlight operational patterns.",["Linux","Networking","ITIL","SQL"]),
         cert=("IT Service Operations","IT Operations Lab","ITIL"), roles=["IT Support Analyst","Network Engineer"], locations=["Coimbatore","Chennai"]),
]

JOBS = [
    dict(title="Graduate Software Engineer", role="Software Engineer", company="Northstar Digital", industry="Software", location="Bengaluru", low=6.0, high=10.0, grad=2029, cgpa=7.0, backlog=1, tenth=70, twelfth=70, programs=[1,2], skills=["Java","SQL","Git","REST APIs"], round="Technical Interview"),
    dict(title="Junior Frontend Developer", role="Frontend Developer", company="PixelForge Labs", industry="Web Development", location="Chennai", low=5.0, high=8.0, grad=2030, cgpa=6.5, backlog=2, tenth=65, twelfth=65, programs=[1,2], skills=["HTML","CSS","JavaScript","React"], round="Technical Assessment"),
    dict(title="Associate Backend Developer", role="Backend Developer", company="Loopstack Software", industry="Software", location="Bengaluru", low=7.0, high=11.0, grad=2029, cgpa=7.0, backlog=1, tenth=70, twelfth=70, programs=[1,2], skills=["Java","Spring Boot","SQL","REST APIs"], round="Technical Interview"),
    dict(title="Full Stack Engineer Trainee", role="Full Stack Developer", company="Blueleaf Systems", industry="Software", location="Hyderabad", low=6.0, high=10.0, grad=2030, cgpa=6.5, backlog=2, tenth=65, twelfth=65, programs=[1,2], skills=["JavaScript","React","Node.js","SQL","REST APIs"], round="Practical Coding Round"),
    dict(title="QA Automation Engineer", role="QA Automation Engineer", company="Meridian Quality Engineering", industry="Quality Engineering", location="Pune", low=4.5, high=7.0, grad=2028, cgpa=6.5, backlog=2, tenth=65, twelfth=65, programs=[2], skills=["Python","Selenium","SQL","Git"], round="Automation Exercise"),
    dict(title="Cloud Support Associate", role="Cloud Engineer", company="CloudHarbor Technologies", industry="Cloud Services", location="Chennai", low=5.0, high=8.0, grad=2028, cgpa=6.5, backlog=2, tenth=65, twelfth=65, programs=[1,2], skills=["AWS","Linux","Networking"], round="Infrastructure Interview"),
    dict(title="DevOps Engineer Trainee", role="DevOps Engineer", company="Aster Platform Systems", industry="Cloud & Infrastructure", location="Remote", low=6.0, high=9.0, grad=2029, cgpa=7.0, backlog=1, tenth=70, twelfth=70, programs=[1,2], skills=["Linux","Docker","Git","CI/CD"], round="Technical Interview"),
    dict(title="Junior Cybersecurity Analyst", role="Cybersecurity Analyst", company="Orbit Security Works", industry="Cybersecurity", location="Bengaluru", low=6.0, high=9.0, grad=2029, cgpa=7.0, backlog=1, tenth=70, twelfth=70, programs=[1,2], skills=["Networking","Cybersecurity","Linux","Python"], round="Security Assessment"),
    dict(title="Associate Business Analyst", role="Business Analyst", company="BrightPath Consulting", industry="Consulting", location="Chennai", low=4.5, high=7.0, grad=2028, cgpa=6.5, backlog=2, tenth=65, twelfth=65, programs=[1,2], skills=["Excel","SQL","Agile","Tableau"], round="Case Study"),
    dict(title="UI/UX Designer Intern", role="UI/UX Designer", company="Studio Forma", industry="Design", location="Remote", low=5.0, high=8.0, grad=2030, cgpa=6.5, backlog=2, tenth=65, twelfth=65, programs=[1,2], skills=["Figma","UX Research","HTML","CSS"], round="Portfolio Review"),
    dict(title="Mobile App Developer", role="Mobile App Developer", company="Nexora Mobility", industry="Mobile Software", location="Hyderabad", low=6.0, high=10.0, grad=2029, cgpa=7.0, backlog=1, tenth=70, twelfth=70, programs=[1,2], skills=["Kotlin","REST APIs","SQL","Git"], round="Practical Coding Round"),
    dict(title="Database Administrator Trainee", role="Database Administrator", company="DataCore Systems", industry="Database Technology", location="Pune", low=4.8, high=7.5, grad=2028, cgpa=6.5, backlog=2, tenth=65, twelfth=65, programs=[1,2], skills=["SQL","Oracle PL/SQL","Linux","Data Modelling"], round="Database Exercise"),
    dict(title="Embedded Software Engineer", role="Embedded Systems Engineer", company="Cobalt Embedded Labs", industry="Embedded Systems", location="Coimbatore", low=5.0, high=8.5, grad=2029, cgpa=7.0, backlog=1, tenth=70, twelfth=70, programs=[2], skills=["C","Embedded C","Linux","Networking"], round="Embedded Coding Round"),
    dict(title="Network Operations Engineer", role="Network Engineer", company="Signal Network Services", industry="Networking", location="Chennai", low=4.0, high=7.0, grad=2028, cgpa=6.5, backlog=2, tenth=65, twelfth=65, programs=[1,2], skills=["Networking","Linux","Cybersecurity"], round="Network Troubleshooting"),
    dict(title="Graduate Data Engineer", role="Data Engineer", company="Fieldstone Data", industry="Data Engineering", location="Bengaluru", low=7.0, high=12.0, grad=2030, cgpa=7.5, backlog=1, tenth=75, twelfth=75, programs=[1,2], skills=["Python","SQL","ETL","Docker","AWS"], round="Data Pipeline Exercise"),
    dict(title="Product Insights Analyst", role="Product Analyst", company="Pioneer Product Labs", industry="Product Analytics", location="Mumbai", low=6.0, high=9.0, grad=2029, cgpa=7.0, backlog=1, tenth=70, twelfth=70, programs=[1,2], skills=["SQL","Statistics","Excel","Power BI"], round="Analytics Case Study"),
    dict(title="Game Developer Trainee", role="Game Developer", company="Copperleaf Interactive", industry="Game Development", location="Hyderabad", low=5.0, high=8.0, grad=2028, cgpa=6.5, backlog=2, tenth=65, twelfth=65, programs=[1,2], skills=["C#","Unity","Git","Scripting"], round="Portfolio and Coding"),
    dict(title="IT Support Engineer", role="IT Support Analyst", company="Harbor IT Services", industry="IT Services", location="Coimbatore", low=3.5, high=5.5, grad=2027, cgpa=6.0, backlog=2, tenth=60, twelfth=60, programs=[1,2], skills=["Linux","Networking","ITIL","SQL"], round="Support Scenario"),
    dict(title="Analytics Engineer I", role="Analytics Engineer", company="MetricSpring Analytics", industry="Analytics", location="Bengaluru", low=6.5, high=10.0, grad=2029, cgpa=7.0, backlog=1, tenth=70, twelfth=70, programs=[1,2], skills=["SQL","Python","Power BI","Data Modelling"], round="Analytics Exercise"),
    dict(title="Cloud Platform Associate", role="Cloud Engineer", company="Aster Platform Systems", industry="Cloud & Infrastructure", location="Remote", low=7.0, high=12.0, grad=2030, cgpa=7.5, backlog=1, tenth=75, twelfth=75, programs=[1,2], skills=["AWS","Docker","Kubernetes","CI/CD","Linux"], round="Platform Interview"),
    dict(title="Data Quality Analyst", role="Data Analyst", company="Northstar Digital", industry="Analytics", location="Pune", low=5.0, high=8.0, grad=2028, cgpa=6.5, backlog=2, tenth=65, twelfth=65, programs=[1,2], skills=["SQL","Excel","Python","Statistics"], round="Data Quality Exercise"),
]


def fail(message: str) -> "NoReturn":
    raise RuntimeError(message)


def env_settings() -> dict[str, str]:
    env_path = ROOT / ".env"
    if not env_path.exists():
        env_path = ROOT / ".env.example"
    raw = {k: str(v) for k, v in dotenv_values(env_path).items() if v is not None}
    if raw.get("DB_PROFILE", "").strip().upper() != "TEST":
        fail("Safety stop: .env must select DB_PROFILE=TEST for this target. No data changed.")
    if raw.get("ORACLE_USER", "").strip().upper() != EXPECTED_USER:
        fail("Safety stop: .env must select ORACLE_USER=PLACEMENT_TEST for this target. No data changed.")
    host = raw.get("ORACLE_HOST", "localhost").strip().lower()
    port = raw.get("ORACLE_PORT", "1521").strip()
    service = raw.get("ORACLE_SERVICE", "FREEPDB1").strip()
    if host not in LOCAL_HOSTS:
        fail("Safety stop: ORACLE_HOST must be localhost/127.0.0.1/::1. No data changed.")
    if port != "1521":
        fail("Safety stop: this demo seeder only permits local Oracle port 1521. No data changed.")
    if service.upper() != EXPECTED_CONTAINER:
        fail("Safety stop: ORACLE_SERVICE must target FREEPDB1. No data changed.")
    return {"host": host, "port": port, "service": service}


def table_exists(cur, name: str) -> bool:
    cur.execute("SELECT COUNT(*) FROM USER_TABLES WHERE TABLE_NAME=:name", {"name": name.upper()})
    return int(cur.fetchone()[0]) > 0


def require_schema(cur) -> None:
    required = {
        "PROGRAM", "LOCATION", "JOB_ROLE", "SKILL", "STUDENT", "STUDENT_SKILL",
        "STUDENT_PROJECT", "PROJECT_SKILL", "STUDENT_CERTIFICATION", "STUDENT_PREF_ROLE",
        "STUDENT_PREF_LOCATION", "COMPANY", "JOB", "JOB_SKILL", "JOB_ELIGIBILITY",
        "JOB_ELIGIBLE_PROGRAM", "APPLICATION", "RECRUITMENT_ROUND", "ROUND_RESULT", "OFFER",
    }
    cur.execute("SELECT TABLE_NAME FROM USER_TABLES")
    existing = {str(row[0]).upper() for row in cur.fetchall()}
    missing = sorted(required - existing)
    if missing:
        fail("Safety stop: PLACEMENT_TEST is missing required schema objects: " + ", ".join(missing) + ". No cohort rows changed.")


def ensure_account_table(cur) -> None:
    if not table_exists(cur, "APP_ACCOUNT"):
        cur.execute("""
            CREATE TABLE APP_ACCOUNT (
                ACCOUNT_ID NUMBER GENERATED BY DEFAULT ON NULL AS IDENTITY,
                USERNAME VARCHAR2(254 CHAR) NOT NULL,
                PASSWORD_HASH VARCHAR2(255 CHAR) NOT NULL,
                ROLE VARCHAR2(30 CHAR) NOT NULL,
                STUDENT_ID VARCHAR2(30 CHAR),
                IS_ACTIVE CHAR(1) DEFAULT 'Y' NOT NULL,
                CREATED_AT TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL,
                CONSTRAINT PK_APP_ACCOUNT PRIMARY KEY (ACCOUNT_ID),
                CONSTRAINT UQ_APP_ACCOUNT_USERNAME UNIQUE (USERNAME),
                CONSTRAINT UQ_APP_ACCOUNT_STUDENT UNIQUE (STUDENT_ID),
                CONSTRAINT FK_APP_ACCOUNT_STUDENT FOREIGN KEY (STUDENT_ID) REFERENCES STUDENT (STUDENT_ID),
                CONSTRAINT CK_APP_ACCOUNT_ROLE CHECK (ROLE IN ('STUDENT', 'PLACEMENT_OFFICER')),
                CONSTRAINT CK_APP_ACCOUNT_ACTIVE CHECK (IS_ACTIVE IN ('Y', 'N')),
                CONSTRAINT CK_APP_ACCOUNT_ROLE_LINK CHECK (
                    (ROLE = 'STUDENT' AND STUDENT_ID IS NOT NULL) OR
                    (ROLE = 'PLACEMENT_OFFICER' AND STUDENT_ID IS NULL)
                )
            )
        """)
    cur.execute("SELECT COLUMN_NAME FROM USER_TAB_COLUMNS WHERE TABLE_NAME='APP_ACCOUNT'")
    cols = {str(row[0]).upper() for row in cur.fetchall()}
    needed = {"ACCOUNT_ID", "USERNAME", "PASSWORD_HASH", "ROLE", "STUDENT_ID", "IS_ACTIVE"}
    if not needed.issubset(cols):
        fail("Safety stop: APP_ACCOUNT exists but its structure is incompatible. No cohort DML has been committed.")


def next_id(cur, table: str, column: str) -> int:
    # Identifiers are internal constants passed by this script, not user input.
    cur.execute(f"SELECT NVL(MAX({column}),0)+1 FROM {table}")
    return int(cur.fetchone()[0])


def ensure_skill(cur, name: str) -> int:
    cur.execute("SELECT SKILL_ID FROM SKILL WHERE LOWER(CANONICAL_NAME)=LOWER(:name)", {"name": name})
    row = cur.fetchone()
    if row:
        return int(row[0])
    skill_id = next_id(cur, "SKILL", "SKILL_ID")
    cur.execute("INSERT INTO SKILL(SKILL_ID,CANONICAL_NAME,CATEGORY) VALUES(:id,:name,:category)",
                 {"id": skill_id, "name": name, "category": SKILLS.get(name, "General")})
    return skill_id


def ensure_role(cur, name: str) -> int:
    cur.execute("SELECT ROLE_ID FROM JOB_ROLE WHERE LOWER(ROLE_NAME)=LOWER(:name)", {"name": name})
    row = cur.fetchone()
    if row:
        return int(row[0])
    role_id = next_id(cur, "JOB_ROLE", "ROLE_ID")
    cur.execute("INSERT INTO JOB_ROLE(ROLE_ID,ROLE_NAME,ROLE_FAMILY) VALUES(:id,:name,:family)",
                 {"id": role_id, "name": name, "family": ROLE_FAMILIES.get(name, "Technology")})
    return role_id


def ensure_location(cur, city: str) -> int:
    state, country = LOCATIONS[city]
    cur.execute("""
        SELECT LOCATION_ID FROM LOCATION
        WHERE LOWER(CITY)=LOWER(:city)
          AND LOWER(NVL(STATE,'~'))=LOWER(:state)
          AND LOWER(NVL(COUNTRY,'~'))=LOWER(:country)
    """, {"city": city, "state": state, "country": country})
    row = cur.fetchone()
    if row:
        return int(row[0])
    location_id = next_id(cur, "LOCATION", "LOCATION_ID")
    cur.execute("INSERT INTO LOCATION(LOCATION_ID,CITY,STATE,COUNTRY) VALUES(:id,:city,:state,:country)",
                 {"id": location_id, "city": city, "state": state, "country": country})
    return location_id


def ensure_company(cur, name: str, industry: str) -> int:
    cur.execute("SELECT COMPANY_ID FROM COMPANY WHERE LOWER(CANONICAL_NAME)=LOWER(:name)", {"name": name})
    row = cur.fetchone()
    if row:
        return int(row[0])
    company_id = next_id(cur, "COMPANY", "COMPANY_ID")
    cur.execute("INSERT INTO COMPANY(COMPANY_ID,CANONICAL_NAME,INDUSTRY) VALUES(:id,:name,:industry)",
                 {"id": company_id, "name": name, "industry": industry})
    return company_id


def check_cohort_boundary(cur) -> None:
    allowed = {f"S{i:03d}" for i in range(1, 26)}
    current_rows: dict[str, tuple[str, str]] = {}
    cur.execute("SELECT STUDENT_ID, NAME, EMAIL FROM STUDENT")
    for sid, name, email in cur.fetchall():
        current_rows[str(sid).upper()] = (str(name), str(email))
    outside = sorted(set(current_rows) - allowed)
    if outside:
        fail("Safety stop: TEST schema contains student IDs outside S001-S025 (" + ", ".join(outside[:12]) + "). "
             "This script will not delete or overwrite unrelated students. Inspect the schema before continuing.")

    # S001-S006 may be the original six golden TEST fixtures or a previous run of
    # this exact cohort seed. Refuse to relabel unrelated records accidentally.
    legacy_names = {
        "S001": "Golden Student", "S002": "Beginner Student", "S003": "Workflow Student",
        "S004": "No Evidence Student", "S005": "No Skills Student", "S006": "No Preference Student",
    }
    for n, profile in enumerate(STUDENTS, start=1):
        sid = f"S{n:03d}"
        if sid not in current_rows:
            continue
        existing_name, existing_email = current_rows[sid]
        desired_name = profile["name"]
        desired_email = f"{desired_name.lower()}{sid.lower()}@placement.local"
        if n <= 6:
            allowed_existing = {legacy_names[sid], desired_name}
            allowed_email = {f"s{n:03d}@test.local", desired_email}
            if existing_name not in allowed_existing or existing_email.lower() not in {v.lower() for v in allowed_email}:
                fail(f"Safety stop: {sid} is not a recognized golden/demo cohort row. No data was changed.")
        elif existing_name != desired_name or existing_email.lower() != desired_email.lower():
            fail(f"Safety stop: {sid} already exists but does not match this seeded cohort. No data was changed.")

    # If target registration numbers already belong to a different student, don't collide with a unique constraint.
    for n in range(1, 26):
        reg_no = f"26CSE{n:04d}"
        student_id = f"S{n:03d}"
        cur.execute("SELECT STUDENT_ID FROM STUDENT WHERE REG_NO=:reg", {"reg": reg_no})
        row = cur.fetchone()
        if row and str(row[0]).upper() != student_id:
            fail(f"Safety stop: registration number {reg_no} already belongs to {row[0]}. No cohort DML committed.")


def student_id_for(index: int) -> str:
    return f"S{index:03d}"


def seed_students(cur, role_ids: dict[str, int], location_ids: dict[str, int], skill_ids: dict[str, int], shared_password: str) -> None:
    project_next = next_id(cur, "STUDENT_PROJECT", "PROJECT_ID")
    cert_next = next_id(cur, "STUDENT_CERTIFICATION", "CERT_ID")

    for index, s in enumerate(STUDENTS, start=1):
        sid = student_id_for(index)
        email = f"{s['name'].lower()}{sid.lower()}@placement.local"
        reg_no = f"26CSE{index:04d}"
        resume_url = None  # Avoid presenting fabricated resume links as real evidence.
        cur.execute("SELECT STUDENT_ID FROM STUDENT WHERE STUDENT_ID=:sid", {"sid": sid})
        exists = cur.fetchone() is not None
        params = {
            "sid": sid, "reg_no": reg_no, "name": s["name"], "email": email,
            "program": s["program"], "grad": s["grad"], "semester": s["semester"],
            "cgpa": s["cgpa"], "backlogs": s["backlogs"], "tenth": s["tenth"],
            "twelfth": s["twelfth"], "salary": s["salary"], "resume": resume_url,
        }
        if exists:
            cur.execute("""
                UPDATE STUDENT SET REG_NO=:reg_no, NAME=:name, EMAIL=:email, PROGRAM_ID=:program,
                    GRAD_YEAR=:grad, SEMESTER=:semester, CGPA=:cgpa, BACKLOGS=:backlogs,
                    TENTH_PCT=:tenth, TWELFTH_PCT=:twelfth, MIN_SALARY_LPA=:salary, RESUME_URL=:resume
                WHERE STUDENT_ID=:sid
            """, params)
        else:
            cur.execute("""
                INSERT INTO STUDENT(STUDENT_ID,REG_NO,NAME,EMAIL,PROGRAM_ID,GRAD_YEAR,SEMESTER,CGPA,
                                    BACKLOGS,TENTH_PCT,TWELFTH_PCT,MIN_SALARY_LPA,RESUME_URL)
                VALUES(:sid,:reg_no,:name,:email,:program,:grad,:semester,:cgpa,:backlogs,:tenth,:twelfth,:salary,:resume)
            """, params)

        # Add or update a distinctive practical skill set for each student.
        for skill_name, proficiency in s["skills"]:
            skill_id = skill_ids[skill_name]
            cur.execute("SELECT PROFICIENCY FROM STUDENT_SKILL WHERE STUDENT_ID=:sid AND SKILL_ID=:skill", {"sid": sid, "skill": skill_id})
            if cur.fetchone():
                cur.execute("UPDATE STUDENT_SKILL SET PROFICIENCY=:prof WHERE STUDENT_ID=:sid AND SKILL_ID=:skill",
                            {"prof": proficiency, "sid": sid, "skill": skill_id})
            else:
                cur.execute("INSERT INTO STUDENT_SKILL(STUDENT_ID,SKILL_ID,PROFICIENCY) VALUES(:sid,:skill,:prof)",
                            {"sid": sid, "skill": skill_id, "prof": proficiency})

        # Every profile receives at least one project as tangible evidence.
        title, domain, description, project_skill_names = s["project"]
        cur.execute("SELECT PROJECT_ID FROM STUDENT_PROJECT WHERE STUDENT_ID=:sid AND TITLE=:title", {"sid": sid, "title": title})
        row = cur.fetchone()
        if row:
            project_id = int(row[0])
            cur.execute("UPDATE STUDENT_PROJECT SET DOMAIN=:domain, DESCRIPTION=:description WHERE PROJECT_ID=:pid",
                        {"domain": domain, "description": description, "pid": project_id})
        else:
            project_id = project_next
            project_next += 1
            cur.execute("INSERT INTO STUDENT_PROJECT(PROJECT_ID,STUDENT_ID,TITLE,DOMAIN,DESCRIPTION) VALUES(:pid,:sid,:title,:domain,:description)",
                        {"pid": project_id, "sid": sid, "title": title, "domain": domain, "description": description})
        for skill_name in project_skill_names:
            skill_id = skill_ids[skill_name]
            cur.execute("SELECT 1 FROM PROJECT_SKILL WHERE PROJECT_ID=:pid AND SKILL_ID=:skill", {"pid": project_id, "skill": skill_id})
            if not cur.fetchone():
                cur.execute("INSERT INTO PROJECT_SKILL(PROJECT_ID,SKILL_ID) VALUES(:pid,:skill)", {"pid": project_id, "skill": skill_id})

        cert_name, issuer, cert_skill = s["cert"]
        cert_skill_id = skill_ids[cert_skill]
        cur.execute("""
            SELECT CERT_ID FROM STUDENT_CERTIFICATION
            WHERE STUDENT_ID=:sid AND CERT_NAME=:name AND ISSUER=:issuer
        """, {"sid": sid, "name": cert_name, "issuer": issuer})
        row = cur.fetchone()
        if row:
            cur.execute("UPDATE STUDENT_CERTIFICATION SET SKILL_ID=:skill,CERT_YEAR=2026 WHERE CERT_ID=:cid",
                        {"skill": cert_skill_id, "cid": int(row[0])})
        else:
            cur.execute("""
                INSERT INTO STUDENT_CERTIFICATION(CERT_ID,STUDENT_ID,SKILL_ID,CERT_NAME,ISSUER,CERT_YEAR)
                VALUES(:cid,:sid,:skill,:name,:issuer,2026)
            """, {"cid": cert_next, "sid": sid, "skill": cert_skill_id, "name": cert_name, "issuer": issuer})
            cert_next += 1

        # Rebuild preferences only for this demo cohort. No applications/offers are touched.
        cur.execute("DELETE FROM STUDENT_PREF_ROLE WHERE STUDENT_ID=:sid", {"sid": sid})
        cur.execute("DELETE FROM STUDENT_PREF_LOCATION WHERE STUDENT_ID=:sid", {"sid": sid})
        for role_name in s["roles"]:
            cur.execute("INSERT INTO STUDENT_PREF_ROLE(STUDENT_ID,ROLE_ID) VALUES(:sid,:role)",
                        {"sid": sid, "role": role_ids[role_name]})
        for city in s["locations"]:
            cur.execute("INSERT INTO STUDENT_PREF_LOCATION(STUDENT_ID,LOCATION_ID) VALUES(:sid,:loc)",
                        {"sid": sid, "loc": location_ids[city]})

    # Account passwords are hashed with a fresh salt for every account. Existing
    # accounts attached to these student IDs are renamed/reset as requested.
    for index, s in enumerate(STUDENTS, start=1):
        sid = student_id_for(index)
        username = f"student_{sid.lower()}"
        password_hash = generate_password_hash(shared_password)
        cur.execute("SELECT ACCOUNT_ID, USERNAME FROM APP_ACCOUNT WHERE STUDENT_ID=:sid", {"sid": sid})
        by_student = cur.fetchone()
        cur.execute("SELECT ACCOUNT_ID, STUDENT_ID FROM APP_ACCOUNT WHERE LOWER(USERNAME)=:username", {"username": username})
        by_username = cur.fetchone()
        if by_username and (by_username[1] is None or str(by_username[1]).upper() != sid):
            fail(f"Account conflict: {username} is already linked to a different student. No changes committed.")
        if by_student:
            account_id = int(by_student[0])
            cur.execute("""
                UPDATE APP_ACCOUNT SET USERNAME=:username,PASSWORD_HASH=:password_hash,ROLE='STUDENT',IS_ACTIVE='Y'
                WHERE ACCOUNT_ID=:account_id
            """, {"username": username, "password_hash": password_hash, "account_id": account_id})
        elif by_username:
            cur.execute("""
                UPDATE APP_ACCOUNT SET PASSWORD_HASH=:password_hash,ROLE='STUDENT',STUDENT_ID=:sid,IS_ACTIVE='Y'
                WHERE ACCOUNT_ID=:account_id
            """, {"password_hash": password_hash, "sid": sid, "account_id": int(by_username[0])})
        else:
            cur.execute("""
                INSERT INTO APP_ACCOUNT(USERNAME,PASSWORD_HASH,ROLE,STUDENT_ID,IS_ACTIVE)
                VALUES(:username,:password_hash,'STUDENT',:sid,'Y')
            """, {"username": username, "password_hash": password_hash, "sid": sid})


def seed_jobs(cur, role_ids: dict[str, int], skill_ids: dict[str, int], location_ids: dict[str, int]) -> int:
    round_next = next_id(cur, "RECRUITMENT_ROUND", "ROUND_ID")
    seeded_job_ids: list[str] = []

    for index, job in enumerate(JOBS, start=1):
        source_id = f"{SEED_SOURCE_PREFIX}{index:03d}"
        proposed_id = f"{SEED_JOB_PREFIX}{index:03d}"
        company_id = ensure_company(cur, job["company"], job["industry"])
        role_id = role_ids[job["role"]]
        location_id = location_ids[job["location"]]
        cur.execute("SELECT JOB_ID FROM JOB WHERE SOURCE_JOB_ID=:source", {"source": source_id})
        existing = cur.fetchone()
        if existing:
            job_id = str(existing[0])
        else:
            cur.execute("SELECT SOURCE_JOB_ID FROM JOB WHERE JOB_ID=:job_id", {"job_id": proposed_id})
            collision = cur.fetchone()
            if collision:
                fail(f"Job ID conflict: {proposed_id} is already used by another source. No changes committed.")
            job_id = proposed_id
            cur.execute("""
                INSERT INTO JOB(JOB_ID,COMPANY_ID,ROLE_ID,LOCATION_ID,TITLE,SALARY_MIN_LPA,SALARY_MAX_LPA,
                                POSTED_DATE,SOURCE_JOB_ID,STATUS)
                VALUES(:job_id,:company,:role,:location,:title,:low,:high,:posted,:source,'OPEN')
            """, {"job_id": job_id, "company": company_id, "role": role_id, "location": location_id,
                  "title": job["title"], "low": job["low"], "high": job["high"], "posted": SEED_POSTED_DATE, "source": source_id})
        if existing:
            cur.execute("""
                UPDATE JOB SET COMPANY_ID=:company,ROLE_ID=:role,LOCATION_ID=:location,TITLE=:title,
                    SALARY_MIN_LPA=:low,SALARY_MAX_LPA=:high,STATUS='OPEN'
                WHERE JOB_ID=:job_id
            """, {"company": company_id, "role": role_id, "location": location_id, "title": job["title"],
                  "low": job["low"], "high": job["high"], "job_id": job_id})

        seeded_job_ids.append(job_id)
        cur.execute("DELETE FROM JOB_SKILL WHERE JOB_ID=:job_id", {"job_id": job_id})
        for skill_name in job["skills"]:
            cur.execute("INSERT INTO JOB_SKILL(JOB_ID,SKILL_ID) VALUES(:job_id,:skill)",
                        {"job_id": job_id, "skill": skill_ids[skill_name]})

        cur.execute("""
            SELECT JOB_ID FROM JOB_ELIGIBILITY WHERE JOB_ID=:job_id
        """, {"job_id": job_id})
        eligibility_exists = cur.fetchone() is not None
        eligibility_params = {"job_id": job_id, "cgpa": job["cgpa"], "backlog": job["backlog"], "grad": job["grad"],
                              "tenth": job["tenth"], "twelfth": job["twelfth"]}
        if eligibility_exists:
            cur.execute("""
                UPDATE JOB_ELIGIBILITY SET MIN_CGPA=:cgpa,MAX_BACKLOGS=:backlog,GRAD_YEAR=:grad,
                    MIN_TENTH_PCT=:tenth,MIN_TWELFTH_PCT=:twelfth,IS_SIMULATED='Y'
                WHERE JOB_ID=:job_id
            """, eligibility_params)
        else:
            cur.execute("""
                INSERT INTO JOB_ELIGIBILITY(JOB_ID,MIN_CGPA,MAX_BACKLOGS,GRAD_YEAR,MIN_TENTH_PCT,MIN_TWELFTH_PCT,IS_SIMULATED)
                VALUES(:job_id,:cgpa,:backlog,:grad,:tenth,:twelfth,'Y')
            """, eligibility_params)

        cur.execute("DELETE FROM JOB_ELIGIBLE_PROGRAM WHERE JOB_ID=:job_id", {"job_id": job_id})
        for program_id in job["programs"]:
            cur.execute("INSERT INTO JOB_ELIGIBLE_PROGRAM(JOB_ID,PROGRAM_ID) VALUES(:job_id,:program)",
                        {"job_id": job_id, "program": program_id})

        cur.execute("SELECT ROUND_ID FROM RECRUITMENT_ROUND WHERE JOB_ID=:job_id AND ROUND_NO=1", {"job_id": job_id})
        round_row = cur.fetchone()
        if round_row:
            cur.execute("UPDATE RECRUITMENT_ROUND SET ROUND_TYPE=:round_type WHERE ROUND_ID=:round_id",
                        {"round_type": job["round"], "round_id": int(round_row[0])})
        else:
            cur.execute("INSERT INTO RECRUITMENT_ROUND(ROUND_ID,JOB_ID,ROUND_NO,ROUND_TYPE) VALUES(:round_id,:job_id,1,:round_type)",
                        {"round_id": round_next, "job_id": job_id, "round_type": job["round"]})
            round_next += 1

    return len(seeded_job_ids)


def main() -> int:
    if os.environ.get("TEST_SCHEMA_COHORT_APPROVAL", "").strip() != APPROVAL_TOKEN:
        print("SAFETY WARNING: this operation changes PLACEMENT_TEST from its golden fixture into a demo database.")
        print("It relabels S001-S006, adds S007-S025 and 21 jobs, and makes SQL checks expecting 6 students/3 jobs fail.")
        print("To proceed, explicitly set TEST_SCHEMA_COHORT_APPROVAL=I_ACCEPT_TEST_FIXTURE_CHANGE in this PowerShell session.")
        print("No database connection or writes were attempted.")
        return 2

    db_cfg = env_settings()
    password = getpass.getpass("Oracle password for local PLACEMENT_TEST @ FREEPDB1: ")
    if not password:
        print("No Oracle password supplied. No connection attempted.")
        return 2

    shared_password = getpass.getpass("Shared password for student_s001 through student_s025 (minimum 12 characters): ")
    confirmation = getpass.getpass("Confirm shared student password: ")
    if len(shared_password) < 12 or len(shared_password) > 128:
        print("Student password must be between 12 and 128 characters. No connection attempted.")
        return 2
    if shared_password != confirmation:
        print("Passwords did not match. No connection attempted.")
        return 2

    dsn = oracledb.makedsn(db_cfg["host"], int(db_cfg["port"]), service_name=db_cfg["service"])
    connection = None
    try:
        connection = oracledb.connect(user=EXPECTED_USER, password=password, dsn=dsn)
        with connection.cursor() as cur:
            cur.execute("SELECT SYS_CONTEXT('USERENV','SESSION_USER'), SYS_CONTEXT('USERENV','CURRENT_SCHEMA'), SYS_CONTEXT('USERENV','CON_NAME') FROM DUAL")
            session_user, current_schema, container = [str(v).upper() for v in cur.fetchone()]
            if session_user != EXPECTED_USER or current_schema != EXPECTED_USER or container != EXPECTED_CONTAINER:
                fail(f"Safety stop: connected to {session_user}/{current_schema}@{container}, expected PLACEMENT_TEST/PLACEMENT_TEST@FREEPDB1.")
            cur.execute("SELECT COUNT(*) FROM SESSION_ROLES WHERE ROLE IN ('DBA','PDB_DBA')")
            if int(cur.fetchone()[0]) != 0:
                fail("Safety stop: TEST cohort seeding cannot run with DBA/PDB_DBA roles.")
            require_schema(cur)
            check_cohort_boundary(cur)
            ensure_account_table(cur)

            # Validate the expected program rows before adding any cohort information.
            cur.execute("SELECT PROGRAM_ID, PROGRAM_NAME, DURATION_SEMESTERS FROM PROGRAM WHERE PROGRAM_ID IN (1,2)")
            programs = {int(row[0]): (str(row[1]), int(row[2])) for row in cur.fetchall()}
            if 1 not in programs or 2 not in programs:
                fail("Safety stop: expected PROGRAM_ID 1 and 2 are missing. No cohort DML committed.")
            if programs[1][1] != 10 or programs[2][1] != 8:
                fail("Safety stop: expected program durations (ID 1 = 10 semesters, ID 2 = 8 semesters) were not found.")

            # Ensure every role, skill, and location referenced by profiles/jobs exists.
            role_names = set(ROLE_FAMILIES)
            for student in STUDENTS:
                role_names.update(student["roles"])
            for job in JOBS:
                role_names.add(job["role"])
            role_ids = {name: ensure_role(cur, name) for name in sorted(role_names)}

            skill_names = set(SKILLS)
            for student in STUDENTS:
                skill_names.update(name for name, _ in student["skills"])
                skill_names.update(student["project"][3])
                skill_names.add(student["cert"][2])
            for job in JOBS:
                skill_names.update(job["skills"])
            skill_ids = {name: ensure_skill(cur, name) for name in sorted(skill_names)}

            cities = set(LOCATIONS)
            for student in STUDENTS:
                cities.update(student["locations"])
            for job in JOBS:
                cities.add(job["location"])
            location_ids = {city: ensure_location(cur, city) for city in sorted(cities)}

            # Record unchanged application/offer counts; this script must not touch them.
            cur.execute("SELECT COUNT(*) FROM APPLICATION")
            applications_before = int(cur.fetchone()[0])
            cur.execute("SELECT COUNT(*) FROM OFFER")
            offers_before = int(cur.fetchone()[0])
            cur.execute("SELECT COUNT(*) FROM OFFER WHERE STATUS='ACCEPTED'")
            accepted_before = int(cur.fetchone()[0])

            seed_students(cur, role_ids, location_ids, skill_ids, shared_password)
            jobs_added = seed_jobs(cur, role_ids, skill_ids, location_ids)

            # Verify intended counts before commit so any validation failure can roll back DML.
            cur.execute("SELECT COUNT(*) FROM STUDENT")
            total_students = int(cur.fetchone()[0])
            cur.execute("SELECT COUNT(*) FROM STUDENT WHERE STUDENT_ID BETWEEN 'S001' AND 'S025'")
            cohort_students = int(cur.fetchone()[0])
            cur.execute("SELECT COUNT(*) FROM APP_ACCOUNT WHERE ROLE='STUDENT' AND USERNAME LIKE 'student_s%' AND STUDENT_ID BETWEEN 'S001' AND 'S025'")
            accounts = int(cur.fetchone()[0])
            cur.execute("SELECT COUNT(*) FROM JOB WHERE SOURCE_JOB_ID LIKE :prefix", {"prefix": SEED_SOURCE_PREFIX + "%"})
            seeded_jobs = int(cur.fetchone()[0])
            cur.execute("SELECT COUNT(*) FROM STUDENT_PROJECT WHERE STUDENT_ID BETWEEN 'S001' AND 'S025'")
            projects = int(cur.fetchone()[0])
            cur.execute("SELECT COUNT(DISTINCT STUDENT_ID) FROM STUDENT_PROJECT WHERE STUDENT_ID BETWEEN 'S001' AND 'S025'")
            students_with_projects = int(cur.fetchone()[0])
            cur.execute("SELECT COUNT(*) FROM STUDENT_CERTIFICATION WHERE STUDENT_ID BETWEEN 'S001' AND 'S025'")
            certifications = int(cur.fetchone()[0])
            cur.execute("SELECT COUNT(DISTINCT STUDENT_ID) FROM STUDENT_CERTIFICATION WHERE STUDENT_ID BETWEEN 'S001' AND 'S025'")
            students_with_certifications = int(cur.fetchone()[0])
            cur.execute("SELECT COUNT(*) FROM APPLICATION")
            applications_after = int(cur.fetchone()[0])
            cur.execute("SELECT COUNT(*) FROM OFFER")
            offers_after = int(cur.fetchone()[0])
            cur.execute("SELECT COUNT(*) FROM OFFER WHERE STATUS='ACCEPTED'")
            accepted_after = int(cur.fetchone()[0])

            if total_students != 25 or cohort_students != 25 or accounts != 25 or seeded_jobs != len(JOBS):
                fail("Post-seed counts do not match the expected 25 students, 25 accounts, and 21 seeded jobs. DML rolled back.")
            if students_with_projects != 25 or students_with_certifications != 25:
                fail("Not every student has project and certification evidence. DML rolled back.")
            if (applications_before, offers_before, accepted_before) != (applications_after, offers_after, accepted_after):
                fail("Application/offer counts changed unexpectedly. DML rolled back.")

            connection.commit()
            print("\nSynthetic demo cohort seed completed in PLACEMENT_TEST.")
            print(f"Students total in TEST schema: {total_students}")
            print(f"Requested cohort rows S001-S025: {cohort_students}/25")
            print(f"Student accounts configured: {accounts}/25")
            print(f"New demo jobs maintained: {seeded_jobs} (this run processed {jobs_added})")
            print(f"Project evidence records for cohort: {projects} (students covered: {students_with_projects}/25)")
            print(f"Certification evidence records for cohort: {certifications} (students covered: {students_with_certifications}/25)")
            print(f"Applications unchanged: {applications_before} -> {applications_after}")
            print(f"Offers unchanged: {offers_before} -> {offers_after}")
            print(f"Accepted offers unchanged: {accepted_before} -> {accepted_after}")
            print("All cohort data is synthetic demonstration data.")
            print("NOTICE: PLACEMENT_TEST no longer has its original 6-student/3-job golden baseline.")
        return 0
    except Exception as exc:
        if connection is not None:
            try:
                connection.rollback()
            except Exception:
                pass
        print(f"\nSEEDING FAILED: {exc}", file=sys.stderr)
        print("Any uncommitted data changes were rolled back. Check the schema and credentials; do not run the destructive rebuild scripts.", file=sys.stderr)
        return 1
    finally:
        if connection is not None:
            try:
                connection.close()
            except Exception:
                pass


if __name__ == "__main__":
    raise SystemExit(main())
