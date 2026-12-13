# SPEC: Directive -- How Issues Are Written In This Repository

**File:** `docs/specs/SPEC__ca-wp-to-django--directive--issue-format.md`

v2 | Sun Dec 13 2026 - 03:56 PM (MST)

**Status:** Active
**Type:** Decision Record
**Created:** Dec 13 2026
**See-Also:** `SPEC__ca-wp-to-django--directive--spec-format.md`, `SPEC__ca-wp-to-django--directive--initial-prompt.md`

---

## Summary

- **`A`**: `What This Page Is` -- the rule for when an issue is opened and how every issue in this repository is titled, structured, and ended. Read it before opening or staging any issue.
- **`B`**: `The Reason` -- decision log entry [D37](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d37-two-directives-how-an-issue-is-written-and-the-initial-prompt-it-carries): the issue-first rule had two gaps, an issue with no prompt for the agent who does the work, and a small change talked into skipping the issue.

## Design

### Issue First, No Change Too Small

- **`A`**: `Every Change Starts As An Issue` -- every piece of work in this repository starts as a GitHub issue, lands on a branch named `issue-N-<topic>`, and reaches `main` only through a pull request reviewed by `@Flavio`.
- **`B`**: `No Change Is Too Small` -- a misspelling, a missing colon, a one-line fix, or a wording tweak still gets an issue, a branch, and a pull request.
- **`C`**: `Remind The Lead` -- when `@Flavio` asks for a small change without an issue, the agent says it needs an issue and stages the issue before touching any file.

### Title And Body

- **`A`**: `Prefixed Title` -- every issue title starts with a bracketed type tag: `[FEAT]`, `[FIX]`, `[DOCS]`, `[CHORE]`, or `[TEST]`, followed by a short imperative summary.
- **`B`**: `Formatting` -- use double dashes `--` and never em dashes. Use lettered items, with lowercase sub-items (`a1`, `a2`). Avoid contractions in formal issue text.
- **`C`**: `Sections` -- open with one short paragraph stating the problem or goal, followed by concise lettered sections for what changes (`## What Changes` or `## Design`) and acceptance (`## Done When`).
- **`D`**: `Initial Prompt At The End` -- every issue ends with a section titled `## Initial Prompt`, written per [the initial prompt directive](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--directive--initial-prompt.md).

### Tagging And Mentions

- **`A`**: `Always Tag @Flavio, In Backticks` -- write the lead's tag with the `@` sign and inside backticks, `` `@Flavio` ``, wherever the lead must act, approve, or is named in a handoff (never write `"via Flavio"` alone). The backticks matter on GitHub: a bare `@` name notifies whichever account owns that login, and the login `Flavio` is not the lead's. Do not add the tag to items that require no action from him.
- **`B`**: `Agent Names In Backticks` -- use an `@` name only where an agent is assigned work (inside `## Initial Prompt`), wrapped in backticks such as `` `@Compass` `` so GitHub notifies no account. Elsewhere in prose, write the plain agent name without `@`.

## Change Log

| Date | Version | Change |
|------|---------|--------|
| Dec 13 2026 | v1 | Initial directive: issue-first rule for changes of any size, lead reminder, title and section layout, `@Flavio` and backticked `@<Agent>` tagging rules, and required `## Initial Prompt` ending ([issue #56](https://github.com/flavioespinoza/ca-wp-to-django/issues/56)). |
| Dec 13 2026 | v2 | The Summary links the reason this page exists (D37). Title And Body item `B` no longer names which letters a list may use: no source backs that list, and issues here use every letter. Tagging item `A`: the lead's tag is written in backticks on GitHub, like the agent names, so no account that owns the login is notified; the `@` sign stays. |
