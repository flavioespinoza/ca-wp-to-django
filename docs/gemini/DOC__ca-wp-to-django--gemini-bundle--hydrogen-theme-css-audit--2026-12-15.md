# Gemini Bundle: Hydrogen, Audit Of The Theme's Stylesheet

**File:** `docs/gemini/DOC__ca-wp-to-django--gemini-bundle--hydrogen-theme-css-audit--2026-12-15.md`

v1.0.0 | Tue Dec 15 2026 - 06:09 AM (MST)

Gemini 4 Hydrogen read `reference/theme.css` and wrote this audit, and the SCSS tree our theme layer starts from ([issue #111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). Like every Gemini answer here, it is a lead and not a finding. What we checked comes first, then what we did with it, then the audit's claims in its own order.

## What We Checked

Each line was run against `reference/theme.css` or the running WordPress site on Dec 15 2026.

| Claim | Result |
|-------|--------|
| `--color-accent` is defined and never used | Correct: 0 uses. |
| 18 hex colors sit outside `:root` | Correct: 18, nine of them `#ffffff`. |
| 16 different font sizes | Wrong: 15, across 25 declarations. |
| 7 other white surfaces besides `.card` | Wrong in the audit's table, which says 7; its own chart says 9, and 9 is correct. |
| The menu may run off the screen at 320 to 375 pixels | Wrong: the last link ends at 283 pixels at both widths, and the page does not scroll sideways. |
| No `:focus` or `:focus-visible` rule | Correct: 0. The keyboard is not lost, though: the browser's own outline does show. |

## What We Did With It

- **`A`**: `The Theme Layer Takes None Of It` -- that layer must be equal to the original, so a finding that would change its look or its names stays out: one palette for the badge, new names for `.page-numbers`, the footer's margin moved elsewhere.
- **`B`**: `The Tokens` -- every hard-coded color now comes from a named token, which changes no pixel. `--color-accent` is not carried.
- **`C`**: `The App Layer` -- the visible keyboard outline is there, in `frontend/scss/app/_focus.scss`.

## The Audit

### Token Architecture

- **`D`**: `Tokens Bypassed` -- the stylesheet opens with 15 custom properties in `:root`, and later rules write raw hex values. A new color for a token would reach only part of the page.
- **`E`**: `White` -- `#ffffff` is written out 9 times; `var(--color-card)` is used once, on `.card`.
- **`F`**: `Other Hard-Coded Colors` -- five grays (`#111827`, `#1f2937`, `#374151`, `#9ca3af`, `#d1d5db`), two greens on `.badge` (`#ecfdf5`, `#d1fae5`), and two in the `.hero` gradient (`#0f766e`, `#134e4a`).

| Token | Value | Uses | Finding |
|-------|-------|------|---------|
| `--color-accent` | `#f59e0b` | 0 | Dead, and the same value as `--color-star`. |
| `--color-card` | `#ffffff` | 1 | Only on `.card`. |
| `--color-primary` | `#0f766e` | 5 | Bypassed in the `.hero` gradient. |
| `--color-star-empty` | `#d1d5db` | 1 | The same hex is written out again in `.site-footer`, for text. |
| `--radius` | `10px` | 4 | No scale: `.pagination .page-numbers` writes `6px` and `.badge` writes `999px`. |

### Palette And Type

- **`G`**: `Two Greens` -- the primary color is Tailwind's Teal and `.badge` uses its Emerald.
- **`H`**: `Font Sizes` -- 16 sizes across 25 declarations, with no stepped scale. Checked above: it is 15.
- **`I`**: `Focus` -- links lose their underline everywhere and have only a `:hover` state.

### WordPress Coupling

| Selector | Lines | Risk named by the audit |
|----------|-------|-------------------------|
| `.pagination .page-numbers` | 306 to 321 | It matches what WordPress's `paginate_links()` prints. Django and React must print the same classes. |
| `.site-footer` with `margin-top: 64px` | 283 to 290 | The footer carries the page's spacing, so a full-width band above it has a gap below. |
| `*`, `html`, `body`, `a`, `img` | 33 to 52 | Bare element rules reach into anything mounted on the page. |
| `.site-nav` with no `flex-wrap` | 75 to 86 | It may run off a narrow screen. Checked above: it does not. |
| One breakpoint, 640 pixels | 323 to 328 | Only `.hero`, `.site-header .container`, and `.grid` adapt. |

### What It Recommends, In Order

1. Keep the `:root` names, and back every hard-coded hex with a token.
2. Bring `.badge` and the grays to one palette, and use or remove `--color-accent`.
3. Rename `.page-numbers` and `.current`, and move the footer's margin into a layout wrapper.
4. Add `:focus-visible` outlines, and `flex-wrap: wrap` on `.site-nav`.
