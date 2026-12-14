# How Each Criterion Is Proven

**File:** `docs/DOC__ca-wp-to-django--how-each-criterion-is-proven.md`

v1.1.1 | Sun Dec 13 2026 - 09:05 PM (MST)

Every module in this repository is built against a spec whose acceptance criteria each carry an id, such as `I26-AC1`. This page says, once, what proves each criterion and where a reviewer finds that proof. Each build's pull request links here instead of repeating it. See: [issue #70](https://github.com/flavioespinoza/ca-wp-to-django/issues/70).

## The Test Is The Proof

- **`A`**: `One Test Per Criterion` -- every criterion has exactly one acceptance test, named for it: `I26-AC1` is proven by `test_i26_ac1_...` in [`backend/tests/acceptance/test_i26_module_200.py`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/backend/tests/acceptance/test_i26_module_200.py#L251).
- **`B`**: `It Runs Against The Live Stack` -- each test calls the running Docker stack from outside, the way a client would, and plants its own rows first. Anyone who clones the repository can run every test (the README says how).
- **`C`**: `Where An Audit Check Existed, The Test Re-Runs It` -- before any code was written, an audit probed the old WordPress site and the target stack. Where a criterion names that audit's earlier check as its Prior proof, the test is a port of it: the same check, re-run here. Where the audit never checked the criterion, the test is new. Each evidence row says which.

## Why The Audit's Raw Runs Are Not Linked

- **`D`**: `They Live In Private Records` -- the audit's raw runs (every command and its output) are kept in private records outside this repository. A link to them would not open for a reviewer.
- **`E`**: `A Copy Would Prove Nothing` -- a pasted command and its output is only text; a reader cannot tell it was ever run. The test that re-runs the check is the proof that can be run.
- **`F`**: `What Is Public` -- the [audit report](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md) is in this repository, with an anchor for every finding (for example [finding `T`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-t)).

## Three Public Links Per Row

Every row of a module's evidence table links to three things, all in this repository:

- **`G`**: `The Criterion` -- its line in the module's spec, for example [`I26-AC1`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#L183).
- **`H`**: `The Test` -- its function's line in the test file, as in item `A`.
- **`J`**: `The Audit Finding` -- when the test is ported, the finding's anchor in the audit report, as in item `F`.

## The Shape Of Full Coverage

Each rule below holds for every built module and is checked by a command whose output the build's evidence file or pull request records.

- **`K`**: `Every Criterion Has A Test` -- `scripts/trust-gates/check-evidence.py` reads every criterion id in the spec and fails if one is missing from the evidence table. For module 200 it printed `evidence ok: 22/22 criteria verified` ([pull request #67](https://github.com/flavioespinoza/ca-wp-to-django/pull/67), Gates item `D`).
- **`L`**: `Every Test Failed First, Then Stayed Sealed` -- the tests are committed before the code, while they fail (the red commit), and are never changed after. Module 200's red commit [`71525e4`](https://github.com/flavioespinoza/ca-wp-to-django/commit/71525e4) printed `22 failed in 18.85s`; `git diff 71525e4 -- backend/tests` was empty when the build finished.
- **`M`**: `Every Test Catches A Planted Fault` -- each criterion names a fault; the build applies it, sees its test fail, and removes it. The evidence file records each fault as applied and the line that failed.
- **`N`**: `Earlier Modules Stay Green` -- every build runs the whole suite, so a new module cannot break an old one. After modules 100 and 200, the suite printed `30 passed in 35.29s`.
- **`P`**: `What No Test Can Show Is Listed` -- each evidence file ends with a Not Proven list, for things a passing test cannot show, such as the SQL a request runs, read and recorded by hand ([module 200's evidence](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/evidence/EVIDENCE__ca-wp-to-django--module-200--2026-12-13.md)).

## Run It Yourself

Every proof on this page can be re-run from a fresh clone with Docker and Python 3.13. The same commands are in the [README](../README.md#run-the-proofs-yourself). The tests empty the catalog in `web-db`, so run them only on a stack whose rows do not matter.

Start the stack:

```bash
git clone https://github.com/flavioespinoza/ca-wp-to-django.git
cd ca-wp-to-django
cp .env.example .env
make up
```

Run every acceptance test, one per criterion, against the running stack:

```bash
cd backend
python3.13 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest tests/acceptance
cd ..
```

Run the gates for one module, module 200 here (its red commit is `71525e4`):

```bash
python3 scripts/trust-gates/check-evidence.py \
  --spec docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md \
  --evidence docs/evidence/EVIDENCE__ca-wp-to-django--module-200--2026-12-13.md \
  --repo . --red-commit 71525e4 --test-dir backend/tests/acceptance/test_i26_module_200.py
python3 scripts/trust-gates/check-docstrings.py
git diff 71525e4 -- backend/tests/acceptance/test_i26_module_200.py
```

The first prints `evidence ok: 22/22 criteria verified`, the second `docstrings ok: ... files checked`, and the `git diff` prints nothing: the sealed test file is unchanged since its red commit.

## Change Log

| Date | Version | Change |
|------|---------|--------|
| Dec 13 2026 | v1.1.1 | The evidence gate is pointed at the module's own test file: run on the whole folder, it flagged the later module 210 test file as a change since module 200's red commit (issue #73). Links the README section. |
| Dec 13 2026 | v1.1.0 | A Run It Yourself section with the commands in code blocks (review on pull request #71). |
| Dec 13 2026 | v1.0.0 | First version ([issue #70](https://github.com/flavioespinoza/ca-wp-to-django/issues/70)). |
