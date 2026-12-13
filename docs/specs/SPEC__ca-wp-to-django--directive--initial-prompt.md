# SPEC: Directive -- How Initial Prompts Are Written In Issues

**File:** `docs/specs/SPEC__ca-wp-to-django--directive--initial-prompt.md`

v1 | Sun Dec 13 2026 - 03:52 PM (MST)

**Status:** Active
**Type:** Decision Record
**Created:** Dec 13 2026
**See-Also:** `SPEC__ca-wp-to-django--directive--spec-format.md`, `SPEC__ca-wp-to-django--directive--issue-format.md`

---

## Summary

- **`A`**: `What This Page Is` -- the rule for the `## Initial Prompt` section at the end of every GitHub issue in this repository. Keep it lean so the assigned agent can start immediately with clear boundaries.

## Design

### Heading And Addressing

- **`A`**: `Section Heading` -- the section at the end of an issue is titled `## Initial Prompt`.
- **`B`**: `H3 Addressee Line` -- each prompt opens with `### For \`@<Agent>\`, From \`@<Sender>\`, Via \`@Flavio\`` (or `### For \`@<Agent>\`, From \`@Flavio\`` when issued directly by `@Flavio`). If an issue hands sequential steps to two agents, use one H3 block per agent.
- **`C`**: `Tagging Rules` -- wrap every agent name in backticks (for example `` `@Blacksmith` ``, `` `@Compass` ``, `` `@Helper - MacBook Pro` ``) so GitHub notifies no account. Always write `@Flavio` with the `@` sign (never `"via Flavio"` alone), and use an `@` name only where an agent is assigned work.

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
