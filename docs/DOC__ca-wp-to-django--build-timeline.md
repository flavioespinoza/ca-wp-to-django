# The Build Timeline

**File:** `docs/DOC__ca-wp-to-django--build-timeline.md`

v1.2.0 | Tue Dec 15 2026 - 12:54 PM (MST)

This page is step G of the plan, issue [#9](https://github.com/flavioespinoza/ca-wp-to-django/issues/9): the timeline that exists before any more code is written. It gives the order of the eleven builds still to come, what each one needs built before it, and what every build must pass. It holds no dates and no estimates of how long a build takes: order and dependencies only.

## Where The Build Stands

- **`A`**: `One Module Is Built` -- module `100`, the skeleton of the main app, merged in pull request [#22](https://github.com/flavioespinoza/ca-wp-to-django/pull/22).
- **`B`**: `Every Spec Is Written` -- the cover sheet lists the canonical spec and twelve module specs, all Active. The eleven not yet built hold 217 acceptance criteria between them.
- **`C`**: `Who Builds` -- the Blacksmith agent, [`.claude/agents/blacksmith.md`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/.claude/agents/blacksmith.md), whose model is set there to Opus 5.5. The Architect reviews each build read-only. The lead reviews and merges every pull request.

## Before The First Build

Three things are still open, and each comes before module `200` is started.

- **`A`**: `The Spec Gate And The Blind First Reader` -- issue [#49](https://github.com/flavioespinoza/ca-wp-to-django/issues/49). A script that checks every spec and decision log change, including a new spec against the criteria of specs already merged, and a blind reviewer that reads every pull request before the lead does. The issue places it "before the first module build".
- **`B`**: `The Issue Format And The Initial Prompt` -- issue [#56](https://github.com/flavioespinoza/ca-wp-to-django/issues/56). Two directive specs, one for how an issue is written and one for the initial prompt an issue carries for the agent who does the work. Once they are merged, each of the eleven module issues below gains its initial prompt for the Blacksmith before its build starts.
- **`C`**: `The Docstring Gate's Issue` -- issue [#52](https://github.com/flavioespinoza/ca-wp-to-django/issues/52) is still open, while the gate itself is merged in pull request [#54](https://github.com/flavioespinoza/ca-wp-to-django/pull/54) and passes on the code built so far (see the next section). The issue is closed or its remaining work is named.

## What Every Build Must Pass

Every module build goes through the same steps, in this order. Steps `B` to `G` come from the build rules of [module spec 100](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#rules-for-the-build), which every later spec carries forward, and from [the spec method page](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--directive--spec-format.md). The gates are the scripts in [`scripts/trust-gates/`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/scripts/trust-gates/test-trust-gates.sh).

- **`A`**: `Canary Migration Check` -- with the stack up on a database whose rows do not matter (module `200` tests run `manage.py flush`) and before writing any test, apply only the module's new migration (`docker compose exec -T web python manage.py migrate <app> <migration>`) and run every earlier sealed suite (`cd backend && .venv/bin/pytest tests/acceptance/test_*.py`); if one breaks, stop and report (issue [#81](https://github.com/flavioespinoza/ca-wp-to-django/issues/81)).
- **`B`**: `Its Own Issue, Branch, And Pull Request` -- the module's issue is in the table below. Work lands on a branch named for it and reaches `main` only through a pull request the lead approves.
- **`C`**: `Prior Proofs First` -- the audit probes named in the criteria's `Prior proof` fields are asked for before a test is written, and ported where they can be used.
- **`D`**: `Tests First, Red` -- one test for every criterion, named for its ID, written before the code and committed while failing. Each failure is a failed assertion, not a test that could not run.
- **`E`**: `Green, With The Seal Kept` -- the code is written until the tests pass. The test files are not changed after the red commit.
- **`F`**: `Every Fault Planted` -- each criterion's planted fault is applied, its test is seen to fail, and the fault is removed.
- **`G`**: `The Evidence File` -- in `docs/evidence/`: one row for each criterion (failed before, passes now, caught its fault), a Not Proven list, and any Option B that was taken, with what failed ([D25](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d25-every-spec-names-an-option-b-starting-with-spec-400)).
- **`H`**: `Earlier Modules Stay Green` -- every sealed test of every module built before it still passes, unchanged.
- **`J`**: `The Evidence Gate` -- [`check-evidence.py`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/scripts/trust-gates/check-evidence.py), given the spec, the evidence file, the red commit, and the module's own test file (`--test-dir` pointing to that file): every criterion has a full row or a Not Proven line, and no test file changed after the red commit.
- **`K`**: `The Test Budget` -- [`test-budget.py`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/scripts/trust-gates/test-budget.py), given the spec: the number of tests and the time of one green run are both at or under the two numbers in the spec's `Budget` section ([D36](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d36-every-module-spec-declares-a-test-budget)).
- **`M`**: `The Docstring Gate` -- [`check-docstrings.py`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/scripts/trust-gates/check-docstrings.py): every Python module, class, and function under `backend/`, `authservice/`, and `shared/` has a doc comment with a `See:` link to a heading that exists in this repository ([spec 000, row `0.6`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#0-across-the-whole-build)).
- **`N`**: `The Code Checks` -- `ruff check .` and `ruff format --check .` both pass ([D18](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d18-ruff-is-the-gate-pytest-runs-the-tests)). The front-end modules add their own: the checks of [D24](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d24-front-end-checks-run-on-nodes-test-runner-and-postcss) for the stylesheet, and the type check and the headless browser of [D31](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d31-the-brand-list-is-checked-in-a-headless-browser) for the component.
- **`O`**: `One Retry, Then The Lead` -- a gate that fails is run through [`retry-gate.py`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/scripts/trust-gates/retry-gate.py): one more try is allowed, and a second failure goes to the lead. The build does not keep trying.
- **`P`**: `The Blind Reviewer` -- a reviewer that sees only the spec and the diff, set up by [`blind-review-worktree.py`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/scripts/trust-gates/blind-review-worktree.py) and held to that by [`blind-review-guard.py`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/scripts/trust-gates/blind-review-guard.py). Its findings go on the pull request before the lead reads it.
- **`Q`**: `The Lead's Review` -- the lead reviews the pull request and merges it. The merge closes the module's issue.
- **`R`**: `The Budget Is Tuned` -- after the merge, the measured count and run time go into a new version of the module's spec, replacing the estimate ([D36](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d36-every-module-spec-declares-a-test-budget)).
- **`S`**: `Browser Comparison And Visual Check` -- a module that draws pages is not done until its pages are compared with the known good ones in a browser, and a person has looked ([issue #112](https://github.com/flavioespinoza/ca-wp-to-django/issues/112)).

Run on `main` as this page is written, the gates' own tests print `trust-gates tests: 16 passed, 0 failed`, and the docstring gate prints `docstrings ok: 7 files checked`.

## The Order

One build at a time, in this order. A build starts only after the one before it is merged, because step `G` reruns every earlier module's sealed tests.

| Step | Module | Issue | Criteria | Budget | Needs built first | Why it sits here |
|------|--------|-------|----------|--------|-------------------|------------------|
| 1 | [`200` Catalog Models And Brand List Endpoint](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md) | [#26](https://github.com/flavioespinoza/ca-wp-to-django/issues/26) | 22 | 33 tests, 180 seconds | `100` | The models and the list endpoint. Everything in the 200 series, the write endpoint, the pages, and the component read these tables or this endpoint. |
| 2 | [`210` Top Review Snippet](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md) | [#37](https://github.com/flavioespinoza/ca-wp-to-django/issues/37) | 19 | 29 tests, 150 seconds | `200` | Adds `top_review` to each row of the list, and the one function that cuts text to words. |
| 3 | [`220` WordPress Content Import](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md) | [#36](https://github.com/flavioespinoza/ca-wp-to-django/issues/36) | 23 | 35 tests, 540 seconds | `200`, `210` | Fills the tables from WordPress. It uses the snippet function of module 210 for the short description. |
| 4 | [`300` Shared Auth Library](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md) | [#35](https://github.com/flavioespinoza/ca-wp-to-django/issues/35) | 22 | 33 tests, 330 seconds | none | The shared library stands alone: its tests need neither Django project. |
| 5 | [`310` Auth Service](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md) | [#34](https://github.com/flavioespinoza/ca-wp-to-django/issues/34) | 18 | 27 tests, 270 seconds | `300` | Issues tokens to the library's contract and installs the library's wheel. |
| 6 | [`320` Account Import](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md) | [#33](https://github.com/flavioespinoza/ca-wp-to-django/issues/33) | 15 | 23 tests, 360 seconds | `310`; after `220` | Creates accounts in the auth service. It tests against a scratch database the way module 220 does, and its Option B follows what that build found. |
| 7 | [`330` Protected Write Endpoint](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md) | [#32](https://github.com/flavioespinoza/ca-wp-to-django/issues/32) | 19 | 29 tests, 300 seconds | `200`, `210`, `300`, `310` | The write endpoint answers with a row of the list, checks tokens with the library, and reads the auth service's public key. |
| 8 | [`400` SCSS Source Tree](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md) | [#31](https://github.com/flavioespinoza/ca-wp-to-django/issues/31) | 13 | 20 tests, 120 seconds | none | The stylesheet stands alone: it compiles in its own container. |
| 9 | [`410` Server-Rendered Pages](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md) | [#30](https://github.com/flavioespinoza/ca-wp-to-django/issues/30) | 26 | 39 tests, 210 seconds | `200`, `210`, `400` | The pages read the tables, use the snippet function, and carry the classes of the stylesheet. |
| 10 | [`420` BrandList Component](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md) | [#29](https://github.com/flavioespinoza/ca-wp-to-django/issues/29) | 26 | 39 tests, 390 seconds | `200`, `210`, `400`, `410` | The component reads the list endpoint and lives on a page that shares the header, the navigation, and the stylesheet of module 410. |
| 11 | [`500` README And Run Book](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md) | [#28](https://github.com/flavioespinoza/ca-wp-to-django/issues/28) | 15 | 23 tests, 3600 seconds | every other module | The README is proved by running every command in it on a fresh clone. |

The order is the order of the spec numbers. The specs were numbered in build order, and the script that wrote this page checked that every module's needs come before it in the table.

## What May Move, And What May Not

- **`A`**: `Two Modules Stand Alone` -- `300` and `400` need nothing but module `100`. Either may be pulled forward if a build ahead of it is blocked.
- **`B`**: `Chains Stay In Order` -- `200`, `210`, `220` in that order; `300`, `310`, `320`, `330` in that order; `400`, `410`, `420` in that order.
- **`C`**: `Three Modules Wait On Two Series` -- `330` waits on `210` and `310`. `410` waits on `210` and `400`. `320` waits on `220` as well as `310`.
- **`D`**: `The README Is Last` -- `500` is built after every other module is merged, and the lead writes his own part of it then.
- **`E`**: `Build In Parallel, Merge In Sequence` -- modules may be built in parallel, but they merge one at a time, because success is sequential, not simultaneous ([#88](https://github.com/flavioespinoza/ca-wp-to-django/issues/88)). Before its review is final, each pull request merges the latest `main` and reruns its tests, and a module that changes a shared file is reviewed on that updated branch.
- **`F`**: `Catch Up Before You Hand Off` -- in every step `A` question set, name the shared files the module touches and run `gh pr list --state open` to flag overlap; if two builds need the same file, the second one waits. Before handing a pull request back or marking it ready, run `git fetch origin` and `git rev-list --count HEAD..origin/main`; if `main` moved, merge it (never rebase a pushed branch), confirm the shared files show only this module's additions, and rerun the tests and gates, because a review only counts on the branch that will actually merge.

## Open Items

Each of these becomes an issue of its own. None blocks module `200`.

- **`A`**: `The README Does Not Yet Point To The Story` -- module spec 500's decision `500.11` lists what the README links under How This Was Built. [The story of how the method improved](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--how-the-method-improved.md) is not in that list, and issue [#48](https://github.com/flavioespinoza/ca-wp-to-django/issues/48) asks for the README to link it. One line in a new version of spec 500.
- **`B`**: `The Cross-Spec Check Is Not On The Method Page` -- reading a new spec against the criteria of earlier specs caught every trap so far, and issue [#49](https://github.com/flavioespinoza/ca-wp-to-django/issues/49) turns it into a gate. The spec method page does not yet state it as a rule.
- **`C`**: `Ids In The Gate Files` -- the files in `scripts/trust-gates/` carry ids that start `I24-` and the words "issue #24" from their first build. In this repository that number is pull request [#24](https://github.com/flavioespinoza/ca-wp-to-django/pull/24), which is about something else. The ids are renamed, or a line in the files says where they come from.
- **`D`**: `Doc Comments Outside Python Have No Gate` -- the docstring gate reads Python only. The stylesheet partials and the component's TypeScript also owe a doc comment with its reason, by spec 000 row `0.6`, and nothing checks them yet.
- **`E`**: `One Sentence In The Story Is Now Out Of Date` -- the story says the order in which a build runs the gates "is part of the build timeline, which is not yet written". This page is that timeline.
