# Gemini Bundle: Hydrogen, Front End

**File:** `docs/gemini/DOC__ca-wp-to-django--gemini-bundle--hydrogen-front-end--2026-12-12.md`

v1.0.1 | Sat Dec 12 2026 - 04:27 PM (MST)

This bundle covered the front end: the React `<BrandList />` component and the SCSS source tree. Gemini 4 Hydrogen received the brief, the compiled stylesheet, the two card templates, the theme `functions.php`, and two earlier read-only reviews of the same code. It was asked to lay out options and costs, not to write code or pick a design. Its answer is a lead only.

<details>
<summary>The prompt, word for word (512 words)</summary>

```txt
Put this title at the top of your answer, alone on the first line: NEON -- Front End

We are replacing a WordPress site with Django. This chat is about the front end: a React <BrandList /> component and an SCSS source tree. I've uploaded the brief (CHALLENGE.md), the compiled stylesheet (reference/theme.css), the two templates that render brand cards today (front-page.php, archive-brand.php) and the theme's functions.php, plus two earlier read-only reviews of this code: docs_ai-log_GEMINI__neon--scss-and-card.md.txt (a map of the stylesheet and the cards) and docs_ai-log_GEMINI__neon--api-contract.md.txt (the options for GET /api/brands/).

The brief, in its words: <BrandList /> consumes GET /api/brands/, has an industry filter (single or multi-select) and a sort control, handles loading, empty and error states, is keyboard accessible with semantic markup, and is responsive. The SCSS is graded on structure: design tokens, partials, naming conventions, separation of concerns, and how easy it is for a second engineer to extend. The questions to answer: where <BrandList /> state lives, how filter and sort state stay in the URL, the loading and error experience, why these partials and tokens, and how a second engineer adds a component without breaking ours.

Your job is to lay out the options and their costs, not to write code or pick for me.

Part 1. <BrandList />:
1. Where state lives: local component state, a reducer, a data-fetching library, or the URL as the single source of truth. For each: what it costs, and how the back button, a shared link, and a page refresh behave.
2. Syncing filter, sort and page to the URL: which changes reset the page number, push versus replace in history, and how to read the URL on first load.
3. Fetching: cancelling a stale request when filters change quickly, race conditions between responses, retries, and what the error state offers the user.
4. Loading, empty and error states: what each shows, how each is announced to a screen reader, and where focus goes after a filter change.
5. Accessibility patterns for a multi-select industry filter and a sort control (native elements versus ARIA widgets), the star rating's accessible name, and the card's link and heading structure. Name the WAI-ARIA pattern for each.
6. How each of the above is tested.

Part 2. The SCSS tree:
1. Organization options (for example ITCSS, the 7-1 pattern, or tokens plus components only) for a stylesheet of this size, with the cost of each.
2. Tokens: Sass variables versus CSS custom properties versus both, and what each allows (theming, runtime changes, use from React).
3. Naming: BEM or not, given the flat names and heading-tied selectors the stylesheet uses today.
4. What makes the tree easy for a second engineer to extend, and what would let a new component break an old one.
5. How to show the compiled output is equivalent to reference/theme.css in structure without matching it byte for byte.

Rules:
- Cite every claim with the uploaded file and line, or say "general knowledge, unverified".
- Numbered list, most important first. No praise, no summary of the brief back to me.
```

The first line, "NEON -- Front End", was sent to Hydrogen as written and is shown as written. No private paths appeared in this prompt, so nothing was replaced. The word count is by whitespace-separated tokens.

</details>
