# Gemini Bundle: Hydrogen, Data And Schema

**File:** `docs/gemini/DOC__ca-wp-to-django--gemini-bundle--hydrogen-data-schema--2026-12-12.md`

v1.0.0 | Sat Dec 12 2026 - 03:22 PM (MST)

This bundle covered the data and schema review: the custom post types, the field definitions, the database dump, the seed script, the compose file, and the theme files. Gemini 4 Hydrogen was asked to find risks, not to fix them, and to cite file and line for each claim. Its answer is a lead only.

The run record notes one change from the first prompt used in the Gemini app: the first two sentences name the folder of flattened files instead of an imported repository, and one sentence was added at the end ("Do not run shell commands; read each file with the file read tool."). A first attempt without that last sentence ended with an empty answer, because the model's first action was a shell command that headless read-only mode denied.

<details>
<summary>The prompt, word for word (454 words)</summary>

```txt
I'm preparing a take-home for a senior full-stack role. The files in this folder are the challenge's source files as the company sent them, with folder names flattened into the file names (wp-content_mu-plugins_cpt.php.txt is wp-content/mu-plugins/cpt.php). Read CHALLENGE.md.txt in full first. The job: replace this WordPress site with Django. That means clean models, a re-runnable data migration, server-rendered pages with matching slugs, GET /api/brands/, a React <BrandList />, SCSS rebuilt from reference/theme.css, a separate Django auth service, and a shared Python library.

Your job is to find, not to fix. Do not write the solution. Read these as the source of truth: wp-content/mu-plugins/cpt.php, wp-content/mu-plugins/acf-fields.php, db/dump.sql, scripts/seed.sh, docker-compose.yml, and the theme files.

Part 1. Check these known risks against the code and data, and say what you see for each:
1. Identity: does anything match records by title instead of WordPress ID? What breaks on a re-run if the import keys on title?
2. Dates and time zones: what form do post dates take in the dump? What happens when a Django model with USE_TZ=True compares them on a re-run?
3. Stored HTML: do any review or brand bodies, titles, or meta values contain HTML, script tags, or event attributes? Which theme templates escape them and which print them raw?
4. Ratings: where can a review's rating fall outside 1 to 5 or not be a number? Does any brand's stored average_rating disagree with the mean of its reviews?
5. Concurrency: if two editors PATCH the same brand at once, what in a naive Django implementation loses an update?

Part 2. Find anything else in the data or schema a careful engineer must handle: duplicates, orphans, missing or extra postmeta keys, slug edge cases, encoding, Yoast fields, multi-industry brands, draft or trashed posts, users with no posts.

Part 3. For each of these eight decisions, name the one fact in this repository that should drive it: (1) store or derive the brand average, (2) which postmeta become fields, JSON, or dropped, (3) migration approach and safe re-runs, (4) API pagination and filter names, (5) where BrandList state lives, (6) SCSS partials and tokens, (7) what the auth service owns and how the main app checks tokens, (8) what goes in the shared library.

Rules:
- Cite every claim with a file and line, or the exact SQL rows from db/dump.sql.
- Mark each item "seen in the code" or "inferred". Nothing here has been run.
- If something in CHALLENGE.md is ambiguous, quote it and say what the two readings are.
- Keep it as a numbered list, most important first. No praise, no summary of the challenge back to me.

Do not run shell commands; read each file with the file read tool.
```

No private paths appeared in this prompt, so nothing was replaced. The word count is by whitespace-separated tokens.

</details>
