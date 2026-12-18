# How The Audit Was Reworked

**File:** `docs/DOC__ca-wp-to-django--how-the-audit-was-reworked--2026-12-12.md`

v1.2.1 | Thu Dec 17 2026 - 07:24 AM (MST)

This page summarizes work done offline between two points of the recorded session: the record jumps from 12:58 PM to 1:49 PM on Sat Dec 12 2026, and this page explains what happened in between and after to rework the "Delta Live-Fire Audit" document.

## Step 1: Report Written for Reviewers

Delta, a team of AI agents that ran the original WordPress site in Docker and proved or disproved every claim with a command and its raw output, wrote the first draft as a briefing for the orchestrating agent. The draft was not technically wrong. It was written for an agent to work from, not for a person to read.

Flavio Espinoza, the lead, and the orchestrating agent went back and forth on it and looked up how people read long reports. The lead then worked with Neon, a Gemini model, online, to redesign the layout. Two of the methods behind the new design:

- **Answer first.** The [inverted pyramid](https://www.nngroup.com/articles/inverted-pyramid/) puts the conclusion at the top and the detail below it. The two decisions that matter most now come before the counts and the tables.
- **Two levels.** [Progressive disclosure](https://www.nngroup.com/articles/progressive-disclosure/) shows what a reader needs first and folds the rest away. The findings that force a decision stay open. The 20 that need no work and the 17 that were disproven are folded, each with its count in the title.

Both are now part of how the team writes every report, as Step 2 explains.

## Step 2: Set a Standing Readability Spec

Research on how people read complex findings from the Nielsen Norman Group, W3C WCAG 2.2, GitHub documentation, and the Google developer documentation style guide became a standing spec for every report the team writes. This spec also became Delta's top priority.

## Step 3: Review in Three Passes

The lead reviewed the report in three passes. The Wispr Flow Notetaker recorded the first pass from 12:18:58 PM to 12:34:46 PM. His rule, in his own words: "The issue is not that the doc is too long. It's that it's not human consumable, so let's get it that way."

## Step 4: Replace Mermaid Diagrams with Site-Styled Images

The diagrams changed from Mermaid to images drawn in the style of the lead's own site. The players diagram became the Delta diagram from that site, with a new row added for the Gemini chat runs and the cross-check.

## Step 5: Check Drafts Against the Original by Script

A script checked two independent Gemini drafts of the new layout against the original document. Both drafts kept all 57 finding ids of the original document, all 290 distinct run and claim references, and all 15 key numbers. The team chose one draft and finalized it as version 1.1.0. The audit has been revised since; its current version is v1.3.2, and it counts 57 findings that force a decision.

## Step 6: Define "Top Review"

The team defined "top review" in direct response to the brief's words, "you decide what 'top' means and document it". That definition includes a policy pushback, five cited sources, and one rule: the most recent published review whose plain-text body has at least 200 characters (falling back to all published reviews), ties broken by body length, star rating, title, reviewer name, then record id; none means no snippet. See [the definition](DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-d).

## Step 7: Rewrite Decision 1 as a Proven Deduction

The team rewrote Decision 1, where the rating comes from, as a deduction that shows what was observed, what was deduced, and how each step was proven on the running site. The proof of Decision 1 now shows the actual database query Delta ran and its raw output table.

Every change kept the evidence; only the layout and the explanations changed.
