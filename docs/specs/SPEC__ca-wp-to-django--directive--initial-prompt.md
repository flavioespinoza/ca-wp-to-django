# SPEC: Directive -- How Initial Prompts Are Written In Issues

**File:** `docs/specs/SPEC__ca-wp-to-django--directive--initial-prompt.md`

v3 | Sun Dec 13 2026 - 03:59 PM (MST)

**Status:** Active
**Type:** Decision Record
**Created:** Dec 13 2026
**See-Also:** `SPEC__ca-wp-to-django--directive--spec-format.md`, `SPEC__ca-wp-to-django--directive--issue-format.md`

---

## Summary

- **`A`**: `What This Page Is` -- the rule for the `## Initial Prompt` section at the end of every GitHub issue in this repository. Keep it lean so the assigned agent can start immediately with clear boundaries.
- **`B`**: `The Reason` -- decision log entry [D37](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d37-two-directives-how-an-issue-is-written-and-the-initial-prompt-it-carries): an issue could be opened with no prompt for the agent who does the work, and a prompt kept in the issue sits on the public record beside the work it started.

## Design

### Heading And Addressing

- **`A`**: `Section Heading` -- the section at the end of an issue is titled `## Initial Prompt`.
- **`B`**: `H3 Addressee Line` -- each prompt opens with `` ### For `@<Agent>`, From `@<Sender>`, Via @flavioespinoza `` (or `` ### For `@<Agent>`, From @flavioespinoza `` when issued directly by the lead). If an issue hands sequential steps to two agents, use one H3 block per agent.
- **`C`**: `Tagging Rules` -- wrap every agent name in backticks (for example `` `@Blacksmith` ``, `` `@Compass` ``, `` `@Helper - MacBook Pro` ``) so GitHub notifies no account. Tag the lead by his real GitHub login, @flavioespinoza, written bare with no backticks (never `"via Flavio"` alone, and never `@Flavio`, which is not his login): a bare `@` name notifies whichever account owns that login, so his own login notifies him and no one else. A customer is tagged the same way, by the customer's real login. Use an `@` name only where an agent is assigned work or a person must act.

### Four Lean Parts, Nothing More

- **`A`**: `First Words` -- the prompt body begins with the exact words `"Your task is"` and states the concrete deliverable in one to three sentences, citing the spec or rule it implements.
- **`B`**: `Tests First` -- for any code, script, or gate change, state that tests are written first, committed while failing (the red commit), and kept sealed once green. Omit or adapt only for pure documentation issues.
- **`C`**: `Fences` -- name the exact allowed and forbidden paths, state that work happens in a `git worktree` on a branch named `issue-N-<topic>` (never switching the branch of a shared folder), forbid reading `.env`, require commits to name the issue, and state whether to open a draft pull request.
- **`D`**: `Report` -- name the exact lines or facts the agent must return when done (for example: red commit, implementation commit, test count, and pull request link).
- **`E`**: `Keep It Lean` -- include only those four parts (task, tests first, fences, report). Background rationale belongs in the issue body above `## Initial Prompt`, not inside the prompt.

## Change Log

| Date | Version | Change |
|------|---------|--------|
| Dec 13 2026 | v1 | Initial directive: H3 addressee format with backticked `@<Agent>` and `@Flavio`, `"Your task is"` opening, and the lean four-part structure (task, tests first, fences, report) ([issue #56](https://github.com/flavioespinoza/ca-wp-to-django/issues/56)). |
| Dec 13 2026 | v2 | The Summary links the reason this page exists (D37). Tagging item `C`: the lead's tag is written in backticks on GitHub, like the agent names, so no account that owns the login is notified; the `@` sign stays. The two heading examples in item `B` of Heading And Addressing are rewritten as code spans that render: a backslash does not escape a backtick inside a code span, so the tags in them showed outside the code. |
| Dec 13 2026 | v3 | The lead decided how he is tagged: by his real GitHub login, @flavioespinoza, written bare, so the tag notifies him and no one else; a customer is tagged the same way. This replaces the backticks of version 2, in Tagging Rules item `C` and in the two heading examples of item `B`. Agent names stay in backticks. |
