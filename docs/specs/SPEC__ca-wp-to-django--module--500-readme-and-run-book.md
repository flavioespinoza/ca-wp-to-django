# SPEC: Module -- 500 README And Run Book

**File:** `docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md`

v6 | Fri Dec 18 2026 - 09:19 AM (MST)

**Status:** Active
**Type:** Module Spec
**Created:** Dec 13 2026
**See-Also:** `SPEC__ca-wp-to-django--architecture--000-canonical.md`, `SPEC__ca-wp-to-django--directive--spec-format.md`, `SPEC__ca-wp-to-django--module--420-brandlist-component.md`

---

## Summary

The last module: the part of `README.md` that tells a reader how to run, check, and judge everything the other modules built. `CHALLENGE.md` lines 158 to 163 list what it must hold. Each earlier module adds its own short section as it is built; this module puts those sections in one order, fills what is still missing, and proves the result the only way a README can be proved: every command in it is run, exactly as printed, on a fresh clone with nothing installed but Docker. The README is the run book.

## Goals

- **`A`**: `Everything CHALLENGE.md Asks The README To Hold` -- how to run the Django app, the auth service, and the React component; how to get a token and call the protected endpoint; how to run the shared library's tests and how a new version reaches each service; how to run the migration and run it again safely; and a short section on decisions.
- **`B`**: `Commands That Work` -- no command in the README can drift from what the repository does, because the tests run the README's own text.
- **`C`**: `A Fresh Clone Works` -- the first thing a reviewer does, clone and start, is the first thing proved ([Not Required][not-required], item `M`).
- **`D`**: `Honest About What Is Not Settled` -- what waits on the company's sign-off, and what was designed and not built, is said in the README, not left for a reviewer to find.

## Non-Goals

- **`A`**: `Rewriting The Shipped README` -- no shipped line is changed or removed; everything here is added below it ([D15][d15]).
- **`B`**: `A Second Guide` -- there is no separate run book file. One file is the guide, so two cannot disagree.
- **`C`**: `Explaining The Design At Length` -- the README points to the specs, the audit, and the decision log; it does not repeat them.
- **`D`**: `Reasons The Record Does Not Hold` -- the part of the decisions section that says where an AI default was chosen over a personal preference is drafted by the build in the lead's first person, but it gives no opinion, experience, or reason that the decision log, a spec, or an evidence file does not show. What only the lead knows is asked of him, and he approves the part before it merges ([D39][d39], which replaces [D35][d35]).
- **`E`**: `Saying What The Shipped Notes Get Wrong` -- the README does not. Three findings about them are in the decision log, each with its proof ([D34][d34]).

## Decisions

| Decision | Value |
|----------|-------|
| `500.1` One place | Everything is added to `README.md`, below the shipped text, under one heading, "The Django Rebuild". No shipped line is changed. Reason: [D15][d15]. |
| `500.2` The order | Under that heading, in this order: What This Is; Run Everything; Run The Migration; Get A Token And Call The Protected Endpoint; The Pages And The Brand List; Compile The SCSS; The Shared Library; Run The Checks; What Waits On The Company; Decisions; How This Was Built. The sections earlier modules added are moved into this order. Where an earlier module's sealed test finds its section by its heading, that heading is kept word for word and stands in this list in place of the name given here. Reason: [spec 000, row `0.1`][s000-0], [D14][d14]. |
| `500.3` The README is the run book | Every command a reader is told to run sits in a fenced block under the section it belongs to. The tests take those blocks from the README and run them as printed. A command that is not meant to be run, such as an example of output, is fenced as plain text. Reason: [Not Required, item `M`][not-required]. |
| `500.4` Proved on a fresh clone | The run is made in a new clone of the repository, in a temporary folder, under a compose project name of its own, with the working stack stopped first and started again after. The clone's containers and volumes are removed when the run ends; the working stack's volumes are never touched. Reason: [D33][d33], [Not Required, item `M`][not-required]. |
| `500.5` No secret, no real password | Where a command needs a password, the README has the reader choose one and keeps it in a shell variable. No token, key, or password is printed in the README. Reason: [Not Required, item `S`][not-required]. |
| `500.6` The three answers are shown | The token section shows three calls to the protected endpoint and the status each must give: none without a token (`401`), a reader (`403`), an editor (`200`). Reason: [D8][d8]. |
| `500.7` How a new library version reaches a service | The shared library section gives the three steps in order: raise the library's version, change each service's pin, rebuild the images. The steps are run by a test, in the fresh clone. Reason: [spec 000, rows `8.4` and `8.5`][s000-8], [finding `AO`][f-ao]. |
| `500.8` What waits on the company | One short section says that the rating shown is computed from the reviews and differs from the stored one on four of five brands, that the top review rule is a proposal, and that neither reaches production until the company's leadership signs off. Reason: [D16][d16], [the audit, leadership policy ownership][top-b]. |
| `500.9` Withdrawn | Withdrawn in v2 with its section, on what the shipped notes get wrong; the three facts are findings in the decision log. The number is not used again. Reason: [D34][d34]. |
| `500.10` The decisions section | At most 350 words, in three parts. Modeling decisions: one line each, linked to its row in spec 000. With more time: taken from the Not Proven lists of the specs. Where an AI default was chosen over a personal preference: drafted by the build in the lead's first person from the record, and approved by him (rule `D`). Reason: [D14][d14], [D39][d39]. |
| `500.11` How this was built | A few lines that point to the brief, the audit, the decision log, the specs, and the evidence files, since `CHALLENGE.md` says the direction of the AI is what is judged. Links only. Reason: [D5][d5]. |
| `500.12` Links | Every link in the section to a file of this repository points at a file that exists, and every anchor at a heading that exists. Reason: [D5][d5]. |
| `500.13` Two kinds of machine | Every shell block of the section runs with Docker and nothing else, except the blocks under Run The Checks. Those also need Python 3.13 and Node 24 on the host, as every module's own acceptance tests do, and Run The Checks says so above its first block. Reason: `CHALLENGE.md` line 20, "You need Docker. Nothing else."; [D31][d31]. |
| `500.14` The checks do not run this module | Run The Checks runs Ruff and the acceptance tests of every module from `100` to `420` in one block. This module's own test is given after it, in a block of its own, which the test of this module does not run: it would run itself. That block is the one that runs `pytest` on this module's test file or on its folder. A block that only names the file, such as the gates, is run like any other. Reason: [Not Required, item `M`][not-required], [issue #209](https://github.com/flavioespinoza/ca-wp-to-django/issues/209). |

## Design

The key words MUST, MUST NOT, SHOULD, SHOULD NOT, and MAY in this document are to be interpreted as described in RFC 2119.

### What Each Section Holds

| Section | It holds |
|---------|----------|
| What This Is | two or three sentences, and what runs on which port: WordPress `8080`, the main app `8000`, the auth service `8001` |
| Run Everything | copy the example environment file, start the stack, and three addresses to open |
| Run The Migration | the content import, the account import, the same two again to show nothing changes, `--prune`, and that the switch is off after go-live |
| Get A Token And Call The Protected Endpoint | set a password for the imported `admin`, log in, and the three calls of decision `500.6` |
| The Pages And The Brand List | the addresses of the homepage, one brand, one review, and the brand list at `/brand/`; that the component is built into the image and runs as part of the stack, with no development server of its own ([module spec 420, decision `420.17`][s420]) |
| Compile The SCSS | the one compile command and where the file lands |
| The Shared Library | how to run its two groups of tests, and the three steps of decision `500.7` |
| Run The Checks | one block that runs Ruff and every module's acceptance tests |
| What Waits On The Company | decision `500.8` |
| Decisions | decision `500.10` |
| How This Was Built | decision `500.11` |

### Rules

- **`A`**: `Runnable Means Run` -- every fenced block marked as shell commands under "The Django Rebuild" MUST be run by a test of this module, in the order of the page, except the block that runs this module's own test (decision `500.14`).
- **`B`**: `Additions Only` -- compared with the challenge's base commit, `README.md` MUST show no removed and no changed line.
- **`C`**: `Stated Results` -- where the README says what a command prints or answers, a test MUST compare that statement with what the command did.
- **`D`**: `The Lead's Part Is Drafted, Then Approved` -- the build MUST draft the third part of Decisions in the lead's first person, stating only what the decision log, a spec, or an evidence file shows, with a link to it, and MUST ask the lead, as a marked question in the draft, anything only he can answer. The pull request body MUST mark that part for his review. The module is not done until he approves it and no question is left in it ([D39][d39]).
- **`E`**: `Plain Words` -- short sentences, one idea each; a term is explained the first time it is used.
- **`F`**: `Earlier Sections Keep Their Commands` -- moving a section MUST NOT change a command that an earlier module's sealed test takes from the README, and MUST NOT change a heading such a test looks for.
- **`G`**: `No Planted Fault In The Page` -- the README MUST NOT hold the text `choose-a-long-password`, the written password that `I28-AC14` plants. It is in `README.md` today twice, in the auth service example and in the protected endpoint example, and the build replaces both with a password kept in a shell variable (decision `500.5`).

### Option B

Option A is what the decisions say. Option B is taken only if A fails in the build, and taking it is written in the evidence file with what failed.

| Choice | Option A | Option B | What would send us to B |
|--------|----------|----------|-------------------------|
| Where the run happens (decision `500.4`) | a new clone, under its own compose project name | the working copy, after `docker compose down` with volumes kept, and the evidence file says it was not a fresh clone | two compose projects cannot both be built on the machine, or the fixed host ports cannot be freed |
| Taking commands from the README (decision `500.3`) | the tests read the fenced blocks under each heading | the tests keep their own list of commands and fail when one is not found, word for word, in the README | the page's layout makes the blocks unreliable to pick out |
| Proving the upgrade steps (decision `500.7`) | run them in the fresh clone, version `1.0.1` to `1.0.2` | describe them and show one image rebuilt by hand in the evidence file | rebuilding both images twice takes longer than the run can allow |

### Files

```txt
README.md                                    "The Django Rebuild" and its eleven sections, added below the shipped text
backend/tests/acceptance/test_i28_module_500.py
backend/tests/acceptance/test_i209_module_500.py  two tests for which block runs this module's test
docs/evidence/                               the evidence file for this module's build
```

### Rules For The Build

The eight rules of [module spec 100][s100-rules] hold here, read for a document. These are added.

- **`A`**: `Last` -- this module is built after every other module is built and merged.
- **`B`**: `The Fresh Clone Cleans Up` -- the test MUST remove the clone, its containers, and its volumes, pass or fail, and MUST bring the working stack back up. It MUST NOT remove a volume of the working stack.
- **`C`**: `Facts From The Records` -- every number and claim in the README MUST come from a spec, the audit, the decision log, or an evidence file, and link to it.
- **`D`**: `Option B Is Reported` -- taking any Option B is written in the evidence file, with what failed.
- **`E`**: `Earlier Modules Stay Green` -- every sealed test of an earlier module MUST still pass, unchanged.

## Acceptance Criteria

"The fresh clone" is the clone of decision `500.4`. "The section" is everything under "The Django Rebuild" in `README.md`. `I28-AC10` was withdrawn in v2 with decision `500.9`, and its number is not used again.

- **`I28-AC1`**: Given the fresh clone with only Docker installed, When every shell block of the section outside Run The Checks is run in the order of the page, Then each exits `0`. Planted fault: the migration block leaves out `WP_IMPORT_ENABLED`, so the import refuses to run. Prior proof: Not Required item `M` (run 4 F04; run 5 F01, F05; run 6 F01; run 7 S13 to S15).
- **`I28-AC2`**: Given the section, When its headings are listed, Then the eleven of decision `500.2` are there, in that order. Planted fault: the section on the shared library is left out. Prior proof: none.
- **`I28-AC3`**: Given the fresh clone after Run Everything, When each address the README lists is read, Then WordPress answers `200` on `8080`, and `/healthz/` answers `200` on `8000` and on `8001`. Planted fault: the README gives the auth service's port as `8002`. Prior proof: Not Required item `M` (run 4 F04; run 5 F01, F05; run 6 F01; run 7 S13 to S15).
- **`I28-AC4`**: Given the fresh clone after the first migration blocks, When the block that runs both imports again is run, Then the content import's four summary lines read created `0` and updated `0`, and the account import's line reads `created 0, existing 9`. Planted fault: the README tells the reader to empty the database before running the migration again. Prior proof: finding `J` (run 4 F30, F38; run 5 F32, F39; run 6 F16, F17; run 10 C11, C12).
- **`I28-AC5`**: Given the fresh clone after the migration, When the three calls of the token section are run, Then they answer `401`, `403`, and `200`, as the README says beside each. Planted fault: the reader's call is made with the editor's token. Prior proof: finding `AM` (run 4 F66; run 6 F36, F37; run 8 A15).
- **`I28-AC6`**: Given the fresh clone, When the shared library's test blocks are run, Then both groups report their tests passed. Planted fault: the README names a target that does not exist. Prior proof: finding `AN` (run 4 F70, F71; run 5 F58; run 6 F40; run 7 D33; run 8 A18 in part, A19, N07).
- **`I28-AC7`**: Given the fresh clone, When the three upgrade steps are followed as the README gives them, from `1.0.1` to `1.0.2`, Then both images build, and each lists `service-auth` at `1.0.2`. Planted fault: the README leaves out the step that changes each service's pin, so the build fails. Prior proof: finding `AO` (run 4 F72; run 5 F56; run 8 A20 in part, A21 in part, N09).
- **`I28-AC8`**: Given the fresh clone after the migration, on a machine with Docker, Python 3.13, and Node 24, When the Run The Checks block is run, Then it exits `0`, its output names the acceptance tests of every module, `100` to `420`, and this module's own test stands in a block of its own after it. Planted fault: one module's tests are left out of the block. Prior proof: none.
- **`I28-AC9`**: Given the section, When What Waits On The Company is read, Then it says the rating shown is computed from the reviews, says the top review rule is a proposal, says neither reaches production before the company's sign-off, and links the decision log entry for each. Planted fault: the section is left out. Prior proof: finding `A` (run 1 N01; run 4 F11; run 5 F19; run 6 F02; run 7 S01, S02).
- **`I28-AC11`**: Given the section, When Decisions is read, Then it has its three parts, each with text, it is at most 350 words, every line of the first part links a row of spec 000, and no part holds a placeholder or a question left for the lead. Planted fault: the third part is left as a placeholder. Prior proof: none.
- **`I28-AC12`**: Given `README.md` and the challenge's base commit, When the two are compared, Then no line of the shipped file is removed or changed. Planted fault: the shipped line about static pages is corrected in place. Prior proof: none.
- **`I28-AC13`**: Given the section, When every link to a file of this repository is followed, Then the file exists and the heading its anchor names exists. Planted fault: a link names a spec by an old file name. Prior proof: none.
- **`I28-AC14`**: Given the section, When its text is searched, Then it holds no private key, no token, and no password written out, the text `choose-a-long-password` included; every password is a shell variable the reader sets. Planted fault: a login example carries a real password. Prior proof: Not Required item `S` (run 1 N18; run 6 F43).
- **`I28-AC15`**: Given the working stack before the run, When the run of `I28-AC1` has ended, Then the working stack answers again on its three ports, its volumes are the ones it had, and no container or volume of the fresh clone is left. Planted fault: the clean-up removes the working stack's volumes. Prior proof: none.
- **`I28-AC16`**: Given the section, When every shell block outside Run The Checks is read, Then none runs `python3`, `python`, `pip`, `node`, or `npm` on the host. Planted fault: the protected endpoint example reads the access token with `python3` on the host. Prior proof: none.
- **`I209-AC1`**: Given the section, When its shell blocks are sorted into the one that runs this module's own test and the rest, Then that one is the last block under Run The Checks, and the gate block, which names the test's file, is among the rest, so it is run and its lines are compared. Planted fault: a block counts when it names the file. Prior proof: none.
- **`I209-AC2`**: Given blocks that run `pytest` on the test's file or on its whole folder, and blocks that name the file and do not run it, When each is judged, Then the first count as running it and the second do not. Planted fault: only the file is looked for, so a block that runs the whole folder is missed. Prior proof: none.

## Budget

| Budget | Value |
|--------|-------|
| `test_count_max` | 26 |
| `runtime_seconds_max` | 3600 |

- **`A`**: `Where The Numbers Come From` -- 17 criteria (15 original, `I209-AC1`, and `I209-AC2`), with half again as headroom, rounded up, gives 26 tests. The run time is an estimate, not a measurement: one run happens on a fresh clone, builds every image, and runs every other module's checks, so it is the sum of the other eleven budgets, 2,910 seconds, rounded up to the hour. Both numbers are tuned in a new version of this spec after this module is built. Reason: [D36](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d36-every-module-spec-declares-a-test-budget).

## Not Proven

- **`A`**: `Another Machine` -- the fresh clone is made on the machine that built the code. A different operating system or an older Docker is not tried.
- **`B`**: `A Slow Network` -- the run pulls and builds images. How long that takes for a reviewer is not measured.
- **`C`**: `Is It Clear` -- the criteria show the README is complete, true, and runnable. Whether it reads well to someone new is for the lead's review.
- **`D`**: `The Lead's Part` -- that the third part of Decisions says what the lead thinks is shown only by his approval of it; no test can show it.
- **`E`**: `The Brand List In A Browser` -- the README says where the brand list is. Module `420`'s own criteria open it in a headless browser; nothing in this module does.

## Alternatives Considered

- **`A`**: `A Separate Run Book File` -- rejected: two guides drift apart, and the reviewer reads the README.
- **`B`**: `Correct The Shipped README In Place` -- rejected: the shipped lines stay as shipped ([D15][d15]).
- **`C`**: `Check The README By Reading It` -- rejected: every drift between a guide and a repository starts with a command nobody ran.
- **`D`**: `Run The README In The Working Copy` -- kept as Option B only: it cannot show that a clone works, which is the first thing a reviewer tries.
- **`E`**: `A README Section On What The Shipped Notes Get Wrong` -- written in the first draft and withdrawn on the lead's word: the three facts are kept, each with its proof, as findings in the decision log ([D34][d34]), and the README states only what this build measured.
- **`F`**: `Run Every Check In A Container` -- considered for v4, so that `I28-AC1` could cover Run The Checks with only Docker. Rejected: every module's acceptance tests run on the host and call `docker compose` from there, so a container would need the Docker socket and every module's tests would change. Decision `500.13` says what the checks need instead.
- **`G`**: `The Lead Writes His Part Himself` -- the rule of v2 ([D35][d35]). Replaced on the lead's word: the build drafts the part from the record and he approves it ([D39][d39]).

## Change Log

| Date | Version | Change |
|------|---------|--------|
| Dec 13 2026 | v1 | Initial draft: twelve README sections in a fixed order, twelve decisions, an Option B table, fifteen criteria with planted faults and prior proofs. |
| Dec 13 2026 | v2 | The lead approved three things. The fresh-clone test removes only its own throwaway project (D33, decision `500.4`). The three facts about the shipped notes are findings in the decision log and not a README section (D34): decision `500.9`, its section, and criterion `I28-AC10` are withdrawn, their numbers are not used again, and the section has eleven parts. The lead writes his own part of Decisions when the module is built (D35, decision `500.10`). Module spec 420 is merged, so the pages section says the component runs as part of the stack. Checked against earlier modules: rule `F` and a sentence in decision `500.2` keep the headings and commands their sealed tests read. The four unresolved questions are closed and the section is removed. Status is Active. Eleven decisions, fourteen criteria. |
| Dec 13 2026 | v3 | Added the Budget section the spec method page now requires (item `g1`, D36): at most 21 tests, and at most 3600 seconds for one green run. The run time is an estimate until this module is built. No decision and no criterion changed. |
| Dec 14 2026 | v4 | The lead decided the build drafts his part of Decisions in his first person, from the record only, and he approves it before merge (D39, which replaces D35): Non-Goal `D`, decision `500.10`, rule `D`, `I28-AC11`, and Not Proven `D` say so. Decisions `500.9` and `I28-AC10`, withdrawn in v2, are named where they would stand, so a reader does not take them for gaps. Two new decisions: `500.13` says which blocks need only Docker and which also need Python 3.13 and Node 24, and `500.14` keeps this module's own test out of the Run The Checks block, which it would otherwise run inside its own run; `I28-AC1` and `I28-AC8` are reworded to match, and new `I28-AC16` checks that no block outside Run The Checks needs Python or Node on the host. New rule `G` and `I28-AC14` name the planted-fault password the README holds today, `choose-a-long-password`. Fifteen criteria; the budget is 23 tests. |
| Dec 17 2026 | v5 | The shared library moved to `1.0.1` (spec 300, v4), so the README's upgrade example now runs from `1.0.1` to `1.0.2` and puts the version back to `1.0.1`: `I28-AC7` and the Option B row say so. The sealed test of `I28-AC7` moved with it, recorded as a seal break in this module's evidence file. No decision changed. |
| Dec 18 2026 | v6 | For [issue #209](https://github.com/flavioespinoza/ca-wp-to-django/issues/209): the sealed test took every block that names its file for the one that runs it, so the gate block was left out. Decision `500.14` says what counts, `I209-AC1` and `I209-AC2` check it in `backend/tests/acceptance/test_i209_module_500.py`, which needs no stack and runs with the other modules' tests (17 criteria in all), and the budget is 26 tests by the same rule as before. The sealed test's one helper changed with it, recorded as a seal break in this module's evidence file; no assertion and no other decision changed. |

[s000-0]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#0-across-the-whole-build
[s000-8]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#8-shared-library
[s100-rules]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#rules-for-the-build
[not-required]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#not-required
[top-b]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-b
[f-ao]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ao
[s420]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
[d33]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d33-the-fresh-clone-test-removes-only-its-own-throwaway-project
[d34]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d34-three-findings-about-the-shipped-notes
[d35]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d35-the-lead-writes-his-own-part-of-the-readme
[d39]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d39-agents-draft-the-leads-part-of-the-readme-and-he-approves-it
[d31]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d31-the-brand-list-is-checked-in-a-headless-browser
[d5]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d5-deltas-findings-reworked-for-people-and-the-reason-behind-every-line-of-code
[d8]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d8-no-token-is-401-the-wrong-role-is-403
[d14]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d14-challengemd-is-the-only-source-of-requirements
[d15]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d15-additions-to-two-shipped-files-and-nothing-else
[d16]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d16-the-derived-rating-is-built-and-waits-on-the-companys-sign-off
