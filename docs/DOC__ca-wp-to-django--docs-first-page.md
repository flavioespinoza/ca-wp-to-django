# ca-wp-to-django Code Documentation

This repository is a WordPress-to-Django rebuild of a small consumer-reviews directory of brands and reviews. It was built from a live-fire audit of the original WordPress site, with every decision linked to its proof.

## Read The Project First

- [The Django Rebuild](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/README.md#the-django-rebuild) -- how to start the stack, import WordPress data, call the API, and run every check.
- [The Canonical Spec (sections 1 to 8)](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#1-schema-modeling) -- the eight architectural decisions that `CHALLENGE.md` names.
- [What We Caught In The Old Site](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--what-we-caught-in-the-old-site.md) -- which numbers differ from WordPress on purpose and what the audit proved.
- [How Each Criterion Is Proven](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--how-each-criterion-is-proven.md) -- how every requirement maps to its spec, tests, and evidence.
- [The Build Timeline](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--build-timeline.md) -- the build order of the modules, what each depends on, and what it must pass.
- [Change Orders](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--change-orders.md) -- what we changed in a spec after the build had begun, and why.

## Look Something Up In The Code

- [Python](python/index.md) -- the models, the two imports, the API, the tokens, and the check both services share.
- [TypeScript](typescript/README.md) -- the `<BrandList />` component and the shape of the API's answer.
- [SCSS](scss/index.md) -- the stylesheet's two entry files and its colors, lengths, and fonts.
- [Every Other File](https://github.com/flavioespinoza/ca-wp-to-django) -- in the repository, where each one opens with a comment that says what it is for.

## Read Why We Did It This Way

- [Why We Did It This Way](why-we-did-it-this-way.md) -- five short stories behind the choices that can surprise a reader on first look.
