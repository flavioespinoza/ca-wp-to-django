# SPEC: Directive -- How Specs Are Written In This Repository

**File:** `docs/specs/SPEC__ca-wp-to-django--directive--spec-format.md`

v5 | Sun Dec 13 2026 - 02:31 PM (MST)

**Status:** Active
**Type:** Decision Record
**Created:** Dec 13 2026

---

## Summary

- **`A`**: `What This Page Is` -- the rule for how every spec in this repository is named, numbered, laid out, and checked. Read it before writing or reviewing a spec.

## Design

### The Spec Set

- **`A`**: `One Canonical Spec` -- the spec numbered `000` holds every architecture decision. Every other spec is governed by it. When another spec disagrees with `000`, the canonical spec wins and the other spec is fixed.
- **`B`**: `The Cover Sheet` -- the spec numbered `001` is the cover sheet. It lists every spec in the set, one line each, with its number, title, and status. It changes whenever the set changes.
- **`C`**: `Module Specs` -- every spec after `001` is a module spec, numbered as a sheet. The hundreds digit is the series, in build order. The tens digit is the sheet inside the series. The units digit is kept free for an insert between two existing sheets.
- **`D`**: `A Number Is Forever` -- a new spec takes the next free number in its series. A spec is never renumbered and its number is never reused. A replaced spec keeps its number and its status changes to `Superseded`.
- **`E`**: `The File Name` -- `SPEC__ca-wp-to-django--{discipline}--{NNN}-{topic}.md`, with three digits, then one hyphen, then the topic. The discipline is `architecture` for the canonical spec and general sheets, and `module` for module specs. This page is a directive, so it carries no number: `SPEC__ca-wp-to-django--directive--{topic}.md`.
- **`F`**: `The H1` -- a numbered spec names its discipline and number in the title, for example `# SPEC: Module -- 120 Reviews Endpoint`.

### The Header

- **`A`**: `The First Lines` -- line 1 is the H1, written with a double dash "--" and never an em dash. Next comes the `**File:**` line with the path from the repository root. Then comes the version stamp, `v{N} | {Mon DD YYYY} - {HH:MM AM/PM (TZ)}`. The version is a whole integer and goes up on every edit.
- **`B`**: `Required Fields` -- below the stamp, in this order: `**Status:**` (`Draft`, `Active`, `Superseded`, or `Deprecated`), `**Type:**` (`Architecture Spec`, `Module Spec`, or `Decision Record`), `**Created:**` (`Mon DD YYYY`, never updated).
- **`C`**: `Optional Fields` -- `**Governs:**` (what the spec is the authority over), `**Replaces:**` (the file this one supersedes), and `**See-Also:**` (related spec file names). Add them only when they apply.
- **`D`**: `The Rule Line` -- a `---` line separates the fields from the first section.

### The Sections

Sections are unnumbered H2 headings, in this order. Leave out a section only when it has no content, except the ones marked required.

- **`A`**: `Summary` -- required. One to three sentences: what the spec defines and why. No design detail.
- **`B`**: `Motivation` -- the problem being solved. Leave it out when the Summary says enough.
- **`C`**: `Goals` -- a lettered list, concrete and testable where possible.
- **`D`**: `Non-Goals` -- a lettered list. Name the spec that owns each concern left out.
- **`E`**: `Decisions` -- the locked choices, as a table with `Decision` and `Value`. Each row links to its reason (see Link The Reason below). These are not asked again without a new decision log entry.
- **`F`**: `Design` -- required. Rules, contracts, data flow, storage. Use H3 headings as needed. A module spec uses the words `MUST`, `MUST NOT`, `SHOULD`, `SHOULD NOT`, and `MAY` as RFC 2119 defines them, and says so in one line at the top of this section.
  - **`f1`**: `Option B` -- inside Design, under an H3 named `Option B`: a table with one row for every choice that rests on a tool or a boundary not yet run in this repository, giving the first choice, the fallback, and what would send the build to the fallback. Required whenever such a choice exists. Taking an Option B is written in the build's evidence, with what failed ([D25](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d25-every-spec-names-an-option-b-starting-with-spec-400); [the lead's answer on issue #9](https://github.com/flavioespinoza/ca-wp-to-django/issues/9#issuecomment-7678037981), item D).
- **`G`**: `Acceptance Criteria` -- required in every module spec. See the next part.
  - **`g1`**: `Budget` -- required in every module spec, as an H2 named `Budget` straight after Acceptance Criteria: a table with the two rows `test_count_max` and `runtime_seconds_max`, and one line saying where each number comes from. The first is the most tests the module may have: its own criteria count plus half again, rounded up, and never below the criteria count. The second is the longest one green run of the module's tests may take, in seconds, as the test runner reports it: measured where a build exists, and until then an estimate that is marked as one and tuned in a new version of the spec after the build. The budget is there to catch a suite that grows or slows without a reason. It is never met by cutting a criterion's test, and a number is raised only in a new version of the spec that says why ([D36](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d36-every-module-spec-declares-a-test-budget)).
- **`H`**: `Not Proven` -- required in every module spec. What the criteria and their tests do not show, written plainly. Nothing is hidden here to make the spec look finished.
- **`I`**: `Drawbacks` and `Alternatives Considered` -- honest trade-offs, and the other designs weighed and why they lost.
- **`J`**: `Unresolved Questions` -- open items that must be settled before the status becomes `Active`.
- **`K`**: `Future Possibilities` -- extensions beyond scope are recorded here and not added to the spec.
- **`L`**: `Change Log` -- required. A table with `Date`, `Version`, and `Change`, one row per substantive revision.

### Acceptance Criteria

- **`A`**: `One Line Each` -- every criterion is one Given, When, Then line, checked through the public interface: an HTTP status, a response field, or a page element. A criterion never depends on how the code is written inside.
- **`B`**: `An ID` -- every criterion has an ID made of the issue number and a criterion number, such as `I12-AC3`. Test names carry it: `test_i12_ac3_...`. One ID follows a criterion from the spec to its test.
- **`C`**: `A Planted Fault` -- every criterion declares one fault that its test must catch, for example "the endpoint returns 200 for a bad token". The fault is declared in the spec before any code is written.
- **`D`**: `Example` -- `I12-AC3`: Given a request with a valid token and no editor role, When it calls the protected endpoint, Then the response status is `403`. Planted fault: the endpoint answers `200`.
- **`E`**: `A Prior Proof` -- every criterion ends with `Prior proof:` and names the audit finding, with the run and claim ids from its Proof column, that already covers the same behavior, or says `none`. A named proof is asked for before the test is written and is ported where it can be used; it counts for this build only after it runs here, through the same gate as a new test.
- **`F`**: `Where The Interface Is Not HTTP` -- some modules have a public interface that is not HTTP: a library is used by calling it, and an import is used by running it. There a criterion may be checked through a function call and its result, or through a command with its exit code and its printed summary. It is still checked from outside: the test uses only what a caller or an operator can use, and never reaches into how the code is written inside.

### Link The Reason

- **`A`**: `Every Decision Has A Reason` -- each decision in a spec links to the reason it exists: a finding in the audit at `docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md`, by its anchor such as `#f-ah`, or an entry in `docs/logs/LOG__ca-wp-to-django--decisions.md`.
- **`B`**: `Full URLs` -- the link is a full GitHub URL on this repository, anchor included, for example `https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ah`. Links point at this public repository only.

### How Specs Move

- **`A`**: `One Issue, One Pull Request` -- each module spec is its own GitHub sub-issue of the plan issue (#9) and its own pull request, which closes that sub-issue.
- **`B`**: `Reviewed On GitHub` -- the lead reviews each spec pull request on GitHub. Each settled pushback becomes a decision log entry that the spec links to.
- **`C`**: `One At A Time` -- no one moves to the next spec until the lead says so.

## Change Log

| Date | Version | Change |
|------|---------|--------|
| Dec 13 2026 | v1 | Initial spec: the numbered set, header and sections, acceptance criteria with planted faults, linked reasons, and one pull request per module spec. |
| Dec 13 2026 | v2 | Acceptance Criteria gains item `E`, the Prior proof field, approved by the lead; module spec 200 is the first to carry it. |
| Dec 13 2026 | v3 | Acceptance Criteria gains item `F`: where a module's public interface is not HTTP, a criterion may be checked through a function call and its result, or a command with its exit code and printed summary. Approved by the lead for the shared library and the two imports. |
| Dec 13 2026 | v4 | The Sections gains item `f1`: every spec names an Option B for any choice that rests on a tool or boundary not yet run here. Approved by the lead (D25). |
| Dec 13 2026 | v5 | The Sections gains item `g1`: every module spec declares a budget, the most tests it may have and the longest one green run may take. Approved by the lead (D36). All twelve module specs carry the section. |
