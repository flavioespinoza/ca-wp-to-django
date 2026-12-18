# SPEC: Module -- 320 Account Import

**File:** `docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md`

v7 | Fri Dec 18 2026 - 09:19 AM (MST)

**Status:** Active
**Type:** Module Spec
**Created:** Dec 13 2026
**See-Also:** `SPEC__ca-wp-to-django--architecture--000-canonical.md`, `SPEC__ca-wp-to-django--module--220-wordpress-content-import.md`, `SPEC__ca-wp-to-django--module--310-auth-service.md`

---

## Summary

One command in the auth service, `manage.py import_wp_users`, that creates an account for every WordPress user. `CHALLENGE.md` line 85 asks that the `wp_users` accounts exist in the auth service after migration and allows their passwords to be reset. The import creates and never updates: a second run cannot take back a password an operator set or a role an operator granted. No WordPress password hash is carried over, so the seeded passwords `admin` and `changeme` open nothing.

## Goals

- **`A`**: `All Nine Accounts` -- every row of `wp_users`, not only the users the WordPress API chooses to list ([finding `AG`][f-ag]).
- **`B`**: `Create, Never Update` -- what the auth service decided about an account after the import is never undone by the import ([finding `AI`][f-ai]).
- **`C`**: `No Old Password Survives` -- an imported account cannot log in until an operator sets a password ([finding `AF`][f-af]).
- **`D`**: `No Number Names The Wrong Person` -- the account's subject is its own UUID, whatever order rows were made in ([finding `AH`][f-ah]).

## Non-Goals

- **`A`**: `Checking WordPress Passwords` -- no hasher for the WordPress format is written ([spec 000, row `3.10`][s000-3]).
- **`B`**: `Keeping Accounts In Step With WordPress` -- a changed name or email in the source is not copied to an existing account, and an account is never deleted by the import.
- **`C`**: `Linking Accounts To Reviewers` -- the main app's reviewers and these accounts both keep `wp_user_id`; nothing in scope joins them ([spec 000, row `1.4`][s000-1]).
- **`D`**: `Setting Passwords` -- the operator command for that belongs to module `310`.

## Decisions

| Decision | Value |
|----------|-------|
| `320.1` The command | `manage.py import_wp_users`, in the app `authservice/accounts/`. It takes no option. Reason: [spec 000, row `3.2`][s000-3]. |
| `320.2` The source | The WordPress database, read as the content import reads it: PyMySQL, a plain connection, one read-only transaction. The auth service has its own small reader; the few lines are written twice, once in each service. Reason: [spec 000, row `3.1`][s000-3], [module spec 220, decision `220.2`][s220], [finding `P`][f-p]. |
| `320.3` The switch | The command runs only when `WP_IMPORT_ENABLED` is `1`, as the content import does. Reason: [D11][d11]. |
| `320.4` What is read | Every row of the users table, and for each user the one usermeta row that holds its WordPress roles. The password column is not read at all. Reason: [finding `AG`][f-ag], [finding `AF`][f-af]. |
| `320.5` The fields | `username` from `user_login`, `email` from `user_email`, `display_name` from `display_name`, `wp_user_id` from `ID`. A new `uuid` is made. The account is active. A login with spaces between its words is taken as WordPress wrote it. A login the username rule refuses, with a space at either end or another symbol, is rejected and named, never tidied, and so is one that normalizing would change, such as one in full-width letters or with a no-break space: no login is stored other than WordPress wrote it. Reason: [issue #180](https://github.com/flavioespinoza/ca-wp-to-django/issues/180), [spec 000, row `7.3`][s000-7], [module spec 310, decision `310.3`][s310], [finding `AH`][f-ah]. |
| `320.6` The roles | Replaced by decision `320.14` on Dec 18 2026. Until then only `administrator` and `subscriber` were mapped, and the role was found by searching the stored text for its name. Reason: [D47](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d47-every-role-wordpress-ships-gets-an-account). |
| `320.7` Create only | An account whose `wp_user_id` is already in the auth service is left exactly as it is: no field is written. Reason: [spec 000, row `3.9`][s000-3], [finding `AI`][f-ai]. |
| `320.8` Passwords | Every imported account is made with no usable password. An operator sets one with `set_password`. Reason: [spec 000, row `3.10`][s000-3], [module spec 310, decision `310.10`][s310], [finding `AF`][f-af]. |
| `320.9` A name already taken | When an account with the same `username` exists and is not this WordPress user, the WordPress user is rejected and named. The existing account is not touched and is not taken over. Reason: [finding `AH`][f-ah]. |
| `320.10` Gone from the source | An account whose WordPress user no longer exists is kept and counted as missing. The import never deletes an account. Reason: [finding `AI`][f-ai]. |
| `320.11` Output and exit codes | For each rejected user, one line: `rejected account wp_user_id=3:` and the reason. Last, one line: `accounts: created 9, existing 0, rejected 0, missing 0`. Exit code `0` when nothing was rejected, `1` when a user was, `2` when the run refused to start or could not read the source and wrote nothing. Reason: [finding `N`][f-n]. |
| `320.12` Tests never write to the shipped data | A test that needs a changed source uses a scratch database it builds and drops inside the `db` container, as the content import's tests do. Reason: [D28][d28], [module spec 220, decision `220.17`][s220], [finding `P`][f-p]. |
| `320.13` One new package | `PyMySQL==1.2.4` is added to `authservice/requirements.txt`. Reason: [spec 000, row `0.2`][s000-0]. |
| `320.14` The roles WordPress ships | Replaces decision `320.6`. WordPress `administrator` and `editor` become `editor`; `author`, `contributor`, and `subscriber` become `reader`. The stored value is read as what it is, PHP's serialized array of role names to true or false, from its first byte to its last (`accounts/wp_roles.py`, no new package). Exactly one role must be set to true. A user whose value is malformed, or who has another role, more than one, or none, is rejected and named, so nobody is given a role by a guess. Reason: [D47](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d47-every-role-wordpress-ships-gets-an-account), [issue #180](https://github.com/flavioespinoza/ca-wp-to-django/issues/180), [spec 000, row `3.11`][s000-3], [finding `AG`][f-ag], [D13][d13]. |
| `320.15` One import at a time | Before it reads anything, the import takes an advisory lock in the auth service's PostgreSQL database, as the content import does in the catalog's ([module spec 220, decision `220.20`][s220]). A second run started meanwhile writes nothing, prints `another import is running; nothing was written`, and exits `2`. The lock ends with the connection, so a run that dies cannot leave it behind. Its number is `320015`, and the content import's is `220020`: they are in two databases and could not meet, and two numbers leave nobody wondering. Reason: [issue #207](https://github.com/flavioespinoza/ca-wp-to-django/issues/207), [finding `N`][f-n]. |
| `320.16` A silent source | 30 seconds without a byte from the WordPress database, on a read or a write, ends the run with one line and exit code `2`, and nothing is written, as in the content import ([module spec 220, decision `220.21`][s220]). Before, the connection had a limit for connecting only, so the import waited forever on a database that takes the connection and then says nothing. Reason: [issue #212](https://github.com/flavioespinoza/ca-wp-to-django/issues/212), [finding `BA`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ba). |

## Design

The key words MUST, MUST NOT, SHOULD, SHOULD NOT, and MAY in this document are to be interpreted as described in RFC 2119.

### Rules

- **`A`**: `Read Only` -- the command MUST open its source transaction as read-only before its first query.
- **`B`**: `The Password Column Is Never Selected` -- no statement the command runs MAY name the WordPress password column.
- **`C`**: `No Write To An Existing Account` -- for a `wp_user_id` already present the command MUST NOT run an update.
- **`D`**: `One Row Fails Alone` -- each account is made inside its own savepoint.
- **`E`**: `A Refusal Writes Nothing` -- every check that can end in exit code `2` MUST happen before the first write.
- **`F`**: `The Subject Is Never A WordPress Id` -- the account's `uuid` MUST be new and random, and its internal id MUST NOT be set from `ID`.

### Option B

Option A is what the decisions say. Option B is taken only if A fails in the build, and taking it is written in the evidence file with what failed.

| Choice | Option A | Option B | What would send us to B |
|--------|----------|----------|-------------------------|
| Reading the WordPress role (decision `320.14`) | a strict reader of our own for this one shape, names to true or false | a small library that reads PHP's serialized format | a role is stored in a shape the reader refuses and WordPress accepts |
| Reading the source (decision `320.2`) | PyMySQL | `mysqlclient`, with its build tools added to the image | PyMySQL cannot log in to the pinned MariaDB |
| The reader's code (decision `320.2`) | written once in each service | none: a second shared package is not made for a migration that runs once | does not apply |
| Where a changed source lives in tests (decision `320.12`) | a scratch database in the shipped `db` container | a second MariaDB container under a compose profile, for tests only, the same fallback as module `220` | the build of module `220` took its Option B for this choice, or the root account cannot create a database |

### Files

```txt
authservice/
  requirements.txt                         PyMySQL added
  config/settings.py                       the WP_ settings
  accounts/
    wp_source.py                           the read-only connection and its two SELECT statements
    wp_roles.py                            the strict reader of the stored roles value
    management/commands/import_wp_users.py
  tests/acceptance/test_i33_module_320.py
  tests/acceptance/test_i207_module_320.py  three tests for one import at a time
  tests/acceptance/test_i212_module_320.py  one test for a source that says nothing
docker-compose.yml                         the WP_ settings added to the auth service
README.md                                  the migration section gains the account import and the password step
docs/evidence/                             the evidence file for this module's build
```

### Rules For The Build

The eight rules of [module spec 100][s100-rules] hold here, read for this service. These are added.

- **`A`**: `What A Test May Use` -- the login endpoint over HTTP; `import_wp_users`, `flush`, `dumpdata`, and the operator commands of module `310`, through `docker compose exec` in the `auth` service; and, inside `db` as root, the scratch database, and `SELECT` and `CHECKSUM TABLE` on `wp`. A test MUST NOT write to `wp` and MUST drop its scratch database, pass or fail.
- **`B`**: `Prior Proofs First` -- the probes named in each criterion's Prior proof are asked for before a test is written, and ported where usable.
- **`C`**: `Option B Is Reported` -- taking any Option B is written in the evidence file, with what failed.
- **`D`**: `Earlier Modules Stay Green` -- every sealed test of an earlier module MUST still pass, unchanged.

## Acceptance Criteria

"The shipped source" is the `wp` database as `db/dump.sql` loads it. "A scratch source" is a copy the test builds, changes as its Given says, and drops. Each Given starts with no accounts and `WP_IMPORT_ENABLED` set to `1`, unless it says otherwise.

- **`I33-AC1`**: Given the shipped source, When the import is run, Then the exit code is `0` and the last line reads `accounts: created 9, existing 0, rejected 0, missing 0`. Planted fault: only users who wrote a published post are read, so `admin` is left out. Prior proof: finding `AG` (run 1 N17, N19; run 4 F13; run 5 F06; run 6 F07; run 10 C01).
- **`I33-AC2`**: Given the shipped source imported, When the accounts are dumped, Then `admin` has the role `editor` and each of the other eight has the role `reader`. Planted fault: the WordPress role is not read and everyone is a reader. Prior proof: finding `AG` (run 1 N17, N19; run 4 F13; run 5 F06; run 6 F07; run 10 C01).
- **`I33-AC3`**: Given the shipped source imported, When the accounts are dumped, Then `sarah_k` has `wp_user_id` `2`, the display name "Sarah K.", the email `sarah@example.com`, and is active. Planted fault: the display name is left empty. Prior proof: none.
- **`I33-AC4`**: Given the shipped source imported, When login is tried as `admin` with the password `admin` and as `sarah_k` with the password `changeme`, Then both answers are `401`. Planted fault: accounts are made with the seeded password. Prior proof: finding `AF` (run 1 N18; run 4 F14, F60, F61; run 5 F28, F29; run 6 F06).
- **`I33-AC5`**: Given the shipped source imported, When the accounts are dumped, Then no value in the dump begins with `$wp$` or `$P$`. Planted fault: the WordPress hash is copied into the account. Prior proof: finding `AF` (run 1 N18; run 4 F14, F60, F61; run 5 F28, F29; run 6 F06).
- **`I33-AC6`**: Given the shipped source imported and a password then set for `admin` with `set_password`, When `admin` logs in with it, Then the status is `200` and the access token's role is `editor`. Planted fault: imported accounts are made inactive. Prior proof: finding `AF` (run 1 N18; run 4 F14, F60, F61; run 5 F28, F29; run 6 F06).
- **`I33-AC7`**: Given the shipped source imported, When the accounts are dumped, the import is run again, and the accounts are dumped again, Then the second run's last line reads `created 0, existing 9`, and the two dumps are the same, byte for byte. Planted fault: every account is saved again with a new `uuid`. Prior proof: finding `AI` (run 4 F68; run 6 F24; run 7 D32 in part).
- **`I33-AC8`**: Given the shipped source imported, a password then set for `sarah_k`, and `sarah_k` then given the role `editor`, When the import is run again and `sarah_k` logs in with that password, Then the status is `200` and the access token's role is `editor`. Planted fault: a re-run sets the role from WordPress again and clears the password. Prior proof: finding `AI` (run 4 F68; run 6 F24; run 7 D32 in part).
- **`I33-AC9`**: Given one account made by an operator before the import, then the shipped source imported and a password set for `sarah_k`, When `sarah_k` logs in, Then the `sub` of the access token is the `uuid` the dump shows for `sarah_k`, it is not `2` and not `3`, and the dump shows her `wp_user_id` as `2`. Planted fault: the subject is the account's row id. Prior proof: finding `AH` (run 4 F67).
- **`I33-AC10`**: Given `WP_IMPORT_ENABLED` unset, When the import is run, Then the exit code is `2`, the output names `WP_IMPORT_ENABLED`, and no account exists. Planted fault: the switch is not checked. Prior proof: none.
- **`I33-AC11`**: Given the shipped source, When `CHECKSUM TABLE` is taken on the users table and the usermeta table, the import is run, and the checksums are taken again, Then both are unchanged. Planted fault: the import writes a marker row to the source. Prior proof: Not Required item `B` (run 4 F01; run 5 F02 in part, F26; run 6 F15; run 7 S17, S34).
- **`I33-AC12`**: Given a scratch source in which user 3 has the role `moderator`, which WordPress does not have, When the import is run, Then the exit code is `1`, the output holds a line starting `rejected account wp_user_id=3:`, and the last line reads created `8` and rejected `1`. Planted fault: a role the map does not know becomes `editor`. Prior proof: finding `AG` (run 1 N17, N19; run 4 F13; run 5 F06; run 6 F07; run 10 C01).
- **`I33-AC13`**: Given an account named `mike_t` made by an operator with the role `editor`, and then the shipped source imported, When the accounts are dumped, Then the output of the import holds a line starting `rejected account wp_user_id=3:`, and the `mike_t` account still has the role `editor` and no `wp_user_id`. Planted fault: the import takes the existing account over and gives it the WordPress user's id and role. Prior proof: finding `AH` (run 4 F67).
- **`I33-AC14`**: Given the scratch source imported, a password set for `kenji_o`, and user 9 then deleted from the scratch source, When the import is run again and `kenji_o` logs in, Then the last line reads missing `1`, and the login answers `200`. Planted fault: the import deletes an account whose WordPress user is gone. Prior proof: finding `AI` (run 4 F68; run 6 F24; run 7 D32 in part).
- **`I33-AC15`**: Given the scratch source imported and a tenth user then added to it with the role `subscriber`, When the import is run again, Then the last line reads `created 1, existing 9`. Planted fault: the import refuses to run once any account exists. Prior proof: finding `AI` (run 4 F68; run 6 F24; run 7 D32 in part).
- **`I207-AC1`**: Given the shipped source and an import that is held at its first account, When a second import is run, Then it exits `2`, its one line reads `another import is running; nothing was written`, and no account was written; the first run then ends with created `9`, and a run after both reads `created 0, existing 9`. Planted fault: no lock is taken. Prior proof: none.
- **`I207-AC2`**: Given the shipped source and an import that is killed while it holds the lock, When the import is run again, Then the exit code is `0` and the last line reads created `9`. Planted fault: the lock is a row in a table, which a killed run leaves there. Prior proof: none.
- **`I207-AC3`**: Given the auth database cannot be reached, When the import is run, Then the exit code is `2` and the output is one line that names the auth database and not its host. Planted fault: the lock is taken outside the block that catches a database error. Prior proof: none.
- **`I212-AC1`**: Given a source that takes the connection and never sends a byte, When the import is run, Then it ends within 60 seconds with exit code `2` and one line that names the WordPress database and not its host, and no account was written. Planted fault: the source connection has no read limit. Prior proof: none.

## Budget

| Budget | Value |
|--------|-------|
| `test_count_max` | 29 |
| `runtime_seconds_max` | 450 |

- **`A`**: `Where The Numbers Come From` -- 19 criteria (15 original, `I207-AC1` to `I207-AC3`, and `I212-AC1`), with half again as headroom, rounded up, gives 29 tests. The run time is an estimate, not a measurement: 15 seconds a test, for tests that build and drop a scratch database and run the import, is 435 seconds, rounded up to the next 30. Only module 100 has been timed, at about 1.8 seconds a test. Both numbers are tuned in a new version of this spec after this module is built. Reason: [D36](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d36-every-module-spec-declares-a-test-budget).

## Not Proven

- **`A`**: `Every WordPress Role` -- `I33-AC12` plants one unknown role. The five roles WordPress ships, a plugin's role, no role, two roles at once, and eight malformed values are tested in `authservice/tests/acceptance/test_i180_roles_module_320.py`, which is not part of the criteria.
- **`B`**: `A Changed Email Or Name` -- by decision `320.7` an existing account is not updated. No criterion plants a changed email to show it stays.
- **`C`**: `The Password Column` -- Rule `B` is shown by reading the two `SELECT` statements in the evidence file, and by `I33-AC5` finding no hash; no criterion can watch the query from outside.
- **`D`**: `The Link To Reviewers` -- that an account's `wp_user_id` and a reviewer's are the same number for the same person is true of the data and is used by nothing here.
- **`E`**: `Many Users` -- nine accounts are imported one at a time. Nothing here measures thousands.

## Alternatives Considered

- **`A`**: `A Hasher That Checks WordPress Passwords` -- rejected in spec 000: custom security code, kept to carry over two known seeded passwords ([finding `AF`][f-af]).
- **`B`**: `Update Accounts On Every Run` -- rejected: a second run reverted a new password and a granted role in the audit ([finding `AI`][f-ai]).
- **`C`**: `Keep The WordPress Id As The Account's Id` -- rejected: it works only when the table is empty first ([finding `AH`][f-ah]).
- **`D`**: `Read Users From The REST API` -- rejected: it hides users with no published post and leaves out email, login, and roles ([finding `AG`][f-ag]).
- **`E`**: `Give An Unknown Role The Least Power` -- considered: making an unknown role a `reader` is safe. Rejected for a migration: a person silently downgraded is found late; a rejected row is found at once.

## Change Log

| Date | Version | Change |
|------|---------|--------|
| Dec 13 2026 | v1 | Initial draft: the command, thirteen decisions, an Option B table, fifteen criteria with planted faults and prior proofs. |
| Dec 13 2026 | v2 | Decision `320.12` links D28, now merged. Module specs 220 and 310 are merged, so decisions `320.2`, `320.5`, `320.8`, and `320.12` link them. The Option B table gains a fourth row, for where a changed source lives in tests, with the same fallback as module `220`. Build rule `A` gains `flush` in the `auth` service, which each Given needs to start with no accounts. The one unresolved question is closed and the section is removed. Status is Active. No criterion changed. |
| Dec 13 2026 | v3 | Added the Budget section the spec method page now requires (item `g1`, D36): at most 23 tests, and at most 360 seconds for one green run. The run time is an estimate until this module is built. No decision and no criterion changed. |
| Dec 18 2026 | v4 | For [issue #180](https://github.com/flavioespinoza/ca-wp-to-django/issues/180): decision `320.5` takes a WordPress login that holds spaces, which was rejected before, and names one the rule still refuses. The tests are in `authservice/tests/acceptance/test_i180_module_320.py`. The role map of decision `320.6`, the criteria, and the sealed tests did not change. |
| Dec 18 2026 | v5 | For [issue #180](https://github.com/flavioespinoza/ca-wp-to-django/issues/180): decision `320.14` replaces `320.6`, maps the five roles WordPress ships, and reads the stored value strictly instead of searching it for a name ([D47](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d47-every-role-wordpress-ships-gets-an-account)); decision `320.5` refuses a login that would be stored changed. `I33-AC12` plants `moderator` in place of `author`, which is mapped now: one recorded change to its sealed test, item `AE` of [the evidence file](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/evidence/EVIDENCE__ca-wp-to-django--module-320--2026-12-14.md#the-seal-break). |
| Dec 18 2026 | v6 | For [issue #207](https://github.com/flavioespinoza/ca-wp-to-django/issues/207): decision `320.15`, one account import at a time, with `I207-AC1` to `I207-AC3` in `authservice/tests/acceptance/test_i207_module_320.py` (18 criteria in all). The budget is 27 tests and 420 seconds, by the same rule as before. No other decision, no other criterion, and no sealed test changed. |
| Dec 18 2026 | v7 | For [issue #212](https://github.com/flavioespinoza/ca-wp-to-django/issues/212): decision `320.16`, the 30-second limit on a silent source that the content import has, with `I212-AC1` in `authservice/tests/acceptance/test_i212_module_320.py` (19 criteria in all). The budget is 29 tests and 450 seconds, by the same rule as before. No other decision, no other criterion, and no sealed test changed. |

[s000-0]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#0-across-the-whole-build
[s000-1]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#1-schema-modeling
[s000-3]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#3-migration-approach
[s000-7]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#7-service-boundary
[s100-rules]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#rules-for-the-build
[f-n]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
[f-p]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-p
[f-af]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-af
[f-ag]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ag
[f-ah]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ah
[f-ai]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ai
[s220]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
[s310]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
[d28]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d28-import-tests-use-a-scratch-database-never-the-shipped-one
[d11]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d11-one-cut-over-then-django-owns-every-row
[d13]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d13-two-code-conventions-for-this-repository
