# How The Method Improved During The Build

**File:** `docs/DOC__ca-wp-to-django--how-the-method-improved.md`

v1.4.0 | Tue Dec 15 2026 - 12:54 PM (MST)

This page tells how the way of writing specs and building from them got stronger while this take-home was being built. It is the story of one day, Dec 13 2026. Every claim links to a commit, a pull request, or a decision log entry in this repository, or shows a command and what it printed. Where something is not yet proven, the last section says so.

## The Method, In Short

A module starts as a spec. The spec lists acceptance criteria, each one a single Given, When, Then line checked from outside, each with an ID and one fault its test must catch. The tests are written first and must fail. They are then sealed: no edit to make the code fit. The code is written until they pass. Each planted fault is put in, seen to be caught, and taken out. An evidence table records all of it, and a Not Proven list says what the tests do not show. The rules are on [the spec method page](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--directive--spec-format.md).

## The Method Page, Version By Version

The method page changed five times in one day. Each change was forced by something that came up in the work.

| Version | What it added | What forced it | Record |
|---------|---------------|----------------|--------|
| `v1` | The numbered spec set. Criteria as one Given, When, Then line each, with one ID each. One planted fault for every criterion. Every decision linked to its reason. | No spec could be written until the format was fixed. | Commit [`e92f5eb`](https://github.com/flavioespinoza/ca-wp-to-django/commit/e92f5eb), pull request [#14](https://github.com/flavioespinoza/ca-wp-to-django/pull/14). The linked reason comes from [D5](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d5-deltas-findings-reworked-for-people-and-the-reason-behind-every-line-of-code). |
| `v2` | The `Prior proof` field: each criterion names the audit finding, with its run and claim ids, that already covers the same behavior, or says `none`. | The audit had already shown many of the behaviors the specs ask for. With no field for it, every test would be written as if nothing were known. | Commit [`0a5cfec`](https://github.com/flavioespinoza/ca-wp-to-django/commit/0a5cfec), pull request [#27](https://github.com/flavioespinoza/ca-wp-to-django/pull/27). |
| `v3` | Where a module's interface is not HTTP, a criterion may be checked through a function call, or a command with its exit code. | Two kinds of module have no HTTP interface: the shared library is called, and the imports are run. | Commit [`ee3c02c`](https://github.com/flavioespinoza/ca-wp-to-django/commit/ee3c02c), pull request [#27](https://github.com/flavioespinoza/ca-wp-to-django/pull/27). |
| `v4` | An `Option B` section: a named fallback for every choice that rests on a tool or a boundary not yet run here, with what would trigger it. | The review of pull request [#38](https://github.com/flavioespinoza/ca-wp-to-django/pull/38): the spec for the SCSS tree rested on one tool with no second plan. | Commit [`3090e32`](https://github.com/flavioespinoza/ca-wp-to-django/commit/3090e32), [D25](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d25-every-spec-names-an-option-b-starting-with-spec-400). |
| `v5` | A `Budget` section in every module spec: the most tests the module may have, and the longest one green run may take. | The four trust gates arrived in the middle of the build, and one of them reads those two numbers. | Commit [`7dfbf63`](https://github.com/flavioespinoza/ca-wp-to-django/commit/7dfbf63), pull request [#50](https://github.com/flavioespinoza/ca-wp-to-django/pull/50), [D36](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d36-every-module-spec-declares-a-test-budget). |

Versions 1 to 3 have no decision log entry of their own. Their record is the commit and the page's own change log.

## Module 100, The Proof Of Method

One module was built before the rest of the specs were written, to see whether the method holds: the skeleton of the main app.

- **`A`**: `The Spec` -- commit [`ebbe874`](https://github.com/flavioespinoza/ca-wp-to-django/commit/ebbe874): ten decisions and eight criteria, each with its planted fault.
- **`B`**: `Red` -- commit [`02bbd7f`](https://github.com/flavioespinoza/ca-wp-to-django/commit/02bbd7f): the eight tests, written first. [The evidence file](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/evidence/EVIDENCE__ca-wp-to-django--module-100--2026-12-13.md#commands) records `8 failed in 241.90s`, and says each failure was a failed assertion and never a test error.
- **`C`**: `Green` -- commit [`8b9d080`](https://github.com/flavioespinoza/ca-wp-to-django/commit/8b9d080): the code. The same file records `8 passed in 14.43s`.
- **`D`**: `Evidence` -- commits [`8797d28`](https://github.com/flavioespinoza/ca-wp-to-django/commit/8797d28) and [`4ce872a`](https://github.com/flavioespinoza/ca-wp-to-django/commit/4ce872a): [the table](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/evidence/EVIDENCE__ca-wp-to-django--module-100--2026-12-13.md#table), one row for each criterion, with the fault as it was applied and the line the test printed when it caught it. The second commit adds a fault for `I19-AC2` that the spec had not declared.
- **`E`**: `Merged` -- pull request [#22](https://github.com/flavioespinoza/ca-wp-to-django/pull/22), with commit [`24b80cf`](https://github.com/flavioespinoza/ca-wp-to-django/commit/24b80cf), which pins every package the image installs.
- **`F`**: `The Build Corrected The Spec` -- commit [`22750d2`](https://github.com/flavioespinoza/ca-wp-to-django/commit/22750d2), pull request [#24](https://github.com/flavioespinoza/ca-wp-to-django/pull/24): the spec was brought in line with what the build found. One finding became a decision of its own, [D17](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d17-gunicorns-control-socket-is-off).

After pull request [#22](https://github.com/flavioespinoza/ca-wp-to-django/pull/22), no more of the product was built. Pull requests [#27](https://github.com/flavioespinoza/ca-wp-to-django/pull/27) and [#38](https://github.com/flavioespinoza/ca-wp-to-django/pull/38) to [#47](https://github.com/flavioespinoza/ca-wp-to-django/pull/47) hold only specs and decision log entries: every remaining module spec was written and merged before the next build. The next section shows why that order paid for itself.

## Traps Caught Before Code

A sealed test cannot be edited to fit later code. So a criterion written too tightly in one spec becomes a wall for a later module. Two such walls were found while the later specs were being written, before any test for them existed.

- **`A`**: `I26-AC3` -- [module spec 200](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#change-log) first said a row of the brand list has exactly six keys. Module 210 adds a seventh, `top_review`. The sealed test would have failed on the day module 210 was built. Fixed in the spec, commit [`c78b8c3`](https://github.com/flavioespinoza/ca-wp-to-django/commit/c78b8c3), pull request [#40](https://github.com/flavioespinoza/ca-wp-to-django/pull/40).
- **`B`**: `I31-AC8` -- [module spec 400](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#change-log) first said the stylesheet holds no class outside its class map. Module 420 adds classes of its own. Fixed in the spec, commit [`3e7dcd9`](https://github.com/flavioespinoza/ca-wp-to-django/commit/3e7dcd9), pull request [#47](https://github.com/flavioespinoza/ca-wp-to-django/pull/47).

Both change log rows end the same way: "Nothing is built yet, so no sealed test is touched." Each fix cost one reworded line.

From then on, each spec was read against the criteria of the specs before it, before it was marked Active. The change logs show what that found.

- **`C`**: `Module 320` -- its criteria start with no accounts, and the first draft gave a test no allowed command to get there. [Its second version](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#change-log), commit [`d9aac60`](https://github.com/flavioespinoza/ca-wp-to-django/commit/d9aac60), pull request [#44](https://github.com/flavioespinoza/ca-wp-to-django/pull/44).
- **`D`**: `Module 330` -- module 100's ignore file lets only named files into the image build, so the shared library's folder had to be named. [Its second version](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#change-log), commit [`cefd3d8`](https://github.com/flavioespinoza/ca-wp-to-django/commit/cefd3d8), pull request [#45](https://github.com/flavioespinoza/ca-wp-to-django/pull/45).
- **`E`**: `Module 420` -- module 410's criteria require three pages to hold no `script` element and no class outside the class map. A component script loaded on every page would have broken them. Two rules and one new criterion, `I29-AC26`, in [its second version](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#change-log), commit [`e370051`](https://github.com/flavioespinoza/ca-wp-to-django/commit/e370051), pull request [#47](https://github.com/flavioespinoza/ca-wp-to-django/pull/47).
- **`F`**: `Module 500` -- it moves the README sections that earlier modules add, and earlier sealed tests take their commands from those sections. One rule in [its second version](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#change-log), commit [`3fa9d1d`](https://github.com/flavioespinoza/ca-wp-to-django/commit/3fa9d1d), pull request [#46](https://github.com/flavioespinoza/ca-wp-to-django/pull/46).

## Four Trust Gates Added Mid-Build

The method above rests on the builder's own word in four places: that the reviewer judged the code and not the builder's account of it, that a failing check was not simply run again until it passed, that the evidence table is complete, and that the tests did not quietly multiply. Four small scripts, the trust gates, take each of those off trust. They were copied into this repository in commit [`a20641e`](https://github.com/flavioespinoza/ca-wp-to-django/commit/a20641e), pull request [#50](https://github.com/flavioespinoza/ca-wp-to-django/pull/50).

| Gate | Files | What it catches |
|------|-------|-----------------|
| A blind reviewer | [`blind-review-worktree.py`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/scripts/trust-gates/blind-review-worktree.py), [`blind-review-guard.py`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/scripts/trust-gates/blind-review-guard.py) | A reviewer that reads the builder's evidence and agrees with it. The first script makes a folder that holds only the spec, the changed files, and the diff. The second is a hook: for a session marked as the blind reviewer, it allows reads of specs, the decision log, and code, denies anything under `docs/evidence/`, and allows only `git diff`, `git status`, and `git log`. |
| One retry, then the lead | [`retry-gate.py`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/scripts/trust-gates/retry-gate.py) | A failing check that is run again and again until it happens to pass. The first failure exits `3`: one retry is allowed. The second prints `ESCALATE TO LEAD` and exits `1`. A pass clears the count. Every outcome is written to a log. |
| An evidence check | [`check-evidence.py`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/scripts/trust-gates/check-evidence.py) | An evidence table that leaves a criterion out, a row whose fault was not caught and is not listed under Not Proven, and a test file changed after the red commit. |
| A test budget | [`test-budget.py`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/scripts/trust-gates/test-budget.py) | A suite that grows or slows with no reason given. It reads the two numbers of the spec's `Budget` section and fails when the count or the run time is over. |

The gates were themselves built tests first. [Their test file](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/scripts/trust-gates/test-trust-gates.sh) holds eleven tests and says in its header: "Sealed after the red gate: do not edit to fit the implementation." The ids in that file come from the gates' first build, before they were copied here; they are not ids of this repository. The commit that brought them in is named "11 of 11 tests passing". Run again in this repository on Dec 13 2026, on `main` at [`e3223ab`](https://github.com/flavioespinoza/ca-wp-to-django/commit/e3223ab):

```txt
$ zsh scripts/trust-gates/test-trust-gates.sh
(eleven lines, each starting PASS)
trust-gates tests: 11 passed, 0 failed
```

The blind reviewer's guard is wired into this repository's settings as a hook that runs before every tool call, in commit [`c4e5dbb`](https://github.com/flavioespinoza/ca-wp-to-django/commit/c4e5dbb). It does nothing unless the session is marked `TRUST_GATE_ROLE=blind-reviewer`.

## The Gates On The One Module Already Built

Module 100 was built before the gates existed. Two of them can still be run on it, because all they need is the spec, the evidence file, and the red commit.

```txt
$ python3 scripts/trust-gates/check-evidence.py \
    --spec docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md \
    --evidence docs/evidence/EVIDENCE__ca-wp-to-django--module-100--2026-12-13.md \
    --repo . --red-commit 02bbd7f --test-dir backend/tests/acceptance
evidence ok: 8/8 criteria verified

$ python3 scripts/trust-gates/test-budget.py \
    --spec docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md \
    --count 8 --seconds 14.65
budget ok: 8/12 tests, 14.65s/60.00s
```

- **`A`**: `What The First Shows` -- all eight criteria of [module spec 100](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#acceptance-criteria) have a full row in the evidence table, and no file under `backend/tests/acceptance` has changed since the red commit [`02bbd7f`](https://github.com/flavioespinoza/ca-wp-to-django/commit/02bbd7f). The seal held.
- **`B`**: `What The Second Shows` -- 8 tests against a budget of 12, and the slowest green run on record, 14.65 seconds, against a budget of 60. The time was given to the gate by hand from [the evidence file](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/evidence/EVIDENCE__ca-wp-to-django--module-100--2026-12-13.md#commands); the gate did not time a run here.

For each build from module 200 on, the gates take the same inputs: the module's spec, its evidence file, its red commit, and its test folder. The order in which a build runs them is set in [the build timeline](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--build-timeline.md#what-every-build-must-pass), merged in pull request [#57](https://github.com/flavioespinoza/ca-wp-to-django/pull/57).

## Two Directives: The Issue And Its Initial Prompt

The spec method page says how a spec is written. Two more directive specs now say how the work around a spec is started. Both arrived in pull request [#60](https://github.com/flavioespinoza/ca-wp-to-django/pull/60), and the decision log entry behind them is [D37](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d37-two-directives-how-an-issue-is-written-and-the-initial-prompt-it-carries).

- **`A`**: `How An Issue Is Written` -- [the issue-format directive](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--directive--issue-format.md). Every change starts as an issue, lands on a branch named for it, and reaches `main` through a pull request. No change is too small for that, a misspelling included. When the lead asks for a small change without an issue, the agent says it needs one and stages the issue before touching a file. The directive also rules the title, the sections, and how people and agents are tagged.
- **`B`**: `How An Initial Prompt Is Written` -- [the initial-prompt directive](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--directive--initial-prompt.md). Every issue ends with a section named `Initial Prompt`, addressed to the agent who does the work. Its body opens with the words "Your task is" and holds four parts and nothing more: the task, tests first, the fences, and what to report.
- **`C`**: `What Forced Them` -- the rule that work starts as an issue was already in force, and it left two gaps: an issue could be opened with no prompt for the agent who does the work, and a small change could be talked into skipping the issue ([D37](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d37-two-directives-how-an-issue-is-written-and-the-initial-prompt-it-carries)). A prompt kept in the issue sits on the public record beside the work it started.
- **`D`**: `The Tag Rule Changed Twice Before It Merged` -- the first draft, commit [`d7fbc8f`](https://github.com/flavioespinoza/ca-wp-to-django/commit/d7fbc8f), told agents to write `@Flavio` in issues. On GitHub a bare `@` name notifies whichever account owns that login, and that login is not the lead's. Commit [`1394b4a`](https://github.com/flavioespinoza/ca-wp-to-django/commit/1394b4a) put the tag in backticks. Commit [`15a5436`](https://github.com/flavioespinoza/ca-wp-to-django/commit/15a5436) settled it as the lead decided: his real login, written bare, so the tag reaches him and no one else. Agent names stay in backticks. Each step is a row in the directive's own change log.
- **`E`**: `The Standing Rule Points To Them` -- item `K` of `.claude/CLAUDE.md`, the rule loaded into every session in this repository, now names both directives: commit [`559cb98`](https://github.com/flavioespinoza/ca-wp-to-django/commit/559cb98).

## A Worked Example: Pull Request #62

Pull request [#62](https://github.com/flavioespinoza/ca-wp-to-django/pull/62) built two more checks, asked for in issue [#49](https://github.com/flavioespinoza/ca-wp-to-django/issues/49): a spec gate, [`check-specs.py`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/scripts/trust-gates/check-specs.py), and a blind first reader, [`blind-first-reader.py`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/scripts/trust-gates/blind-first-reader.py). It took three rounds before it was merged, in commit [`7ede874`](https://github.com/flavioespinoza/ca-wp-to-django/commit/7ede874). Compass built it, the Helper reviewed each round against the issue, and the Architect checked one of the gate's own findings. Every round is kept in the pull request, and it is the clearest example here of how a pull request is reviewed.

| Round | Tests first | Code | What the next review found |
|-------|-------------|------|----------------------------|
| 1 | [`ad2105e`](https://github.com/flavioespinoza/ca-wp-to-django/commit/ad2105e): seven new criteria, committed failing. The pull request's description records `16 passed, 7 failed`. | [`5518495`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5518495), the spec gate, and [`78f2643`](https://github.com/flavioespinoza/ca-wp-to-django/commit/78f2643), the first reader. The description records `23 passed, 0 failed`. | [The first review](https://github.com/flavioespinoza/ca-wp-to-django/pull/62#issuecomment-7682573599): the cross-spec check looked for the one trap already known, by name, where the issue asks for a general check, and on `main` it flagged spec 410 against spec 420 wrongly. The reader ran no model. It could also post its own findings, past the lead's approval. |
| 2 | [`a424fa8`](https://github.com/flavioespinoza/ca-wp-to-django/commit/a424fa8): two new criteria, committed failing. | [`0a439ed`](https://github.com/flavioespinoza/ca-wp-to-django/commit/0a439ed), a general cross-spec check, and [`41cc2b9`](https://github.com/flavioespinoza/ca-wp-to-django/commit/41cc2b9), a reader that runs a model in a clean worktree, with the posting flag removed. | [The third review](https://github.com/flavioespinoza/ca-wp-to-django/pull/62#issuecomment-7682643347): 25 of 25 tests pass and the first two findings are closed. The reader still passed when its model command was missing, and its default model was not the one the lead chose. The link label finding, below, was still open. |
| 3 | [`c20bbe4`](https://github.com/flavioespinoza/ca-wp-to-django/commit/c20bbe4): two new criteria, committed failing. | [`44f5608`](https://github.com/flavioespinoza/ca-wp-to-django/commit/44f5608), the link label fix, and [`2773206`](https://github.com/flavioespinoza/ca-wp-to-django/commit/2773206), a reader that fails when it cannot run and runs Opus 5.5 by default. | Nothing further. Merged. |

- **`A`**: `A Finding That Was The Gate's Own Fault` -- run on `main`, the new gate reported five unused link labels, four in module spec 200 and one in module spec 220; the pull request's description lists them. The Architect checked the specs and found all five in use, as issue [#65](https://github.com/flavioespinoza/ca-wp-to-django/issues/65) records. In [module spec 200](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions), decision `200.4`, and in [module spec 220](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#goals), each label is used by a link whose text is only a code span. The gate removed code spans before it looked for uses, and its pattern needed at least one character of link text, so it saw no link at all. [The second review](https://github.com/flavioespinoza/ca-wp-to-django/pull/62#issuecomment-7682587603) names the two lines. The gate was fixed in [`44f5608`](https://github.com/flavioespinoza/ca-wp-to-django/commit/44f5608), after a sealed test for the case was added in [`c20bbe4`](https://github.com/flavioespinoza/ca-wp-to-django/commit/c20bbe4). The specs were not changed.
- **`B`**: `A Review Is A Claim Too` -- the five labels arrived as findings of a check. They were treated like any other claim: looked at against the files before anyone acted on them. Had the specs been edited to satisfy the gate, a correct decision row would have been reworded, and the fault would still be in the gate for the next spec.
- **`C`**: `Tests First In Every Round` -- each round opens with a commit of new failing tests. Across the whole pull request the gates' test file only grew: `git diff --numstat ad2105e^ 2773206` on [`test-trust-gates.sh`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/scripts/trust-gates/test-trust-gates.sh) prints 318 lines added and 0 removed. No sealed test was edited to make a round pass.
- **`D`**: `Each Review Carried Its Own Prompt` -- each of the three review comments ends with an `Initial Prompt` section for the builder: the task, tests first, the fences, and what to report, in the form of [the initial-prompt directive](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--directive--initial-prompt.md).
- **`E`**: `Proven On What Is Already Merged` -- after the merge, on `main` at [`7ede874`](https://github.com/flavioespinoza/ca-wp-to-django/commit/7ede874), the spec gate passes on every spec and the decision log, and all the gates' own tests pass:

```txt
$ python3 scripts/trust-gates/check-specs.py --all
specs ok: 18 files checked

$ zsh scripts/trust-gates/test-trust-gates.sh
(27 lines, each starting PASS)
trust-gates tests: 27 passed, 0 failed
```

## Credit, Drawn As A Tree

Since Dec 12 2026 every commit has credited the agents who worked on it as a tree ([D4](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d4-every-commit-credits-its-agents-as-a-tree)). On Dec 13 2026 the same tree began to close pull request bodies and reviews: whoever directed the work at the root, and under it each agent who helped, by name, short id, and model. The format settled in three steps, each of which can still be seen.

- **`A`**: `First On A Pull Request` -- the bodies of pull requests [#67](https://github.com/flavioespinoza/ca-wp-to-django/pull/67) and [#68](https://github.com/flavioespinoza/ca-wp-to-django/pull/68), the builds of modules 200 and 210, end with a Credit section: the Helper at the root and the Blacksmith under it.
- **`B`**: `The Lead At The Root Of A Review` -- reviews are posted from the lead's account. The reviews of [pull request #67](https://github.com/flavioespinoza/ca-wp-to-django/pull/67#pullrequestreview-6323936618) and [pull request #68](https://github.com/flavioespinoza/ca-wp-to-django/pull/68#pullrequestreview-6324162522) credit the reviewing agent alone. From [the first review of pull request #71](https://github.com/flavioespinoza/ca-wp-to-django/pull/71#pullrequestreview-6324293153) on, the lead stands at the root by his GitHub login, with the reviewing agent under him.
- **`C`**: `Inside A Code Fence` -- [a comment on pull request #74](https://github.com/flavioespinoza/ca-wp-to-django/pull/74#issuecomment-7688046884) records why: outside a fence GitHub draws the tree in a proportional font and its branches drift apart, and inside a `txt` fence it keeps its shape. From that point the tree sits in a fence under a `Credit` heading: in both comments on pull request [#74](https://github.com/flavioespinoza/ca-wp-to-django/pull/74), and in the body and [the review](https://github.com/flavioespinoza/ca-wp-to-django/pull/75#pullrequestreview-6325108868) of pull request [#75](https://github.com/flavioespinoza/ca-wp-to-django/pull/75).
- **`D`**: `Earlier Reviews Stay As Written` -- the three reviews on pull request [#62](https://github.com/flavioespinoza/ca-wp-to-django/pull/62) carry no Credit tree, and the first two steps above are still in the form they were posted in. None of them is edited to match: issue [#72](https://github.com/flavioespinoza/ca-wp-to-django/issues/72) says why, that editing them would rewrite what was posted.

The tree as it now closes a review, from pull request [#75](https://github.com/flavioespinoza/ca-wp-to-django/pull/75):

```txt
@flavioespinoza
└── Compass (daf04bfa), Gemini 4 Hydrogen
```

## The Proof Guard Caught Its Own Team

The trust gates check what a build produces. One more check sits on the agents themselves. A hook reads every reply an agent is about to give. Each item that states a fact must carry its proof beside it: a command and what it printed, a file, a commit, a link, or a quote. An item with none is refused, and so is a link to a file that is not there. The agent answers again with the proof added, or marks the claim as unverified.

- **`A`**: `It Caught The Architect` -- the Architect's own transcript of the build, which is not in this repository, holds 25 replies the guard refused. In 23 a statement had no proof beside it, and one of those also linked a file that did not exist where the reply said. One gave numbers that were not in the file cited beside them. One used the word "confirmed" with nothing to show for it. Among the 23: a note that a file had been updated, with no read-back of the file; a count with no command beside it; a heading over a draft with nothing to say where the draft was.
- **`B`**: `It Caught The Helper Too` -- issue [#72](https://github.com/flavioespinoza/ca-wp-to-django/issues/72) records that the Helper was refused in the same way. This page holds no count for it.
- **`C`**: `The Same Rule As For Code` -- a criterion counts here only when a test can fail on it. The guard puts the same weight on a sentence in a report: it counts only when the reader can check it. In a build where agents report to each other and to the lead, a sentence with no proof would otherwise travel as fact. The worked example above shows one such claim, a gate's finding, being checked before anyone acted on it.
- **`D`**: `What It Does Not Do` -- as far as its refusals show, the guard checks that a proof is there, that a linked file exists, and that a number appears in the file cited beside it. It does not judge whether the proof is enough. That stays with the reader.

## Where The Gates Came From

The four gates came out of a discussion the lead had with a colleague and friend, someone he used to work with, about building trust in code written by agents. This page describes only what is in this repository.

## The Stylesheet That Passed Every Test

Module 400 was built in [issue #31](https://github.com/flavioespinoza/ca-wp-to-django/issues/31) and merged with every test passing. When the lead looked at the pages, they did not look right. Issue [#112](https://github.com/flavioespinoza/ca-wp-to-django/issues/112) records what happened in order, while [issue #111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111) rebuilt the stylesheet.

- **`A`**: `Dec 13, The Spec` -- [module spec 400](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md) gave every WordPress class a new name through a map from old to new. The lead approved it in [pull request #38](https://github.com/flavioespinoza/ca-wp-to-django/pull/38) (commit [`1d94b80`](https://github.com/flavioespinoza/ca-wp-to-django/commit/1d94b80)) and [D22](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d22-the-component-uses-the-scss-trees-class-names).
- **`B`**: `Dec 14, The Build` -- [pull request #86](https://github.com/flavioespinoza/ca-wp-to-django/pull/86) (commit [`edc5778`](https://github.com/flavioespinoza/ca-wp-to-django/commit/edc5778)) merged with its tests passing. Those tests compared our values with the original stylesheet, rule by rule, through that map.
- **`C`**: `Dec 15, The Lead Looked` -- he did not think it looked right. Placed on the original WordPress pages, our stylesheet left much of them without style, because those pages use the old names. Our own pages had faults no test had caught: stretched badges, and no green banner on the brands page. Recorded in [D41](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d41-the-scss-keeps-the-themes-own-class-names-and-django-compiles-it) and [issue #111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111).
- **`D`**: `The Helper Read It Wrong First` -- the Helper called the new names a mistake in the conversion. The record showed they were a decision, the values were right, and the faults on our own pages were in the HTML. This step has no record in the repository or in `PULL_REQUESTS.md`.
- **`E`**: `A Second And A Third Attempt` -- the lead asked for fresh attempts from others. The Designer (Claude Sonnet 5.5) wrote one from screenshots and the original files; that attempt has no record in the repository or in `PULL_REQUESTS.md`. The lead took the original stylesheet to the CSS Architect, an outside agent: Gemini 4 Hydrogen on `gemini.google.com`, working in Gemini Tasks. Its audit and SCSS work are recorded in [D41](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d41-the-scss-keeps-the-themes-own-class-names-and-django-compiles-it) and [the Hydrogen CSS audit](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/gemini/DOC__ca-wp-to-django--gemini-bundle--hydrogen-theme-css-audit--2026-12-15.md).
- **`F`**: `The First Prompt` -- the lead gave the CSS Architect `theme.css` and the words of Pillar 4. It returned the SCSS and assumed Node.js and npm to compile it, which the prompt had not ruled out. This step has no record in the repository or in `PULL_REQUESTS.md`.
- **`G`**: `The Correction` -- the lead asked for a Django way instead of npm. The CSS Architect checked current sources, explained that most Django Sass packages rest on LibSass, which cannot read `@use` and `@forward`, and repackaged the same SCSS with a Django command. The exchange itself has no record in the repository or in `PULL_REQUESTS.md`; the resulting Django command is in [D41](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d41-the-scss-keeps-the-themes-own-class-names-and-django-compiles-it) and commit [`d5ff84c`](https://github.com/flavioespinoza/ca-wp-to-django/commit/d5ff84c) ([pull request #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113)).
- **`H`**: `The Audit` -- the original stylesheet had looked odd to the lead from the start. In his words to the CSS Architect: "it looked weird to me. I just couldn't figure out what it was." The second task was a report on what was odd about it. The lead's prompt has no record in the repository or in `PULL_REQUESTS.md`; the audit is in [the Hydrogen CSS audit](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/gemini/DOC__ca-wp-to-django--gemini-bundle--hydrogen-theme-css-audit--2026-12-15.md) (commit [`8f0b15b`](https://github.com/flavioespinoza/ca-wp-to-django/commit/8f0b15b)).
- **`J`**: `What We Tested` -- both new stylesheets were put in place of the theme's own on 9 WordPress pages at 4 widths, 36 screens. Each changed 0 pixels. The Django command did not run as delivered: it asked for a package version that does not exist, used a name the package lacks, and left out a required argument. The CSS Architect said later that its workspace has no Sass compiler, so it had not run either version. With those fixed it compiles the same CSS. The swap test and the fixed compile command are in commit [`af91221`](https://github.com/flavioespinoza/ca-wp-to-django/commit/af91221), commit [`d5ff84c`](https://github.com/flavioespinoza/ca-wp-to-django/commit/d5ff84c), and [pull request #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113); the Designer's 36-screen run and the CSS Architect's broken first command have no record in the repository or in `PULL_REQUESTS.md`.
- **`K`**: `The Decision` -- the lead: "I want to go with the Django approach to CSS or SCSS per the issue 111, and so I rejected the other one." Recorded in [D41](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d41-the-scss-keeps-the-themes-own-class-names-and-django-compiles-it), [issue #111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111), and [pull request #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113).

## What Is Not Yet Proven

- **`A`**: `One Module` -- the method has been run end to end on one module. The other eleven specs are written and checked against each other, and none of them is built.
- **`B`**: `Two Gates Not Yet Used Here` -- the blind reviewer and the retry gate pass their own tests in this repository. Neither has yet been used on a build here.
- **`C`**: `Eleven Estimates` -- only module 100's run time is measured. The other eleven budgets are estimates, marked as estimates in each spec and in [D36](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d36-every-module-spec-declares-a-test-budget), to be tuned after each build.
- **`D`**: `The Cross-Spec Check Is New` -- checking a new spec against the criteria of earlier specs was done by reading until pull request [#62](https://github.com/flavioespinoza/ca-wp-to-django/pull/62) made it part of the spec gate. So far that gate has only passed on specs already merged; it has not yet caught a trap of its own. The check is still not stated as a rule on the method page.
- **`E`**: `No Module Issue Carries Its Prompt Yet` -- as this version is written, 0 of the 11 module issues end with an `Initial Prompt` section. Each gains one before its build starts.
