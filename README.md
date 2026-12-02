# Football Hub

## Overview

Football Hub is a personal football data management
platform designed to manage football clubs, players,
managers, stadiums, leagues, competitions, fixtures,
results and tournament standings.

The project currently focuses on building a reliable
and scalable REST API backend before frontend development.

## Technology Stack

- Python
- Django
- Django REST Framework
- PostgreSQL
- Git and GitHub

## Backend Features

### Core Football Management

- Club management
- Player management
- Manager management
- Stadium management
- League management
- REST API CRUD operations

### Competition Management

- Domestic and international competition models
- Competition seasons
- Club registration and participation
- League and group standings
- Fixtures and match results

### Knockout Tournament Management

- Configurable knockout rounds
- Single-leg and two-legged knockout ties
- Aggregate score calculation
- Penalty shootout winner determination
- Automatic tie completion
- Knockout round progression
- Automatic fixture generation
- Configurable fixture scheduling
- Admin-only round progression
- Database integrity constraints
- Transaction rollback protection
- Concurrency protection for tested scenarios

## Backend Architecture

Football Hub uses a modular Django architecture.

| Application | Responsibility |
|-------------|----------------|
| clubs | Football club management |
| players | Player management |
| managers | Manager management |
| stadiums | Stadium management |
| leagues | League management |
| competitions | Competitions, seasons and tournaments |
| fixtures | Match scheduling and results |
| config | Project configuration and API routing |

## Local Development

Create and activate a virtual environment:

    python3 -m venv .venv
    source .venv/bin/activate

Install dependencies:

    pip install -r requirements.txt

Create a local environment configuration:

    cp .env.example .env

Configure the environment variables and PostgreSQL
database before applying migrations.

Apply database migrations:

    python manage.py migrate

Start the development server:

    python manage.py runserver

## Automated Testing

Run the complete backend test suite:

    python manage.py test

Run competition and fixture tests:

    python manage.py test competitions fixtures

Check Django configuration:

    python manage.py check

Check migration consistency:

    python manage.py makemigrations --check --dry-run

### Latest Verified Test Results

Date: 3 December 2026

| Metric | Result |
| --- | ---: |
| Total tests | 1963 |
| Passed | 1963 |
| Failed | 0 |
| Test files | 12 |
| Test class definitions | 202 |
| Duplicate test definitions | 0 |
| Duplicate test IDs | 0 |
| Statement coverage | 99.10% |
| Branch coverage | 100.00% |
| Combined coverage | 99.31% |

- Django system issues: 0
- Pending model migrations: None
- Full regression duration: 29.869 seconds
- Coverage regression duration: 39.424 seconds

The only remaining uncovered module is the unfinished
automatic club importer.

Core application testing acceptance checks have passed.

The automatic club importer will be completed and tested
during Milestone 4.

Additional cross-application integrity hardening will be
scheduled before public deployment.

Passing tests and high code coverage do not eliminate
the documented data integrity risks.

Remaining Milestone 3 testing activities:

- Authentication and permissions.
- GitHub Actions continuous integration.
- Final regression and documentation.

### Backend Documentation

- [Backend Testing and Coverage](docs/backend-testing-and-coverage.md)
- [Data Integrity Risks](docs/data-integrity-risks.md)
- [Knockout Tournament Management](docs/knockout-tournaments.md)

## Development Roadmap

| Milestone | Description | Status |
|-----------|-------------|--------|
| 1 | Django and REST API foundations | Completed |
| 2 | Core football models and CRUD | Completed |
| 3A | Competition management | Completed |
| 3B | Seasons and club participation | Completed |
| 3C | Fixtures and match results | Completed |
| 3D | League and group standings | Completed |
| 3E | Knockout tournaments | Implementation complete |
| 3F | Automated testing | In progress |
| 4 | Automatic club importing | Started |
| 5 | National teams | Planned |

## Frontend Development

Frontend development will begin after the agreed
backend milestones have been completed.

The frontend technology has not yet been finalised.

## Security

Local environment variables and database credentials
must not be committed to version control.

Use .env.example as the configuration template.

## Project Status

Active development.
