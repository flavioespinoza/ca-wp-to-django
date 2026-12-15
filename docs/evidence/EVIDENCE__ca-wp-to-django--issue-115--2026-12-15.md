# Evidence: Issue 115, One Silent Connection Froze The Main App

**File:** `docs/evidence/EVIDENCE__ca-wp-to-django--issue-115--2026-12-15.md`

v1 | Tue Dec 15 2026 - 08:46 AM (MST)

Issue `#115`, branch `issue-115-idle-connection-freeze`, from `issue-111-scss-theme-names` at `40c8053`. Decision [D42](../logs/LOG__ca-wp-to-django--decisions.md#d42-silent-connections-meet-threads-and-the-limit-is-written-down). Specs: [100](../specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#silent-connections) v5, [310](../specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions) v4, and [330](../specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions) v4. Documents `7cdca9b`. Red commit `5dd940c`. Code commit `42ad142`.

## Commands

- **`A`**: `Where It Ran` -- a git worktree with its own compose project (`ca-pr115`), on Docker. The two sets of workers were changed inside the image, and each planted fault was built into the image and run on the real stack, then removed.
- **`B`**: `Before` -- on the stack as the branch started, from the host: `/brand/` on the main app took `31.66` seconds with 1 silent connection open and gave no answer in `45` seconds with 20. The auth service's `/healthz/` took `0.20` seconds with 1 and gave no answer in `45` seconds with 20: two plain workers are held by two silent connections, and one is not enough to hold them both.
- **`C`**: `After` -- the same, three tries each, slowest answer in seconds, with the number of tries that answered `200` in under 1 second. Command: `MEASURE_TRIES=3 python3 -I scripts/idle-connections/measure.py localhost:8000 /brand/ 1 6 15 20`, and `localhost:8001 /healthz/` for the auth service. Main app: 1 silent `0.13`, 6 silent `0.01`, 15 silent `0.14`, all `3/3`; 20 silent `4.00`, `2/3`. Auth service: `0.21`, `0.02`, `0.01`, all `3/3`; 20 silent `4.01`, `2/3`. Twenty is past the written limit and is not promised.
- **`D`**: `Red` -- `I115-AC1` to `I115-AC4` fail on the plain workers. The main app's old line is the planted fault `plain-web`, the auth service's old line is `plain-auth`: `plain-web` gave `3 failed` (`AC1` `30.98 s`, `AC2` and `AC4` no answer), and `plain-auth` gave `2 failed` (`AC3` and `AC4`, no answer). `I115-AC5` and `I115-AC6` pass on the plain workers, because one worker that serves one request at a time cannot race two writes. They exist for the threaded server, and the faults below show they can fail.
- **`E`**: `The Number` -- `scripts/idle-connections/measure.py` on five gunicorn settings. The table is in [D42](../logs/LOG__ca-wp-to-django--decisions.md#d42-silent-connections-meet-threads-and-the-limit-is-written-down). Chosen: `--workers 2 --threads 16`.
- **`F`**: `Green` -- `backend/.venv/bin/pytest backend/tests/acceptance/test_i115_idle_connections.py`: `6 passed in 33.61s`.
- **`G`**: `The Seal` -- `git diff --name-only 5dd940c..HEAD -- backend/tests/acceptance/test_i115_idle_connections.py` prints nothing: the test was not changed after its red commit.
- **`H`**: `Everything Else` -- the list after the table of what two editors get, below.

## Table

| Criterion | Failed before | Passes now | Caught its fault | Test | Planted fault, as applied | Fault run output (one line) |
|-----------|---------------|------------|------------------|------|---------------------------|-----------------------------|
| [`I115-AC1`](../specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#silent-connections) | yes | yes | yes | [`test_i115_idle_connections.py`](../../backend/tests/acceptance/test_i115_idle_connections.py#L174) | `--workers 2 --threads 16` taken out of `backend/entrypoint.sh`: one plain worker | `http://localhost:8000/brand/ took 30.98 s with 1 silent connection(s) open; the limit is 1.0 s` |
| [`I115-AC2`](../specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#silent-connections) | yes | yes | yes | [`test_i115_idle_connections.py`](../../backend/tests/acceptance/test_i115_idle_connections.py#L184) | the same | `/brand/ got no answer with 6 silent connection(s) open` |
| [`I115-AC3`](../specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions) | yes | yes | yes | [`test_i115_idle_connections.py`](../../backend/tests/acceptance/test_i115_idle_connections.py#L194) | `--threads 16` taken out of `authservice/entrypoint.sh`: two plain workers | `/healthz/ got no answer with 6 silent connection(s) open` |
| [`I115-AC4`](../specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#silent-connections) | yes | yes | yes | [`test_i115_idle_connections.py`](../../backend/tests/acceptance/test_i115_idle_connections.py#L204) | `--threads 8` in both entrypoints, run ten times, asking for 8 pages together | `http://localhost:18165/brand/ took 4.25 s with 15 silent connection(s) open; the limit is 1.0 s`; all ten runs failed, eight on the main app and two on the auth service. The test as it was (1 page) passed 2 of 8 runs with this fault, as a reviewer measured. On the right threads, 10 of 10 runs passed |
| [`I115-AC5`](../specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions) | no: passes on plain workers | yes | yes | [`test_i115_idle_connections.py`](../../backend/tests/acceptance/test_i115_idle_connections.py#L388) | two, one at a time: the view joins the new text to the old one; the view keeps the text in a class attribute that every thread shares (set before the brand is looked up, read when it is saved). Three runs of the first, ten of the second | `round 0: acme-insurance stored 'Acme Insurance short description. Round 0, acme-insurance, editor 1, ...', which is neither of [...]` for the first; `round 0: acme-insurance stored 'Round 0, beta-insurance, editor 0, ...', which is neither of [...]` for the second. All ten runs failed for the shared attribute, in round 0 or round 1 |
| [`I115-AC6`](../specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions) | no: passes on plain workers | yes | yes | [`test_i115_idle_connections.py`](../../backend/tests/acceptance/test_i115_idle_connections.py#L433) | three, one at a time: `brand.save()` with no `update_fields`; `name` and `website_url` added to `update_fields`; `seo_title` changed and added to `update_fields` | `78 of 502 headquarters were overwritten by a save` for the first two; `a save changed 'seo_title': it was 'Acme Insurance SEO title' and is 'Acme Insurance SEO titlexxx...'` for the third |

## What Two Editors Saving At Once Get

- **`A`**: `Both Are Told 200` -- four `PATCH` requests at the same moment, two for each of two brands, forty times: every one answered `200` (`I115-AC5`).
- **`B`**: `One Whole Text Stays` -- each brand's stored short description was, every time, exactly one of the two texts sent for that brand, never a blend, never a text meant for the other brand, and never an error. The names did not change and its time of change moved forward.
- **`C`**: `The Other Text Is Lost` -- the last write wins, as decision `330.9` already said, and the editor whose text lost is told nothing. An `If-Match` check was considered and rejected for one short field (module spec 330, Alternatives Considered, item `C`).
- **`D`**: `Nothing Else Is Written` -- while editors saved, another process changed the brand's headquarters, name, and website address every few milliseconds and read each change back: no save overwrote one. After the saves, every other column of the brand (all of them but the short description and the time of the change) is read back and equals what was planted (`I115-AC6`). Three faults were planted and each is caught: the whole row saved (`78 of 502` changes overwritten in the run recorded here), a save that also writes the name and the website address (caught by the same count), and a save that also writes the SEO title, which no other column watches and only the read-back sees (`a save changed 'seo_title'`).

## Everything Else

Every command of the README section Run The Proofs Yourself, run on this branch, in its order, on the running stack:

- **`A`**: `Lint` -- Ruff in `backend` and in `authservice`: `All checks passed!` and `39 files already formatted`, `27 files already formatted`.
- **`B`**: `Backend` -- modules 100 to 410 and this issue's six: `123 passed in 434.46s`. Before this issue it was `117`.
- **`C`**: `Auth` -- `33 passed in 185.95s`.
- **`D`**: `Shared Library` -- `18 passed, 1 deselected` and `6 passed`, then the README test `1 passed`.
- **`E`**: `Stylesheet` -- `compile_scss` exit `0`; module 400 host `pass 2`, the compile test `pass 5`, the container run `pass 12`.
- **`F`**: `Brand List` -- the unit test `pass 3`; the browser run `pass 4`, `pass 16`, `pass 5`, and `pass 1`.
- **`G`**: `The Swap` -- `36 pairs of pictures compared, 0 differ`, `1138 WordPress elements read, 938 listed differences, 0 unlisted`, `21 elements hovered on each site, 0 differences`, and the issue `#106` tests `pass 2`.
- **`H`**: `The Gates` -- the evidence gate on every module: `8/8`, `22/22`, `19/19`, `23/23`, `18/18`, `15/15`, `13/13`, `26/26` as the README lists them, exit `0`; `check-docstrings.py`: `docstrings ok: 135 files checked`; `check-specs.py --all`: `specs ok: 18 files checked`; `check-proof-links.py`: `proof links ok: 57 audit rows, 242 evidence rows verified`.
- **`I`**: `Not Changed` -- no sealed test of any module changed, and no criterion of any module's table: the six criteria of this issue live in this file and in `backend/tests/acceptance/test_i115_idle_connections.py`.
- **`J`**: `The README Test` -- `backend/tests/acceptance/test_i28_module_500.py`, which makes a fresh clone and runs every command block: `16 passed in 1035.69s`. The first run failed `1 failed, 15 passed`: the README said `pass 11` for module 400's container run, which prints `pass 12` since that module's test `I31-AC14` was added before this issue. The README line is changed to `pass 12` in its own commit, `1c2e5c9`.

## Not Proven

- **`A`**: `More Than 15` -- the written limit is 15. At 20 silent connections the main app and the auth service each had a try of 3 that took about 4 seconds on the running stack. Past 15 the answer depends on how the connections spread over the two workers.
- **`B`**: `A Client That Never Stops` -- a client that opens connections without end gets past any number of threads, and so does a connection that sends its first byte and then stops: the threaded worker sets no time limit after the first byte, so that connection holds its thread until the client closes it. Measured: 32 such connections left 4 of 5 page requests without an answer for 20 seconds on both services, and 15 of them did no harm. The time limit is the proxy's work; the README says so, and none is installed here.
- **`C`**: `The Spread Over Workers` -- no test chooses which worker takes a connection. The limit of 15 is the number that holds whichever one does, and the faults show a lower number does not.
- **`D`**: `One Browser` -- the silent connections are plain sockets. A browser's own pre-connection was not driven.
- **`E`**: `Database Connections` -- 2 workers of 16 threads may hold up to 32 database connections at once for each service. No test counts them.
- **`F`**: `The Second Worker` -- no test needs the second worker. `--workers 1 --threads 16` passes `I115-AC1` to `I115-AC6`, because 15 silent connections leave one thread free in a single worker of 16 as well. The second worker is there for the reason in D42 (a crash or a long task in one does not take the other with it), and nothing here shows that either. A count of the gunicorn processes in each container would show the two workers, but it would test the command line and not what a visitor gets, so it was not added.
