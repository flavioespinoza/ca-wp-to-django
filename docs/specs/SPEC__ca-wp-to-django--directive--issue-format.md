# SPEC: Directive -- How Issues Are Written In This Repository

**File:** `docs/specs/SPEC__ca-wp-to-django--directive--issue-format.md`

v3 | Sun Dec 13 2026 - 03:59 PM (MST)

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

- **`A`**: `Every Change Starts As An Issue` -- every piece of work in this repository starts as a GitHub issue, lands on a branch named `issue-N-<topic>`, and reaches `main` only through a pull request reviewed by the lead.
- **`B`**: `No Change Is Too Small` -- a misspelling, a missing colon, a one-line fix, or a wording tweak still gets an issue, a branch, and a pull request.
- **`C`**: `Remind The Lead` -- when the lead asks for a small change without an issue, the agent says it needs an issue and stages the issue before touching any file.

### Title And Body

- **`A`**: `Prefixed Title` -- every issue title starts with a bracketed type tag: `[FEAT]`, `[FIX]`, `[DOCS]`, `[CHORE]`, or `[TEST]`, followed by a short imperative summary.
- **`B`**: `Formatting` -- use double dashes `--` and never em dashes. Use lettered items, with lowercase sub-items (`a1`, `a2`). Avoid contractions in formal issue text.
- **`C`**: `Sections` -- open with one short paragraph stating the problem or goal, followed by concise lettered sections for what changes (`## What Changes` or `## Design`) and acceptance (`## Done When`).
- **`D`**: `Initial Prompt At The End` -- every issue ends with a section titled `## Initial Prompt`, written per [the initial prompt directive](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--directive--initial-prompt.md).

### Tagging And Mentions

- **`A`**: `Tag The Lead By His Real Login, Bare` -- on GitHub write the lead's tag as his real login, @flavioespinoza, bare, with no backticks around it, wherever the lead must act, approve, or is named in a handoff (never write `"via Flavio"` alone). Written bare, the tag notifies him, and because it is his own login it notifies no one else. `@Flavio` is not his login: written bare it would notify whichever account owns it. A customer is tagged the same way, by the customer's real login, bare. Do not add the tag to items that require no action from him.
- **`B`**: `Agent Names In Backticks` -- use an `@` name only where an agent is assigned work (inside `## Initial Prompt`), wrapped in backticks such as `` `@Compass` `` so GitHub notifies no account. Elsewhere in prose, write the plain agent name without `@`.
- **`C`**: `Not Yet In Place: Agents With Accounts Of Their Own` -- agents may later get GitHub accounts of their own (for example `helper-macbook-pro`; a GitHub login may hold single hyphens). An agent that has one is then tagged by that login, bare, like the lead. Until then every agent name stays in backticks.

## Change Log

| Date | Version | Change |
|------|---------|--------|
| Dec 13 2026 | v1 | Initial directive: issue-first rule for changes of any size, lead reminder, title and section layout, `@Flavio` and backticked `@<Agent>` tagging rules, and required `## Initial Prompt` ending ([issue #56](https://github.com/flavioespinoza/ca-wp-to-django/issues/56)). |
| Dec 13 2026 | v2 | The Summary links the reason this page exists (D37). Title And Body item `B` no longer names which letters a list may use: no source backs that list, and issues here use every letter. Tagging item `A`: the lead's tag is written in backticks on GitHub, like the agent names, so no account that owns the login is notified; the `@` sign stays. |
| Dec 13 2026 | v3 | The lead decided how he is tagged: by his real GitHub login, @flavioespinoza, written bare, so the tag notifies him and no one else; a customer is tagged the same way. This replaces the backticks of version 2. Agent names stay in backticks. Tagging gains item `C`, not yet in place: an agent that later gets a GitHub account of its own is tagged bare too. The two sentences that named the lead as `@Flavio` now say "the lead". |
