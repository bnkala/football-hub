# Backend Authentication and Permissions

## 1. Overview

This document defines the authentication, authorization,
access control and backend security requirements for Football Hub.

The objective is to protect official football data from
unauthorized modifications while maintaining public access
to football information through future web and mobile
applications.

This document supports Milestone 3F.5.

## 2. Scope

The scope includes:

- Authentication and permissions inventory.
- API endpoint access auditing.
- Access control policy definition.
- JWT authentication configuration.
- Reusable permission implementation.
- Authentication testing.
- Authorization testing.
- Unauthorized operation and data integrity testing.
- Full regression and coverage verification.
- Documentation and Git checkpoint.

User registration, password recovery, account management
and personalisation are deferred to Milestone 10.

Production security hardening remains part of the later
backend optimisation and deployment milestones.

## 3. Authentication and Permissions Inventory

### 3.1 Initial configuration

Before authentication implementation, the backend used:

- Django SessionAuthentication.
- Django REST Framework BasicAuthentication.
- AllowAny as the default API permission.
- Django's built-in User model.
- Django administration for administrative access.

### 3.2 Identified security gaps

- Ten football ModelViewSets used AllowAny.
- Forty standard CRUD write actions lacked authorization
  restrictions at the permission level.
- JWT authentication was not configured.
- Permanent authentication tests were not available.
- Comprehensive authorization tests were not available.
- Unauthorized write-operation integrity testing was incomplete.

Knockout round retrieval and progression were already
protected by IsAdminUser.

## 4. API Endpoint Access Audit

### 4.1 Registered football resources

| Resource | Initial permission |
|---|---|
| Leagues | AllowAny |
| Clubs | AllowAny |
| Players | AllowAny |
| Managers | AllowAny |
| Stadiums | AllowAny |
| Fixtures | AllowAny |
| Competitions | AllowAny |
| Seasons | AllowAny |
| Competition entries | AllowAny |
| Competition groups | AllowAny |
| Knockout rounds | IsAdminUser |

Total registered football ViewSets: 11.

### 4.2 Custom API actions

| Action | Method | Initial access |
|---|---|---|
| Season standings | GET | Public |
| Season group standings | GET | Public |
| Knockout progression | POST | Staff only |

### 4.3 Runtime access verification

Runtime read-access verification was performed using:

- Anonymous visitors.
- Authenticated regular users.
- Authenticated staff users.

Results:

- HTTP read-access checks: 36/36 passed.
- Unexpected responses: 0.
- Temporary audit users successfully rolled back.
- Django system checks: no issues.

The runtime audit verified resource list access and
current-user profile access.

Comprehensive detail endpoint, write-operation and JWT
authorization testing remains within later substages.

### 4.4 Existing test compatibility

Introducing JWTAuthentication as the primary authentication
class changed anonymous protected endpoint responses
from HTTP 403 to HTTP 401.

Two existing knockout round retrieval test assertions
were updated accordingly.

Targeted regression results:

- Knockout round retrieval tests: 7/7 passed.
- Knockout progression tests: 5/5 passed.
- Total targeted tests: 12/12 passed.
- Failures: 0.

## 5. Approved Access Control Policy

Approval date: 3 December 2026.

### 5.1 User roles

#### Anonymous visitor

- Browse public football information.
- View fixtures, results and standings.
- View knockout rounds.
- Cannot modify official football records.
- Cannot progress knockout rounds.
- Cannot access authenticated account information.

#### Authenticated regular user

- All public read-access capabilities.
- Access their own authenticated profile.
- Cannot modify official football records.
- Cannot progress knockout rounds.

Personalisation and account management will be introduced
during Milestone 10.

#### Staff user

- All public read-access capabilities.
- Access their own authenticated profile.
- Create, update and delete supported football records.
- Progress eligible knockout rounds.
- Remains subject to business validation and database
  integrity constraints.

#### Superuser

- Administrative access through Django administration.
- User and permission management.
- System-level administrative capabilities.

Football API staff authorization requires the appropriate
staff flag.

### 5.2 Approved access matrix

| Operation | Anonymous | Regular | Staff |
|---|---|---|---|
| Read leagues | Allowed | Allowed | Allowed |
| Read clubs | Allowed | Allowed | Allowed |
| Read players | Allowed | Allowed | Allowed |
| Read managers | Allowed | Allowed | Allowed |
| Read stadiums | Allowed | Allowed | Allowed |
| Read fixtures | Allowed | Allowed | Allowed |
| Read competitions | Allowed | Allowed | Allowed |
| Read seasons | Allowed | Allowed | Allowed |
| Read competition entries | Allowed | Allowed | Allowed |
| Read competition groups | Allowed | Allowed | Allowed |
| Read knockout rounds | Allowed | Allowed | Allowed |
| Read standings | Allowed | Allowed | Allowed |
| Read group standings | Allowed | Allowed | Allowed |
| Create football records | Denied | Denied | Allowed |
| Update football records | Denied | Denied | Allowed |
| Delete football records | Denied | Denied | Allowed |
| Progress knockout rounds | Denied | Denied | Allowed |
| Access own profile | Denied | Allowed | Allowed |

### 5.3 HTTP method policy

| Method | Anonymous | Regular | Staff |
|---|---|---|---|
| GET | Allowed | Allowed | Allowed |
| HEAD | Allowed | Allowed | Allowed |
| OPTIONS | Allowed | Allowed | Allowed |
| POST | 401 | 403 | Allowed |
| PUT | 401 | 403 | Allowed |
| PATCH | 401 | 403 | Allowed |
| DELETE | 401 | 403 | Allowed |

This matrix applies to supported football resource
operations.

Authentication endpoints have separate access rules.
Unsupported operations remain unavailable.

Authorized operations remain subject to business
validation, database constraints and resource existence.

### 5.4 Knockout round policy

Approved Option A:

- Public knockout round list access.
- Public knockout round detail access.
- Staff-only knockout progression.
- No unrestricted knockout modification endpoints.
- Existing knockout progression business rules retained.

Existing staff-only retrieval tests must be updated
during permission implementation to reflect this
approved policy change.

### 5.5 Authentication endpoint policy

| Endpoint | Access requirement |
|---|---|
| POST /api/auth/token/ | Valid credentials |
| POST /api/auth/token/refresh/ | Valid refresh token |
| POST /api/auth/token/verify/ | Token submitted for verification |
| POST /api/auth/token/blacklist/ | Valid refresh token |
| GET /api/auth/me/ | Authenticated user |

### 5.6 Implemented permission architecture

- IsStaffOrReadOnly for public football resources.
- IsAdminUser for staff-only knockout progression.
- IsAuthenticated for current-user profile access.
- Explicit public permissions for authentication
  endpoints where required.

The implemented global default is IsAuthenticated.

Public football resources explicitly declare
their public-read and staff-write permission policy.

Future sensitive endpoints must define appropriate
role-based and object-level permissions.

## 6. Authentication Configuration

Status: Completed.

### 6.1 Authentication dependencies

- djangorestframework-simplejwt==5.5.1
- PyJWT==2.15.1

### 6.2 Authentication mechanisms

- JWTAuthentication as the primary authentication class.
- SessionAuthentication retained.
- BasicAuthentication removed.
- Django's built-in User model retained.

### 6.3 JWT configuration

| Setting | Value |
|---|---|
| Access token lifetime | 15 minutes |
| Refresh token lifetime | 7 days |
| Refresh token rotation | Enabled |
| Blacklist after rotation | Enabled |
| Update last login | Disabled |
| Signing algorithm | HS256 |
| Authorization header type | Bearer |
| User identifier field | id |
| User identifier claim | user_id |

### 6.4 Secret management

- DJANGO_SECRET_KEY supplied through environment variables.
- JWT_SIGNING_KEY supplied through environment variables.
- Independent Django and JWT signing secrets.
- Local .env file excluded from Git.
- Placeholder configuration documented in .env.example.
- Local .env file permissions restricted to its owner.

Historical secrets in Git history remain an outstanding
security remediation item.

### 6.5 Authentication endpoints

Five authentication endpoints have been registered:

- Token obtain.
- Token refresh.
- Token verification.
- Token blacklisting.
- Current-user profile.

All endpoint URL registrations were verified.

### 6.6 Database configuration

- Simple JWT token blacklist application enabled.
- Twelve token blacklist migrations applied.
- Outstanding token table created.
- Blacklisted token table created.
- No pending database migrations.

## 7. Permission Implementation

Status: Completed.

### 7.1 Reusable permission class

Implemented IsStaffOrReadOnly in config/permissions.py.

The permission class allows public GET, HEAD and OPTIONS
requests while restricting supported write operations
to authenticated staff users.

Permission class verification: 21/21 checks passed.

### 7.2 Football resource protection

The reusable permission class has been applied to all
ten football ModelViewSets and the knockout round
ReadOnlyModelViewSet.

All 40 previously unrestricted standard write actions
are now configured to require staff authorization.

Public football resource retrieval remains available.

### 7.3 Knockout round permissions

Knockout round list and detail retrieval are publicly
accessible.

Knockout progression explicitly requires IsAdminUser.

Existing progression validation, scheduling and
database integrity behaviour has been preserved.

### 7.4 Global permission configuration

The default REST framework permission has been changed
from AllowAny to IsAuthenticated.

Football resources explicitly declare their public
read and staff-only write policy.

Authentication endpoints retain their intended access
requirements.

The API discovery root remains authenticated-only,
pending a separate policy decision.

Effective permission configuration verification:
20/20 checks passed.

### 7.5 Existing test migration

Implemented shared authentication helpers in
config/test_helpers.py:

- create_staff_user
- staff_api_client

Existing business functionality tests requiring write
access were migrated to staff-authenticated clients.

Public read tests and explicit authorization scenarios
were preserved.

Concurrent API tests use independent clients with a
shared staff identity established before worker
execution.

| Application | Tests passed |
|---|---:|
| Leagues | 22/22 |
| Clubs | 29/29 |
| Players | 279/279 |
| Managers | 347/347 |
| Stadiums | 373/373 |
| Fixtures | 467/467 |
| Competitions | 446/446 |
| Total | 1963/1963 |

### 7.6 Code cleanup

- Removed 17 unused APIClient imports.
- Reformatted 12 staff client assignments.
- Verified AST equivalence for formatting changes.
- Organized permission imports across seven applications.
- Preserved existing public-access test clients.
- Completed Python compilation and repository checks.

### 7.7 Implementation verification

The combined application regression suite passed before
and after code cleanup.

| Verification | Result |
|---|---|
| Pre-cleanup regression | 1963/1963 passed |
| Pre-cleanup execution time | 34.690 seconds |
| Post-cleanup regression | 1963/1963 passed |
| Post-cleanup execution time | 32.734 seconds |
| Test failures | 0 |
| Django system issues | 0 |
| Broken dependencies | 0 |
| Pending migrations | 0 |
| Git whitespace validation | Passed |
| Environment secret file protection | Confirmed |

The original application test-count baseline has been
restored following permission implementation.

Permanent JWT authentication tests, comprehensive
authorization tests, unauthorized operation integrity
tests and updated coverage measurements remain within
their respective subsequent substages.

Previously documented protected deletion HTTP 500
defects remain outstanding.

## 8. Authentication Testing

**Status: Completed**

**Completion date: 3 December 2026**

Permanent automated authentication tests have been
implemented in:

`config/tests/test_authentication.py`

The test suite uses Django REST Framework APITestCase,
temporary database users and real JWT bearer credentials.

### 8.1 Permanent Authentication Test Inventory

| Test class | Tests | Result |
|---|---:|---|
| TokenAcquisitionTests | 12 | Passed |
| AccessTokenAuthenticationTests | 16 | Passed |
| TokenVerificationTests | 8 | Passed |
| RefreshTokenTests | 12 | Passed |
| TokenBlacklistingTests | 9 | Passed |
| CurrentUserProfileTests | 8 | Passed |
| SessionAuthenticationTests | 6 | Passed |
| SensitiveInformationExposureTests | 6 | Passed |
| Total | 77 | Passed |

### 8.2 Token Acquisition and Credential Validation

Verified:

- Successful token acquisition for regular and staff users.
- Correct user identity in access and refresh tokens.
- Invalid password and unknown username rejection.
- Inactive account rejection.
- Missing and empty credential validation.
- Outstanding refresh token persistence.
- Failed login attempts do not create token records.

### 8.3 Access Token Security

Verified:

- Valid JWT bearer authentication.
- Missing, malformed and expired token rejection.
- Tampered signature rejection.
- Unsupported authorization scheme rejection.
- Invalid bearer header rejection.
- Refresh tokens cannot authenticate as access tokens.
- Tokens belonging to deleted or inactive users are rejected.
- Access token lifetime of 15 minutes.
- Refresh token lifetime of seven days.
- Unique token identifiers.

### 8.4 Token Verification

Verified:

- Valid access and refresh token verification.
- Malformed, expired and tampered token rejection.
- Missing and empty token validation.
- Verification does not create token records.

### 8.5 Refresh Token Rotation and Blacklisting

Verified:

- Successful refresh token rotation.
- New access and refresh token issuance.
- Original refresh token blacklisting.
- Rotated refresh token persistence.
- Sequential reuse of blacklisted refresh tokens is rejected.
- Explicit refresh token revocation.
- Revocation of one refresh token preserves unrelated tokens.

The installed SimpleJWT implementation returns HTTP 400
when a blacklisted refresh token is submitted to the
verification endpoint.

This behaviour was confirmed through inspection of
TokenVerifySerializer and permanent automated testing.

Blacklisted refresh token reuse through the refresh
endpoint returns HTTP 401.

Existing access tokens remain usable until expiry,
provided the associated account remains eligible for
authentication.

### 8.6 Current-User Profile

Verified:

- Anonymous profile access returns HTTP 401.
- Regular and staff users receive their own profiles.
- Query parameters cannot select another user's profile.
- Profile responses reflect current account information.
- Profile responses reflect current staff status.
- Unsupported profile write operations return HTTP 405.
- Rejected profile modification attempts preserve account data.

### 8.7 Session Authentication Compatibility

Verified:

- Regular and staff users can authenticate through sessions.
- Session logout removes session-based profile access.
- Session authentication does not issue JWT tokens.
- Valid JWT credentials take precedence over sessions.
- Invalid JWT credentials do not fall back to valid sessions.

### 8.8 Sensitive Information Exposure

Verified:

- Profile responses exclude password hashes.
- Sensitive account fields are excluded from profiles.
- JWT payloads exclude unnecessary personal account claims.
- Token acquisition returns only the access and refresh pair.
- Profile responses do not expose authentication tokens.

### 8.9 Authentication Test Execution Results

| Verification | Result |
|---|---|
| Initial authentication smoke checks | 20/20 passed |
| Token acquisition tests | 12/12 passed |
| Access token authentication tests | 16/16 passed |
| Token verification tests | 8/8 passed |
| Refresh token tests | 12/12 passed |
| Token blacklisting tests | 9/9 passed |
| Current-user profile tests | 8/8 passed |
| Session authentication tests | 6/6 passed |
| Sensitive information exposure tests | 6/6 passed |
| Complete authentication suite | 77/77 passed |
| Authentication execution time | 13.369 seconds |
| Combined backend regression | 2040/2040 passed |
| Combined execution time | 116.620 seconds |
| Failed tests | 0 |
| Residual authentication test users | 0 |
| Residual outstanding tokens | 0 |
| Residual blacklisted tokens | 0 |
| Django system issues | 0 |
| Broken dependencies | 0 |
| Pending migrations | 0 |

### 8.10 Authentication Testing Limitations

The completed tests establish the expected authentication
behaviour within the current development environment.

The following remain outside the verified scope:

- Concurrent refresh token reuse protection.
- Comprehensive CSRF enforcement testing.
- Login and token endpoint rate limiting.
- Refresh requests associated with deleted or deactivated
  accounts.
- Production security configuration.
- Account registration and password recovery.
- Unauthorized football operation integrity testing.
- Final combined code coverage verification.

Previously documented protected deletion defects and
historical credential exposure remain open.

### 8.11 Token Lifetime Test Stability

During the combined authentication and authorization
regression, the access token lifetime test reported
899 seconds instead of the expected 900 seconds.

The initial combined execution completed with
2109 passing tests and one failing test.

Inspection of the installed SimpleJWT implementation
confirmed that access token issuance and expiration
timestamps can originate from separate clock readings.

Crossing a one-second boundary during token generation
can therefore shorten the observed token lifetime.

The authentication test was updated to use a controlled
clock during access token generation.

Explicit configuration assertions were also added for
the access and refresh token lifetimes.

The exact lifetime assertions remain unchanged:

- Access token: 900 seconds.
- Refresh token: 604800 seconds.

Production JWT configuration and token generation
behaviour were not modified.

| Verification | Result |
|---|---|
| Original independent lifetime test executions | 5/5 passed |
| Corrected lifetime tests | 2/2 passed |
| Repeated deterministic executions | 5/5 passed |
| Complete authentication suite | 77/77 passed |
| Combined security suite | 147/147 passed |
| Complete backend regression | 2110/2110 passed |

The timing-sensitive test failure is resolved.
The underlying SimpleJWT timestamp behaviour remains
unchanged.

## 9. Authorization Testing

**Status: Completed**

**Completion date: 3 December 2026**

Permanent authorization tests have been implemented in:

`config/tests/test_permissions.py`

The tests use isolated database fixtures, Django REST
Framework APITestCase and real JWT bearer credentials
for authenticated endpoint verification.

### 9.1 Authorization Test Inventory

| Category | Tests | Result |
|---|---:|---|
| Reusable permission class | 9 | Passed |
| Authorization fixtures | 6 | Passed |
| Public read access | 12 | Passed |
| Anonymous write rejection | 4 | Passed |
| Regular-user write rejection | 4 | Passed |
| Staff write authorization | 4 | Passed |
| Custom endpoint authorization | 11 | Passed |
| Role changes and privilege enforcement | 10 | Passed |
| Authentication and authorization integration | 10 | Passed |
| Total | 70 | Passed |

### 9.2 Reusable Permission Class Verification

The IsStaffOrReadOnly permission class was verified
against anonymous, regular and staff identities.

Verified:

- GET, HEAD and OPTIONS are permitted.
- Anonymous write operations are denied.
- Regular-user write operations are denied.
- Authenticated staff write operations are permitted.
- Missing user identities cannot perform writes.
- Unauthenticated identities cannot gain access through
  a staff flag.
- The configured permission denial message is returned.

### 9.3 Public Football Resource Access

All 11 registered football resources were verified
using anonymous, regular and staff identities.

| Operation | Anonymous | Regular user | Staff |
|---|---|---|---|
| List | 200 | 200 | 200 |
| Retrieve | 200 | 200 | 200 |
| HEAD | 200 | 200 | 200 |
| OPTIONS | 200 | 200 | 200 |

List and detail responses were checked against the
expected football records.

Public knockout round retrieval was also verified.

### 9.4 Football Resource Write Authorization

All ten writable football resources were verified
against the approved access control policy.

| Operation | Anonymous | Regular user | Staff |
|---|---|---|---|
| POST | 401 | 403 | 201 |
| PUT | 401 | 403 | 200 |
| PATCH | 401 | 403 | 200 |
| DELETE | 401 | 403 | 204 |

Staff operations used valid payloads and disposable
test records.

Successful writes were verified against persisted
database values and record counts.

Anonymous and regular-user rejection tests verified
that permission enforcement occurs before payload
validation.

Comprehensive unauthorized operation integrity testing
using valid mutation payloads remains scheduled for
substage 3F.5.8.

### 9.5 Standard Endpoint Verification

| Scenario | Verified requests |
|---|---:|
| Public GET requests | 66 |
| HEAD requests | 66 |
| OPTIONS requests | 66 |
| Anonymous write rejection | 40 |
| Regular-user write rejection | 40 |
| Staff CRUD operations | 40 |
| Total | 318 |

These scenarios are covered by test methods and
parameterized subtests. They are not 318 additional
automated test methods.

### 9.6 Custom Endpoint Authorization

| Endpoint | Anonymous | Regular user | Staff |
|---|---|---|---|
| Season standings | 200 | 200 | 200 |
| Group standings | 200 | 200 | 200 |
| Eligible knockout progression | 401 | 403 | 201 |

Additional verification established that:

- Unauthorized progression creates no knockout ties
  or fixtures.
- Authorized progression persists the expected tie.
- Incomplete rounds cannot be progressed.
- Duplicate progression attempts are rejected.
- Existing knockout retrieval and progression tests
  remain operational.

The existing anonymous progression test now requires
HTTP 401 rather than accepting either 401 or 403.

### 9.7 Role Changes and Privilege Enforcement

Authorization was verified against current database
account permissions using existing JWT access tokens.

Verified:

- Staff demotion immediately removes write access.
- Demoted staff retain public read access.
- Regular-user promotion grants staff write access.
- Subsequent demotion removes previously granted access.
- Deactivated staff accounts cannot perform writes.
- Deleted staff accounts cannot perform writes.
- Regular users cannot assign their own staff privileges
  through the current-user endpoint.
- Demoted staff cannot progress knockout rounds.
- Promoted users can progress eligible knockout rounds.
- A superuser flag without staff status does not grant
  football resource write access.

Role changes were simulated through isolated database
updates because account management functionality is
scheduled for Milestone 10.

### 9.8 Authentication and Authorization Integration

Verified:

- Invalid JWT credentials are rejected on public routes.
- Expired JWT credentials are rejected on public routes.
- Refresh tokens cannot authorize write operations.
- Regular JWT credentials take precedence over staff
  sessions.
- Staff JWT credentials take precedence over regular
  sessions.
- Invalid JWT credentials cannot fall back to a staff
  session.
- Regular sessions cannot perform protected writes.
- Staff sessions can perform authorized writes.
- Refreshed staff access tokens retain authorized access.
- Existing access tokens remain usable after refresh
  token blacklisting, subject to expiry and current
  account permissions.

Session authorization verification does not establish
comprehensive CSRF enforcement.

### 9.9 Authorization Execution Results

| Verification | Result |
|---|---|
| Permanent authorization tests | 70/70 passed |
| Permanent authentication tests | 77/77 passed |
| Combined security suite | 147/147 passed |
| Combined security execution time | 45.831 seconds |
| Complete backend regression | 2110/2110 passed |
| Default Django test discovery | Passed |
| Complete regression execution time | 62.522 seconds |
| Residual security test users | 0 |
| Residual outstanding tokens | 0 |
| Residual blacklisted tokens | 0 |
| Django system issues | 0 |
| Broken dependencies | 0 |
| Pending migrations | 0 |

### 9.10 Authorization Testing Limitations

The approved football resource access policy has been
verified through permanent automated tests.

The following remain outstanding:

- Comprehensive unauthorized operation integrity
  verification.
- API discovery root access policy decision.
- Login and token endpoint rate limiting.
- Comprehensive CSRF enforcement testing.
- Concurrent refresh token reuse protection.
- Consolidation of duplicated progression test helpers.
- Final combined code coverage verification.

Previously documented protected deletion defects,
historical credential exposure and deferred
cross-application integrity risks remain open.


## 10. Unauthorized Operations and Data Integrity Testing

Status: Completed.

**Verification date: 3 December 2026**

Unauthorized operation integrity testing verifies that
rejected API requests do not modify persisted football
records or introduce unintended relationship changes.

### 10.1 Test implementation

Permanent test module:

- config/tests/test_unauthorized_operations.py

Shared test utilities:

- config/tests/authorization_helpers.py

Reusable test components:

- ResourceMutationMixin
- KnockoutProgressionMixin
- DatabaseSnapshotMixin
- UnauthorizedOperationTestBase

Existing resource mutation and knockout progression
helpers were extracted into reusable mixins.

Duplicated progression preparation and rejection
helpers were removed from the authorization test module.

Existing authorization test behaviour was preserved.

### 10.2 Database snapshot verification

Database snapshots capture persisted records across
all 12 football models:

- League
- Club
- Player
- Manager
- Stadium
- Match
- Competition
- Season
- CompetitionEntry
- CompetitionGroup
- KnockoutRound
- KnockoutTie

Snapshots include all concrete model fields, primary
keys, foreign key identifiers and persisted values.

Records are retrieved in primary key order using
fresh database queries.

The database state is captured after test preparation
and compared immediately after the rejected request.

Six permanent snapshot tests verify:

- Complete football model inventory.
- Snapshot stability without mutations.
- Detection of record creation.
- Detection of field modification.
- Detection of record deletion.
- Detection of relationship changes.

### 10.3 Permanent integrity test inventory

| Test category | Tests | Result |
|---|---:|---|
| Database snapshot verification | 6 | Passed |
| Unauthorized creation | 2 | Passed |
| Unauthorized full update | 2 | Passed |
| Unauthorized partial update | 2 | Passed |
| Unauthorized deletion | 2 | Passed |
| Related record preservation | 6 | Passed |
| Knockout progression integrity | 4 | Passed |
| Invalid credential integrity | 6 | Passed |
| Total | 30 | 30/30 passed |

### 10.4 Standard unauthorized mutation testing

All ten writable football resources were tested
using anonymous and authenticated regular users.

| HTTP method | Anonymous | Regular user | Total |
|---|---:|---:|---:|
| POST | 10 | 10 | 20 |
| PUT | 10 | 10 | 20 |
| PATCH | 10 | 10 | 20 |
| DELETE | 10 | 10 | 20 |
| Total | 40 | 40 | 80 |

Anonymous requests returned HTTP 401.

Authenticated regular-user requests returned HTTP 403.

Valid creation and update payloads were reused from
the existing staff CRUD authorization tests.

Disposable records were used for standard update
and deletion scenarios.

All 80 scenarios preserved the complete persisted
football database state.

### 10.5 Related record and relationship preservation

Additional tests targeted existing interconnected
football records.

| Scenario category | Scenarios | Result |
|---|---:|---|
| Dependency-heavy deletion | 12 | Passed |
| Foreign key reassignment | 12 | Passed |
| Nullable relationship clearing | 2 | Passed |
| Total | 26 | 26/26 passed |

The tests verified that unauthorized requests did not
delete dependent records, modify foreign key assignments
or clear the tested nullable fixture relationship.

The model inventory contains 19 foreign key relationships:

- CASCADE: 12.
- PROTECT: 5.
- SET_NULL: 2.

The targeted scenarios do not independently exercise
every foreign key relationship.

### 10.6 Unauthorized knockout progression

Both eligible and incomplete knockout rounds were
tested against unauthorized progression requests.

| Scenario | Expected response | Result |
|---|---|---|
| Anonymous eligible progression | 401 | Passed |
| Regular-user eligible progression | 403 | Passed |
| Anonymous incomplete progression | 401 | Passed |
| Regular-user incomplete progression | 403 | Passed |

All four scenarios preserved existing knockout rounds,
ties, winners and fixtures.

No new knockout ties or fixtures were generated.

### 10.7 Invalid credential operation integrity

Six invalid credential conditions were tested:

- Malformed JWT.
- Expired staff access token.
- Invalid token signature.
- Refresh token used as an access token.
- Access token belonging to an inactive staff user.
- Access token belonging to a deleted staff user.

Each condition was tested against:

- League creation.
- League full update.
- League partial update.
- League deletion.
- Eligible knockout progression.

All 30 scenarios returned HTTP 401 and preserved
the complete persisted football database state.

### 10.8 Unauthorized operation scenario summary

| Scenario category | Executed | Passed |
|---|---:|---:|
| Standard CRUD mutations | 80 | 80 |
| Dependency-heavy deletion | 12 | 12 |
| Relationship reassignment | 12 | 12 |
| Nullable relationship clearing | 2 | 2 |
| Knockout progression | 4 | 4 |
| Invalid credential operations | 30 | 30 |
| Total | 140 | 140 |

The 140 operation scenarios are implemented within
24 permanent operation test methods.

Six additional snapshot verification tests bring
the complete integrity test inventory to 30 methods.

### 10.9 Existing integrity regression

Existing application tests were dynamically selected
using integrity-related test class and method names.

The selection included database constraints, uniqueness,
transactions, rollback, concurrency, validation,
relationships and bulk operations.

| Metric | Result |
|---|---|
| Existing application test inventory | 1963 |
| Selected integrity regression tests | 1031 |
| Passed | 1031 |
| Reported unsuccessful tests | 0 |
| Execution time | 18.354 seconds |

Name-based selection is not an exhaustive classification
of test behaviour.

The complete backend regression was subsequently
executed to verify all application tests.

### 10.10 Integrity testing execution results

| Metric | Result |
|---|---|
| Snapshot verification tests | 6/6 passed |
| Permanent integrity tests | 30/30 passed |
| Unauthorized operation scenarios | 140/140 passed |
| Integrity suite execution time | 5.868 seconds |
| Combined security tests | 177/177 passed |
| Existing targeted integrity regression | 1031/1031 passed |
| Complete backend regression | 2140/2140 passed |
| Complete regression execution time | 58.556 seconds |
| Django system issues | 0 |
| Broken dependencies | 0 |
| Pending migrations | 0 |

### 10.11 Development database isolation

All permanent security and integrity tests were
executed using Django's isolated test database.

Post-regression development database verification:

| Record category | Count |
|---|---:|
| Authorization test users | 0 |
| Outstanding JWT tokens | 0 |
| Blacklisted JWT tokens | 0 |

The test database was destroyed following successful
regression execution.

### 10.12 Integrity testing limitations

The completed tests establish persisted football data
preservation for the 140 planned operation scenarios.

The following limitations remain:

- Snapshots cover football records rather than all
  authentication tables, sequence counters or external
  side effects.
- Transient database mutations are not independently
  monitored.
- Invalid credential operation tests use representative
  league endpoints and knockout progression.
- Relationship reassignment payloads are not all
  independently verified through staff-side validation.
- Concurrent refresh token reuse remains unverified.
- Comprehensive CSRF enforcement remains unverified.
- Protected club and league deletion HTTP 500 defects
  remain open.
- Direct ORM and bulk operation validation limitations
  remain documented.
- Cross-application integrity hardening remains deferred.
- Historical credential exposure remains unresolved.

No production code changes or database migrations
were required during substage 3F.5.8.

All planned unauthorized operation and data integrity
testing tasks have been completed.

## 11. Regression and Coverage Verification

Status: Final regression and coverage verification completed.

### 11.1 Previous core testing baseline

| Metric | Baseline |
|---|---|
| Automated tests passed | 1963 |
| Combined coverage | 99.31% |
| Statement coverage | 99.10% |
| Branch coverage | 100% |

These results represent the baseline before authentication
and permission implementation.

### 11.2 Authentication-stage verification

| Metric | Result |
|---|---|
| Authentication smoke checks | 20/20 passed |
| Initial runtime read-access audit | 36/36 passed |
| Permission class checks | 21/21 passed |
| Permission configuration checks | 20/20 passed |
| Applications individually verified | 7/7 |
| Combined pre-cleanup regression | 1963/1963 passed |
| Combined post-cleanup regression | 1963/1963 passed |
| Final regression execution time | 32.734 seconds |
| Test failures | 0 |
| Django system issues | 0 |
| Broken dependencies | 0 |
| Pending migrations | 0 |

The existing 1963-test application regression baseline
has been successfully restored following authentication
configuration and permission implementation.

These results establish the implementation verification
checkpoint for substage 3F.5.5.

The previous coverage figures remain historical
baseline measurements and have not yet been reverified.

Permanent authentication, authorization and unauthorized
operation tests will be added before the final regression
and coverage verification in substage 3F.5.9.


### 11.3 Authentication Regression Checkpoint

**Verification date: 3 December 2026**

| Metric | Result |
|---|---|
| Original application regression tests | 1963 |
| New permanent authentication tests | 77 |
| Combined automated tests | 2040 |
| Passed | 2040 |
| Failed | 0 |
| Test success rate | 100% |
| Authentication execution time | 13.369 seconds |
| Combined regression execution time | 116.620 seconds |
| Database isolation | Passed |
| Django system checks | Passed |
| Dependency integrity | Passed |
| Pending migrations | None |

The original application regression suite remains
operational following authentication and permission
implementation.

The existing protected club and league deletion HTTP 500
diagnostics remain known defects.

The previous coverage baseline remains historical:

- Combined coverage: 99.31%.
- Statement coverage: 99.10%.
- Branch coverage: 100%.

Updated coverage measurements, including the config
authentication and permission modules, will be established
during 3F.5.9.


### 11.4 Authorization Regression Checkpoint

**Verification date: 3 December 2026**

| Metric | Result |
|---|---|
| Original application regression tests | 1963 |
| Permanent authentication tests | 77 |
| Permanent authorization tests | 70 |
| Combined security tests | 147 |
| Combined automated tests | 2110 |
| Passed | 2110 |
| Failed | 0 |
| Test success rate | 100% |
| Complete regression execution time | 62.522 seconds |
| Default Django test discovery | Passed |
| Database isolation | Passed |
| Django system checks | Passed |
| Dependency integrity | Passed |
| Pending migrations | None |

The initial combined regression identified one
timing-sensitive access token lifetime assertion.

Following the deterministic test correction, the
complete backend regression passed using default
Django test discovery.

The corrected regression included all seven football
applications and the permanent security test modules.

The original protected deletion HTTP 500 diagnostics
remain known defects and were observed during the
successful regression.

This checkpoint does not replace the final regression
and coverage verification scheduled for 3F.5.9.

The historical coverage baseline remains unchanged
until new coverage measurements are established.

### 11.5 Unauthorized Operation Regression Checkpoint

**Verification date: 3 December 2026**

| Metric | Result |
|---|---|
| Original application regression tests | 1963 |
| Permanent authentication tests | 77 |
| Permanent authorization tests | 70 |
| Permanent unauthorized operation and integrity tests | 30 |
| Combined security tests | 177 |
| Combined automated tests | 2140 |
| Passed | 2140 |
| Failed | 0 |
| Test success rate | 100% |
| Unauthorized operation scenarios | 140/140 passed |
| Targeted existing integrity regression | 1031/1031 passed |
| Complete regression execution time | 58.556 seconds |
| Default Django test discovery | Passed |
| Development database isolation | Passed |
| Test database cleanup | Passed |
| Django system checks | Passed |
| Dependency integrity | Passed |
| Python compilation | Passed |
| Git whitespace verification | Passed |
| Environment file protection | Passed |
| Pending migrations | None |

The complete backend regression was executed using:

    python manage.py test --verbosity=1

All 2140 tests passed successfully.

This establishes the verified functional regression
baseline following unauthorized operation and data
integrity testing.

The existing protected club and league deletion
HTTP 500 diagnostics remain known defects.

The historical coverage measurements remain unchanged
until updated coverage verification is performed.

Expanded coverage verification and the final combined
regression checkpoint remain scheduled for 3F.5.9.

### 11.6 Final Regression and Coverage Checkpoint

**Verification date: 3 December 2026**

Substage: 3F.5.9 - Full regression and coverage verification.

#### 11.6.1 Final regression results

| Metric | Result |
|---|---|
| Original application regression tests | 1963 |
| Permanent authentication tests | 77 |
| Permanent authorization tests | 70 |
| Permanent unauthorized operation integrity tests | 30 |
| Total permanent security tests | 177 |
| Total automated tests | 2140 |
| Passed | 2140 |
| Failed | 0 |
| Test success rate | 100% |
| Initial expanded coverage regression | 68.642 seconds |
| Final coverage regression | 69.195 seconds |
| Targeted security regression | 177/177 passed |
| Targeted security regression duration | 28.390 seconds |
| Unauthorized operation scenarios | 140/140 passed |
| Targeted existing integrity regression | 1031/1031 passed |
| Final regression exit status | 0 |

The final regression was executed using default Django
test discovery and Coverage.py:

    python -m coverage erase
    python -m coverage run manage.py test --verbosity=1
    python -m coverage report -m

The isolated test database was created and destroyed
successfully.

#### 11.6.2 Expanded coverage configuration

The centralized .coveragerc configuration now measures
eight production packages:

- clubs
- competitions
- fixtures
- leagues
- managers
- players
- stadiums
- config

Branch measurement remains enabled.

The run and reporting exclusions cover migrations,
test modules, test directories, administration and
application configuration modules, and the project
ASGI and WSGI entry points.

The unfinished club importer remains included in
the official coverage scope.

Coverage.py 7.17.5 is maintained in the tracked
requirements-dev.txt dependency configuration.

#### 11.6.3 Final coverage results

| Metric | Total | Covered | Missing | Coverage |
|---|---:|---:|---:|---:|
| Statements | 1192 | 1182 | 10 | 99.16% |
| Branches | 342 | 342 | 0 | 100.00% |
| Combined | 1534 | 1524 | 10 | 99.35% |

Measured production packages: 8.

Measured production files: 40.

Partially covered branches: 0.

All measured files except the deferred club importer
achieved 100% combined coverage.

#### 11.6.4 Coverage by application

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

#### 11.6.5 Authentication and permission coverage

| Production module | Statements | Branches | Coverage |
|---|---:|---:|---:|
| config/authentication_urls.py | 5 | 0 | 100.00% |
| config/authentication_views.py | 8 | 0 | 100.00% |
| config/permissions.py | 7 | 2 | 100.00% |
| config/settings.py | 24 | 0 | 100.00% |
| config/urls.py | 23 | 0 | 100.00% |
| Total | 67 | 2 | 100.00% |

Both measured branches of IsStaffOrReadOnly were
executed successfully.

The permanent security test suite provides additional
behavioural verification beyond statement and branch
execution.

Complete measured code coverage does not establish
complete security coverage or production readiness.

#### 11.6.6 Historical coverage comparison

| Scope | Statements | Branches | Statement coverage | Branch coverage | Combined |
|---|---:|---:|---:|---:|---:|
| Documented 3F.4 baseline | 1108 | 340 | 99.10% | 100.00% | 99.31% |
| Current seven applications | 1125 | 340 | 99.11% | 100.00% | 99.32% |
| Configuration and security | 67 | 2 | 100.00% | 100.00% | 100.00% |
| Complete expanded scope | 1192 | 342 | 99.16% | 100.00% | 99.35% |

The documented historical 3F.4 measurement remains
preserved as a previous milestone checkpoint.

An archived pre-expansion coverage database reported
80.27% combined coverage when evaluated against the
current source files.

This archived measurement did not reproduce the
documented historical baseline. The reason for the
discrepancy has not been established.

The archived measurement is retained as unverified
historical evidence and must not replace the documented
3F.4 baseline.

The current expanded coverage measurement was
independently reproduced successfully.

#### 11.6.7 Coverage gap remediation

The only uncovered production module is:

    clubs/management/commands/import_clubs.py

Missing executable statements: 10.

Missing source lines:

    1, 3, 4, 6, 7, 14, 22, 23, 24, 26

The management command remains an unfinished scaffold
for automatic club importing.

Implementation and testing are deferred to Milestone 4.

No additional coverage exclusions were introduced to
remove this outstanding gap.

All remaining measured production statements and
branches were covered.

No additional numerical coverage remediation was
required within the current milestone scope.

#### 11.6.8 Coverage verification evidence

| Verification activity | Result |
|---|---|
| Expanded coverage configuration | 10/10 passed |
| Statement coverage verification | 7/7 passed |
| Branch coverage verification | 10/10 passed |
| Coverage gap remediation assessment | 13/13 passed |
| Final coverage reproducibility | 12/12 passed |
| Final coverage acceptance | 14/14 passed |
| Coverage artifact verification | 6/6 passed |
| JSON and XML consistency | 7/7 passed |
| Archive integrity verification | 5/5 passed |
| Total automated verification checks | 84/84 passed |

These verification checks are separate from the 2140
permanent Django automated tests.

The final measurement reproduced the initial expanded
coverage totals, measured file inventory, per-file
coverage summaries and missing statement and branch
inventories.

#### 11.6.9 Final coverage evidence archive

Final coverage evidence is stored locally under:

    coverage-artifacts/3f5-final/

The archive contains:

- .coverage
- .coveragerc
- coverage.json
- coverage.xml
- coverage.txt
- htmlcov/

The HTML index rendered successfully in the browser
and displayed 99.35% combined coverage.

Individual source-file navigation was not independently
verified.

The archived JSON and XML reports contain consistent
statement and branch totals.

Five archived files were verified against their active
counterparts using SHA-256 checksums.

Generated coverage artifacts remain excluded from Git.

#### 11.6.10 Final environment verification

| Verification | Result |
|---|---|
| Django system checks | Passed |
| Dependency integrity | Passed |
| Python compilation | Passed |
| Git whitespace verification | Passed |
| Environment file protection | Passed |
| Coverage artifact protection | Passed |
| Model changes | None |
| Pending migrations | None |
| Authorization test users in development database | 0 |
| Associated outstanding tokens | 0 |
| Associated blacklisted tokens | 0 |

The development database verification was limited to
the identified authorization fixtures and associated
token records.

#### 11.6.11 Remaining limitations

The successful final regression and coverage
verification do not resolve the following:

- Protected club and league deletion HTTP 500 defects.
- Historical database credential exposure in Git history.
- Historical Django secret exposure in Git history.
- Comprehensive CSRF enforcement testing.
- Concurrent refresh token reuse protection.
- Refresh requests for deleted or inactive accounts.
- Login and token endpoint rate limiting.
- API discovery root access policy decision.
- Cross-application integrity hardening.
- Production security configuration.
- Historical coverage archive discrepancy.

The previous core testing documentation records
rotation of the local PostgreSQL password. Historical
exposure remains open and the old credential must not
be reused.

Any other exposed credentials that remain valid
require prompt rotation.

#### 11.6.12 Formal coverage closure

Substage 3F.5.9 is completed.

The final verified baseline is 2140 passing automated
tests, 99.16% statement coverage, 100% measured branch
coverage and 99.35% combined coverage.

The final documentation and Git checkpoint remains
scheduled for substage 3F.5.10.


### 11.7 Final Repository, Security and Dependency Review

Review date: 3 December 2026.

This review was conducted under substage 3F.5.10
following completion of the authentication,
authorization, unauthorized operation integrity,
regression and coverage testing activities.

The previous Section 11.6 remains preserved as the
historical pre-remediation coverage checkpoint.

#### 11.7.1 Repository and change inventory

The authentication implementation remains on the
feature/authentication-permissions branch.

The final pre-staging repository inventory consists of:

| Metric | Result |
|---|---:|
| Modified tracked files | 26 |
| New individual files | 10 |
| Total changed files | 36 |
| Staged files | 0 |
| New migration files | 0 |

The implementation has not yet been committed,
pushed or merged into the main branch.

Generated coverage reports, local environment files,
virtual environments and security assessment evidence
remain excluded from version control.

#### 11.7.2 Production implementation verification

The implementation review confirmed:

- JWT authentication is the primary authentication mechanism.
- Django session authentication remains supported.
- Basic authentication is excluded from the default configuration.
- IsAuthenticated remains the default permission.
- IsStaffOrReadOnly protects all eleven football resource viewsets.
- Knockout round retrieval remains publicly accessible.
- Knockout progression requires staff authorization.
- Current user profile retrieval requires authentication.
- Authentication routes are registered before the resource router.
- Django and JWT signing secrets remain independent.

All fourteen production permission verification checks
passed during the implementation review.

The subsequent dependency compatibility remediation
introduced a targeted SeasonSerializer adjustment,
documented in Section 11.7.7.

#### 11.7.3 Test implementation and discovery audit

The permanent authentication and permissions test
inventory consists of:

| Test category | Tests |
|---|---:|
| Authentication | 77 |
| Authorization | 70 |
| Unauthorized operations and integrity | 30 |
| Total | 177 |

The complete backend test suite contains 2140 tests.

The test discovery audit identified no duplicate
test identifiers or unexpected test packages.

Reusable staff authentication helpers, authorization
fixtures, mutation helpers and database snapshot
helpers remain separated from production code.

No explicit skipped tests were identified by the
scoped static audit.

Static inspection does not establish the absence of
every possible dynamic test exclusion or import.

#### 11.7.4 Secret management and repository security

The local environment file remains excluded from Git
and is protected by filesystem permissions of 600.

The Django signing secret and JWT signing key are
independent and supplied through environment variables.

The environment template remains tracked without
the current sensitive values.

| Security assessment | Result |
|---|---|
| Signing key verification | 8/8 passed |
| Current source files inspected for current secrets | 114 |
| Historical named Git blobs inspected | 141 |
| Exact current secret matches | 0 |
| Production Python files inspected | 56 |
| Targeted hardcoded secret findings | 0 |
| Gitleaks version | 8.30.1 |
| Current source scan findings | 0 |
| Git history scan findings | 0 |
| Git commits inspected by Gitleaks | 12 |

The security assessment evidence remains in:

coverage-artifacts/3f5-security-audit/

The evidence directory is Git-ignored and protected
by filesystem permissions of 700.

The previously documented local PostgreSQL password
rotation has already been completed.

Historical database credential exposure and historical
Django secret exposure remain outstanding repository
security concerns.

Zero reported scanner findings do not establish that
previously exposed secrets have been removed from
repository history.

Historical credentials must not be reused. Any other
exposed credentials that remain valid require prompt
rotation.

The final staged-content security audit remains
pending before the Git commit.

#### 11.7.5 Dependency vulnerability assessment

Dependency vulnerability scanning was conducted using
pip-audit 2.10.1.

The initial runtime and development assessments
identified four distinct vulnerabilities affecting
two dependencies.

| Advisory | Dependency |
|---|---|
| PYSEC-2026-3717 | Django |
| CVE-2026-114136 | Django REST Framework |
| CVE-2026-114137 | Django REST Framework |
| CVE-2026-114138 | Django REST Framework |

The runtime and development assessments reported the
same four vulnerabilities. These are not eight
separate findings.

#### 11.7.6 Dependency remediation

The affected dependencies were upgraded within their
existing minor release series.

| Dependency | Previous version | Final version |
|---|---|---|
| Django | 6.1 | 6.1.4 |
| Django REST Framework | 3.18.0 | 3.18.3 |

All other pinned runtime dependencies were retained.

The development requirements file remains unchanged.

The final dependency assessments reported:

| Metric | Runtime | Development |
|---|---:|---:|
| Dependencies inspected | 9 | 10 |
| Original vulnerabilities | 4 | 4 |
| Remaining reported vulnerabilities | 0 | 0 |
| Skipped dependencies | 0 | 0 |

Dependency integrity verification reported no broken
requirements.

These results represent the verified assessment
checkpoint and do not guarantee that future
vulnerabilities will not be disclosed.

#### 11.7.7 Season serializer compatibility remediation

The initial full regression following the dependency
upgrades identified seven failures in the season
validation and integrity error handling tests.

The updated Django REST Framework version generated
an additional conditional uniqueness validator for
the current-season database constraint.

This validator returned a non-field validation error
before the existing field-specific validation and
database integrity handling could execute.

The SeasonSerializer get_validators method was
adjusted to exclude only the conflicting conditional
validator.

The following protections remain intact:

- Competition and season name uniqueness validation.
- Existing field-specific current-season validation.
- Competition and season name database constraint.
- Conditional current-season uniqueness constraint.
- Season date range database constraint.
- Transactional database integrity error handling.

No database constraint was removed or weakened.

No model or migration changes were required.

All six final season integrity verification checks
passed.

#### 11.7.8 Post-remediation regression verification

| Regression activity | Result |
|---|---|
| Initial security regression after upgrades | 177/177 passed |
| Initial full regression after upgrades | 2133/2140 passed |
| Targeted compatibility regression | 15/15 passed |
| Complete season regression | 115/115 passed |
| Competitions regression | 446/446 passed |
| Authentication and permissions regression | 177/177 passed |
| Final complete backend regression | 2140/2140 passed |

The seven compatibility failures were resolved.

The final complete regression executed successfully
in 68.138 seconds.

Previously documented protected club and league
deletion HTTP 500 diagnostics remain known defects.

Passing regression tests do not establish that these
known defects have been resolved.

#### 11.7.9 Final coverage baseline

The final post-remediation coverage assessment
supersedes the pre-remediation assessment as the
latest verified testing baseline.

| Metric | Before remediation | After remediation |
|---|---:|---:|
| Passing tests | 2140 | 2140 |
| Measured files | 40 | 40 |
| Measured statements | 1192 | 1195 |
| Covered statements | 1182 | 1185 |
| Missing statements | 10 | 10 |
| Statement coverage | 99.16% | 99.16% |
| Measured branches | 342 | 342 |
| Covered branches | 342 | 342 |
| Missing branches | 0 | 0 |
| Partial branches | 0 | 0 |
| Branch coverage | 100.00% | 100.00% |
| Combined opportunities | 1534 | 1537 |
| Covered opportunities | 1524 | 1527 |
| Combined coverage | 99.35% | 99.35% |

The serializer compatibility remediation introduced
three additional measured statements.

All three additional statements were covered by the
existing automated tests.

The measured source scope and missing statement
inventory remain unchanged.

The only uncovered statements remain within the
deferred automatic club importing management command.

All seventeen final coverage baseline reconciliation
checks passed.

#### 11.7.10 Django configuration assessment

| Configuration | Verified value |
|---|---|
| Python | 3.13.6 |
| Django | 6.1.4 |
| Django REST Framework | 3.18.3 |
| SimpleJWT | 5.5.1 |
| PyJWT | 2.15.1 |
| Coverage.py | 7.17.5 |
| DEBUG | True |
| ALLOWED_HOSTS | Empty |
| Time zone | UTC |
| User model | auth.User |
| Installed applications | 15 |
| Middleware components | 7 |
| Global throttling | Unconfigured |
| Global pagination | Unconfigured |
| Global API versioning | Unconfigured |

The configuration remains intended for local
development.

All twelve configuration documentation review
checks passed.

#### 11.7.11 Database and migration verification

| Metric | Result |
|---|---|
| Database engine | PostgreSQL |
| PostgreSQL server version | 15.13 |
| Database connectivity | Passed |
| Database tables | 24 |
| Applied migrations | 52 |
| Applied token blacklist migrations | 12 |
| Pending migrations | 0 |
| Unrecorded model changes | None |

All ten database infrastructure checks and six
migration verification checks passed.

The assessment verifies connectivity, migration
consistency and required table availability.

It does not constitute a comprehensive database
security, performance or schema audit.

#### 11.7.12 Deployment readiness assessment

The Django deployment assessment identified one
error and six warnings.

| Identifier | Outstanding finding |
|---|---|
| mail.E001 | Development-only email backend |
| security.W004 | HSTS not configured |
| security.W008 | HTTPS redirection disabled |
| security.W012 | Secure session cookie disabled |
| security.W016 | Secure CSRF cookie disabled |
| security.W018 | DEBUG enabled |
| security.W020 | ALLOWED_HOSTS empty |

The deployment assessment returned exit status 1.

These findings remain outstanding production
readiness requirements.

No findings were suppressed and no production
security settings were changed during the review.

The local development environment remains verified,
but the backend is not yet approved for production
deployment.

#### 11.7.13 Final review evidence

The supporting local evidence is preserved in:

- coverage-artifacts/3f5-final/
- coverage-artifacts/3f5-security-audit/
- coverage-artifacts/3f5-dependency-audit/
- coverage-artifacts/3f5-final-documentation-review/

The evidence includes historical and final coverage
reports, dependency assessments, security assessment
reports, compatibility remediation snapshots and
documentation backups.

Generated evidence remains excluded from Git.

The original documentation and historical coverage
measurements remain preserved.

The historical coverage archive discrepancy remains
documented and unresolved.

#### 11.7.14 Review conclusion

The repository, implementation, test discovery,
dependency, configuration, database and coverage
reviews have been completed.

The latest verified backend baseline consists of
2140 passing automated tests, 99.16% statement
coverage, 100% measured branch coverage and
99.35% combined coverage.

No known dependency vulnerabilities were reported
by the final dependency assessment.

Outstanding security, integrity and production
readiness requirements remain documented.

Final documentation validation is completed.
Acceptance criteria verification, staged-content security review,
Git commit, remote branch verification and
pull request closure remain pending.

Substage 3F.5.10 remains in progress.

## 12. Known Limitations and Technical Debt

| Item | Status |
|---|---|
| Unrestricted football write permissions | Resolved and verified through authorization tests |
| Public knockout round retrieval | Implemented and verified |
| API discovery root access policy | Authenticated-only; policy decision pending |
| Permanent authentication tests | Completed: 77/77 passed |
| Comprehensive authorization tests | Completed: 70/70 passed |
| Unauthorized operation integrity tests | Completed: 30/30 tests and 140/140 scenarios passed |
| Timing-sensitive access token lifetime test | Resolved using deterministic clock |
| SimpleJWT timestamp boundary behaviour | Library behaviour unchanged |
| Comprehensive CSRF enforcement testing | Pending |
| Concurrent refresh token reuse protection | Not verified |
| Refresh requests for deleted or inactive accounts | Not verified |
| Duplicated progression test helpers | Resolved through reusable authorization mixins |
| Login and token rate limiting | Pending |
| Historical database credentials in Git history | Open |
| Historical Django secret in Git history | Open |
| Protected deletion HTTP 500 defects | Open |
| Cross-application integrity hardening | Deferred |
| Automatic club importing | Deferred to Milestone 4 |
| Historical coverage archive discrepancy | Open; documented baseline preserved |
| Final expanded coverage verification | Completed: 99.35% combined coverage |
| Account registration and recovery | Deferred to Milestone 10 |
| Production security configuration | Pending |

Existing data integrity risks remain documented in
docs/data-integrity-risks.md.

### 12.1 Final Review Technical Debt Assessment

The final repository, dependency, configuration and
deployment readiness reviews identified additional
requirements and confirmed existing limitations.

| Item | Current status |
|---|---|
| Dependency vulnerabilities identified during final review | Four original findings remediated |
| Season serializer compatibility regression | Resolved; seven previously failing tests passed |
| Final post-remediation regression | Completed: 2140/2140 passed |
| Final post-remediation coverage | Completed: 99.35% combined coverage |
| Current secret exclusion from repository | Verified within reviewed source and history scope |
| Final staged-content secret assessment | Pending |
| Global API throttling | Unconfigured |
| Global API pagination | Unconfigured |
| Global API versioning | Unconfigured |
| Automated CI coverage threshold | Pending |
| Environment-specific configuration | Pending |
| Docker configuration | Deferred |
| Production email backend | Pending |
| Production HTTPS and HSTS configuration | Pending |
| Secure session and CSRF cookies | Pending |
| Production DEBUG and ALLOWED_HOSTS configuration | Pending |
| Comprehensive database security assessment | Not performed |
| PostgreSQL patch currency assessment | Not performed |
| Transient database mutation verification | Not independently verified |
| External side-effect verification | Outside current integrity testing scope |

The dependency assessment reported zero remaining
known vulnerabilities at the final scanning checkpoint.

This does not establish complete application security
or guarantee the absence of future vulnerabilities.

### 12.2 Existing Data Integrity Risk Reconciliation

The existing data integrity risk register contains
69 distinct risk identifiers across seven categories.

| Category | Registered identifiers |
|---|---:|
| Competition integrity (INT) | 7 |
| Fixture integrity (FIX) | 10 |
| Model relationships (REL) | 8 |
| Concurrency (CON) | 4 |
| Player integrity (PLY) | 12 |
| Manager integrity (MGR) | 13 |
| Stadium integrity (STD) | 15 |
| Total | 69 |

The registered identifiers include open, mitigated
and partially mitigated risks.

The total does not represent 69 confirmed unresolved
defects.

Relevant outstanding risks include:

| Risk identifiers | Outstanding concern |
|---|---|
| INT-003 | Registration and fixture concurrency |
| MGR-005, STD-005 | Protected parent deletion HTTP 500 errors |
| PLY-005, MGR-006, STD-009 | Direct ORM validation bypass |
| PLY-006, MGR-007, STD-010 | Bulk operation validation bypass |
| PLY-011, MGR-012, STD-014 | Destination club validation races |
| CON-004, PLY-012, MGR-013, STD-015 | Cross-application lock coordination |

The existing risk register remains authoritative
for individual risk classifications and remediation
requirements.

No existing risk identifiers were replaced,
duplicated or reclassified during this review.

The risk register retains the historical proposed
3F.4.11 cross-application integrity hardening
milestone.

Any revised milestone allocation requires separate
approval.

### 12.3 Proposed Future Milestone Allocation

The following allocations are recommendations
for subsequent development and testing activities.

They do not constitute approved changes to the
project roadmap.

| Requirement | Proposed milestone |
|---|---|
| Automated regression and coverage threshold | 3F.6 |
| API discovery root access policy decision | 3F.7 |
| Final backend quality review | 3F.7 |
| Automatic club importing | 4 |
| User registration and account recovery | 10 |
| Email verification | 10 |
| Login and token endpoint throttling | 11 |
| API pagination and versioning decisions | 11 |
| Protected deletion error handling | 11 |
| Cross-application data integrity hardening | 11 |
| Concurrent refresh token reuse verification | 11 / 16 |
| Refresh requests for inactive or deleted accounts | 11 / 16 |
| Environment-specific configuration | 11A |
| Docker configuration | 11A |
| Frontend CORS and CSRF configuration | 15 |
| Comprehensive security and CSRF testing | 16 |
| Production HTTPS and HSTS configuration | 17 |
| Secure production cookies | 17 |
| Production email delivery verification | 17 |
| Final deployment security assessment | 17 |
| Dependency and PostgreSQL maintenance | 20 |

The proposed allocations remain subject to review
and explicit approval.

### 12.4 Historical Repository Security Requirements

The previously documented local PostgreSQL password
rotation has already been completed.

Historical database credential exposure and historical
Django secret exposure remain open repository
security concerns.

Historical credentials must not be reused.

Any other exposed credentials that remain valid
require prompt rotation.

The historical exposure requires separate review
before the final Git checkpoint.

Any repository history rewriting or remote history
remediation requires explicit approval and a
coordinated repository security plan.

Zero reported secret scanning findings do not
establish that historical exposures have been removed.

### 12.5 Production Readiness Conclusion

The current backend configuration remains intended
for local development.

The deployment assessment identified one error
and six warnings.

The outstanding deployment findings are documented
in Section 11.7.12.

The verified regression and coverage results do
not establish production readiness.

Production deployment remains subject to completion
of the outstanding environment, security, integration
and deployment requirements.

The historical coverage archive discrepancy also
remains documented and unresolved.

## 13. Security Acceptance Criteria

| ID | Acceptance criterion | Status |
|---|---|---|
| AC-01 | Anonymous users can browse all 11 football resources | Verified through permanent public read tests |
| AC-02 | Regular users can browse all football resources | Verified through permanent JWT authorization tests |
| AC-03 | Anonymous football writes return 401 | Verified: 40/40 anonymous write scenarios |
| AC-04 | Regular-user football writes return 403 | Verified: 40/40 regular-user write scenarios |
| AC-05 | Staff can perform valid supported CRUD operations | Verified: 40/40 staff CRUD scenarios |
| AC-06 | Knockout round list and detail access is public | Verified through permanent public read tests |
| AC-07 | Anonymous knockout progression returns 401 | Verified: HTTP 401 |
| AC-08 | Regular-user knockout progression returns 403 | Verified: HTTP 403 |
| AC-09 | Staff can progress eligible knockout rounds | Verified: HTTP 201 and persisted knockout tie |
| AC-10 | Invalid and expired JWT credentials are rejected | Verified through permanent tests |
| AC-11 | Refresh token rotation and blacklisting work | Verified through permanent sequential lifecycle tests |
| AC-12 | Unauthorized operations do not modify records | Verified: 140/140 planned scenarios preserved all 12 football models |
| AC-13 | Anonymous profile access is denied | Verified through permanent tests |
| AC-14 | Authenticated users can retrieve their own profile | Verified through permanent tests |
| AC-15 | Existing business validation remains operational | Post-remediation regression verified: 2140/2140 passed |
| AC-16 | Existing concurrency and integrity protections remain operational | Targeted regression: 1031/1031; final post-remediation regression: 2140/2140; known integrity defects remain open |
| AC-17 | Full regression and coverage verification passes | Post-remediation verification: 2140/2140 tests; 99.35% combined coverage; 100% measured branch coverage |
| AC-18 | Current authentication secrets are excluded from Git | Verified: current secrets excluded from all 114 indexed files; staged Gitleaks scan passed |

## 14. Milestone Progress and Git Checkpoint

| Substage | Description | Status |
|---|---|---|
| 3F.5.1 | Authentication and permissions inventory | Completed |
| 3F.5.2 | API endpoint access audit | Completed |
| 3F.5.3 | Access control policy definition | Completed |
| 3F.5.4 | Authentication configuration | Completed |
| 3F.5.5 | Permission implementation | Completed |
| 3F.5.6 | Authentication testing | Completed |
| 3F.5.7 | Authorization testing | Completed |
| 3F.5.8 | Unauthorized operation and data integrity testing | Completed |
| 3F.5.9 | Full regression and coverage verification | Completed |
| 3F.5.10 | Documentation and Git checkpoint | Completed |

Feature branch: feature/authentication-permissions.

Final Git checkpoint: Completed.

Authentication and permission implementation, testing,
regression and coverage verification are completed.

Final documentation review is completed.
Acceptance criteria verification and the Git checkpoint
are completed.

### 14.1 Final Documentation and Git Review Progress

| Review activity | Status |
|---|---|
| Final repository and change inventory | Completed |
| Production implementation review | Completed |
| Test implementation and discovery audit | Completed |
| Secret management and repository security audit | Completed within reviewed scope |
| Dependency and configuration review | Completed |
| Documentation consistency and technical debt review | Completed |
| Final acceptance criteria verification | Completed |
| Git staging and pre-commit verification | Completed |
| Git commit and remote branch verification | Completed |
| Pull request, merge and formal milestone closure | Completed |

The final verified post-remediation backend baseline
consists of 2140 passing automated tests, 99.16%
statement coverage, 100.00% measured branch coverage
and 99.35% combined coverage.

The final dependency assessment reported zero
remaining known vulnerabilities.

Historical credential exposure, outstanding data
integrity risks and production readiness requirements
remain documented.

The feature branch was committed, pushed and merged
through pull request #1.

Substage 3F.5.10 is formally completed.

### 14.2 Final Acceptance Criteria Review

Completed: 3 December 2026.

- AC-01 through AC-17 verified and reconciled.
- AC-18 verified through final staged-content verification.
- Fresh targeted security regression: 171/171 passed.
- Previous full security regression: 177/177 passed.
- Full backend regression: 2140/2140 passed.
- Statement coverage: 99.16%.
- Branch coverage: 100%.
- Combined coverage: 99.35%.
- Current environment secrets remain excluded from Git.
- Django system and dependency checks passed.

Existing regression and coverage evidence was reused
to avoid unnecessary repeated testing.

Historical credential exposure, existing integrity
defects, comprehensive CSRF testing, concurrent
refresh token reuse and production hardening remain
documented outstanding requirements.

The final acceptance review is complete.
Git staging, staged-content security verification,
commit and merge are completed.

### 14.3 Final Git Checkpoint

- Completion date: 3 December 2026
- Implementation commit: f0b65cf
- Pull request: #1
- Merge commit: 5f5f2d1
- Acceptance criteria: 18/18 verified
- Repository synchronisation: Completed
- Milestone 3F.5: Completed
