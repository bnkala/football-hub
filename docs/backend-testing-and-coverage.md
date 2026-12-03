# Football Hub – Backend Testing and Coverage

## 1. Overview

This document describes the automated backend testing
strategy, regression results, code coverage, validation
protections and outstanding limitations of Football Hub.

The objective is to establish a reliable and maintainable
backend foundation before subsequent development milestones
and frontend integration.

Review date: 3 December 2026

Historical milestone: 3F.4.10 – Core Regression and Coverage

Latest checkpoint: 3F.5.9 – Full Regression and Coverage Verification

Status: Core application testing and authentication coverage verification completed.

Sections 2–18 and Appendices A–B retain the historical
core testing evidence, with selected scope and future
activity notes updated to reflect subsequent progress.

Appendix C records the current expanded regression
and coverage baseline.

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

Authentication and permissions testing was subsequently
completed within the defined 3F.5 scope, as recorded
in Appendix C.

Continuous integration and production deployment testing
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

- Authentication documentation and Git checkpoint (3F.5.10).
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


## Appendix C. Authentication and Permissions Regression

Verification date: 3 December 2026.

Checkpoint: 3F.5.9 - Full regression and coverage verification.

Status: Completed.

### C.1 Current backend testing baseline

The authentication and permissions implementation
introduced 177 additional permanent automated tests.

| Application or package | Tests |
|---|---:|
| Leagues | 22 |
| Clubs | 29 |
| Competitions | 446 |
| Fixtures | 467 |
| Players | 279 |
| Managers | 347 |
| Stadiums | 373 |
| Configuration and security | 177 |
| Total | 2140 |

The original 1963 application regression tests
remain part of the complete test suite.

### C.2 Permanent security test inventory

| Test module | Tests |
|---|---:|
| config/tests/test_authentication.py | 77 |
| config/tests/test_permissions.py | 70 |
| config/tests/test_unauthorized_operations.py | 30 |
| Total | 177 |

The security tests verify JWT authentication,
token lifecycle behaviour, public read access,
staff-only write access, role changes, custom
endpoint permissions and database preservation
following unauthorized operations.

All 140 planned unauthorized operation scenarios
passed.

Detailed security implementation and verification
are maintained in:

[Backend Authentication and Permissions](backend-authentication-and-permissions.md)

### C.3 Test suite progression

| Checkpoint | Passing tests |
|---|---:|
| Core application testing | 1963 |
| Authentication testing | 2040 |
| Authorization testing | 2110 |
| Unauthorized operation integrity testing | 2140 |
| Final combined regression | 2140 |

The permanent test suite increased by 177 tests,
representing approximately 9.02% growth from the
core application testing baseline.

### C.4 Final regression executions

| Execution | Tests passed | Failed | Duration |
|---|---:|---:|---:|
| Functional regression | 2140 | 0 | 58.556s |
| Initial expanded coverage regression | 2140 | 0 | 68.642s |
| Targeted security regression | 177 | 0 | 28.390s |
| Final expanded coverage regression | 2140 | 0 | 69.195s |

The targeted security regression is a subset of the
complete backend test suite.

The final coverage execution returned exit status 0.

Execution durations are individual local observations
and are not formal performance benchmarks.

### C.5 Expanded coverage methodology

The current .coveragerc measures eight production
packages, including the project config package.

Branch coverage remains enabled.

Coverage excludes migrations, automated test files
and directories, administration and application
configuration modules, and the ASGI and WSGI
entry points.

The unfinished club importer remains included.

The development dependency configuration contains
Coverage.py 7.17.5.

### C.6 Current official coverage results

| Metric | Total | Covered | Missing | Coverage |
|---|---:|---:|---:|---:|
| Statements | 1192 | 1182 | 10 | 99.16% |
| Branches | 342 | 342 | 0 | 100.00% |
| Combined | 1534 | 1524 | 10 | 99.35% |

Measured production packages: 8.

Measured production files: 40.

Partially covered branches: 0.

### C.7 Coverage by package

| Package | Statements | Missing | Branches | Combined coverage |
|---|---:|---:|---:|---:|
| clubs | 38 | 10 | 0 | 73.68% |
| competitions | 507 | 0 | 162 | 100.00% |
| config | 67 | 0 | 2 | 100.00% |
| fixtures | 201 | 0 | 80 | 100.00% |
| leagues | 25 | 0 | 0 | 100.00% |
| managers | 130 | 0 | 40 | 100.00% |
| players | 107 | 0 | 22 | 100.00% |
| stadiums | 117 | 0 | 36 | 100.00% |
| Total | 1192 | 10 | 342 | 99.35% |

### C.8 Historical and current coverage comparison

| Measurement | Statement coverage | Branch coverage | Combined coverage |
|---|---:|---:|---:|
| Documented 3F.4 baseline | 99.10% | 100.00% | 99.31% |
| Current seven applications | 99.11% | 100.00% | 99.32% |
| Configuration and security | 100.00% | 100.00% | 100.00% |
| Complete expanded scope | 99.16% | 100.00% | 99.35% |

The historical and expanded measurements have
different source inventories.

The documented historical baseline remains unchanged.

An archived pre-expansion coverage database produced
80.27% combined coverage when evaluated against
the current source files.

The discrepancy remains unexplained. This archived
measurement is not accepted as a replacement for
the documented historical baseline.

### C.9 Outstanding coverage gap

The only remaining uncovered file is:

    clubs/management/commands/import_clubs.py

The file contains ten uncovered executable statements
and no measured branches.

Implementation and testing remain deferred to
Milestone 4.

The importer remains included in the official
99.35% coverage measurement.

All other measured production statements and
branches were covered.

### C.10 Coverage reproducibility and verification

The initial and final expanded coverage regressions
produced identical measured file inventories,
coverage totals, per-file summaries and missing
statement and branch inventories.

| Verification activity | Result |
|---|---|
| Coverage configuration | 10/10 passed |
| Statement coverage | 7/7 passed |
| Branch coverage | 10/10 passed |
| Coverage gap remediation | 13/13 passed |
| Coverage reproducibility | 12/12 passed |
| Final coverage acceptance | 14/14 passed |
| Report artifact verification | 6/6 passed |
| JSON/XML consistency | 7/7 passed |
| Archive integrity | 5/5 passed |
| Total verification checks | 84/84 passed |

The verification checks are not additional permanent
Django automated tests.

### C.11 Coverage reporting artifacts

The final local evidence archive is:

    coverage-artifacts/3f5-final/

The archive contains the raw measurement database,
coverage configuration, JSON report, XML report,
text report and HTML report.

The HTML index rendered successfully and displayed
99.35% combined coverage.

Individual source-file navigation was not independently
verified.

The archive and generated reports remain excluded
from Git.

The centralized coverage configuration and development
dependency file remain tracked.

### C.12 Current reproduction commands

Activate the development environment:

    source .venv/bin/activate

Install dependencies:

    python -m pip install -r requirements-dev.txt

Verify the environment:

    python manage.py check
    python -m pip check
    python manage.py makemigrations --check --dry-run
    python manage.py migrate --plan

Execute the complete backend regression:

    python manage.py test --verbosity=1

Execute the targeted security regression:

    python manage.py test config.tests --verbosity=1

Generate a new coverage measurement:

    python -m coverage erase
    python -m coverage run manage.py test --verbosity=1

Generate reports:

    python -m coverage report -m
    python -m coverage json -o coverage.json
    python -m coverage xml -o coverage.xml
    python -m coverage html

Verify Git whitespace consistency:

    git diff --check

### C.13 Remaining limitations

The current regression and coverage results do not
resolve previously documented integrity risks.

Outstanding items include:

- Protected club and league deletion HTTP 500 defects.
- Direct ORM and bulk validation bypass.
- Cross-application lock coordination.
- Destination relationship validation races.
- Historical credential and secret exposure.
- Comprehensive CSRF enforcement testing.
- Concurrent refresh token reuse protection.
- Refresh requests for inactive or deleted accounts.
- Login and token endpoint rate limiting.
- API discovery root access policy.
- Historical coverage archive discrepancy.
- Automatic club importing.
- Production security configuration.

The earlier local PostgreSQL password rotation remains
recorded in Appendix B.

Historical credentials must not be reused. Any exposed
credentials that remain valid require prompt rotation.

Complete measured code coverage does not establish
complete functional correctness, security or production
readiness.

### C.14 Subsequent development activities

| Substage | Status |
|---|---|
| 3F.5.9 - Full regression and coverage verification | Completed |
| 3F.5.10 - Documentation and Git checkpoint | Pending |
| 3F.6 - GitHub Actions continuous integration | Pending |
| 3F.7 - Final regression and documentation | Pending |

The current verified backend baseline consists of
2140 passing automated tests and 99.35% combined
coverage.

The next checkpoint is the final authentication
documentation and Git review.

Continuous integration will subsequently automate
dependency installation, environment verification,
migration checks, regression testing and coverage
measurement.

## Appendix D. Dependency Remediation and Final Environment Verification

### D.1 Review Overview

Review date: 3 December 2026.

This appendix records the final dependency remediation,
regression, coverage, repository security and environment
verification activities conducted during substage 3F.5.10.

The historical testing results documented in the main
document and Appendices A, B and C remain preserved.

This appendix establishes the latest verified backend
testing baseline following dependency remediation.

### D.2 Final Runtime Environment

| Component | Verified version |
|---|---|
| Python | 3.13.6 |
| Django | 6.1.4 |
| Django REST Framework | 3.18.3 |
| PostgreSQL server | 15.13 |
| PostgreSQL client | 16.9 |
| psycopg | 3.3.4 |
| psycopg-binary | 3.3.4 |
| SimpleJWT | 5.5.1 |
| PyJWT | 2.15.1 |
| asgiref | 3.12.1 |
| python-dotenv | 1.2.3 |
| sqlparse | 0.6.0 |
| Coverage.py | 7.17.5 |
| pip | 26.2.1 |

The backend continues to use the local Python virtual
environment and PostgreSQL development database.

Runtime dependencies remain explicitly pinned in
requirements.txt.

Development requirements continue to include the
runtime requirements and Coverage.py.

Docker configuration remains deferred to the dedicated
environment configuration milestone.

### D.3 Dependency Vulnerability Assessment

Dependency vulnerability scanning was conducted using
pip-audit 2.10.1.

The initial assessments identified four distinct known
vulnerabilities affecting two runtime dependencies.

| Advisory | Affected dependency |
|---|---|
| PYSEC-2026-3717 | Django |
| CVE-2026-114136 | Django REST Framework |
| CVE-2026-114137 | Django REST Framework |
| CVE-2026-114138 | Django REST Framework |

Both runtime and development assessments reported the
same four vulnerabilities.

The findings represent four distinct vulnerabilities,
not eight separate vulnerabilities.

The original dependency requirements, installed
dependency inventory and vulnerability reports were
preserved before remediation.

### D.4 Dependency Remediation

The affected framework dependencies were upgraded
within their existing minor release series.

| Dependency | Before | After |
|---|---|---|
| Django | 6.1 | 6.1.4 |
| Django REST Framework | 3.18.0 | 3.18.3 |

The remaining seven runtime dependency versions
were unchanged.

The development requirements file was unchanged.

The post-remediation vulnerability assessments
reported the following results:

| Metric | Runtime | Development |
|---|---:|---:|
| Dependencies inspected | 9 | 10 |
| Original vulnerabilities | 4 | 4 |
| Remaining reported vulnerabilities | 0 | 0 |
| Skipped dependencies | 0 | 0 |

All four original vulnerabilities were absent from
the final assessment results.

Dependency integrity verification reported no
broken requirements.

The vulnerability assessment represents the findings
available at the time of scanning. It does not
guarantee the absence of undiscovered or subsequently
disclosed vulnerabilities.

### D.5 Season Serializer Compatibility Regression

The initial authentication and permissions regression
following the framework upgrades passed all 177 tests.

However, the initial complete backend regression
identified seven failures in season validation and
database integrity error handling tests.

| Metric | Initial post-upgrade result |
|---|---:|
| Tests executed | 2140 |
| Tests passed | 2133 |
| Tests failed | 7 |
| Execution time | 71.333 seconds |

The affected tests were:

- SeasonCurrentValidationAPITests.test_reject_second_current_season
- SeasonCurrentValidationAPITests.test_reject_patch_second_current_season
- SeasonCurrentValidationAPITests.test_reject_move_current_season_to_occupied_competition
- SeasonCurrentValidationAPITests.test_reject_put_second_current_season
- SeasonIntegrityErrorAPITests.test_current_season_conflict_during_create
- SeasonIntegrityErrorAPITests.test_current_season_conflict_during_patch
- SeasonIntegrityErrorAPITests.test_current_season_conflict_during_put

The upgraded REST framework generated an automatic
conditional uniqueness validator associated with
the current-season database constraint.

The automatic validator preempted the existing
field-specific validation and database integrity
error handling paths.

The affected responses returned non-field validation
errors rather than the expected is_current field
validation errors.

### D.6 Compatibility Remediation Verification

A targeted adjustment was implemented in the
SeasonSerializer get_validators method.

The adjustment excludes only the conflicting
automatic conditional uniqueness validator.

The following protections remain intact:

- Competition and season name uniqueness validation.
- Existing field-specific current-season validation.
- Competition and season name database constraint.
- Conditional current-season uniqueness constraint.
- Season date range database constraint.
- Transactional database integrity error handling.

No database model or migration changes were required.

| Verification activity | Result |
|---|---|
| Targeted compatibility regression | 15/15 passed |
| Complete season regression | 115/115 passed |
| Competitions application regression | 446/446 passed |
| Authentication and permissions regression | 177/177 passed |
| Final season integrity checks | 6/6 passed |

The seven previously failing tests passed following
the compatibility remediation.

No existing tests were removed or weakened to
accommodate the dependency upgrades.

### D.7 Final Backend Regression

The complete backend regression was executed using
the centralized coverage configuration.

| Application | Passing tests |
|---|---:|
| Leagues | 22 |
| Clubs | 29 |
| Players | 279 |
| Managers | 347 |
| Stadiums | 373 |
| Fixtures | 467 |
| Competitions | 446 |
| Configuration and security | 177 |
| Total | 2140 |

The final execution completed successfully in
68.138 seconds.

| Metric | Result |
|---|---|
| Tests executed | 2140 |
| Tests passed | 2140 |
| Failures | 0 |
| Regression exit status | 0 |
| Isolated test database creation | Successful |
| Isolated test database destruction | Successful |

The permanent security test inventory consists of:

| Category | Tests |
|---|---:|
| Authentication | 77 |
| Authorization | 70 |
| Unauthorized operations and integrity | 30 |
| Total | 177 |

The test suite increased from 1963 tests at the core
backend testing checkpoint to 2140 tests.

This represents 177 additional permanent tests,
or approximately 9.02 percent test suite growth.

Previously documented protected club and league
deletion HTTP 500 diagnostics remain known defects.

The successful regression does not establish that
these known defects have been resolved.

### D.8 Final Coverage Results

The final coverage assessment measured 40 source
files across eight packages.

| Metric | Final result |
|---|---:|
| Measured files | 40 |
| Measured statements | 1195 |
| Covered statements | 1185 |
| Missing statements | 10 |
| Statement coverage | 99.16% |
| Measured branches | 342 |
| Covered branches | 342 |
| Missing branches | 0 |
| Partial branches | 0 |
| Branch coverage | 100.00% |
| Combined coverage opportunities | 1537 |
| Covered opportunities | 1527 |
| Combined coverage | 99.35% |

The ten missing statements remain exclusively within:

clubs/management/commands/import_clubs.py

The automatic club importing functionality remains
deferred.

The importer remains included in the official
coverage scope.

No coverage exclusions were introduced to conceal
the remaining uncovered statements.

### D.9 Coverage Baseline Comparison

| Metric | Pre-remediation | Post-remediation |
|---|---:|---:|
| Passing tests | 2140 | 2140 |
| Measured files | 40 | 40 |
| Statements | 1192 | 1195 |
| Covered statements | 1182 | 1185 |
| Missing statements | 10 | 10 |
| Statement coverage | 99.16% | 99.16% |
| Branches | 342 | 342 |
| Covered branches | 342 | 342 |
| Missing branches | 0 | 0 |
| Partial branches | 0 | 0 |
| Branch coverage | 100.00% | 100.00% |
| Combined opportunities | 1534 | 1537 |
| Covered opportunities | 1524 | 1527 |
| Combined coverage | 99.35% | 99.35% |

The compatibility remediation introduced three
additional measured statements.

All three statements were covered by the existing
automated tests.

The only changed file coverage summary belongs to
competitions/serializers.py.

| Serializer metric | Before | After |
|---|---:|---:|
| Statements | 80 | 83 |
| Covered statements | 80 | 83 |
| Branches | 36 | 36 |
| Covered branches | 36 | 36 |
| Combined coverage | 100.00% | 100.00% |

The measured file scope, missing statement inventory
and branch coverage remained unchanged.

### D.10 Final Application Coverage

| Package | Statements | Covered | Branches | Covered branches | Combined |
|---|---:|---:|---:|---:|---:|
| Clubs | 38 | 28 | 0 | 0 | 73.68% |
| Competitions | 510 | 510 | 162 | 162 | 100.00% |
| Configuration | 67 | 67 | 2 | 2 | 100.00% |
| Fixtures | 201 | 201 | 80 | 80 | 100.00% |
| Leagues | 25 | 25 | 0 | 0 | 100.00% |
| Managers | 130 | 130 | 40 | 40 | 100.00% |
| Players | 107 | 107 | 22 | 22 | 100.00% |
| Stadiums | 117 | 117 | 36 | 36 | 100.00% |
| Total | 1195 | 1185 | 342 | 342 | 99.35% |

Seven of the eight measured packages achieved
100 percent combined coverage.

The configuration package includes the measured
authentication and permission implementation.

Coverage describes measured source execution and
does not establish exhaustive behavioral correctness
or complete security assurance.

### D.11 Repository Security Verification

Repository security assessment included exact
current sensitive-value searches, targeted static
Python inspection and Gitleaks 8.30.1.

| Assessment | Result |
|---|---|
| Current source files inspected | 114 |
| Historical named Git blobs inspected | 141 |
| Current sensitive-value matches | 0 |
| Production Python files inspected | 56 |
| Targeted hardcoded secret findings | 0 |
| Gitleaks current source findings | 0 |
| Gitleaks Git history findings | 0 |
| Git commits inspected by Gitleaks | 12 |

The local environment file remains excluded from Git
and protected by filesystem permissions of 600.

Django and JWT signing secrets remain independently
configured through environment variables.

Security assessment evidence remains protected by
directory permissions of 700 and excluded from Git.

The previously documented local PostgreSQL password
rotation has already been completed.

Historical database credential exposure and historical
Django secret exposure remain outstanding repository
security considerations.

Zero reported scanner findings do not establish that
previously exposed credentials have been removed from
Git history.

Final staged-content security verification remains
pending.

### D.12 Database and Migration Verification

| Verification | Result |
|---|---|
| Database vendor | PostgreSQL |
| Server version | 15.13 |
| Database connectivity | Passed |
| Database tables | 24 |
| Applied migrations | 52 |
| Token blacklist migrations applied | 12 |
| Pending migrations | 0 |
| Unrecorded model changes | None |

The required football resource and authentication
tables remain available.

Migration history consistency was verified.

No new model or migration changes were required
during dependency remediation.

The assessment does not constitute a comprehensive
database security, schema or performance audit.

### D.13 Deployment Readiness

The standard Django development system check reported
zero issues.

The deployment security assessment identified one
error and six warnings.

| Identifier | Finding |
|---|---|
| mail.E001 | Development-only email backend |
| security.W004 | HSTS not configured |
| security.W008 | HTTPS redirection disabled |
| security.W012 | Secure session cookie disabled |
| security.W016 | Secure CSRF cookie disabled |
| security.W018 | DEBUG enabled |
| security.W020 | ALLOWED_HOSTS empty |

The deployment assessment returned exit status 1.

The findings were not suppressed.

The current configuration remains intended for
local development and is not approved for production
deployment.

Production email delivery, environment-specific
settings, HTTPS enforcement, secure cookies and HSTS
remain outstanding requirements.

Global API throttling, pagination and versioning
remain unconfigured.

### D.14 Outstanding Risks and Technical Debt

The following limitations remain outstanding:

- Historical credential exposure in Git history.
- Protected parent deletion HTTP 500 error handling.
- Direct ORM and bulk operation validation bypass.
- Remaining destination assignment concurrency risks.
- Cross-application lock coordination.
- Concurrent refresh token reuse verification.
- Refresh requests for inactive or deleted accounts.
- Comprehensive CSRF enforcement testing.
- API discovery root access policy decision.
- Authentication endpoint throttling.
- Global API pagination and versioning decisions.
- Automated CI coverage threshold enforcement.
- Environment-specific settings and Docker configuration.
- Production security configuration and email delivery.
- Deferred automatic club importing functionality.
- Historical coverage archive discrepancy.

Existing data integrity risk identifiers remain
documented in data-integrity-risks.md.

Relevant risks include:

- INT-003
- MGR-005 and STD-005
- PLY-005, MGR-006 and STD-009
- PLY-006, MGR-007 and STD-010
- PLY-011, MGR-012 and STD-014
- CON-004, PLY-012, MGR-013 and STD-015

The existing risk classifications remain unchanged.

Future milestone allocations remain proposals until
explicitly approved.

The historical credential exposure requires separate
security review before the final Git checkpoint.

### D.15 Verification Evidence

The following local evidence directories remain
preserved and excluded from Git:

- coverage-artifacts/3f5-final/
- coverage-artifacts/3f5-security-audit/
- coverage-artifacts/3f5-dependency-audit/
- coverage-artifacts/3f5-final-documentation-review/

The dependency audit directory includes the original
and remediated dependency requirements, installed
package inventories, vulnerability reports and
serializer compatibility snapshots.

The final coverage evidence includes the coverage
database, configuration, JSON, XML, text and HTML
reports.

The active coverage database and JSON report matched
the archived post-remediation evidence during the
final coverage reconciliation.

| Verification activity | Result |
|---|---|
| Dependency evidence verification | 37/37 passed |
| Vulnerability documentation reconciliation | 12/12 passed |
| Season integrity documentation verification | 6/6 passed |
| Configuration documentation verification | 12/12 passed |
| Database infrastructure documentation verification | 10/10 passed |
| Migration documentation verification | 6/6 passed |
| Final coverage baseline reconciliation | 17/17 passed |

These verification checks are supporting audit
activities, not additional permanent automated tests.

The historical coverage archive discrepancy remains
documented and unresolved. The previously documented
core backend coverage result is preserved separately
from the unverified historical archive measurement.

### D.16 Checkpoint Conclusion

The final post-remediation backend testing baseline
consists of:

- 2140 passing automated tests.
- 177 permanent authentication and permissions tests.
- 1195 measured statements.
- 1185 covered statements.
- 99.16 percent statement coverage.
- 342 fully covered measured branches.
- 100.00 percent branch coverage.
- 99.35 percent combined coverage.
- Zero reported known dependency vulnerabilities
  at the final assessment.
- Zero pending migrations.

The dependency upgrades and targeted compatibility
remediation did not reduce the measured coverage
percentage or introduce additional uncovered
statements.

The final post-remediation baseline supersedes the
pre-remediation baseline for subsequent testing
and continuous integration activities.

Historical testing evidence remains preserved.

Outstanding security, data integrity and production
readiness requirements remain documented.

Final documentation validation is completed.
Acceptance criteria verification, staged-content security verification,
Git commit and pull request closure are completed.

Substage 3F.5.10 is completed.


## Appendix E – Final Milestone 3 Review

### E.1 Final Regression Baseline

Review date: 3 December 2026

| Metric | Result |
|---|---|
| Automated tests | 2140 |
| Tests passed | 2140 |
| Failed tests | 0 |
| Permanent security tests | 177 |
| Unauthorized operation scenarios | 140 |
| Measured statements | 1195 |
| Covered statements | 1185 |
| Missed statements | 10 |
| Statement coverage | 99.16% |
| Measured branches | 342 |
| Branch coverage | 100% |
| Combined coverage | 99.35% |
| CI coverage threshold | 95% |
| Successful CI executions | 4/4 |
| Authentication acceptance criteria | 18/18 |
| Django system checks | Passed |
| Migration consistency | Passed |
| Dependency consistency | Passed |

The initial GitHub Actions execution reproduced
the local regression and coverage baseline.

Existing CI evidence was reused for this review.
No additional manual full regression was performed.

### E.2 Outstanding Technical Debt

| Requirement | Status |
|---|---|
| Protected club and league deletion HTTP 500 responses | Open |
| Cross-application data integrity hardening | Open |
| Direct ORM and bulk-operation validation bypasses | Open |
| Historical credential exposure | Outstanding |
| Historical coverage archive discrepancy | Unresolved |
| Comprehensive CSRF testing | Pending |
| Concurrent refresh token reuse testing | Pending |
| API throttling and pagination | Pending |
| API discovery root access policy | Pending decision |
| Required CI status checks and branch protection | Unverified |
| Production security configuration | Pending |
| CI action deprecation warnings | Outstanding |
| Automatic club importing and associated coverage | Deferred |

Detailed integrity risks remain documented in
data-integrity-risks.md.

These requirements are not considered resolved
by the successful regression and CI results.

### E.3 Final Git Checkpoints

| Milestone | Pull request | Merge commit | Status |
|---|---|---|---|
| 3F.5 Authentication and permissions | #1 | 5f5f2d1 | Completed |
| 3F.6 Continuous integration | #2 | 147a89d | Completed |
| 3F.7 Final regression and documentation | Pending | Pending | In progress |

### E.4 Milestone Closure

Final regression reconciliation, documentation
consolidation and technical debt review are completed.

Final pull request validation, merge and repository
synchronisation remain pending.

Milestone 3 will be formally closed after the final
Git checkpoint is verified.

The backend is not yet considered production-ready.
