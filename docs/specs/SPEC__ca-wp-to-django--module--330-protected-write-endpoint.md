# SPEC: Module -- 330 Protected Write Endpoint

**File:** `docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md`

v9 | Fri Dec 18 2026 - 03:24 AM (MST)

**Status:** Active
**Type:** Module Spec
**Created:** Dec 13 2026
**See-Also:** `SPEC__ca-wp-to-django--architecture--000-canonical.md`, `SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md`, `SPEC__ca-wp-to-django--module--300-shared-auth-library.md`, `SPEC__ca-wp-to-django--module--310-auth-service.md`

---

## Summary

The one write endpoint of the main app: `PATCH /api/brands/<slug>/`, which changes a brand's short description and nothing else, and which only an editor may call. `CHALLENGE.md` lines 88 and 89 ask for it and for a decision: does the main app check a token itself, or ask the auth service every time? It checks the token itself, with the shared library and the auth service's public key. So an editor who holds a token can still write while the auth service is down, and the main app can never issue a token of its own.

## Goals

- **`A`**: `Three Answers, Told Apart` -- no token or a bad one is `401`; a good token without the editor role is `403`; an editor is `200` ([D8][d8]).
- **`B`**: `Checked Locally` -- no request to the auth service and no account lookup when a token is checked ([spec 000, row `7.5`][s000-7]).
- **`C`**: `One Field` -- the endpoint can change `short_description` only, and says so loudly when asked for more ([spec 000, row `4.7`][s000-4]).
- **`D`**: `Public Stays Public` -- the list endpoint and the pages answer exactly as before, with or without an `Authorization` header.

## Non-Goals

- **`A`**: `Issuing Or Refreshing Tokens` -- module `310`.
- **`B`**: `Any Other Write` -- no create, no delete, no full replace, no other field.
- **`C`**: `Reading One Brand` -- `GET` on this address is not offered; the list and the brand page already show a brand.
- **`D`**: `Who Changed What` -- no history table. An edit is written to the log with the caller's id.
- **`E`**: `Withdrawing A Token Early` -- a token is good until it expires, at most five minutes ([spec 000, row `7.7`][s000-7]).

## Decisions

| Decision | Value |
|----------|-------|
| `330.1` Where the code lives | In the app `backend/catalog/`: one view, one serializer, one route; and the settings that tell the shared library where the public key is. Reason: [spec 000, row `0.3`][s000-0]. |
| `330.2` The endpoint | `PATCH /api/brands/<slug>/` with a JSON body holding `short_description`. `200` answers with the brand's row, in the shape of a row of the list. Reason: [spec 000, row `4.7`][s000-4]. |
| `330.3` The three answers | No `Authorization` header, a token that fails any check, or a refresh token: `401` with `WWW-Authenticate: Bearer`. A good access token whose role is not `editor`: `403`. A good editor token: `200`. Reason: [D8][d8], [finding `AM`][f-am]. |
| `330.4` How a token is checked | By the shared library's adapter for Django REST Framework: signature, expiry, type, issuer, audience, version, subject, and role, all on the main app's side. The main app sends nothing to the auth service and looks nothing up in a database. The caller is whatever the token says. Reason: [spec 000, row `7.5`][s000-7], [module spec 300, decisions `300.6` and `300.10`][s300], [finding `AL`][f-al]. |
| `330.5` Only this view reads a token | Token checking is set on the write view alone, not for the whole API. So a public request that happens to carry a broken `Authorization` header is still answered. Reason: [spec 000, row `4.1`][s000-4], [finding `T`][f-t]. |
| `330.6` The public key | Read from the file the auth service writes to the shared key volume, which `web` mounts read-only. It is read when first needed and again whenever the file changes, so a key rotation needs no restart. The adapter is given a function that returns the key, which it calls for each token it checks. The main app never holds a private key. Reason: [spec 000, row `7.2`][s000-7], [module spec 300, decision `300.10`][s300], [module spec 310, decisions `310.8` and `310.9`][s310], [finding `BD`][f-bd]. |
| `330.7` `web` does not wait for `auth` | The `web` service does not depend on the `auth` service in compose and starts without it. Reason: [spec 000, row `7.6`][s000-7], [finding `AL`][f-al]. |
| `330.8` What a body may hold | Exactly one key, `short_description`: a JSON string, not blank once trimmed, with at least one visible character, at most 500 characters, holding no HTML tag or comment. A blank value, a value with nothing visible in it (decision `330.19`), a longer one, a number or any other value that is not a string, a value with a tag or a comment in it, a missing key, or any other key answers `400`, naming the key at fault, and writes nothing. Reason: [finding `AD`][f-ad], [issue #171][i171], [issue #187][i187]. |
| `330.9` What is written | One column, and the row's update time. The update names its fields, so it cannot carry a stale copy of any other field. Two editors changing the same brand at once: the last one wins. Both are told `200`, the brand holds one editor's whole text and never a blend of the two, and the text of the editor who lost is gone with no notice. Since [decision `100.11`][s100] the main app serves requests at the same moment, so this can happen and is tested ([issue #115][i115]). Reason: [finding `AD`][f-ad], [finding `AE`][f-ae], [D42][d42]. |
| `330.10` Finding the brand | The slug from the address is lowercased, then matched. The address works with or without its final slash, and a write is never answered with a redirect. An unknown slug answers `404`. Reason: [spec 000, row `0.9`][s000-0], [finding `AV`][f-av], [finding `Q`][f-q]. |
| `330.11` Methods | `PATCH` and `OPTIONS`. Every other method answers `405`. Reason: [spec 000, row `4.7`][s000-4]. |
| `330.12` The shared library | `backend/requirements.txt` pins `service-auth` with its `drf` extra to one exact version, installed from the wheel while the image is built. A pin the wheel does not match fails the build. Every package the library brings in is pinned in the same file, as the main app's other packages are. Reason: [spec 000, rows `8.4` and `8.5`][s000-8], [module spec 300, decision `300.14`][s300], [finding `AO`][f-ao]. |
| `330.13` When the auth service is down | Nobody can log in or refresh. A token already held keeps working here until it expires. The list and the pages are not affected. Reason: [spec 000, row `7.6`][s000-7], [finding `AL`][f-al]. |
| `330.14` When a role is taken away | A token issued before the change still says `editor` and still works, for at most the five minutes it has left. After that the editor must refresh, and the new token says `reader`. This is the price of checking locally, and it is stated, not hidden. Reason: [spec 000, row `7.7`][s000-7], [finding `AK`][f-ak]. |
| `330.15` The log line | Each accepted edit writes one line with the caller's id from the token and the brand's slug. The token itself and the text written are not logged. Reason: [finding `BD`][f-bd]. |
| `330.16` Telling a tag from text | The framework's `CharField` turns a JSON number into its text, so the field takes a string only, before the framework sees it; a bool, a list, and an object it already refused. A `<` followed by a letter, `/`, `!`, or `?` opens markup: a start tag, an end tag, a comment or declaration, or a processing instruction, the branches Python's own `html.parser` takes at a `<`. Any other `<`, and every `&` and `>`, is text, so `AT&T`, `rated <3 by users`, and `5 > 4` are stored as sent. The check is that pattern, not the `nh3` cleaner of module `410`: `nh3` gives `AT&T` back as `AT&amp;T`, so its output cannot tell a tag from plain text. Only new writes are checked: no stored row, no migration, and no import changes. Reason: [issue #171][i171]. |
| `330.17` A non-Latin slug | The route takes any slug, and the brand is found as [module spec 410, decision `410.19`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions) says, so an editor can write to a brand at the address WordPress serves. Reason: [finding `AV`][f-av], [issue #177][i177]. |
| `330.18` A body nested too deeply | Answers `400` with `{"detail": "JSON parse error - nested too deeply"}`. Python stops reading such a body, at about ten thousand levels, with a `RecursionError`, which the framework's parser does not catch, so it was a `500`. The app's parser is the framework's own with that one error turned into a `400`. Reason: [issue #183][i183], [finding `AD`][f-ad]. |
| `330.19` Telling a visible character from one that is not | A value with nothing visible in it answers `400`, naming the key, and writes nothing. The framework trims only what Python's `str.strip` calls white space, so a zero-width space was "not blank" and left an empty line on the card. The check is made from the Unicode category of each character, `unicodedata.category`, not from a list of code points typed by hand. A character shows nothing when its category is `Cc` (control), `Cf` (format: zero-width space, zero-width joiner and non-joiner, byte order mark, soft hyphen, direction marks, tag characters), `Cs` (surrogate), `Co` (private use), `Cn` (unassigned), `Zs` (space), `Zl` (line separator), `Zp` (paragraph separator), `Mn` (nonspacing mark), or `Me` (enclosing mark). The last two are included because such a mark has nothing to attach to when no other character is there, so a lone variation selector or combining accent shows nothing. A value is refused only when every character is in those categories; one visible character, any letter, digit, mark that spaces (`Mc`), punctuation, symbol, or emoji, lets the whole value pass and it is stored exactly as sent, so a family emoji joined with zero-width joiners, a Hindi word with a zero-width joiner, and a Persian word with a zero-width non-joiner keep working. Nothing is stripped or rewritten. What a category cannot tell: a letter or symbol drawn as blank, such as the Hangul filler `U+3164` (`Lo`) and the Braille blank `U+2800` (`So`), has a visible category and passes; a font that draws nothing for a visible category is outside any rule made from the category. Only new writes are checked: no stored row, no migration, and no import changes. Reason: [issue #187][i187]. |

## Design

The key words MUST, MUST NOT, SHOULD, SHOULD NOT, and MAY in this document are to be interpreted as described in RFC 2119.

### Contract

- **`A`**: `Request` -- `PATCH /api/brands/<slug>/`, header `Authorization: Bearer <access token>`, body `{"short_description": "..."}`.
- **`B`**: `200` -- the brand's row, as the list returns it, holding the new short description.
- **`C`**: `400` -- a JSON object with a key named for what was wrong: `short_description`, or the name of a key that is not allowed; or the key `detail` when the body cannot be read as JSON. The brand is unchanged.
- **`D`**: `401` -- carries `WWW-Authenticate: Bearer`. The body MUST NOT say which check failed.
- **`E`**: `403` -- a good token, the wrong role. The brand is unchanged.
- **`F`**: `404` -- no brand has that slug. `405` -- any method but `PATCH` and `OPTIONS`.

### Rules

- **`A`**: `Checks Before Work` -- the token and the role MUST be checked before the body is read or the brand is looked up, so a caller without rights learns nothing about what exists.
- **`B`**: `No Call Out` -- handling this request MUST NOT open a connection to the auth service.
- **`C`**: `No Private Key Here` -- the `web` container MUST mount the key volume read-only and MUST NOT hold any file with a private key.
- **`D`**: `The Key Is Re-Read On Change` -- a new public key file MUST be in use by the next request after it is written.
- **`E`**: `If The Key File Cannot Be Used` -- when the file is missing, unreadable, empty, or holds anything but an RSA public key, the endpoint MUST answer `503` with a fixed body, since no token can be judged; the public endpoints MUST go on answering.

### Option B

Option A is what the decisions say. Option B is taken only if A fails in the build, and taking it is written in the evidence file with what failed.

| Choice | Option A | Option B | What would send us to B |
|--------|----------|----------|-------------------------|
| Noticing a new key (decision `330.6`) | re-read when the file's change time moves | read the file on every request | the change time does not move across the shared volume |
| Getting the key at all (decision `330.6`) | the file in the shared volume | an environment variable the operator fills, with a restart after a rotation | compose will not share the volume read-only |
| The address without its final slash (decision `330.10`) | the route matches both forms | the form without the slash answers `404` in JSON, never a redirect | the framework's router cannot match both forms cleanly |
| Installing the shared library (decision `330.12`) | a wheel built in a stage of the image build | the package folder copied in and installed from its path, at the pinned version | the wheel stage cannot reach `shared/` from the build context |

### Files

```txt
backend/
  requirements.txt             service-auth with the drf extra, pinned
  Dockerfile                   installs the shared library's wheel
  Dockerfile.dockerignore      lets shared/ into the build context
  config/settings.py           the key file, the issuer, the audience
  catalog/
    write_views.py  write_serializers.py  urls.py
    public_key.py              read the key file; read it again when it changes
  tests/acceptance/test_i32_module_330.py
  tests/acceptance/test_i171_write_refuses_numbers_and_html.py   numbers, tags, and plain text (issue #171)
  tests/acceptance/test_i187_write_refuses_invisible_text.py     nothing visible, and joiners among visible text (issue #187)
docker-compose.yml             web mounts the shared key volume read-only; three settings added
README.md                      one section added: get a token and call the protected endpoint
docs/evidence/                 the evidence file for this module's build
```

### Rules For The Build

The rules of [module spec 200][s200-rules] hold here, with the eight of module spec 100 they carry. These are added.

- **`A`**: `What A Test May Use` -- this endpoint and the auth service's two endpoints over HTTP; the operator commands of module `310`; `docker compose stop` and `start` on `auth`; and a key pair of the test's own, to make a token the auth service never signed. A test MUST start `auth` again, pass or fail.
- **`B`**: `Prior Proofs First` -- the probes named in each criterion's Prior proof are asked for before a test is written, and ported where usable.
- **`C`**: `Option B Is Reported` -- taking any Option B is written in the evidence file, with what failed.
- **`D`**: `Earlier Modules Stay Green` -- every sealed test of an earlier module MUST still pass, unchanged.

## Acceptance Criteria

"An editor token" and "a reader token" are access tokens got by logging in to the auth service as an account with that role. Each Given starts with the stack up and one brand, `acme-insurance`, planted as module spec 200 describes.

- **`I32-AC1`**: Given no `Authorization` header, When the endpoint is called with a good body, Then the status is `401`, the response carries `WWW-Authenticate: Bearer`, and the brand is unchanged. Planted fault: the view names no challenge, so the answer is `403`. Prior proof: finding `AM` (run 4 F66; run 6 F36, F37; run 8 A15).
- **`I32-AC2`**: Given the header `Authorization: Bearer not-a-token`, When the endpoint is called, Then the status is `401`. Planted fault: a token that cannot be read is not handled and the answer is `500`. Prior proof: finding `AM` (run 4 F66; run 6 F36, F37; run 8 A15).
- **`I32-AC3`**: Given a reader token, When the endpoint is called with a good body, Then the status is `403` and the brand is unchanged. Planted fault: any caller with a good token is let in. Prior proof: finding `AM` (run 4 F66; run 6 F36, F37; run 8 A15).
- **`I32-AC4`**: Given an editor token, When the endpoint is called with `{"short_description": "Edited by an editor."}`, Then the status is `200`, the row in the answer holds that text, and `GET /api/brands/` shows it too. Planted fault: the body is checked and never saved. Prior proof: finding `AD` (run 4 F47; run 5 F45).
- **`I32-AC5`**: Given a token with an editor's claims that the test signed with its own private key, When the endpoint is called, Then the status is `401` and the brand is unchanged. Planted fault: the signature is not checked. Prior proof: finding `BD` (run 4 F63; run 6 F32; run 7 D31).
- **`I32-AC6`**: Given an editor's refresh token sent as the bearer token, When the endpoint is called, Then the status is `401`. Planted fault: the main app decodes the token itself and does not check its type. Prior proof: finding `AM` (run 4 F66; run 6 F36, F37; run 8 A15).
- **`I32-AC7`**: Given an editor token, When the endpoint is called with `{"short_description": "   "}`, Then the status is `400`, the JSON body has the key `short_description`, and the brand is unchanged. Planted fault: a blank value is saved. Prior proof: finding `AD` (run 4 F47; run 5 F45).
- **`I32-AC8`**: Given an editor token, When the endpoint is called with `{"short_description": "New.", "name": "Renamed"}`, Then the status is `400`, the JSON body has the key `name`, and neither the name nor the short description changed. Planted fault: every field of the model can be written. Prior proof: finding `AD` (run 4 F47; run 5 F45).
- **`I32-AC9`**: Given an editor token, When the endpoint is called with a short description of 501 characters, Then the status is `400` and the brand is unchanged. Planted fault: the length is not checked, and the database's error becomes a `500`. Prior proof: none.
- **`I32-AC10`**: Given an editor token, When `PATCH /api/brands/no-such-brand/` is called with a good body, Then the status is `404` and the body is JSON. Planted fault: a missing brand is not handled and the answer is `500`. Prior proof: none.
- **`I32-AC11`**: Given an editor token, When `PATCH /api/brands/Acme-Insurance/` is called with a good body, Then the status is `200` and the brand `acme-insurance` is changed. Planted fault: the slug is matched exactly, so the answer is `404`. Prior proof: finding `Q` (run 4 F22, F23; run 6 F10, F42).
- **`I32-AC12`**: Given an editor token, When `PATCH /api/brands/acme-insurance` is called with no final slash and redirects are not followed, Then the status is `200` and the brand is changed. Planted fault: the route needs the slash, so the write is answered with a redirect. Prior proof: finding `AV` (run 4 F22; run 5 F14, F44; run 6 F12, F31; run 7 S29).
- **`I32-AC13`**: Given an editor token, When `DELETE /api/brands/acme-insurance/` is called, Then the status is `405` and `GET /api/brands/` still lists the brand. Planted fault: the view is a full model view, which deletes. Prior proof: none.
- **`I32-AC14`**: Given the header `Authorization: Bearer not-a-token`, When `GET /api/brands/` is called, Then the status is `200`. Planted fault: token checking is set for the whole API, so a public request with a broken header is refused. Prior proof: none.
- **`I32-AC15`**: Given an editor token and the `auth` service then stopped, When the endpoint is called with a good body and `GET /api/brands/` is read, Then both answer `200`, and a login attempt gets no answer. Planted fault: the main app asks the auth service about the token on each request. Prior proof: finding `AL` (run 4 F65; run 5 F53 in part; run 6 F35; run 7 D30; run 8 A03, A13).
- **`I32-AC16`**: Given only `web` and `web-db` started, with `auth` never started, When `GET /api/brands/` is read, Then the status is `200`. Planted fault: `web` is declared to depend on `auth`. Prior proof: finding `AL` (run 4 F65; run 5 F53 in part; run 6 F35; run 7 D30; run 8 A03, A13).
- **`I32-AC17`**: Given an editor token, When `rotate_keys` is run in the auth service, the endpoint is called with the old token, and then called with a token from a new login, with `web` not restarted, Then the first answer is `401` and the second is `200`. Planted fault: the public key is read once when `web` starts. Prior proof: none.
- **`I32-AC18`**: Given the stack up, When the key folder inside `web` is listed and a file is written to it, Then it holds one public key file and no file with the words `PRIVATE KEY`, and the write is refused. Planted fault: `web` mounts the auth service's private key volume. Prior proof: finding `BD` (run 4 F63; run 6 F32; run 7 D31).
- **`I32-AC19`**: Given the built `web` image, When its installed packages are listed, Then `service-auth` is there at the version `backend/requirements.txt` pins; and Given that pin changed to a version the wheel is not, When the image is built, Then the build fails. Planted fault: the requirements file names the library with no version. Prior proof: finding `AO` (run 4 F72; run 5 F56; run 8 A20 in part, A21 in part, N09).

## Budget

| Budget | Value |
|--------|-------|
| `test_count_max` | 29 |
| `runtime_seconds_max` | 300 |

- **`A`**: `Where The Numbers Come From` -- 19 criteria, with half again as headroom, rounded up, gives 29 tests. The run time is an estimate, not a measurement: 10 seconds a test, for tests that log in to the auth service, and three that stop it, rotate its keys, or build an image, is 290 seconds, rounded up to the next 30. Only module 100 has been timed, at about 1.8 seconds a test. Both numbers are tuned in a new version of this spec after this module is built. Reason: [D36](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d36-every-module-spec-declares-a-test-budget).

## Not Proven

- **`A`**: `One Column` -- decision `330.9` cannot be seen from outside when one request runs alone. The build shows the `UPDATE` statement of one request in the evidence file.
- **`B`**: `Two Editors At Once` -- no criterion of this module races two writes. [Issue #115][i115] does, in `backend/tests/acceptance/test_i115_idle_connections.py`: two editors save the same brand at the same moment forty times and each is told `200`, one whole text stays, and the name is unchanged (`I115-AC5`); a second test changes another column while editors save and shows no save puts an old copy of it back (`I115-AC6`). The only loss is the one the decision names: the earlier text.
- **`C`**: `An Expired Token` -- no test waits five minutes. The shared library's own criteria prove an expired token is refused and that the adapter answers `401` for it (`I35-AC3` and `I35-AC19` of [module spec 300][s300-ac]), and `I32-AC2` proves a refused token is `401` here.
- **`D`**: `The Five-Minute Window After A Demotion` -- decision `330.14` is a stated cost. It is what the design does, so no criterion calls it a fault; the auth service's criteria prove the next token says `reader`.
- **`E`**: `No Call Out` -- `I32-AC15` shows the endpoint works with `auth` stopped. That it opens no connection when `auth` is up is shown by reading the view.
- **`F`**: `The Missing Key File` -- no criterion holds Rule `E`. A test of [issue #178](https://github.com/flavioespinoza/ca-wp-to-django/issues/178), `backend/tests/acceptance/test_i178_module_330.py`, shows it for a file that is empty, is not a key, or holds a key of another kind. No test takes the file away.
- **`G`**: `An Edit And A Later Import` -- that an edit made here survives the next import is proved in module `220`, with the field set by hand; the two are not run together here.

## Alternatives Considered

- **`A`**: `Ask The Auth Service On Every Request` -- rejected in spec 000: every write would fail whenever the auth service is down ([finding `AL`][f-al]).
- **`B`**: `Token Checking For The Whole API` -- rejected under decision `330.5`: it turns a broken header on a public request into a refusal.
- **`C`**: `A Version Check To Stop A Lost Update` -- considered: an `If-Match` header would refuse the second of two editors. Rejected for one text field: it adds a round trip and a header for a loss that is the earlier draft of the same sentence ([finding `AE`][f-ae]).
- **`D`**: `Accept And Ignore Unknown Keys` -- rejected: a caller who sends `name` and gets `200` believes the name changed.
- **`E`**: `Redirect The Address Without A Slash` -- rejected: a redirected write arrives as a different request or not at all ([finding `AV`][f-av]).

## Change Log

| Date | Version | Change |
|------|---------|--------|
| Dec 13 2026 | v1 | Initial draft: the endpoint, fifteen decisions, an Option B table, nineteen criteria with planted faults and prior proofs. |
| Dec 13 2026 | v2 | Module specs 300 and 310 are merged, so decisions `330.4`, `330.6`, and `330.12` link them. Spec 300 now says its adapter takes the public key as a function (its decision `300.10` and criterion `I35-AC22`), so the Option B row for that choice is removed and decision `330.6` says the function is what the adapter is given. A new Option B row covers installing the shared library's wheel, as in module `310`; the Files list gains the ignore file that must let `shared/` into the build. Both unresolved questions are closed and the section is removed. Status is Active. No criterion changed. |
| Dec 13 2026 | v3 | Added the Budget section the spec method page now requires (item `g1`, D36): at most 29 tests, and at most 300 seconds for one green run. The run time is an estimate until this module is built. No decision and no criterion changed. |
| Dec 15 2026 | v4 | Decision `330.9` says what two editors saving at once get now that the main app serves requests at the same moment: both `200`, one whole text, the other lost with no notice. Not Proven item `B` points to the two tests that race writes ([issue #115][i115]). No criterion of this module and no sealed test changed. |
| Dec 17 2026 | v5 | Decision `330.8` refuses a value that is not a JSON string or that holds an HTML tag or comment, and the new decision `330.16` says how a tag is told from text ([issue #171][i171]). Two blind probes of the finished build found that `123` was saved as "123" and a `script` tag was saved as sent. The eleven cases are in a file of their own, `backend/tests/acceptance/test_i171_write_refuses_numbers_and_html.py`. No criterion of this module and no sealed test changed. |
| Dec 18 2026 | v6 | Merged with the change of issue #171. [Issue #177][i177]: added decision `330.17`, the write endpoint finds a brand with a non-Latin slug. The test is in `backend/tests/acceptance/test_i177_page_and_write_routes.py`. No criterion, no sealed test, and no budget number changed. |
| Dec 18 2026 | v5 | Added decision `330.18` for [issue #183][i183]: a body nested too deeply is a `400`, not a `500` (`backend/config/parsers.py`). Contract item `C` names the body of a `400` for JSON that cannot be read. Test `I183-AC9` in `backend/tests/acceptance/test_i183_server_plumbing.py`. No criterion and no budget number changed. |
| Dec 17 2026 | v5 | For [issue #178](https://github.com/flavioespinoza/ca-wp-to-django/issues/178): Rule `E` covers a key file that is empty or holds anything but an RSA public key, which answered `401` before, and Not Proven item `F` names its test. No criterion and no sealed test changed. |
| Dec 18 2026 | v6 | Decision `330.8` refuses a value with nothing visible in it, and the new decision `330.19` says which characters count as nothing visible: the Unicode categories `Cc`, `Cf`, `Cs`, `Co`, `Cn`, `Zs`, `Zl`, `Zp`, `Mn`, and `Me`, read with `unicodedata.category`, never a typed list; text with a visible character among them is stored as sent ([issue #187][i187]). A probe of the finished build found that a zero-width space was saved as an empty line. The thirteen cases are in a file of their own, `backend/tests/acceptance/test_i187_write_refuses_invisible_text.py`. No criterion of this module and no sealed test changed. |

[i177]: https://github.com/flavioespinoza/ca-wp-to-django/issues/177
[s000-0]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#0-across-the-whole-build
[s000-4]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#4-api-contract
[s000-7]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#7-service-boundary
[s000-8]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#8-shared-library
[s200-rules]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#rules-for-the-build
[f-q]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-q
[f-t]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-t
[f-ad]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ad
[f-ae]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ae
[f-ak]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ak
[f-al]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-al
[f-am]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am
[f-ao]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ao
[f-av]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-av
[f-bd]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bd
[s300]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
[s300-ac]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#acceptance-criteria
[s310]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
[d8]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d8-no-token-is-401-the-wrong-role-is-403
[s100]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions
[i115]: https://github.com/flavioespinoza/ca-wp-to-django/issues/115
[i171]: https://github.com/flavioespinoza/ca-wp-to-django/issues/171
[i183]: https://github.com/flavioespinoza/ca-wp-to-django/issues/183
[i187]: https://github.com/flavioespinoza/ca-wp-to-django/issues/187
[d42]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d42-silent-connections-meet-threads-and-the-limit-is-written-down
