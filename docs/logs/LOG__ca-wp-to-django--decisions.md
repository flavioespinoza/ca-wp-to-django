# Decision Log

**File:** `docs/logs/LOG__ca-wp-to-django--decisions.md`

Created: Sat Dec 12 2026 - 10:01 AM (MST)

v8 | Updated: Sun Dec 13 2026 - 08:05 AM (MST)

Every decision made while building this take-home, in the order it was made. Entries are only ever added; nothing is deleted or rewritten. A later change of mind is a new entry that points back to the one it replaces.

Each entry gives the time, what was done, why, the proof (a command and its output, or a commit), and the session point: the lettered item in the recorded working session where it happened. Session points become links to the published session page when the build is done.

## D1. Local Claude Setup

- **Time:** Sat Dec 12 2026 - 09:44 AM (MST)
- **What:** added `.claude/CLAUDE.md` (names the lead, the crew, the commit rules, and that shipped files stay as shipped), `.claude/settings.json` (never read `.env`; ask before `git push`, `make reset`, or `docker compose down -v`), five agent definitions in `.claude/agents/` (Architect, Blacksmith, Sherlock, Editor, Designer), and `.vscode/settings.json` (the editor color theme).
- **Why:** every agent working in this repo reads the same rules, and the riskiest commands need a human yes. The shipped `.claude/settings.local.json` was left exactly as it came.
- **Proof:** commit `bc43613`. Before any change, the clone was checked against the original: all 2471 tracked files had identical SHA-256 hashes (`git ls-files -z | xargs -0 shasum -a 256`, compared with `diff`).
- **Session point:** K to AK (proposal and files), BA (commit), F to H (the hash check).

## D2. Public Repository, With ConsumerAffairs As A Fetch-Only Upstream

- **Time:** Sat Dec 12 2026 - 09:57 AM (MST)
- **What:** created the public repository `flavioespinoza/ca-wp-to-django` and pushed `main`. The original ConsumerAffairs repository was renamed from `origin` to `upstream`, and its push URL was set to `no-push`.
- **Why:** this work needs its own home for issues and pull requests. A GitHub fork was not used; the instruction on the intro call was not to fork the repository. Keeping the original as `upstream` allows fetching its changes, and the blocked push URL means no push can ever reach ConsumerAffairs, even by mistake.
- **Proof:** `git ls-remote origin main` returned `bc4361308e323245a2909a2e28b27ea259fe921e`. `git remote -v` shows `upstream no-push (push)`. A test `git push upstream main` failed with `fatal: 'no-push' does not appear to be a git repository`.
- **Session point:** BX to CG.

## D3. Folder Names Follow ConsumerAffairs, File Names Follow FX

- **Time:** Sat Dec 12 2026 - 10:22 AM (MST)
- **What:** logs go in `docs/logs/` and specs in `docs/specs/`. The decision log moved to `docs/logs/`, and the README link points there.
- **Why:** in our own repos, folders are named like `_docs/` and `_specs/`, because VS Code's Explorer sorts them to the top, even above `.claude/` and `.vscode/`. This is the ConsumerAffairs codebase, so it follows their convention: their public repositories use common folder names, like `docs/` and `tests/`, with no leading underscore. The files we write inside those folders still follow our FX naming standard, for example `LOG__ca-wp-to-django--decisions.md`.
- **Proof:** `gh repo list ConsumerAffairs --visibility public` lists 33 repositories. The top-level folders of the eight most recently pushed (`gh api repos/ConsumerAffairs/<repo>/contents`) include `docs` in `django-eventlog-ca`, `oauth2client`, and `twilio-python`, and `tests` in four of them; none starts with an underscore.
- **Second check:** their `docs/` folders are documentation sites with one `docs/` at the repository root, for example `django-axes/docs` holds `1_requirements.rst` to `10_changelog.rst` with `conf.py` and `index.rst`, and `oauth2client/docs` holds `conf.py`, `_static/`, and `source/` (`gh api repos/ConsumerAffairs/<repo>/contents/docs`). None of the 33 public repositories has a top-level `specs` or `logs` folder. So logs and specs live inside the one `docs/`: `docs/logs/` and `docs/specs/`.
- **Session point:** CT, and DA for the second check.

## D4. Every Commit Credits Its Agents As A Tree

- **Time:** Sat Dec 12 2026 - 11:25 AM (MST)
- **What:** every commit message in this repo ends with a `CREDIT` block drawn as a tree: the agent that ran the session at the top, and under it every agent it started, each with its short ID (the first 8 characters of its session or agent ID) and its model. Then one `Co-Authored-By` line per model.
- **Why:** this is agent orchestration: one orchestrating agent directs specialist agents (an Architect that designs, a Blacksmith that builds, investigators and editors), the way the brief expects AI to be directed and owned. The tree shows the chain of command on every commit. If something in a commit is wrong, the short IDs lead straight to the transcript of the agent that wrote it and the model it ran on, which is what comparing models needs. Credits are filled from a ledger that records every subagent as it finishes, so nobody has to remember who worked.
- **Example:**

```txt
CREDIT
Helper - MacBook Pro (adbf8def), Opus 5.5
└── Blacksmith (aafe73dd), Sonnet 5.5
```

- **Proof:** the commit kit's tests include this tree shape byte for byte and pass (`results: 32/32 passed`); the first commits that carry it are in the tooling repository that builds these messages.
- **Session point:** FC.

## D5. Delta's Findings, Reworked For People, And The Reason Behind Every Line Of Code

- **Time:** Sat Dec 12 2026 - 03:23 PM (MST)
- **What:** Delta's report became the Delta Live-Fire Audit (`docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md`), with its diagrams in `docs/img/`, a page on how it was reworked (`docs/DOC__ca-wp-to-django--how-the-audit-was-reworked--2026-12-12.md`), and pages on how the Gemini models were briefed (`docs/gemini/`). From here on, every spec and every module, class, and function links to the reason it exists, as a full URL with its anchor, in Python on a `See:` line in the docstring.
- **Why:** the lead's review rule: "The issue is not that the doc is too long. It's that it's not human consumable, so let's get it that way." A finding nobody can read is a finding nobody acts on, and code that links to its reason can be defended line by line.
- **Proof:** the lead's first review was recorded by the Wispr Flow Notetaker from 12:18:58 PM to 12:34:46 PM (`docs/DOC__ca-wp-to-django--issue-2-review-part-1--2026-12-12.md`). Two independent layouts were checked by script against the original: all 58 finding ids of the original document (the audit as it stands counts 57 findings that force a decision), all 290 run and claim references, and all 15 key numbers kept.
- **Session point:** the record resumes after the offline review; see the process page.

## D6. Personal Claude Settings Removed From The Repository

- **Time:** Sat Dec 12 2026 - 07:20 PM (MST)
- **What:** `.claude/settings.local.json`, which shipped with the challenge, is removed from the repository and added to `.gitignore`, so it cannot be committed again. The shared settings stay in `.claude/settings.json`.
- **Why:** a `settings.local.json` holds one person's settings for one machine. This one exposed nothing secret, but it carried a local username and a folder path from someone's computer. The same file is where people keep personal tokens, emails, and allow-rules for their own scripts, so committing it is how those leak. The lead: "Even though, again, this did not expose anything, it could have."
- **Proof:** `git log -- .claude/settings.local.json` shows it arrived in the first commit of the challenge; `git rm` and the `.gitignore` line are in the commit that closes issue #7.
- **Session point:** issue #7, opened by the lead.

## D7. Page Numbers For The Brand Listing

- **Time:** settled by the lead before the Architect started; on record in the Architect's brief at v4.1.0, Sun Dec 13 2026 - 07:05 AM (MST).
- **What:** `GET /api/brands/` is paginated by page number, and every ordering ends in the record id. A cursor replaces it only if a mobile client becomes real.
- **Why:** the lead: "page numbers with an id tie-break; a cursor is the answer if mobile comes up." A card grid with page links needs a count and a page number. Without a tie-breaker two identical requests can return different orders ([finding `W`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-w)), and a cursor on the average rating repeats or misses the boundary row ([finding `V`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-v)), so the cursor that finding `V` proposes is not taken for this endpoint.
- **Proof:** [the brief, item N](https://github.com/flavioespinoza/ca-wp-to-django/blob/7f36afb40af7636f4e01e217c29b9c97ab7c2024/docs/briefs/BRIEF__architect--ca-wp-to-django--2026-12-12.md#L37); findings `U`, `V`, and `W` in the audit.
- **Session point:** the Architect's brief, Already Settled By Flavio, item N.

## D8. No Token Is 401, The Wrong Role Is 403

- **Time:** settled by the lead before the Architect started; on record in the Architect's brief at v4.1.0, Sun Dec 13 2026 - 07:05 AM (MST).
- **What:** on the protected endpoint, a request with no token or a bad token gets `401`, a valid token without the editor role gets `403`, and an editor gets `200`.
- **Why:** the lead: "No or bad token gets 401, a valid token without the role gets 403, an editor gets 200." The two answers tell a caller two different things: sign in, or you may not. The framework does not do this by default: without an authenticate header it answers `403` to a request with no token ([finding `AM`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am)).
- **Proof:** [the brief, item O](https://github.com/flavioespinoza/ca-wp-to-django/blob/7f36afb40af7636f4e01e217c29b9c97ab7c2024/docs/briefs/BRIEF__architect--ca-wp-to-django--2026-12-12.md#L38).
- **Session point:** the Architect's brief, Already Settled By Flavio, item O.

## D9. The Auth Service Has Its Own Container And Its Own Database

- **Time:** settled by the lead before the Architect started; on record in the Architect's brief at v4.1.0, Sun Dec 13 2026 - 07:05 AM (MST).
- **What:** the auth service is a separate Django project that runs in its own container with its own database, wired into `docker-compose.yml`. No foreign key crosses from the main app's database to the auth database.
- **Why:** the lead: "the auth service runs in its own container with its own database, wired into `docker-compose.yml`". `CHALLENGE.md` asks for it in two places (lines 83 and 156). Django refuses a foreign key across two databases ([finding `S`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-s)), so the two services share an id, never a table.
- **Proof:** [the brief, item Q](https://github.com/flavioespinoza/ca-wp-to-django/blob/7f36afb40af7636f4e01e217c29b9c97ab7c2024/docs/briefs/BRIEF__architect--ca-wp-to-django--2026-12-12.md#L40); [CHALLENGE.md line 83](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/CHALLENGE.md#L83).
- **Session point:** the Architect's brief, Already Settled By Flavio, item Q.

## D10. The Versions Are The Ones Delta Proved

- **Time:** Sun Dec 13 2026 - 07:52 AM (MST)
- **What:** the build pins Django 6.1.4, Django REST Framework 3.18.3, and Python 3.13. The README gives the reason.
- **Why:** the lead, answering the Architect's question on issue #9: "Pin what Delta proved: Django 6.1.4, Django REST Framework 3.18.3, Python 3.13, with the reason in the README." Every destination finding in the audit was proven on these versions, and a Django 5.x destination was never run ([Version Facts](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#version-facts)). The trade-off: ConsumerAffairs' public libraries target Django 5.2 LTS, so this build is one feature release ahead of them; the shared library keeps a loose lower bound so a 5.2 host can still install it.
- **Proof:** [the lead's answers on issue #9](https://github.com/flavioespinoza/ca-wp-to-django/issues/9#issuecomment-7674452026), item B. Checked through Context7 on Sun Dec 13 2026: at tag `6.1.4` of `django/django`, `django/__init__.py` line 3 reads `VERSION = (6, 1, 4, "final", 0)` and `pyproject.toml` line 8 reads `requires-python = ">= 3.12"`; at `3.18.3` of `encode/django-rest-framework`, `rest_framework/__init__.py` line 11 reads `__version__ = '3.18.3'` and `pyproject.toml` line 19 lists `Framework :: Django :: 6.1`.
- **Session point:** the Architect's step B questions on issue #9, item B.

## D11. One Cut-Over, Then Django Owns Every Row

- **Time:** Sun Dec 13 2026 - 07:52 AM (MST)
- **What:** the migration is a one-time cut-over, not a standing sync. The import can be re-run safely until go-live. After go-live Django owns every row, and a re-run never touches a field Django owns: the short description, credentials, and roles.
- **Why:** the lead: "The import is re-runnable until go-live; after that Django owns every row, and a re-run never touches a field Django owns." `CHALLENGE.md` line 45 asks for an import that is "re-runnable without producing duplicates", and line 115 puts the WordPress editor experience out of scope. This settles what four findings turn on: a destination edit erased by the next import ([`K`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-k)), deletes not mirrored ([`L`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-l)), renamed slugs ([`M`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-m)), and passwords and roles reverted ([`AI`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ai)).
- **Proof:** [the lead's answers on issue #9](https://github.com/flavioespinoza/ca-wp-to-django/issues/9#issuecomment-7674452026), item C.
- **Session point:** the Architect's step B questions on issue #9, item C.

## D12. The Canonical Spec Sets The Front-End Boundaries, The Designer Decides The Look

- **Time:** Sun Dec 13 2026 - 07:52 AM (MST)
- **What:** for the React component and the SCSS, the canonical spec fixes the boundaries: where state lives, how the URL carries it, and the partial and token structure. The Designer decides the look inside those boundaries, in the module specs.
- **Why:** the lead: "The canonical spec sets the boundaries for state and SCSS; the Designer decides the look inside them, in the module specs." `CHALLENGE.md` lists component state (line 108) and SCSS architecture (line 109) among the decisions to defend, so they are architecture; colors, spacing, and polish are design.
- **Proof:** [the lead's answers on issue #9](https://github.com/flavioespinoza/ca-wp-to-django/issues/9#issuecomment-7674452026), item E.
- **Session point:** the Architect's step B questions on issue #9, item E.

## D13. Two Code Conventions For This Repository

- **Time:** Sun Dec 13 2026 - 07:54 AM (MST)
- **What:** two conventions hold in all code here. First, when a simple string method does the job, use it instead of a regular expression. Second, front-end files are named in lowercase with dashes, and React hooks live in a `hooks/` folder.
- **Why:** the lead: "when a simple string method does the job (`name.startswith("aws-sm:")`), use it instead of a regular expression. It is easier to read and harder to get wrong." And: "front-end files are named in lowercase with dashes (`brand-card.tsx`), and React hooks, the shared logic such as `useBrandSearch`, live in a `hooks/` folder." One naming rule means a file is found by guessing its name, on any file system, whatever its letter case rules.
- **Proof:** [the lead's answer on issue #9](https://github.com/flavioespinoza/ca-wp-to-django/issues/9#issuecomment-7674480620), items A and B.
- **Session point:** the Architect's step B report, the note on code conventions.

## D14. CHALLENGE.md Is The Only Source Of Requirements

- **Time:** Sun Dec 13 2026 - 07:52 AM (MST)
- **What:** every requirement comes from `CHALLENGE.md`. No due date, version, or client is assumed from anywhere else, and the build timeline carries no outside date.
- **Why:** the lead, asked what the intro call added: "nothing beyond what is already recorded. `CHALLENGE.md` is the only source; the timeline in step G carries no outside date." A design that leans on something said outside the written brief cannot be defended line by line.
- **Proof:** [the lead's answers on issue #9](https://github.com/flavioespinoza/ca-wp-to-django/issues/9#issuecomment-7674452026), item A.
- **Session point:** the Architect's step B questions on issue #9, item A.
## D7. Page Numbers For The Brand Listing

- **Time:** settled by the lead before the Architect started; on record in the Architect's brief at v4.1.0, Sun Dec 13 2026 - 07:05 AM (MST).
- **What:** `GET /api/brands/` is paginated by page number, and every ordering ends in the record id. A cursor replaces it only if a mobile client becomes real.
- **Why:** the lead: "page numbers with an id tie-break; a cursor is the answer if mobile comes up." A card grid with page links needs a count and a page number. Without a tie-breaker two identical requests can return different orders ([finding `W`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-w)), and a cursor on the average rating repeats or misses the boundary row ([finding `V`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-v)), so the cursor that finding `V` proposes is not taken for this endpoint.
- **Proof:** [the brief, item N](https://github.com/flavioespinoza/ca-wp-to-django/blob/7f36afb40af7636f4e01e217c29b9c97ab7c2024/docs/briefs/BRIEF__architect--ca-wp-to-django--2026-12-12.md#L37); findings `U`, `V`, and `W` in the audit.
- **Session point:** the Architect's brief, Already Settled By Flavio, item N.

## D8. No Token Is 401, The Wrong Role Is 403

- **Time:** settled by the lead before the Architect started; on record in the Architect's brief at v4.1.0, Sun Dec 13 2026 - 07:05 AM (MST).
- **What:** on the protected endpoint, a request with no token or a bad token gets `401`, a valid token without the editor role gets `403`, and an editor gets `200`.
- **Why:** the lead: "No or bad token gets 401, a valid token without the role gets 403, an editor gets 200." The two answers tell a caller two different things: sign in, or you may not. The framework does not do this by default: without an authenticate header it answers `403` to a request with no token ([finding `AM`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am)).
- **Proof:** [the brief, item O](https://github.com/flavioespinoza/ca-wp-to-django/blob/7f36afb40af7636f4e01e217c29b9c97ab7c2024/docs/briefs/BRIEF__architect--ca-wp-to-django--2026-12-12.md#L38).
- **Session point:** the Architect's brief, Already Settled By Flavio, item O.

## D9. The Auth Service Has Its Own Container And Its Own Database

- **Time:** settled by the lead before the Architect started; on record in the Architect's brief at v4.1.0, Sun Dec 13 2026 - 07:05 AM (MST).
- **What:** the auth service is a separate Django project that runs in its own container with its own database, wired into `docker-compose.yml`. No foreign key crosses from the main app's database to the auth database.
- **Why:** the lead: "the auth service runs in its own container with its own database, wired into `docker-compose.yml`". `CHALLENGE.md` asks for it in two places (lines 83 and 156). Django refuses a foreign key across two databases ([finding `S`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-s)), so the two services share an id, never a table.
- **Proof:** [the brief, item Q](https://github.com/flavioespinoza/ca-wp-to-django/blob/7f36afb40af7636f4e01e217c29b9c97ab7c2024/docs/briefs/BRIEF__architect--ca-wp-to-django--2026-12-12.md#L40); [CHALLENGE.md line 83](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/CHALLENGE.md#L83).
- **Session point:** the Architect's brief, Already Settled By Flavio, item Q.

## D10. The Versions Are The Ones Delta Proved

- **Time:** Sun Dec 13 2026 - 07:52 AM (MST)
- **What:** the build pins Django 6.1.4, Django REST Framework 3.18.3, and Python 3.13. The README gives the reason.
- **Why:** the lead, answering the Architect's question on issue #9: "Pin what Delta proved: Django 6.1.4, Django REST Framework 3.18.3, Python 3.13, with the reason in the README." Every destination finding in the audit was proven on these versions, and a Django 5.x destination was never run ([Version Facts](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#version-facts)). The trade-off: ConsumerAffairs' public libraries target Django 5.2 LTS, so this build is one feature release ahead of them; the shared library keeps a loose lower bound so a 5.2 host can still install it.
- **Proof:** [the lead's answers on issue #9](https://github.com/flavioespinoza/ca-wp-to-django/issues/9#issuecomment-7674452026), item B. Checked through Context7 on Sun Dec 13 2026: at tag `6.1.4` of `django/django`, `django/__init__.py` line 3 reads `VERSION = (6, 1, 4, "final", 0)` and `pyproject.toml` line 8 reads `requires-python = ">= 3.12"`; at `3.18.3` of `encode/django-rest-framework`, `rest_framework/__init__.py` line 11 reads `__version__ = '3.18.3'` and `pyproject.toml` line 19 lists `Framework :: Django :: 6.1`.
- **Session point:** the Architect's step B questions on issue #9, item B.

## D11. One Cut-Over, Then Django Owns Every Row

- **Time:** Sun Dec 13 2026 - 07:52 AM (MST)
- **What:** the migration is a one-time cut-over, not a standing sync. The import can be re-run safely until go-live. After go-live Django owns every row, and a re-run never touches a field Django owns: the short description, credentials, and roles.
- **Why:** the lead: "The import is re-runnable until go-live; after that Django owns every row, and a re-run never touches a field Django owns." `CHALLENGE.md` line 45 asks for an import that is "re-runnable without producing duplicates", and line 115 puts the WordPress editor experience out of scope. This settles what four findings turn on: a destination edit erased by the next import ([`K`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-k)), deletes not mirrored ([`L`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-l)), renamed slugs ([`M`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-m)), and passwords and roles reverted ([`AI`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ai)).
- **Proof:** [the lead's answers on issue #9](https://github.com/flavioespinoza/ca-wp-to-django/issues/9#issuecomment-7674452026), item C.
- **Session point:** the Architect's step B questions on issue #9, item C.

## D12. The Canonical Spec Sets The Front-End Boundaries, The Designer Decides The Look

- **Time:** Sun Dec 13 2026 - 07:52 AM (MST)
- **What:** for the React component and the SCSS, the canonical spec fixes the boundaries: where state lives, how the URL carries it, and the partial and token structure. The Designer decides the look inside those boundaries, in the module specs.
- **Why:** the lead: "The canonical spec sets the boundaries for state and SCSS; the Designer decides the look inside them, in the module specs." `CHALLENGE.md` lists component state (line 108) and SCSS architecture (line 109) among the decisions to defend, so they are architecture; colors, spacing, and polish are design.
- **Proof:** [the lead's answers on issue #9](https://github.com/flavioespinoza/ca-wp-to-django/issues/9#issuecomment-7674452026), item E.
- **Session point:** the Architect's step B questions on issue #9, item E.

## D13. Two Code Conventions For This Repository

- **Time:** Sun Dec 13 2026 - 07:54 AM (MST)
- **What:** two conventions hold in all code here. First, when a simple string method does the job, use it instead of a regular expression. Second, front-end files are named in lowercase with dashes, and React hooks live in a `hooks/` folder.
- **Why:** the lead: "when a simple string method does the job (`name.startswith("aws-sm:")`), use it instead of a regular expression. It is easier to read and harder to get wrong." And: "front-end files are named in lowercase with dashes (`brand-card.tsx`), and React hooks, the shared logic such as `useBrandSearch`, live in a `hooks/` folder." One naming rule means a file is found by guessing its name, on any file system, whatever its letter case rules.
- **Proof:** [the lead's answer on issue #9](https://github.com/flavioespinoza/ca-wp-to-django/issues/9#issuecomment-7674480620), items A and B.
- **Session point:** the Architect's step B report, the note on code conventions.

## D14. CHALLENGE.md Is The Only Source Of Requirements

- **Time:** Sun Dec 13 2026 - 07:52 AM (MST)
- **What:** every requirement comes from `CHALLENGE.md`. No due date, version, or client is assumed from anywhere else, and the build timeline carries no outside date.
- **Why:** the lead, asked what the intro call added: "nothing beyond what is already recorded. `CHALLENGE.md` is the only source; the timeline in step G carries no outside date." A design that leans on something said outside the written brief cannot be defended line by line.
- **Proof:** [the lead's answers on issue #9](https://github.com/flavioespinoza/ca-wp-to-django/issues/9#issuecomment-7674452026), item A.
- **Session point:** the Architect's step B questions on issue #9, item A.
