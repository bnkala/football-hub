# Football Hub – Outstanding Data Integrity Risks

## Review date

30 November 2026

## Review scope

Milestone 3F.4.5 – Competition Entry Testing

## Verified testing results

- Competition entry tests: 129 passed
- Integrity and concurrency tests: 12 passed
- Full backend regression: 497 passed
- Django system checks: No issues
- Migration consistency: No changes detected

## Outstanding risks

| ID | Risk | Priority | Status |
|---|---|---|---|
| INT-001 | Direct ORM registration deletion | High | Open |
| INT-002 | Direct ORM club and season reassignment | High | Open |
| INT-003 | Concurrent fixture creation and registration modification | High | Open |
| INT-004 | Django admin bypassing API validation | High | Open |
| INT-005 | Concurrent updates to the same registration | Medium | Open |
| INT-006 | Cross-season group assignment outside the API | High | Open |
| INT-007 | Concurrent registration deletion and update | Medium | Open |

## Existing protections

- Database uniqueness constraint for season and club.
- API field and relationship validation.
- Cross-season group validation through the API.
- Sequential fixture-related registration protection.
- Atomic database writes and integrity error handling.
- Concurrent duplicate registration protection.
- Concurrent conflicting updates to separate registrations.

## Proposed remediation

Milestone 3F.4.11 – Cross-Application Data Integrity Hardening

- Centralize shared business validation rules.
- Review transaction boundaries and row locking.
- Protect Django administration operations.
- Review direct ORM and bulk operations.
- Introduce cross-application concurrency tests.
- Verify fixture and knockout participation integrity.
- Run full backend regression testing.

## Limitations

Passing the current automated tests does not establish
complete protection against all concurrent operations.

The direct ORM deletion bypass is a confirmed existing
limitation. Other identified risks require targeted testing
and remediation.

Integrity hardening is recommended before automatic data
importing and frontend integration.

---

## Additional Review – Fixture Status and Score Integrity

### Review scope

Milestone 3F.4.6.4 – Match Status and Score Validation

### Verified testing results

- Match status validation: 10 passed
- Home and away score validation: 14 passed
- Finished match score requirements: 8 passed
- Penalty score validation: 14 passed
- Match status and score updates: 20 passed
- Total match status and score tests: 66 passed
- Dedicated fixture tests passed individually: 119

### Outstanding fixture risks

| ID | Risk | Priority | Status |
|---|---|---|---|
| FIX-001 | Unrestricted match status transitions | Medium | Open |
| FIX-002 | Score consistency for non-finished matches | Medium | Open |
| FIX-003 | Incomplete penalty score pairs | High | Open |
| FIX-004 | Equal penalty scores stored | High | Open |
| FIX-005 | Penalty scores accepted on regular fixtures | High | Open |
| FIX-006 | Penalty scores on unfinished matches | Medium | Open |
| FIX-007 | Penalty eligibility and aggregate consistency | High | Open |
| FIX-008 | ORM bypass of finished score requirements | High | Open |
| FIX-009 | Match status and kickoff time consistency | Low | Open |
| FIX-010 | Historical match result correction policy | Medium | Open |

### Existing fixture protections

- API validation of supported match statuses.
- Non-negative integer score validation.
- Penalty score field range validation.
- Complete scores required for finished matches through API.
- Invalid updates preserve existing database records.
- Aggregate-based knockout winner determination.
- Penalties determine winners only when aggregate scores
  are equal and all required fixtures are finished.
- Missing or equal penalty scores do not determine a
  penalty winner.
- Completed knockout fixtures are protected against
  API modifications.

### Confirmed limitations

- Regular fixtures currently accept penalty scores.
- The fixture serializer does not explicitly validate
  penalty eligibility or complete penalty score pairs.
- No explicit database constraint requires both scores
  when a match is marked as finished.
- Match lifecycle transitions are not explicitly enforced.

### Proposed remediation

Extend Milestone 3F.4.11 – Cross-Application Data
Integrity Hardening to include:

- Define supported match lifecycle transitions.
- Define score consistency rules for each match status.
- Validate penalty score pairs and eligibility.
- Validate penalties against knockout format and aggregate.
- Review first-leg and deciding-leg penalty restrictions.
- Introduce appropriate database score constraints.
- Protect direct ORM and Django admin operations.
- Define historical result correction procedures.
- Add targeted regression and concurrency tests.

### Limitations

Some findings are based on source code inspection and
require targeted tests before remediation.

Penalty winner calculation does not guarantee that all
stored penalty data is valid.

Business rule decisions must account for historical
data importing, postponed matches, live shootouts,
and competition-specific formats.

No production code changes were introduced during
this review.

## Model Relationship and Cross-Application Deletion Risks

### Review scope

- Milestone: 3F.4.6.8
- Review date: 2026-12-01
- Applications: Fixtures, Clubs, Leagues and Competitions
- Dedicated relationship tests: 62
- Test result: All 62 tests passed across targeted runs
- Remediation status: Open

The following risks were confirmed through automated
characterization tests of the existing implementation.
Passing these tests does not establish the observed
behaviour as an approved business requirement.

### REL-001 - Club Cascade Deletion of Fixtures

- Severity: High
- Status: Open
- Verification: Confirmed

Both home_club and away_club relationships on the Match
model use CASCADE deletion.

Deleting a participating club can permanently remove
scheduled fixtures and completed historical match results.

The behaviour is confirmed through ORM and API deletion
tests where no protected relationship blocks deletion.

Recommended remediation:
- Evaluate PROTECT for fixture club relationships.
- Consider club archiving instead of permanent deletion.
- Preserve historical fixtures and results.
- Introduce explicit deletion eligibility validation.

### REL-002 - Indirect League Cascade Deletion

- Severity: High
- Status: Open
- Verification: Confirmed

Although the Match league relationship uses SET_NULL,
the Club league relationship uses CASCADE.

Deleting a league can therefore delete its clubs,
associated fixtures and competition registrations.

This behaviour is confirmed through ORM and API tests.

Leagues containing protected knockout participants
cannot be deleted in the tested ORM scenario.

Recommended remediation:
- Review league and club deletion policies together.
- Prevent unintended indirect historical data deletion.
- Evaluate league archiving.
- Add cross-application deletion validation.

### REL-003 - Loss of Competition Registrations

- Severity: High
- Status: Open
- Verification: Confirmed

Deleting a club can cascade to its competition entries.

This removes historical participation records and can
change calculated competition standings.

The deletion can occur indirectly through club or league
deletion without using the competition entry endpoint.

Recommended remediation:
- Extend participation protection across applications.
- Preserve historical competition registrations.
- Review existing competition entry deletion safeguards.
- Coordinate remediation with INT-001 and related risks.

### REL-004 - Season Detachment Bypasses Protection

- Severity: High
- Status: Open
- Verification: Confirmed

The Match season relationship uses PROTECT, preventing
season deletion while fixtures reference the season.

However, the season relationship is nullable.

Detaching a regular fixture through the ORM removes
this protection and permits subsequent season deletion
when no other protected relationships remain.

Detaching a finished fixture also removes its result
from the calculated season standings.

Recommended remediation:
- Review when season detachment should be permitted.
- Protect historical fixtures from unintended detachment.
- Introduce consistent API and model-level validation.

### REL-005 - Knockout Tie and Round Deletion

- Severity: High
- Status: Open
- Verification: Confirmed

The Match knockout_tie relationship uses SET_NULL.

Deleting a knockout tie preserves its fixtures but
removes their tournament association.

Deleting a knockout round cascades to its ties and
detaches their associated fixtures.

Deleting a completed tie also removes its recorded
winner and completion information.

Recommended remediation:
- Evaluate PROTECT for knockout fixture relationships.
- Prevent destructive deletion of completed ties.
- Protect rounds containing historical tournament data.
- Introduce explicit tournament deletion policies.

### REL-006 - Invalid Detached Knockout Fixtures

- Severity: High
- Status: Open
- Verification: Confirmed

Deleting a knockout tie can leave associated fixtures
with knockout_tie set to NULL while retaining leg numbers.

The resulting records can be retrieved through the API
but fail subsequent ordinary update validation.

Recommended remediation:
- Enforce consistency between knockout_tie and leg.
- Review database constraints.
- Prevent invalid relationship detachment.
- Identify and safely remediate existing detached records.

### REL-007 - ORM Bypass of Completed Fixture Protection

- Severity: High
- Status: Open
- Verification: Confirmed

The fixture API prevents deletion of fixtures belonging
to completed knockout ties.

Direct ORM deletion bypasses this API protection.

A completed tie can consequently remain marked as
completed with a recorded winner but without its
supporting match result.

Recommended remediation:
- Extend completed fixture protection beyond the API.
- Review ORM, bulk deletion and Django admin operations.
- Preserve consistency between results and tie completion.
- Introduce targeted integrity regression tests.

### REL-008 - Knockout Standings Contamination

- Severity: High
- Status: Open
- Verification: Confirmed

The standings calculation excludes fixtures that have
a knockout tie relationship.

Deleting a knockout tie or its parent round can detach
a completed knockout fixture.

The detached fixture is subsequently included in the
tested season standings calculation.

Confirmed test evidence:

- Completed knockout result: Barcelona 3-1 Real Madrid.
- Total standings points before deletion: 0.
- Total standings points after tie deletion: 3.
- Total standings points after round deletion: 3.

Recommended remediation:
- Prevent unintended knockout fixture detachment.
- Review standings eligibility validation.
- Enforce consistent knockout fixture classification.
- Add regression tests for detached knockout records.

## Relationship Risk Remediation Plan

Proposed milestone:
3F.4.11 - Cross-Application Data Integrity Hardening

Priority areas:

1. Historical fixture and competition data preservation.
2. Knockout relationship integrity.
3. Standings calculation integrity.
4. Consistent API, ORM and admin deletion protection.
5. Database constraints and relationship validation.
6. Cross-application regression testing.

All REL risks remain open pending remediation.

The characterization tests must be reviewed and updated
when approved business rules are implemented.

No production model changes or database migrations were
introduced during this relationship testing phase.

---

## Fixture Concurrency and Transaction Integrity Review

Date: 2026-12-01
Milestone: 3F.4.6.9

### Testing Summary

66 automated integrity and concurrency tests passed.

Coverage includes:

- Database constraint enforcement.
- API IntegrityError handling.
- Transaction atomicity and rollback.
- Concurrent fixture creation.
- Concurrent fixture and result updates.
- Concurrent fixture deletion.
- Knockout tie deletion races.
- Competition entry deletion and reassignment races.
- Knockout participant changes.
- Knockout round format changes.

### Confirmed Defects and Implemented Remediation

#### Concurrent fixture deletion

Status: Resolved in tested scenarios.

Fixture row locking and missing fixture handling
prevent unhandled errors when a fixture is deleted
before another operation acquires its lock.

#### Concurrent knockout tie deletion

Status: Resolved in tested scenarios.

Three regression tests reproduced HTTP 500 errors
when knockout ties disappeared before fixture
creation, update or deletion acquired a tie lock.

The shared knockout tie locking method now handles
KnockoutTie.DoesNotExist and returns a controlled
HTTP 400 validation response.

All three regression tests pass.

#### INT-003 Remediation Update

Status: Partially remediated. Remains open.

Two regression tests confirmed that competition
entries could be deleted after fixture validation
but before fixture creation.

The API previously returned HTTP 201 and stored
fixtures involving unregistered clubs.

Fixture creation now repeats serializer validation
inside the transaction before saving.

Verified protections:

- Home competition entry deletion.
- Away competition entry deletion.
- Home club reassignment.
- Away club reassignment.
- Home entry season reassignment.
- Away entry season reassignment.

All six regression tests pass.

The mitigation does not eliminate the race window
between revalidation and database insertion.

Coordinated cross-application locking remains
necessary for comprehensive remediation.

### CON-001: Stale Explicit Knockout Tie References

Severity: High
Status: Open - requires further verification.

Fixture updates may contain explicitly supplied
knockout tie objects resolved before transaction
locking.

Although tested participant and round format
changes are detected, explicit relationship
references require additional verification.

Recommended remediation:

- Use freshly locked relationship objects.
- Verify explicit knockout tie references.
- Test concurrent relationship reassignment.
- Preserve consistent transaction lock ordering.

### CON-002: Concurrent Knockout Round Modifications

Severity: High
Status: Open.

Locking a knockout tie does not automatically lock
its associated knockout round.

Round format or season relationships could change
after fixture revalidation.

Recommended remediation:

- Establish coordinated round and tie locking.
- Prevent incompatible round format changes.
- Validate existing fixtures before round changes.
- Add simultaneous transaction regression tests.

### CON-003: Knockout Participant Modification

Severity: High
Status: Open.

Direct ORM changes can modify knockout participants
while existing fixtures retain their original clubs.

Fixture-side revalidation detects the tested
participant changes but does not prevent the
underlying relationship inconsistency.

Recommended remediation:

- Protect participant changes after fixture creation.
- Centralise knockout relationship validation.
- Review Django admin and direct ORM write paths.
- Add coordinated transaction tests.

### CON-004: Cross-Application Lock Ordering

Severity: High
Status: Open.

Fixture, competition entry, knockout tie and
knockout round operations do not yet share a
comprehensive locking strategy.

Recommended remediation:

- Define a consistent lock acquisition order.
- Coordinate fixture and competition entry writes.
- Repeat validation after acquiring relevant locks.
- Test simultaneous PostgreSQL transactions.
- Verify deadlock prevention and recovery.

### Proposed Follow-up Milestone

3F.4.11 - Cross-Application Data Integrity Hardening

Subject to approval.

The proposed milestone should address outstanding
relationship, concurrency, historical data,
ORM and Django admin integrity risks before
automatic data importing and frontend integration.

Passing regression tests confirm the tested
behaviour only and do not establish that all
concurrency risks have been eliminated.
