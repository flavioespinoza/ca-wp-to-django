# The SCSS Source Tree

**File:** `frontend/scss/README.md`

The source of the stylesheet, in two layers. The theme layer is `reference/theme.css` taken apart: the same class names and the same values, in named pieces. The app layer adds to it: blocks the theme never had, and a few additions to the theme's own blocks. Why it is built this way is in [module spec 400](../../docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md).

## Compile It

From the root of the repository, with Docker and nothing else:

```bash
docker compose --profile frontend run --rm --build frontend python manage.py compile_scss
```

It writes two files to `frontend/dist/`, which is not committed:

- **`A`**: `theme.css` -- the theme layer alone, from `theme.scss`. The swap test serves it on the WordPress site in place of the theme's own stylesheet, and no pixel may change.
- **`B`**: `main.css` -- the theme layer, then the app layer, from `main.scss`. This is the file the site serves.

## The Folders

```txt
frontend/scss/
  theme.scss      the theme layer alone
  main.scss       the theme layer, then the app layer
  abstracts/      every color, length, and font, with the functions and mixins that read them; prints no CSS
  base/           the custom properties, the reset, and links
  layout/         the frame of every page: container, grid, section, header, footer
  components/     pieces for any page: hero, card, stars, badge, review item, pagination
  pages/          rules for one kind of page: a brand, a review, a plain page
  app/            the app layer, one partial for each block: new blocks, and additions to the theme's
```

## Two Ways To Name A Class

- **`C`**: `In The Theme Layer` -- the theme's own names, one block at the root and its parts nested inside it: `.card .excerpt`. They stay as they are, because the swap test needs them.
- **`D`**: `In The App Layer` -- block, element, modifier, and one class to a selector: `.status-message__action`. A few partials, such as `_card.scss`, also add to a block of the theme. They may add a property, and they may not change one the theme sets. A test holds the written list of every such addition, and fails on any other.

## Add A Component

1. Make `app/_name.scss`, named for its block, and start it with `@use "../abstracts" as *;`.
2. Take every color and length from a function: `color(primary)`, `space(22)`, `radius(sm)`. A name that does not exist stops the build. Write a narrow-screen rule with `@include respond-below(narrow)`.
3. Add one `@forward` line to `app/_index.scss`.
4. Compile, then run the tests with `FRONTEND_TARGET=test docker compose --profile frontend run --rm --build frontend`.

If the rule is for a class of the theme, it must add and not change, and it needs a line in `ALLOWED_ADDITIONS` in `frontend/tests/acceptance/test-i31-module-400-scss.test.mjs`, with its reason.

A theme rule changes only when `reference/theme.css` does.

## What Was Left Out

- **`E`**: `--color-accent` -- the reference defines it, never uses it, and gives it the value of `--color-star`.
