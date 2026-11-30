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
