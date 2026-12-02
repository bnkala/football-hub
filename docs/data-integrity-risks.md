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

---

## Player Relationships and Deletion Integrity

Review date: 2026-12-01

Milestone: 3F.4.7.7 - Model Relationships and Deletion Behaviour

### Review Scope

The review covered:

- Forward and reverse player-club relationships.
- Club cascading deletion.
- Player deletion and parent record preservation.
- Indirect player deletion through league deletion.
- Cross-league player transfers.
- Club league reassignment.
- Knockout relationship deletion protection.
- Preservation of unrelated database records.

### Risk Summary

| Risk ID | Description | Severity | Status |
|---|---|---|---|
| PLY-001 | Club deletion cascades to associated players | High | Open |
| PLY-002 | League deletion indirectly deletes players | High | Open |
| PLY-003 | Permanent player deletion without archival | Medium | Open |
| PLY-004 | Player transfers overwrite previous club association | Medium | Open |

### PLY-001 - Club Cascading Player Deletion

Severity: High

Status: Open

Evidence: Confirmed through ORM and API tests.

The Player model uses a mandatory ForeignKey to Club
with on_delete=models.CASCADE.

Deleting a club removes its associated player records
when no protected relationship prevents deletion.

Potential impact:

- Loss of player profiles.
- Loss of current squad information.
- Reduced ability to maintain historical football records.

Recommended mitigation:

- Review club deletion business requirements.
- Consider protected deletion or club archival.
- Preserve player identity independently of club membership.

### PLY-002 - Indirect Player Deletion Through League Deletion

Severity: High

Status: Open

Evidence: Confirmed through ORM and API tests.

The Club model uses a ForeignKey to League with
on_delete=models.CASCADE.

Deleting a league can therefore delete its clubs
and their associated players.

Potential impact:

- Large-scale loss of player and club records.
- Loss of squad information across multiple clubs.
- Cross-application historical data loss.

Recommended mitigation:

- Review league deletion protection.
- Consider league archival instead of permanent deletion.
- Introduce dependency checks before destructive operations.

### PLY-003 - Permanent Player Deletion

Severity: Medium

Status: Open

Evidence: Confirmed through ORM and API tests.

Player deletion permanently removes the player record
while preserving the associated club, league and
unrelated players.

Potential impact:

- Loss of player identity and profile information.
- Future difficulties maintaining historical statistics.
- No application-level player restoration mechanism
  demonstrated within the current implementation.

Recommended mitigation:

- Consider player archival or soft deletion.
- Define historical data retention requirements.
- Review deletion permissions before production use.

### PLY-004 - Player Club Membership History

Severity: Medium

Status: Open

Evidence: Confirmed through player transfer tests
and current model inspection.

Player transfers update the existing club foreign key.
The current Player model does not independently
represent historical club memberships.

Potential impact:

- Previous club associations are not retained by
  the Player model.
- Historical squad reconstruction is limited.
- Transfer history cannot be derived from the current
  player record alone.

Recommended mitigation:

- Introduce a player club membership history model.
- Consider season-based squad registrations.
- Introduce transfer records when transfer management
  is implemented.

### Verified Protective Behaviour

The following behaviours were successfully tested:

- Player deletion preserves parent clubs and leagues.
- Unrelated players remain unchanged.
- Transferred players survive deletion of their
  former clubs and leagues.
- Club league reassignment preserves associated players.
- Knockout participant protection prevents club and
  league deletion in the tested ORM scenarios.
- Protected deletion attempts preserve the tested
  database records.

### Remaining Limitations

- API error handling for knockout-protected club
  and league deletion requires further verification.
- Concurrent player transfers and parent deletion
  have not been tested in this review.
- Historical squad and transfer models are not
  implemented within the current scope.
- Existing CASCADE policies remain unchanged.

### Test Evidence

| Test Class | Passing Tests |
|---|---:|
| PlayerModelRelationshipTests | 10 |
| PlayerClubCascadeTests | 12 |
| PlayerDeletionRelationshipTests | 12 |
| PlayerCrossApplicationDeletionTests | 10 |
| Total | 44 |

All four test classes passed their targeted executions.

Combined relationship regression is required before
formal milestone closure.

The existing deletion policies have been characterized,
not approved as final production business requirements.

---

## Player Data Integrity and Concurrency

Review date: 2026-12-01

Milestone: 3F.4.7.8 - Data Integrity and Concurrency

### Review Scope

The review covered:

- PostgreSQL database constraint enforcement.
- Model and serializer validation consistency.
- Direct ORM and bulk operation behaviour.
- Transaction atomicity and rollback.
- Concurrent player creation.
- Concurrent player updates and transfers.
- Concurrent player deletion.
- Destination club validation race conditions.
- Database integrity error handling.
- Preservation of unrelated database records.

### Risk Summary

| Risk ID | Description | Severity | Status |
|---|---|---|---|
| PLY-005 | Direct ORM validation bypass | High | Open |
| PLY-006 | Bulk operation validation bypass | High | Open |
| PLY-007 | Duplicate player profiles | Medium | Decision required |
| PLY-008 | Duplicate squad shirt numbers | Medium | Decision required |
| PLY-009 | Concurrent player lost updates | High | Mitigated |
| PLY-010 | Concurrent deletion response inconsistency | Medium | Mitigated |
| PLY-011 | Destination club validation race | High | Partially mitigated |
| PLY-012 | Cross-application lock coordination | High | Open |

### PLY-005 - Direct ORM Validation Bypass

Severity: High

Status: Open

Evidence: Confirmed through model, serializer and
direct ORM validation tests.

Direct ORM persistence does not automatically
execute model full_clean() or serializer validation.

The tested ORM operations permitted:

- Unsupported player positions.
- Future dates of birth.
- Empty required text fields.

Potential impact:

- Invalid player profiles.
- Inconsistent application data.
- Invalid records introduced through scripts,
  administrative workflows or data imports.

Recommended mitigation:

- Establish shared player validation rules.
- Review model-level validation requirements.
- Introduce appropriate database constraints.
- Validate records before automated imports.

### PLY-006 - Bulk Operation Validation Bypass

Severity: High

Status: Open

Evidence: Confirmed through bulk_create(),
bulk_update() and QuerySet.update() tests.

Bulk operations can bypass application-level
validation and persist unsupported field values.

Database constraints continue to reject tested
negative shirt numbers and invalid club references.

Potential impact:

- Large-scale invalid player data.
- Inconsistent imported squad information.
- Increased data correction requirements.

Recommended mitigation:

- Validate records before bulk persistence.
- Introduce controlled import services.
- Review database-level validation constraints.
- Preserve atomicity during batch operations.

### PLY-007 - Duplicate Player Profiles

Severity: Medium

Status: Decision required

Evidence: Confirmed through database constraint,
bulk creation and concurrent creation tests.

The current Player model permits multiple records
with identical profile attributes.

Concurrent creation of identical profiles also
succeeds and generates distinct primary keys.

Potential impact:

- Duplicate player identities.
- Inaccurate squad counts.
- Inconsistent future player statistics.

Recommended mitigation:

- Define player identity requirements.
- Consider stable external player identifiers.
- Introduce duplicate detection during imports.
- Avoid assuming that player names are unique.

### PLY-008 - Duplicate Squad Shirt Numbers

Severity: Medium

Status: Decision required

Evidence: Confirmed through serializer, database
constraint and concurrent creation tests.

Multiple players belonging to the same club can
currently have identical shirt numbers.

The current model also permits zero and nullable
shirt numbers.

Potential impact:

- Inconsistent squad representations.
- Ambiguous player identification within squads.

Recommended mitigation:

- Define squad shirt number business rules.
- Consider competition and season-specific
  squad registrations.
- Introduce uniqueness constraints only after
  the relevant business requirements are agreed.

### PLY-009 - Concurrent Player Lost Updates

Severity: High

Status: Mitigated

Evidence: Confirmed through concurrent player
update and transfer tests.

Initial tests identified two failing scenarios:

- Concurrent updates to independent player fields.
- Concurrent club transfer and position update.

Both requests could return HTTP 200 while one
request silently overwrote another request's changes.

Implemented mitigation:

- Atomic PUT and PATCH operations.
- PostgreSQL row-level locking.
- Player retrieval within the locked transaction.

Verification:

- All eight concurrent update tests passed.
- Independent changes were preserved in the
  previously failing scenarios.
- The subsequent 265-test player regression passed.

Remaining limitations:

- Direct ORM and bulk updates are not covered by
  the Player API locking implementation.
- Competing changes to the same field continue
  to use last-write-wins behaviour.
- Test synchronization does not independently
  demonstrate database lock waiting.

### PLY-010 - Concurrent Deletion Response Inconsistency

Severity: Medium

Status: Mitigated

Evidence: Confirmed through concurrent player
deletion tests.

Initial testing demonstrated that two concurrent
DELETE requests targeting the same player could
both return HTTP 204.

Implemented mitigation:

- Atomic DELETE operations.
- PostgreSQL row-level locking before deletion.

Verification:

- One competing deletion returns HTTP 204.
- The other returns HTTP 404.
- Concurrent update and deletion scenarios passed.
- Concurrent transfer and deletion scenarios passed.
- Unrelated database records remained unchanged.

Remaining limitations:

- Direct ORM deletion does not use the Player API
  transaction and locking implementation.
- Cross-application deletion requires additional
  coordinated concurrency verification.

### PLY-011 - Destination Club Validation Race

Severity: High

Status: Partially mitigated

Evidence: Confirmed through controlled relationship
race tests and database integrity error tests.

A destination club could be deleted after serializer
validation but before player creation or transfer.

Initial testing returned HTTP 500 for both scenarios.

PostgreSQL prevented invalid foreign key relationships
from being persisted.

Implemented mitigation:

- Destination club revalidation before persistence.
- Atomic player creation and update operations.
- Targeted PostgreSQL foreign key error handling.
- HTTP 400 responses for the recognized player-club
  foreign key constraint violation.
- Transaction rollback on unsuccessful persistence.

Verification:

- Both controlled relationship race tests passed.
- Both known foreign key error tests passed.
- Both unexpected integrity error tests passed.
- Database snapshots confirmed rollback of
  unsuccessful player persistence.

Remaining limitations:

- Revalidation narrows but does not eliminate
  the validation-to-persistence race window.
- Independently committed club deletion races
  require additional verification.
- Deferred constraint handling depends on the
  surrounding transaction boundary.
- The error mapping depends on the recognized
  PostgreSQL constraint name.

### PLY-012 - Cross-Application Lock Coordination

Severity: High

Status: Open

Evidence: Architectural review and residual risks
identified during player concurrency testing.

Player update and deletion operations now acquire
player-level database locks.

However, coordinated lock ordering across players,
clubs, leagues and related applications has not
been comprehensively established.

Potential impact:

- Cross-application race conditions.
- Potential database deadlocks.
- Conflicting relationship modifications.
- Unexpected failures during concurrent deletion
  and transfer operations.

Recommended mitigation:

- Establish consistent cross-application lock ordering.
- Review parent and dependent record transactions.
- Test independently committed relationship changes.
- Review club and league deletion policies.
- Consider a dedicated cross-application integrity
  hardening milestone.

### Verified Protective Behaviour

The following behaviours were successfully tested:

- Database rejection of invalid club references.
- Database rejection of negative shirt numbers.
- Database rejection of duplicate primary keys.
- Transaction rollback after unsuccessful writes.
- Nested transaction savepoint recovery.
- Concurrent creation of independent player records.
- Preservation of independent concurrent updates.
- Concurrent player transfer consistency.
- Concurrent deletion response consistency.
- Preservation of unrelated database records.
- Controlled destination club race handling.
- Recognized foreign key error translation.
- Rollback after unexpected integrity errors.

### Test Evidence

| Test Class | Passing Tests |
|---|---:|
| PlayerDatabaseConstraintTests | 12 |
| PlayerValidationConsistencyTests | 16 |
| PlayerBulkOperationTests | 16 |
| PlayerTransactionAtomicityTests | 12 |
| PlayerConcurrentCreationTests | 8 |
| PlayerConcurrentUpdateTests | 8 |
| PlayerConcurrentDeletionTests | 8 |
| PlayerRelationshipRaceTests | 2 |
| PlayerIntegrityErrorHandlingTests | 4 |
| Total | 86 |

All nine test classes passed their targeted executions.

Combined integrity regression and final application
regression are required before formal closure.

### Production Changes

The Player API now includes:

- Atomic player creation.
- Atomic player updates and transfers.
- Atomic player deletion.
- Row-level locking for updates and deletion.
- Destination club revalidation.
- Targeted foreign key integrity error handling.

No database schema changes were introduced during
the concurrency correction phase.

### Remaining Limitations

Passing regression tests confirm the tested behaviour
only and do not establish that all concurrency risks
have been eliminated.

Existing player deletion policies remain unchanged.

Duplicate player profiles and squad shirt numbers
have been characterized but are not approved as
final production business requirements.

Historical player memberships and transfer records
remain outside the current implementation.

Cross-application integrity hardening remains
recommended, subject to scope approval.

---

## Player Testing Final Regression and Closure

Review date: 2026-12-01

Milestone: 3F.4.7.9 - Final Player Regression and Closure

### Final Verification Results

| Verification | Result |
|---|---|
| Player relationship regression | 44/44 passed |
| Player integrity regression | 86/86 passed |
| Complete player regression | 279/279 passed |
| Complete backend regression | 1232/1232 passed |
| Django system check | No issues |
| Pending database migrations | None |
| Git whitespace validation | Passed |
| Production source review | Complete |
| Unique project risk identifiers | 41 |
| Player-related risk identifiers | 12 |

### Regression Execution Times

- Combined player integrity regression: 2.080 seconds.
- Complete player regression: 9.286 seconds.
- Complete backend regression: 21.204 seconds.

### Testing Summary

The Players application test suite increased from
7 baseline tests to 279 passing tests.

A total of 272 additional tests were implemented.

The complete backend regression passed without
detected test failures.

All required player relationship, integrity and
application regression checks are complete.

### Implemented Improvements

- Future date of birth validation.
- Club filter validation.
- Position filter validation.
- Integer overflow protection.
- Atomic player creation, updates and deletion.
- PostgreSQL row-level locking.
- Destination club revalidation.
- Targeted foreign key integrity error handling.
- Transaction rollback protection.

### Residual Risks

Cross-application concurrency coordination,
ORM validation bypass, historical player data
preservation and unresolved business rules
remain documented for future consideration.

Passing tests do not establish that all possible
data integrity or concurrency risks are eliminated.

Existing database deletion policies remain unchanged.

### Closure Status

Player testing implementation: Complete.

Regression verification: Complete.

Production source review: Complete.

Version control checkpoint: Pending.

Next application testing stage:
3F.4.8 - Managers Testing.


## Manager Model Relationships and Deletion Behaviour

Review date: 2026-12-02

Milestone: 3F.4.8.7

### MGR-001 - Club Cascading Deletion

- Severity: High
- Status: Open
- Component: Managers / Clubs

Description:

The Manager model uses a mandatory OneToOneField
with CASCADE deletion behaviour.

Deleting an unprotected club permanently deletes
its associated manager record.

Evidence:

- ORM club deletion cascades to managers.
- API club deletion cascades to managers.
- Bulk club deletion cascades to managers.
- Unrelated managers remain unchanged.

Potential impact:

- Permanent loss of manager information.
- Loss of managerial appointment information.
- Reduced historical reporting capabilities.

Recommendation:

Evaluate soft deletion, archival or alternative
relationship policies before production use.


### MGR-002 - Indirect League Cascading Deletion

- Severity: High
- Status: Open
- Component: Managers / Clubs / Leagues

Description:

Deleting an unprotected league cascades to its
associated clubs and indirectly deletes their
manager records.

Evidence:

- ORM league deletion removes associated managers.
- API league deletion removes associated managers.
- Bulk league deletion removes associated managers.
- Managers belonging to unrelated leagues are preserved.

Potential impact:

- Loss of multiple manager records.
- Loss of historical managerial information.
- Large-scale unintended data deletion.

Recommendation:

Review league deletion restrictions, archival
requirements and dependency validation.


### MGR-003 - Permanent Manager Deletion

- Severity: Medium
- Status: Open
- Component: Managers

Description:

Manager deletion permanently removes the database
record without retaining an archived profile.

Evidence:

- ORM manager deletion succeeds.
- API manager deletion returns HTTP 204.
- Subsequent retrieval returns HTTP 404.
- Repeated deletion returns HTTP 404.
- Associated clubs and unrelated records are preserved.

Potential impact:

- Loss of personal and appointment information.
- Limited recovery capabilities.
- Reduced historical reporting.

Recommendation:

Evaluate soft deletion or archival based on
historical data retention requirements.


### MGR-004 - Manager Appointment History

- Severity: Medium
- Status: Open
- Component: Managers / Clubs

Description:

The current Manager model represents a manager's
current club assignment using a OneToOneField.

Reassigning a manager updates the existing club
relationship without retaining previous appointments.

Evidence:

- Manager reassignment within a league succeeds.
- Manager reassignment across leagues succeeds.
- Previous club reverse relationship is removed.
- The original manager identifier is preserved.
- Appointment dates are not automatically updated.

Potential impact:

- Previous managerial appointments are unavailable.
- Historical club management cannot be reconstructed
  from the current Manager record alone.
- Appointment dates may require explicit updates.

Recommendation:

Evaluate a separate ManagerAppointment model
containing manager, club, appointment start date
and appointment end date.

No appointment history model is introduced during
the current testing milestone.


### MGR-005 - Protected Parent Deletion Error Handling

- Severity: Medium
- Status: Open - Confirmed
- Component: Clubs / Leagues / Competitions

Description:

Knockout tie relationships protect referenced clubs
from deletion through Django's PROTECT behaviour.

The current Club and League API implementations
return HTTP 500 when protected deletion is attempted.

Evidence:

- Protected home club ORM deletion raises ProtectedError.
- Protected away club ORM deletion raises ProtectedError.
- Protected league ORM deletion raises ProtectedError.
- Protected club API deletion returns HTTP 500.
- Protected league API deletion returns HTTP 500.
- Database snapshots confirm that all tested records
  remain unchanged following rejected deletion.

Potential impact:

- Unexpected server errors.
- Unclear feedback to API consumers.
- Poor frontend error handling experience.
- Misleading application monitoring alerts.

Recommendation:

Implement controlled ProtectedError handling in
the Club and League API ViewSets.

Return an appropriate client-facing error response,
preferably HTTP 409 Conflict, with a meaningful
dependency-related message.

Replace diagnostic tests that accept HTTP 500
with strict API response assertions after remediation.

Proposed remediation stage:

3F.4.11 - Cross-Application Data Integrity Hardening

This stage remains subject to scope approval.


### Manager Relationship Regression Results

| Test category | Tests | Passed | Failed |
| --- | ---: | ---: | ---: |
| Forward and reverse relationships | 12 | 12 | 0 |
| Manager reassignment | 10 | 10 | 0 |
| Manager deletion | 12 | 12 | 0 |
| Club cascading deletion | 12 | 12 | 0 |
| League cascading deletion | 12 | 12 | 0 |
| Cross-application preservation | 12 | 12 | 0 |
| Total relationship tests | 70 | 70 | 0 |

Additional verification:

- Relationship regression: 70/70 passed in 0.731s.
- Manager regression: 257/257 passed in 2.777s.
- Full backend regression: 1481/1481 passed in 20.866s.
- Django system check: Passed.
- Pending migrations: None.
- Manager migrations: All three applied.
- Git whitespace validation: Passed.

The existing relationship and deletion policies
remain unchanged.

Protected deletion tests are diagnostic and verify
data preservation rather than acceptable HTTP
error handling.

Concurrent relationship modifications remain
outside the completed relationship testing scope.

Relationship testing status: Complete with
documented outstanding risks.

Next stage:

3F.4.8.8 - Manager Data Integrity and Concurrency


## Manager Data Integrity and Concurrency Risks

Review date: 2026-12-02

Testing stage: 3F.4.8.8

Application: Managers

Database: PostgreSQL

### Testing Summary

A total of 90 automated data integrity tests were
executed successfully, covering:

- Database constraint verification: 16 tests.
- Model and serializer validation consistency: 16 tests.
- Bulk operation integrity: 16 tests.
- Transaction atomicity and rollback: 12 tests.
- Concurrent manager creation: 8 tests.
- Concurrent updates and reassignment: 8 tests.
- Concurrent deletion: 8 tests.
- Destination club race conditions: 6 tests.

All 90 tests passed in the combined regression,
with an execution time of 4.238 seconds.

### MGR-006 - Direct ORM Validation Bypass

Severity: High

Status: Open

Description:

Manager business validation is primarily implemented
at the serializer level.

Direct ORM operations can bypass validation for
required text fields, future birth dates and invalid
birth and appointment date relationships.

Impact:

Invalid manager information may be introduced through
management commands, scripts or other database write
paths that do not invoke serializer validation.

Existing protection:

Database constraints enforce required non-null fields,
field lengths, club uniqueness and foreign key integrity.

Recommended mitigation:

- Review model-level business validation.
- Introduce database check constraints where appropriate.
- Establish consistent validation across write paths.
- Review administrative and data import operations.

### MGR-007 - Bulk Operation Validation Bypass

Severity: High

Status: Open

Description:

Bulk creation, bulk updates and QuerySet.update()
operations can bypass serializer and model validation.

Testing confirmed that invalid business attributes
can be persisted through bulk operations where no
corresponding database constraint exists.

Impact:

Large volumes of invalid manager data may be introduced
through future import or administrative processes.

Existing protection:

Database uniqueness, foreign key and non-null
constraints remain enforced during bulk operations.

Recommended mitigation:

- Validate records before bulk persistence.
- Introduce dedicated validated import services.
- Use atomic transactions for bulk operations.
- Review additional database constraints.

### MGR-008 - Concurrent Duplicate Manager Appointments

Severity: High

Status: Mitigated

Description:

Concurrent creation or reassignment requests may
attempt to appoint multiple managers to the same club.

Before remediation, conflicting requests could
produce an unhandled HTTP 500 response.

Implemented mitigation:

- Atomic manager creation and update operations.
- Existing database uniqueness constraint on club_id.
- Targeted handling of the club uniqueness violation.
- Controlled HTTP 400 validation responses.

Verification:

Concurrent creation and reassignment tests confirmed
that only one conflicting appointment succeeds.

Remaining limitations:

Direct ORM operations remain responsible for handling
their own database exceptions.

### MGR-009 - Concurrent Manager Lost Updates

Severity: High

Status: Mitigated

Description:

Concurrent updates to different attributes of the
same manager could overwrite previously saved changes.

Testing reproduced lost first-name and nationality
updates during overlapping update requests.

Implemented mitigation:

- Atomic PUT and PATCH operations.
- PostgreSQL row-level locking using select_for_update.
- Manager record retrieval within the transaction.
- Validation against the retrieved locked record.

Verification:

Concurrent updates to different attributes and
concurrent updates combined with club reassignment
preserved both successful changes.

Remaining limitations:

Concurrent updates to the same attribute retain
last-write-wins behaviour.

Direct ORM and bulk updates are not protected by
the Manager API locking implementation.

Concurrent PUT requests require additional verification.

### MGR-010 - Concurrent Appointment Date Validation

Severity: High

Status: Mitigated

Description:

Concurrent changes to date_of_birth and appointed_date
could independently validate against stale manager data.

Before remediation, conflicting date updates could
both receive HTTP 200 responses.

Implemented mitigation:

- Atomic update operations.
- Manager row-level locking before serializer validation.
- Validation against the latest retrieved manager state.

Verification:

Conflicting concurrent date updates now result in
one successful update and one HTTP 400 response.

The resulting manager record preserves valid
birth and appointment date chronology.

Remaining limitations:

Direct ORM and bulk operations may still bypass
serializer date validation.

### MGR-011 - Concurrent Manager Deletion Inconsistency

Severity: Medium

Status: Mitigated

Description:

Simultaneous deletion requests could retrieve the
same manager before the first deletion completed.

Multiple requests could incorrectly report HTTP 204
for the deletion of the same record.

Implemented mitigation:

- Atomic destroy operation.
- Row-level locking for Manager deletion.
- Consistent locking between updates and deletions.

Verification:

Two concurrent deletion requests now produce
HTTP 204 and HTTP 404 responses.

Three concurrent deletion requests produce
one HTTP 204 and two HTTP 404 responses.

Concurrent update, reassignment and deletion tests
also passed.

Remaining limitations:

Concurrent cascading deletion from related applications
has not been fully verified.

### MGR-012 - Destination Club Validation Race

Severity: High

Status: Partially Mitigated

Description:

A destination club may disappear after serializer
validation but before manager creation or reassignment
has completed.

Before remediation, the resulting foreign key
violation could produce an unhandled HTTP 500 response.

Implemented mitigation:

- Destination club revalidation before persistence.
- Atomic creation and update operations.
- Targeted foreign key constraint error handling.
- Controlled HTTP 400 validation responses.
- Transaction rollback on failed operations.

Verification:

Six controlled failure-injection tests passed,
including destination club disappearance, foreign
key violations and unknown integrity errors.

Database snapshots confirmed rollback and preservation
of the original records.

Remaining limitations:

Destination revalidation reduces but does not eliminate
the race window.

Independently committed concurrent club deletions
have not been verified.

Deferred foreign key constraint handling may depend
on the surrounding transaction boundary.

Constraint-name-based exception handling must be
reviewed if database constraints change.

### MGR-013 - Cross-Application Lock Coordination

Severity: High

Status: Open

Description:

Manager update and deletion operations use row-level
locking within the Manager API.

Related Club and League operations do not necessarily
follow a coordinated locking strategy.

Impact:

Concurrent manager appointments, club deletion,
league deletion and related application operations
may introduce inconsistent outcomes, lock contention
or potential deadlocks.

These outcomes require further verification.

Recommended mitigation:

- Establish a consistent cross-application lock order.
- Review parent and child deletion transactions.
- Test independently committed concurrent operations.
- Verify manager appointment and club deletion races.
- Review database deadlock handling.
- Evaluate coordinated service-layer transactions.

A dedicated cross-application integrity hardening
stage has been proposed, subject to scope approval.

### Manager Integrity Review Conclusion

Manager data integrity testing confirmed that database
constraints, atomic transactions, row-level locking
and targeted exception handling provide improved
protection for Manager API operations.

All 90 data integrity tests passed.

The implemented protections do not eliminate every
possible concurrency risk or validation bypass.

Remaining risks are documented for future review,
particularly direct ORM validation, bulk operations,
destination club races and cross-application locking.

---

## Stadium Data Integrity Risks

### STD-001 – Club Cascade Deletion

**Severity:** High

**Status:** Open – Confirmed

**Description:**

The Stadium model maintains a required one-to-one
relationship with Club using CASCADE deletion.

Deleting an unprotected club permanently deletes its
associated stadium record.

**Potential impact:**

- Loss of stadium information.
- Loss of historical capacity and opening-year information.
- Unintended deletion during club administration.
- Loss of stadium identity when a club ceases to exist.

**Testing evidence:**

- API club cascade deletion verified.
- ORM club cascade deletion verified.
- Bulk club cascade deletion verified.
- Unrelated stadiums and leagues remain unchanged.
- Subsequent access to deleted stadiums returns HTTP 404.

**Recommendation:**

Evaluate whether stadium records should be preserved
independently of club records.

Consider PROTECT, nullable relationships, archival,
or soft deletion where appropriate.

**Relevant tests:**

- StadiumClubCascadeTests
- StadiumModelRelationshipTests


### STD-002 – Indirect League Cascade Deletion

**Severity:** High

**Status:** Open – Confirmed

**Description:**

Deleting an unprotected league cascades to its clubs.
Deleting those clubs subsequently deletes their
associated stadium records.

Relationship chain:

League -> Club -> Stadium

**Potential impact:**

- Multiple stadium records may be deleted through
  a single league deletion.
- Historical stadium information may be lost.
- Accidental league deletion may have a significant
  downstream impact.

**Testing evidence:**

- API league cascade deletion verified.
- ORM league cascade deletion verified.
- Multiple associated stadiums are deleted.
- Unrelated leagues, clubs and stadiums are preserved.
- Stadiums reassigned to another league's club survive
  deletion of their previous league.

**Recommendation:**

Introduce an explicit deletion impact assessment
before destructive league operations.

Evaluate archival and relationship protection
strategies across the application.

**Relevant tests:**

- StadiumLeagueCascadeTests
- StadiumReassignmentTests


### STD-003 – Permanent Stadium Deletion

**Severity:** Medium

**Status:** Open – Confirmed

**Description:**

Stadium deletion permanently removes the stadium
record from the database.

The current Stadium model does not provide soft
deletion or archival functionality.

**Potential impact:**

- Historical stadium information cannot be retrieved
  through the existing API after deletion.
- Accidental deletion may require recovery from backups.
- Stadium changes cannot be reconstructed from the
  current record alone.

**Testing evidence:**

- API and ORM stadium deletion verified.
- Bulk stadium deletion verified.
- Club and league records remain unchanged.
- Deleted stadium endpoints return HTTP 404.
- Replacement stadium creation is supported.

**Recommendation:**

Evaluate soft deletion, archival, audit logging,
and restoration requirements before introducing
production data.

**Relevant tests:**

- StadiumDeletionBehaviourTests
- StadiumCrossApplicationTests


### STD-004 – Stadium Assignment History Loss

**Severity:** Medium

**Status:** Open

**Description:**

A stadium may be reassigned from its current club
to another available club.

The reassignment updates the current club relationship
without retaining a dedicated assignment history.

**Potential impact:**

- Previous stadium-club associations are not retained
  by the Stadium model.
- Historical stadium occupancy cannot be reconstructed
  from the current relationship.
- Historical football records may lack accurate
  stadium context.

**Testing evidence:**

- PATCH and PUT reassignment verified.
- Stadium identity and unchanged attributes preserved.
- Previous club reverse relationship removed.
- Destination club reverse relationship established.
- Cross-league filtering updated after reassignment.

**Recommendation:**

Consider a historical stadium assignment model with
effective start and end dates if historical occupancy
becomes a project requirement.

**Relevant tests:**

- StadiumReassignmentTests
- StadiumClubValidationTests


### STD-005 – Protected Parent Deletion API Error

**Severity:** Medium

**Status:** Open – Confirmed

**Description:**

Deleting clubs or leagues associated with protected
knockout competition relationships may raise a Django
ProtectedError.

The current API returns HTTP 500 rather than a
controlled client-facing conflict response.

**Potential impact:**

- Incorrect HTTP error semantics.
- Unclear feedback to API consumers.
- Reduced reliability of administrative workflows.
- Unnecessary server error monitoring alerts.

**Testing evidence:**

- Protected home club ORM deletion rejected.
- Protected away club ORM deletion rejected.
- Protected club API deletion returned HTTP 500.
- Protected league API deletion returned HTTP 500.
- All captured application records remained unchanged.

**Recommendation:**

Handle ProtectedError explicitly in the relevant
club and league deletion endpoints.

Return HTTP 409 Conflict with a structured explanation
of the protected relationships.

Coordinate remediation with the existing Manager
protected deletion risk MGR-005.

**Relevant tests:**

- StadiumCrossApplicationTests


### STD-006 – Shared Stadium Representation

**Severity:** Medium

**Status:** Open – Architectural decision required

**Description:**

The Stadium model uses a one-to-one relationship
with Club.

A stadium record can therefore belong to only one
club at a time.

This does not directly represent situations where
multiple football clubs share the same physical stadium.

**Potential impact:**

- Shared stadiums may require duplicate records.
- Stadium capacity and opening-year information may
  become inconsistent between duplicate records.
- Historical or temporary stadium sharing cannot be
  represented through a single stadium record.

**Testing evidence:**

- One-to-one relationship verified.
- Assignment to an occupied club rejected.
- Reassignment to an available club supported.

**Recommendation:**

Determine whether shared stadium support is required.

If required, evaluate a separate stadium entity
and club-stadium assignment model.

Retain the current relationship until the architectural
decision has been made.

**Relevant tests:**

- StadiumModelRelationshipTests
- StadiumClubValidationTests
- StadiumReassignmentTests


### STD-007 – Duplicate Stadium Information

**Severity:** Medium

**Status:** Open – Business rule decision required

**Description:**

Stadium names are not globally unique.

Different clubs may have stadium records with
identical names.

This may represent legitimate stadium naming,
shared physical stadiums, or accidental duplicates.

**Potential impact:**

- Duplicate physical stadium records.
- Ambiguous stadium identification.
- Inconsistent stadium capacity and location data.
- Difficulties during future automated data importing.

**Testing evidence:**

- Duplicate stadium names across different clubs
  are accepted by the current API.

**Recommendation:**

Define stadium identity and duplicate detection rules.

Consider external identifiers or normalized
location-based matching when automated stadium
importing is introduced.

Do not enforce global stadium name uniqueness without
confirming the intended business rules.

**Relevant tests:**

- StadiumNameValidationTests


### STD-008 – Club and Stadium Information Inconsistency

**Severity:** Medium

**Status:** Open

**Description:**

The Club model stores stadium_name and city attributes.

The Stadium model independently stores name and city
attributes.

The current implementation does not automatically
synchronize these values.

**Potential impact:**

- Club stadium names may differ from Stadium names.
- Club cities may differ from Stadium cities.
- API consumers may receive inconsistent information.
- Future data imports may introduce conflicting values.

Some differences may be legitimate, such as a club
playing in a stadium outside its registered city.

**Testing evidence:**

- Stadium name changes preserve Club attributes.
- Club name changes preserve Stadium records.
- Stadium reassignment preserves other application data.
- Stadium mutations do not automatically update
  associated Club information.

**Recommendation:**

Define the authoritative source for stadium names
and location information.

Determine whether Club.stadium_name should remain
independent, be derived from Stadium, or be removed
in a future migration.

Do not introduce automatic synchronization until
the intended domain rules have been established.

**Relevant tests:**

- StadiumModelRelationshipTests
- StadiumCrossApplicationTests


### Stadium Relationship Testing Summary

The Stadium relationship testing stage verifies:

- Required one-to-one club relationships.
- Forward and reverse relationships.
- Stadium reassignment.
- Permanent stadium deletion.
- Club cascade deletion.
- Indirect league cascade deletion.
- Cross-application data preservation.
- Protected parent deletion behaviour.

Total relationship tests: 70

The current relationship implementation is retained.

Identified risks remain open for future architectural
decisions or remediation.

Database constraint enforcement, validation consistency,
bulk write behaviour, transaction handling and concurrent
operations will be evaluated separately during Stadium
data integrity and concurrency testing.


### STD-009 – Direct ORM Validation Bypass

**Severity:** High

**Status:** Open – Confirmed

**Description:**

The Stadium API applies serializer-level validation
to stadium names, cities, capacity and opening years.

Direct ORM operations do not automatically execute
serializer validation or model full_clean().

Consequently, values rejected by the API may still
be persisted through direct database operations.

**Potential impact:**

- Empty or whitespace-only stadium names and cities.
- Stadium records with zero capacity.
- Invalid or future stadium opening years.
- Inconsistent data between API and non-API operations.
- Invalid records introduced through administrative
  scripts or automated data imports.

**Testing evidence:**

- Serializer rejects empty and whitespace-only text.
- Serializer rejects zero stadium capacity.
- Serializer rejects zero and future opening years.
- Direct ORM operations can persist these values.
- QuerySet.update() can bypass serializer validation.
- Database constraints continue to reject negative
  numeric values and invalid club relationships.

**Recommendation:**

Introduce shared domain-level validation for stadium
creation and modification.

Evaluate appropriate database constraints for minimum
capacity and minimum opening year.

Ensure administrative scripts and future data
importing services use validated write operations.

**Relevant tests:**

- StadiumValidationConsistencyTests
- StadiumDatabaseConstraintTests
- StadiumCapacityValidationTests
- StadiumOpeningYearValidationTests


### STD-010 – Bulk Operation Validation Bypass

**Severity:** High

**Status:** Open – Confirmed

**Description:**

Django bulk_create(), bulk_update() and QuerySet.update()
can bypass serializer validation and model validation.

Although database constraints enforce selected integrity
requirements, they do not enforce every stadium business
validation rule.

**Potential impact:**

- Large volumes of invalid stadium records.
- Empty or whitespace-only required text.
- Zero stadium capacity.
- Invalid or future opening years.
- Inconsistent records during automated data importing.

**Testing evidence:**

- Bulk creation accepts empty and whitespace-only text.
- Bulk creation accepts zero capacity.
- Bulk creation accepts zero and future opening years.
- Bulk updates accept invalid text and zero capacity.
- Bulk updates accept future opening years.
- Duplicate club assignments are rejected.
- Invalid foreign key relationships are rejected.
- Negative capacity and opening years are rejected.
- Failed multi-batch creation operations roll back.

**Recommendation:**

Introduce validated bulk operation services before
implementing automated stadium data importing.

Validate all records before persistence and use
atomic transactions for related bulk operations.

Retain database constraints as the final integrity
enforcement layer.

**Relevant tests:**

- StadiumBulkOperationTests
- StadiumValidationConsistencyTests
- StadiumTransactionTests


### STD-011 – Concurrent Duplicate Stadium Assignment

**Severity:** High

**Status:** Mitigated

**Description:**

Concurrent stadium creation or reassignment requests
may target the same available club.

Multiple requests may pass serializer uniqueness
validation before another request completes its write.

Previously, competing requests could produce an
unhandled database integrity error and HTTP 500.

**Potential impact:**

- Incorrect API error responses.
- Unreliable concurrent stadium creation.
- Failed stadium reassignment requests.
- Unnecessary server error monitoring alerts.

The database uniqueness constraint prevents multiple
stadium records from being assigned to the same club.

**Implemented mitigation:**

- Atomic stadium creation and update transactions.
- Database uniqueness constraint enforcement.
- Constraint-specific IntegrityError handling.
- Controlled HTTP 400 club validation responses.
- Transaction rollback when assignments fail.

**Testing evidence:**

- Concurrent creation targeting different clubs succeeds.
- Concurrent creation targeting the same club produces
  one successful creation and controlled rejection.
- Three competing creation requests produce one
  HTTP 201 and two HTTP 400 responses.
- Deterministic contention after serializer validation
  is handled correctly.
- Concurrent reassignment targeting the same club
  produces one HTTP 200 and one HTTP 400.
- Unrelated records remain unchanged.

**Recommendation:**

Retain database uniqueness enforcement and targeted
integrity error handling.

Include concurrent assignment scenarios in future
integration and regression testing.

**Relevant tests:**

- StadiumConcurrentCreationTests
- StadiumConcurrentUpdateTests
- StadiumDatabaseConstraintTests


### STD-012 – Concurrent Stadium Lost Updates

**Severity:** High

**Status:** Mitigated

**Description:**

Concurrent stadium update requests may retrieve the
same existing record before either request completes.

Without coordinated locking, one request may overwrite
changes made by another request.

Previously identified scenarios included concurrent
updates to independent fields and simultaneous capacity
updates and club reassignment.

**Potential impact:**

- Loss of successfully submitted stadium changes.
- Incorrect stadium capacity information.
- Inconsistent club assignments.
- Unreliable concurrent administrative operations.

**Implemented mitigation:**

- Atomic stadium update transactions.
- Stadium row-level locking using select_for_update().
- Lock acquisition before retrieving the update target.
- Constraint-specific integrity error handling.
- Transaction rollback when updates fail.

**Testing evidence:**

- Concurrent updates to different stadiums succeed.
- Concurrent updates to independent fields on the
  same stadium preserve both changes.
- Concurrent capacity updates and reassignment
  preserve both successful modifications.
- Concurrent valid and invalid updates preserve
  the valid changes.
- Concurrent reassignment conflicts are rejected.

**Remaining limitations:**

Concurrent updates to the same field retain
last-write-wins behaviour.

The current implementation does not provide
optimistic version checking or conflict detection
for competing changes to the same attribute.

Concurrent PUT operations and every possible
transaction interleaving have not been verified.

**Recommendation:**

Retain atomic updates and row-level locking.

Evaluate optimistic concurrency control if explicit
same-field conflict detection becomes a requirement.

**Relevant tests:**

- StadiumConcurrentUpdateTests
- StadiumTransactionTests
- StadiumConcurrentDeletionTests


### STD-013 – Concurrent Deletion Response Inconsistency

**Severity:** Medium

**Status:** Mitigated

**Description:**

Concurrent deletion requests may retrieve the same
stadium before the first deletion completes.

Previously, multiple requests could report HTTP 204
even though only one stadium record was deleted.

**Potential impact:**

- Inconsistent API deletion responses.
- Incorrect feedback to API consumers.
- Unreliable concurrent administrative workflows.
- Potential conflicts between updates and deletions.

**Implemented mitigation:**

- Atomic stadium deletion transactions.
- Stadium row-level locking for destroy operations.
- Shared row-locking strategy for update and deletion.
- Object retrieval within the deletion transaction.

**Testing evidence:**

- Two concurrent deletions of the same stadium now
  return one HTTP 204 and one HTTP 404.
- Three concurrent deletions of the same stadium now
  return one HTTP 204 and two HTTP 404 responses.
- Concurrent deletion of different stadiums succeeds.
- Concurrent update and deletion scenarios pass.
- Concurrent reassignment and deletion scenarios pass.
- Unrelated stadium, club and league records remain
  unchanged.
- Five repeated deletion test runs passed, covering
  40 successful test executions.

**Recommendation:**

Retain atomic deletion and row-level locking.

Continue testing concurrent update, reassignment
and deletion operations.

**Relevant tests:**

- StadiumConcurrentDeletionTests
- StadiumConcurrentUpdateTests
- StadiumDeletionBehaviourTests


### STD-014 – Destination Club Validation Race

**Severity:** High

**Status:** Partially mitigated

**Description:**

A destination club may become unavailable after
serializer validation but before stadium creation
or reassignment completes.

Previously, missing destination relationships and
foreign key integrity failures produced HTTP 500
responses rather than controlled validation errors.

**Potential impact:**

- Failed stadium creation or reassignment.
- Incorrect API error responses.
- Unreliable operations during concurrent club deletion.
- Potential cross-application transaction conflicts.

**Implemented mitigation:**

- Destination club revalidation immediately before saving.
- Fresh retrieval of explicitly supplied club relationships.
- Foreign key constraint-specific IntegrityError handling.
- Controlled HTTP 400 club validation responses.
- Atomic creation and update transactions.
- Rollback of failed stadium operations.
- Propagation of unexpected integrity errors.

**Testing evidence:**

- Destination deletion during creation returns HTTP 400.
- Destination deletion during update returns HTTP 400.
- Foreign key failure during creation returns HTTP 400.
- Foreign key failure during update returns HTTP 400.
- Unexpected integrity errors continue to return HTTP 500.
- Failed operations preserve the captured database state.
- Five repeated destination race test runs passed,
  covering 30 successful test executions.

**Remaining limitations:**

Destination Club rows are not explicitly locked.

A residual race window exists between destination
club revalidation and transaction completion.

The current tests use controlled fault injection
within the stadium request transaction.

Independently committed concurrent club deletions
have not been comprehensively verified.

**Recommendation:**

Evaluate coordinated Club and Stadium row locking
within a consistent cross-application lock order.

Add integration tests involving independently
committed concurrent club deletion and stadium writes.

Coordinate remediation with PLY-011 and MGR-012.

**Relevant tests:**

- StadiumDestinationRaceTests
- StadiumConcurrentCreationTests
- StadiumConcurrentUpdateTests
- StadiumTransactionTests


### STD-015 – Cross-Application Lock Coordination

**Severity:** High

**Status:** Open

**Description:**

Stadium operations use atomic transactions and
row-level locking to protect selected API operations.

However, Stadium, Club, League, Player, Manager,
Competition and Fixture operations do not yet share
a comprehensive transaction and locking strategy.

Individual application protections do not guarantee
safe behaviour across every related application.

**Potential impact:**

- Cross-application race conditions.
- Inconsistent parent and child deletion behaviour.
- Transaction conflicts during stadium reassignment.
- Potential database deadlocks.
- Unexpected integrity errors during concurrent writes.
- Unreliable administrative operations involving
  multiple related football entities.

**Testing evidence:**

- Stadium-specific concurrency tests pass.
- Stadium transaction rollback tests pass.
- Controlled destination race tests pass.
- Cross-application data preservation tests pass.
- Protected parent deletion attempts continue to
  return HTTP 500 while preserving captured records.

These results establish selected application-level
protections but do not establish comprehensive
cross-application concurrency safety.

**Recommendation:**

- Establish a consistent cross-application lock order.
- Review parent and child deletion transactions.
- Test independently committed concurrent operations.
- Review club deletion and stadium reassignment races.
- Evaluate database deadlock handling.
- Evaluate coordinated service-layer transactions.
- Resolve protected parent deletion error handling.

Coordinate this work with PLY-012, MGR-013,
CON-004 and STD-005.

A dedicated cross-application integrity hardening
stage has been proposed, subject to scope approval.

**Relevant tests:**

- StadiumCrossApplicationTests
- StadiumDestinationRaceTests
- StadiumConcurrentCreationTests
- StadiumConcurrentUpdateTests
- StadiumConcurrentDeletionTests
- StadiumTransactionTests


### Stadium Integrity Review Conclusion

Stadium data integrity testing confirmed that database
constraints, atomic transactions, row-level locking,
destination club revalidation and targeted integrity
error handling provide improved protection for
Stadium API operations.

Data integrity test inventory:

| Test category | Tests |
| --- | ---: |
| Database constraint enforcement | 20 |
| Model and serializer validation consistency | 21 |
| Bulk operation integrity | 20 |
| Atomic transactions and rollback | 12 |
| Concurrent creation | 8 |
| Concurrent updates | 8 |
| Concurrent deletion | 8 |
| Destination club race conditions | 6 |
| Total | 103 |

All 103 data integrity tests passed as part of the
372-test Stadium application regression.

The implemented protections do not eliminate every
possible concurrency risk or validation bypass.

Remaining risks include direct ORM validation,
bulk operation validation, destination club races,
cross-application locking and protected parent
deletion error handling.

The existing Stadium model and database schema
are retained.

Future architectural decisions include shared
stadium representation, historical stadium
assignments, duplicate detection, archival and
the authoritative source of stadium information.

These decisions remain documented for future review.
