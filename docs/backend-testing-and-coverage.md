# Football Hub – Backend Testing and Coverage

## 1. Overview

This document describes the automated backend testing
strategy, regression results, code coverage, validation
protections and outstanding limitations of Football Hub.

The objective is to establish a reliable and maintainable
backend foundation before subsequent development milestones
and frontend integration.

Review date: 3 December 2026

Milestone: 3F.4.10 – Core Regression and Coverage

Status: Core application testing completed.

## 2. Scope

The automated testing scope includes seven Django applications:

- Leagues
- Clubs
- Competitions
- Fixtures
- Players
- Managers
- Stadiums

The testing scope covers:

- Model behaviour.
- REST API CRUD operations.
- Required and optional fields.
- Field and relationship validation.
- API filtering.
- Competition participation.
- League and group standings.
- Knockout tournament management.
- Fixture scheduling and match results.
- Database constraints.
- Transaction integrity and rollback.
- Selected concurrent operations.
- Defensive service validation.
- Database state preservation following rejected operations.

Comprehensive authentication and permissions testing,
continuous integration and production deployment testing
remain separate development activities.

## 3. Testing Environment

| Component | Version or configuration |
| --- | --- |
| Python | 3.13.6 |
| Django | 6.1 |
| Django REST Framework | 3.18.0 |
| PostgreSQL | 15 |
| Coverage.py | 7.17.5 |
| Development operating system | macOS |
| Test framework | Django unittest |
| API testing | Django REST Framework APIClient |
| Version control | Git and GitHub |
| Branch | main |
| Previous committed checkpoint | 2419633 |

Testing is performed using a dedicated Django test database.

PostgreSQL is used to support realistic database constraint,
transaction and row-locking tests.

## 4. Testing Methodology

### 4.1 Model Testing

Model testing verifies:

- Field definitions and supported values.
- Database relationships.
- Uniqueness and check constraints.
- String representations.
- Model-level validation behaviour.
- Direct ORM operation behaviour.

### 4.2 API Testing

API testing verifies:

- Create, retrieve, update and delete operations.
- HTTP response status codes.
- Response data structures.
- Required and optional fields.
- Invalid payload rejection.
- Relationship validation.
- Filtering and combined filtering.
- Preservation of existing records after invalid requests.

### 4.3 Business Logic Testing

Business logic testing includes:

- Competition season management.
- Club participation and registration.
- Group assignments.
- League and group standings.
- Knockout aggregate score calculation.
- Penalty winner determination.
- Knockout tie completion.
- Knockout round progression.
- Automatic knockout fixture generation.

### 4.4 Transaction and Concurrency Testing

Transaction and concurrency testing includes:

- Atomic database operations.
- Transaction rollback.
- Concurrent duplicate creation.
- Concurrent record updates.
- Concurrent deletion behaviour.
- Selected row-level locking scenarios.
- Destination relationship revalidation.
- Controlled fault injection.
- Stale fixture and knockout tie state protection.

These tests establish protection for the tested scenarios
but do not guarantee complete cross-application
concurrency safety.

### 4.5 Regression Testing

Regression testing is performed at multiple levels:

- Individual test methods.
- Dedicated test classes.
- Individual Django applications.
- Related application combinations.
- Complete backend test suite.
- Coverage-instrumented backend regression.

## 5. Final Test Inventory

| Application | Test files | Class definitions | Tests |
| --- | ---: | ---: | ---: |
| Leagues | 1 | 3 | 22 |
| Clubs | 1 | 3 | 29 |
| Competitions | 6 | 73 | 446 |
| Fixtures | 1 | 43 | 467 |
| Players | 1 | 24 | 279 |
| Managers | 1 | 27 | 347 |
| Stadiums | 1 | 29 | 373 |
| Total | 12 | 202 | 1963 |

Source inventory and Django test discovery reconcile
exactly at 1,963 test methods and discovered test IDs.

## 6. Duplicate Test Audit

The test inventory was reviewed using Python abstract
syntax tree analysis and Django test discovery.

The review identified duplicate class and method
definitions that could obscure earlier test definitions.

Duplicate definitions were removed from the relevant
test modules while preserving the discovered test suite.

The final audit confirmed:

| Metric | Result |
| --- | ---: |
| Test files | 12 |
| Class definitions | 202 |
| Source test methods | 1963 |
| Standalone test functions | 0 |
| Duplicate source definitions | 0 |
| Django-discovered tests | 1963 |
| Unique test IDs | 1963 |
| Duplicate test IDs | 0 |

The audit detects duplicate definitions and test IDs.
It does not establish that every test is semantically unique.

## 7. Final Regression Results

| Execution | Tests | Passed | Failed | Duration |
| --- | ---: | ---: | ---: | ---: |
| Standard backend regression | 1963 | 1963 | 0 | 29.869s |
| Coverage-instrumented regression | 1963 | 1963 | 0 | 39.424s |

Additional verification:

- Django system checks: No issues.
- Migration consistency: No changes detected.
- Git whitespace validation: Passed.
- Test discovery reconciliation: Passed.

Execution durations represent individual local runs
and are not formal performance benchmarks.

## 8. Coverage Methodology

Coverage.py measures executed Python statements and
branch execution across the seven football applications.

The measured applications are:

- clubs
- competitions
- fixtures
- leagues
- managers
- players
- stadiums

The report excludes:

- Database migration files.
- Automated test files.
- Django administration configuration.
- Django application configuration.

Project-level configuration outside the seven selected
applications is not included in the reported coverage.

The unfinished club importer remains included in the
official coverage calculation.

## 9. Final Coverage Results

### 9.1 Statement and Branch Coverage

| Metric | Total | Covered | Missing | Coverage |
| --- | ---: | ---: | ---: | ---: |
| Statements | 1108 | 1098 | 10 | 99.10% |
| Branches | 340 | 340 | 0 | 100.00% |
| Combined | 1448 | 1438 | 10 | 99.31% |

Combined coverage includes both statement and branch
coverage opportunities.

### 9.2 Application Coverage

| Application | Statements | Missing statements | Branches | Combined coverage |
| --- | ---: | ---: | ---: | ---: |
| Leagues | 23 | 0 | 0 | 100.00% |
| Clubs | 36 | 10 | 0 | 72.22% |
| Competitions | 502 | 0 | 162 | 100.00% |
| Fixtures | 199 | 0 | 80 | 100.00% |
| Players | 105 | 0 | 22 | 100.00% |
| Managers | 128 | 0 | 40 | 100.00% |
| Stadiums | 115 | 0 | 36 | 100.00% |
| Total | 1108 | 10 | 340 | 99.31% |

The reduced Clubs application coverage is entirely
attributable to the unfinished automatic club importer.

All other measured modules achieved 100% coverage.

### 9.3 Targeted Module Coverage

| Module | Coverage |
| --- | ---: |
| competitions/fixture_generation.py | 100% |
| competitions/knockout.py | 100% |
| competitions/models.py | 100% |
| competitions/serializers.py | 100% |
| competitions/standings.py | 100% |
| competitions/views.py | 100% |
| fixtures/models.py | 100% |
| fixtures/serializers.py | 100% |
| fixtures/views.py | 100% |
| players/models.py | 100% |
| players/serializers.py | 100% |
| players/views.py | 100% |
| managers/models.py | 100% |
| managers/serializers.py | 100% |
| managers/views.py | 100% |
| stadiums/models.py | 100% |
| stadiums/serializers.py | 100% |
| stadiums/views.py | 100% |

## 10. Coverage Improvement

| Metric | Regression baseline | Final result |
| --- | ---: | ---: |
| Discovered tests | 1935 | 1963 |
| Statement coverage | 96.75% | 99.10% |
| Branch coverage | 95.88% | 100.00% |
| Combined coverage | 96.55% | 99.31% |
| Missing statements | 36 | 10 |
| Missing branches | 14 | 0 |

The targeted improvement phase introduced 28 additional
automated tests.

Combined coverage increased by 2.76 percentage points.

All previously identified missing branch coverage
opportunities were covered.

## 11. Additional Defensive Validation Tests

| Category | Additional tests |
| --- | ---: |
| Knockout winner determination | 3 |
| Knockout completion consistency | 2 |
| Knockout progression validation | 4 |
| Knockout round API retrieval | 7 |
| Protected group deletion | 1 |
| Fixture stale-state protection | 3 |
| First competition group validation | 2 |
| Unsupported fixture generation format | 1 |
| Model string representations | 5 |
| Total | 28 |

The additional tests verify defensive service behaviour,
selected authorization rules, invalid state rejection
and database preservation.

Some defensive tests deliberately introduce invalid
states using direct ORM operations or controlled mocking.

These tests verify defensive behaviour rather than
establishing that invalid states cannot be persisted.

## 12. Data Integrity Testing

Implemented protections include:

- Database uniqueness constraints.
- Selected database check constraints.
- API field and relationship validation.
- Atomic database writes.
- Transaction rollback.
- Selected row-level locking.
- Destination relationship revalidation.
- Constraint-specific integrity error handling.
- Protection of completed knockout fixtures.
- Selected competition participation protections.
- Stale fixture state detection.

Detailed findings and remaining risks are maintained in:

[Data Integrity Risk Register](data-integrity-risks.md)

Knockout tournament architecture and implementation
details are maintained in:

[Knockout Tournament Management](knockout-tournaments.md)

## 13. Known Limitations and Outstanding Risks

The following limitations remain relevant:

| Risk category | Status |
| --- | --- |
| Protected club deletion HTTP 500 response | Open |
| Protected league deletion HTTP 500 response | Open |
| Direct ORM validation bypass | Open |
| Bulk operation validation bypass | Open |
| Cross-application lock coordination | Open |
| Destination club validation races | Partially mitigated |
| Historical record deletion and retention | Requires review |
| Match lifecycle and penalty validation | Requires review |
| Historical player and manager assignments | Future development |
| Shared stadium representation | Architectural decision required |

Some automated tests characterize existing undesirable
behaviour, including protected parent deletion errors.

Passing characterization tests does not establish
that the observed behaviour is an approved requirement.

Controlled fault injection also does not establish
complete protection against independently committed
concurrent database operations.

Code coverage measures execution rather than complete
functional correctness, security or production readiness.

## 14. Outstanding Coverage Gap

The only remaining uncovered module is:

    clubs/management/commands/import_clubs.py

| Metric | Result |
| --- | ---: |
| Total statements | 10 |
| Covered statements | 0 |
| Missing statements | 10 |
| Missing branches | 0 |
| Coverage | 0% |

Uncovered source lines:

    1, 3, 4, 6, 7, 14, 22, 23, 24, 26

The management command is an unfinished implementation
scaffold for automatic club importing.

Approved disposition:

Complete and test the importer during Milestone 4.

The importer remains included in the official coverage
calculation to preserve transparent reporting.

## 15. Core Testing Acceptance Criteria

| Acceptance criterion | Result |
| --- | --- |
| All seven application suites pass | Passed |
| Full backend regression passes | Passed |
| Coverage-instrumented regression passes | Passed |
| Source and discovered test counts reconcile | Passed |
| No duplicate test definitions | Passed |
| No duplicate test IDs | Passed |
| All measured branches covered | Passed |
| Remaining coverage gaps identified | Passed |
| Outstanding integrity risks documented | Recorded |
| Django system checks pass | Passed |
| Migration consistency checks pass | Passed |
| Git whitespace validation passes | Passed |
| Documentation and configuration review | Passed |
| Final Git checkpoint | Core testing closure commit |

## 16. Future Testing Activities

Remaining Milestone 3 testing activities include:

- Authentication and permissions testing.
- Endpoint access restriction review.
- GitHub Actions continuous integration.
- Automated migration consistency checks.
- Automated coverage measurement.
- Final Milestone 3 regression and documentation.

Additional cross-application integrity hardening
will be scheduled separately before public deployment.

The automatic club importer will require dedicated
functional, validation and integration testing.

Frontend, mobile application and production deployment
testing will be addressed during subsequent milestones.

## 17. Reproduction Commands

Activate the local virtual environment:

    source .venv/bin/activate

Install runtime and development dependencies:

    python -m pip install -r requirements-dev.txt

Verify dependency consistency:

    python -m pip check

Run the complete backend regression:

    python manage.py test --keepdb -v 1

Run competition and fixture regression:

    python manage.py test competitions fixtures --keepdb -v 1

Run Django system checks:

    python manage.py check

Verify migration consistency:

    python manage.py makemigrations --check --dry-run

Measure backend coverage using .coveragerc:

    python -m coverage erase

    python -m coverage run manage.py test --keepdb -v 1

Generate the coverage report:

    python -m coverage report

Generate machine-readable coverage evidence:

    python -m coverage json -o /tmp/football-hub-final-coverage.json

Verify Git whitespace consistency:

    git diff --check

Coverage artifacts are generated locally and should not
be committed as source files.

The centralized coverage configuration was verified
against the original explicit coverage commands.

Both configurations produced identical statement counts,
branch counts, combined coverage and measured file
inventories.

## 18. Conclusion

The Football Hub core backend testing phase has
established a verified regression baseline of 1,963
passing automated tests.

The measured application code achieved:

- 99.10% statement coverage.
- 100.00% branch coverage.
- 99.31% combined coverage.
- Zero duplicate test definitions.
- Zero duplicate discovered test IDs.

The remaining coverage gap is isolated to the unfinished
automatic club importer.

These results establish a strong automated regression
baseline for subsequent backend development.

They do not eliminate the documented integrity risks
or establish complete production readiness.

Core testing acceptance checks have passed.
The completed testing baseline is recorded in version control.

## Appendix A. Documentation Verification

Verification date: 3 December 2026

### Coverage Configuration

The centralized .coveragerc configuration was verified
through two additional full backend regression runs.

| Execution | Tests passed | Duration | Coverage |
| --- | ---: | ---: | ---: |
| Configuration regression | 1963 | 41.535s | 99.31% |
| Independent configuration verification | 1963 | 40.306s | 99.31% |

All measured coverage totals and file inventories
matched the original coverage evidence.

### Risk Register Identifier Audit

| Metric | Result |
| --- | ---: |
| Unique referenced identifiers | 69 |
| Unique heading identifiers | 53 |
| Unique table identifiers | 29 |
| Identifiers defined only in tables | 16 |
| Total unique defined identifiers | 69 |
| Duplicate heading definitions | 0 |
| Undefined risk identifiers | 0 |

All referenced risk identifiers have corresponding
heading or table definitions.

No identifier corrections are required.

This audit verifies documentation consistency.
It does not establish that the documented risks
have been resolved.

## Appendix B. Core Testing Closure

### Approved Scope Decisions

The following scope decisions were approved on
3 December 2026:

- Automatic club importer implementation and testing
  are deferred to Milestone 4.
- The unfinished importer remains included in the
  official coverage calculation.
- Additional cross-application integrity hardening
  will be scheduled separately before public deployment.
- The proposed additional 3F.4.11 stage is not required
  within the current core testing scope.
- Outstanding integrity risks remain documented
  and require appropriate future remediation.

### Repository Security Review

The repository review identified a database credential
in the tracked example environment configuration.

Remediation included:

- Replacing the credential with a safe placeholder.
- Rotating the local PostgreSQL password.
- Updating the ignored local environment configuration.
- Verifying PostgreSQL and Django database connectivity.
- Executing the complete backend regression suite.
- Excluding generated coverage reports from Git.

Historical credential exposure remains in previous
Git commits. The previous credential must not be reused.

### Post-Remediation Regression

| Metric | Result |
| --- | ---: |
| Total tests | 1963 |
| Passed | 1963 |
| Failed | 0 |
| Execution duration | 31.854s |
| Django system issues | 0 |
| Pending migrations | None |
| Broken dependencies | None |

The credential correction introduced no observed
regression failures.

Coverage was not remeasured during this execution.

### Final Core Testing Baseline

| Metric | Result |
| --- | ---: |
| Applications tested | 7 |
| Test files | 12 |
| Test class definitions | 202 |
| Passing automated tests | 1963 |
| Duplicate test definitions | 0 |
| Duplicate discovered test IDs | 0 |
| Statement coverage | 99.10% |
| Branch coverage | 100.00% |
| Combined coverage | 99.31% |
| Missing statements | 10 |
| Missing branches | 0 |
| Documented risk identifiers | 69 |

### Subsequent Development Activities

The remaining Milestone 3 activities are:

- 3F.5 - Authentication and permissions.
- 3F.6 - GitHub Actions continuous integration.
- 3F.7 - Final regression and documentation.

Core testing closure does not establish complete
production readiness or resolution of all known risks.
