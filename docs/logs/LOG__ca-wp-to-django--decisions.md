# Decision Log

**File:** `docs/logs/LOG__ca-wp-to-django--decisions.md`

Created: Sat Dec 12 2026 - 10:01 AM (MST)

v32 | Fri Dec 18 2026 - 03:36 AM (MST)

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

## D15. Additions To Two Shipped Files, And Nothing Else

- **Time:** Sun Dec 13 2026 - 08:17 AM (MST)
- **What:** the build may add lines to the shipped `docker-compose.yml` and the shipped `README.md`, and to no other shipped file. No line that shipped in either file is changed or removed. `Makefile`, `.env.example`, and the root `.gitignore` stay exactly as shipped.
- **Why:** the lead, answering the first unresolved question in spec 000: "The build may add to `docker-compose.yml` and `README.md`, those two files only, because `CHALLENGE.md` lines 156 and 158 ask for both. Every other shipped file stays as shipped." Line 156 asks for the auth service "wired into `docker-compose.yml`" and line 158 asks for a `README.md` that says how to run everything. The standing rule that shipped files stay as shipped still holds for the rest. One effect: `make up` starts only the three shipped services, so the README tells readers to use `docker compose up -d`.
- **Proof:** [the lead's answers on pull request #18](https://github.com/flavioespinoza/ca-wp-to-django/pull/18#issuecomment-7674848918), item A. The first build under this rule added lines only: [the module 100 evidence](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/evidence/EVIDENCE__ca-wp-to-django--module-100--2026-12-13.md), Commands, item E.
- **Session point:** spec 000, Unresolved Questions, item A, in the review of pull request #18.

## D16. The Derived Rating Is Built And Waits On The Company's Sign-Off

- **Time:** Sun Dec 13 2026 - 08:17 AM (MST)
- **What:** the build computes each brand's rating from its published reviews and shows that number. The README says plainly that this changes what visitors see and that it waits on the company's sign-off before it reaches them.
- **Why:** the lead, answering the third unresolved question in spec 000: "Build it, and say in the README that it waits on the company's sign-off before it reaches visitors." The stored WordPress average disagrees with the reviews on 4 of 5 brands ([finding `A`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-a)), so a derived rating moves the number a visitor sees. Which number a company shows its readers is policy, not an engineering call ([the audit, leadership policy ownership](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-b)); engineering proposes and builds, and says so.
- **Proof:** [the lead's answers on pull request #18](https://github.com/flavioespinoza/ca-wp-to-django/pull/18#issuecomment-7674848918), item C.
- **Session point:** spec 000, Unresolved Questions, item C, in the review of pull request #18.

## D17. gunicorn's Control Socket Is Off

- **Time:** Sun Dec 13 2026 - 08:41 AM (MST)
- **What:** the main app starts gunicorn with `--no-control-socket`.
- **Why:** gunicorn 27 opens a control socket by default, under the home folder of the user it runs as. The app runs as a user with no home folder, so the default cannot be created. Nothing in this build uses that socket, and it can change the worker count and shut the server down, so the smaller surface is the better one. The Blacksmith found this during the module 100 build and the Architect accepted it in review.
- **Proof:** `backend/entrypoint.sh` holds the flag ([the file](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/backend/entrypoint.sh)). Checked through Context7 at tag `27.0.1` of `benoitc/gunicorn` on Sun Dec 13 2026: `gunicorn/config.py` line 3371 defines `--no-control-socket`, line 3322 builds the default path under the home folder, and lines 3337 to 3338 describe the socket's commands as "adjusting worker count, and graceful reload/shutdown".
- **Session point:** the Architect's review of the module 100 build, pull request #22.

## D18. Ruff Is The Gate, pytest Runs The Tests

- **Time:** Sun Dec 13 2026 - 09:45 AM (MST)
- **What:** two Ruff commands are the lint and format gate, and both must pass: `ruff check .` and `ruff format --check .`. pytest runs the tests, with pytest-django inside the two Django services. flake8 and black are not used. They come back only if Ruff misses something they would catch.
- **Why:** the lead, on row `0.7` of spec 000: "We are fine to go with your way." And: "Keep both commands as the gate. I would like to avoid complexity, but coverage is more important: if Ruff ever misses something flake8 and black would catch, we add them back." One tool does the work of three, so there is one configuration to read and one version to pin. It is also what ConsumerAffairs' newest public library does: it gates on the same two commands, and no `black` configuration appears in any of their repositories that were read.
- **Proof:** [the lead's answers on issue #23](https://github.com/flavioespinoza/ca-wp-to-django/issues/23#issuecomment-7676213912), items l1, l4, and l5. Both commands already ran clean on the first build: [the module 100 evidence, Commands, item D](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/evidence/EVIDENCE__ca-wp-to-django--module-100--2026-12-13.md#commands) records `ruff check .` printing `All checks passed!` and `ruff format --check .` printing `7 files already formatted`. [Sherlock's report](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/reports/REPORT__ca-wp-to-django--how-consumeraffairs-builds-with-django--sherlock--2026-12-12.md), item f1, records `ruff==0.11.0` with both commands as a `tox` environment in `django-eventlog-ca`, and item f3 records no `black` configuration. The versions pinned here are `ruff==0.17.7`, `pytest==9.2.0`, and `pytest-django==4.14.0`, in `backend/requirements-dev.txt`.
- **Session point:** issue #23, the lead's answers on spec 000, row `0.7`. His question in item l2, how a proof Delta already holds is brought into this repository, is answered on that issue and is not settled by this entry.

## D19. The Brand List Keeps Its State In The URL

- **Time:** Sun Dec 13 2026 - 09:51 AM (MST)
- **What:** the `<BrandList />` component keeps its filter, sort, and page in the URL query string, under the same names the API takes: `industry`, `ordering`, and `page`. The URL is the single source. A filter or sort change writes the URL and resets `page`. The component keeps in memory only the state of the request: loading, failed, or done.
- **Why:** the lead: "Yes on row 5.1, URL state as written: the filter, sort, and page live in the address bar with the API's own names, a filter or sort change resets to page 1, and the component keeps only whether a request is loading, failed, or done. A reload, a shared link, and the Back button all keep the view." `CHALLENGE.md` line 108 asks where the state lives and how filter and sort state stays in step with the URL. With one source there is nothing to keep in step. Using the API's names means a caller reads, filters, and sorts with one vocabulary ([finding `AB`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ab)). Resetting the page matters because a page past the end answers `404` ([finding `U`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-u)), and a narrower filter can leave the old page number past the end.
- **Proof:** [the lead's answer on issue #23](https://github.com/flavioespinoza/ca-wp-to-django/issues/23#issuecomment-7676302147). Not yet proven on this build: that a reload, a shared link, and the Back button keep the view. Each becomes an acceptance criterion with a planted fault in the component's module spec. Proven since: criteria `I29-AC12` to `I29-AC14` of module 420.
- **Session point:** issue #23, the lead's answer on spec 000, row `5.1`.

## D20. The Brand List Fetches Through One Hook

- **Time:** Sun Dec 13 2026 - 09:54 AM (MST)
- **What:** one hook, `hooks/use-brand-list.ts`, calls `GET /api/brands/`, cancels a request that is no longer wanted, and reports one of four states: loading, empty, error, or ready. The component uses no state library and no data-fetching library.
- **Why:** the lead: "yes on row 5.2, one fetch hook as written." `CHALLENGE.md` line 67 asks for loading, empty, and error states, and one hook that names all four states leaves no state unhandled. Cancelling matters because a visitor who changes a filter twice quickly would otherwise see the older answer land on top of the newer one. A data-fetching library earns its place with caching and shared requests across many consumers; this build has one endpoint and one consumer, so it would be a dependency to pin and defend for problems the component does not have. The trade-off: if a second consumer or a cache is ever needed, that library is the answer, and it gets its own entry here.
- **Proof:** [the lead's answers on issue #23](https://github.com/flavioespinoza/ca-wp-to-django/issues/23#issuecomment-7676351329), item A. Not yet proven on this build: the four states and the cancelled request each become an acceptance criterion with a planted fault in the component's module spec. Proven since: `I29-AC5` to `I29-AC7` (the states) and `I29-AC15` (the cancelled request) of module 420.
- **Session point:** issue #23, the lead's answer on spec 000, row `5.2`.

## D21. TypeScript, Built To A Bundle, Mounted On A Django Page

- **Time:** Sun Dec 13 2026 - 09:54 AM (MST)
- **What:** the `<BrandList />` component is written in TypeScript, built to a static bundle, and mounted on a page that Django renders.
- **Why:** the lead: "yes on row 5.4, TypeScript mounted on a Django page." TypeScript is this build's choice, not a requirement: `CHALLENGE.md` names no language for the component (`grep -c -i typescript CHALLENGE.md` returns `0`). The reason is type checks against the API's data shape. A row from `GET /api/brands/` has two fields that can be null, the average rating and the top review ([finding `X`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-x), [spec 000, row `4.5`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#4-api-contract)), and its numbers are numbers, not strings ([finding `AC`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ac)). With the row typed once, the compiler refuses code that forgets a null. Mounting on a Django page keeps one site on one origin: the pages are server-rendered (`CHALLENGE.md` line 46), so the component needs no second server and no cross-origin setup. The trade-off is a build step, which the README has to explain once the component exists (`CHALLENGE.md` line 159 asks for it).
- **Proof:** [the lead's answers on issue #23](https://github.com/flavioespinoza/ca-wp-to-django/issues/23#issuecomment-7676351329), item B. The build tool is not chosen here: the component's module spec names it after a check through Context7.
- **Session point:** issue #23, the lead's answer on spec 000, row `5.4`.

## D22. The Component Uses The SCSS Tree's Class Names

- **Time:** Sun Dec 13 2026 - 09:54 AM (MST)
- **What:** the `<BrandList />` component is styled with class names from `frontend/scss/`. It uses no CSS-in-JS, no CSS modules, and no utility framework. One styling system serves the server-rendered pages and the component.
- **Why:** the lead: "yes on row 5.5, SCSS class names as written." `CHALLENGE.md` line 71 leaves the styling choice open and asks that it be defended, and lines 73 to 79 already require an SCSS source tree. With one system, a brand card on a server-rendered page and a brand card in the component are styled by the same partial, and every color and length comes from one set of tokens; the old stylesheet shows what happens otherwise, with the same values hard-coded in many places ([finding `AY`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ay)). The trade-off is that class names are global, so the block, element, modifier naming of spec 000, row `6.4`, does the scoping ([finding `AZ`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-az)).
- **Proof:** [the lead's answers on issue #23](https://github.com/flavioespinoza/ca-wp-to-django/issues/23#issuecomment-7676351329), item C.
- **Session point:** issue #23, the lead's answer on spec 000, row `5.5`.

## D23. The Accessibility Floor For The Brand List

- **Time:** Sun Dec 13 2026 - 09:54 AM (MST)
- **What:** the `<BrandList />` component meets this floor: the results are a list of articles; every control has a visible label; the result count is announced through a polite live region; loading sets `aria-busy`; an error shows a message and a retry button; everything works from the keyboard.
- **Why:** the lead: "yes on row 5.6, accessibility as written." `CHALLENGE.md` line 68 asks for a component that is "Keyboard accessible; semantic markup; meets basic a11y expectations." Each item in the floor is a thing a test can find on the page, so "basic expectations" becomes a list that can pass or fail. It is a floor, not a ceiling: the Designer may go further inside it ([D12](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d12-the-canonical-spec-sets-the-front-end-boundaries-the-designer-decides-the-look)).
- **Proof:** [the lead's answers on issue #23](https://github.com/flavioespinoza/ca-wp-to-django/issues/23#issuecomment-7676351329), item D. Not yet proven on this build: each item becomes an acceptance criterion with a planted fault in the component's module spec. Color contrast is not in this floor; the audit measured the old theme at one width only (Not Required, item `L`).
- **Session point:** issue #23, the lead's answer on spec 000, row `5.6`.

## D24. Front-End Checks Run On Node's Test Runner And postcss

- **Time:** Sun Dec 13 2026 - 10:56 AM (MST)
- **What:** the tests of the front-end modules run on Node's built-in test runner, and they read CSS with `postcss`. Both versions are pinned. No style linter is added. A linter comes in only if these checks miss something it would catch.
- **Why:** the lead, on module spec 400: "yes: Node's built-in test runner and postcss, no style linter, with the same way back as D18 if they ever miss something." The runner ships with Node, so it adds no package to pin. A style linter would repeat what the criteria of [module spec 400](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#acceptance-criteria) already check directly: no color or length outside the tokens (`I31-AC5`), the form of every selector (`I31-AC7`), and one block per partial (`I31-AC9`). It is the same trade as D18 made for Python: fewer tools, with a named way back.
- **Proof:** [the lead's answers on issue #31](https://github.com/flavioespinoza/ca-wp-to-django/issues/31#issuecomment-7677317984), item A. Not yet proven: no front-end check has run in this repository, and the versions of Node, `sass`, and `postcss` are not confirmed; the build confirms each before pinning. This entry does not decide whether module `420` needs a browser for its keyboard checks. Since then the front-end checks of modules 400 and 420 have run, and Node 24.21.0 and `postcss` 8.5.35 are pinned.
- **Session point:** module spec 400, Unresolved Questions, item A, in the review of pull request #38.

## D25. Every Spec Names An Option B, Starting With Spec 400

- **Time:** Sun Dec 13 2026 - 11:11 AM (MST)
- **What:** from here on, every spec names a fallback, an Option B, for any choice that rests on a tool or a boundary not yet run in this repository. Option B is taken only if the first choice fails in the build, and taking it is written in the evidence file. Module spec 400 gets two: if `@media (width > 640px)` is not accepted, the breakpoint is written `@media not all and (max-width: 640px)`; if `postcss` fails to parse or to load, the tests read CSS with `css-tree`. This adds to D24; it does not replace it.
- **Why:** the lead, reviewing pull request #38: "Moving forward on future specs, include a fallback Option B for any unverified tool or boundary choice so we have a second option ready if the first one does not work." And on D24: "I have had trouble with PostCSS in the past, so I am fine trying it here, but let us make sure we have a backup plan before we build". A second choice picked calmly before the build costs one table row; picked in the middle of a failing build it costs the build.
- **Proof:** the lead's review comments on pull request #38: [on the decision log](https://github.com/flavioespinoza/ca-wp-to-django/pull/38#discussion_r4905462364) and [on module spec 400](https://github.com/flavioespinoza/ca-wp-to-django/pull/38#discussion_r4905473769). The two fallbacks are in [module spec 400, Option B](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#option-b). Not yet proven: neither Option A nor Option B has run in this repository, and `css-tree` has not been read or pinned; the build confirms it before using it.
- **Session point:** the review of pull request #38, the lead's inline comments on D24 and on module spec 400.

## D26. The Brand List Lives At /brand/

- **Time:** Sun Dec 13 2026 - 11:02 AM (MST)
- **What:** the React `<BrandList />` component lives on a page at `/brand/`. Module `420` adds that page, spec 000 row `0.9` gains the address in the same pull request, and the navigation gains a Brands link then. Until module 420 is built, the pages of module `410` carry one navigation link, Home.
- **Why:** the lead: "Yes: the React brand list lives at `/brand/`, the listing the old site had (`wp-content/mu-plugins/cpt.php` line 24). Module 420 adds the page, spec 000 row 0.9 gains it, and the navigation gains a Brands link." The old site listed its brands at that address, so links to it keep working, and the address sits one step above `/brand/<slug>/`, where a visitor would look for it. Spec 000 had listed no listing page, so the component had nowhere to be mounted.
- **Proof:** [the lead's answer on issue #30](https://github.com/flavioespinoza/ca-wp-to-django/issues/30#issuecomment-7677398618). `wp-content/mu-plugins/cpt.php` line 24 reads `'has_archive'   => true,` under the post type whose rewrite slug, on line 25, is `brand`.
- **Session point:** module spec 410, Unresolved Questions, item A.

## D27. One Function Cuts Text To Words

- **Time:** Sun Dec 13 2026 - 11:41 AM (MST)
- **What:** every place that shows the start of a text cuts it with the one snippet function that module `210` defines: the top review snippet in the API, the review cards on the pages of module `410`, both at 24 words, and the short description the import fills, at 22. The cut ends in the one character `…` when words were left out.
- **Why:** the lead: "yes: spec 410's review cards use the snippet function of spec 210 (decision 210.5), so every place cuts text to 24 words the same way". Two cuts written twice drift apart: one adds a space before the ending, the other does not, and the same review reads differently on a card and in the API.
- **Proof:** [the lead's answers on issue #9](https://github.com/flavioespinoza/ca-wp-to-django/issues/9#issuecomment-7678037981), item A. Module spec 210, which defines the function in its decision `210.5`, is in pull request #40 as this is written. Not yet proven: the function does not exist yet; module 210's criteria `I37-AC15` and `I37-AC16` prove it when it is built.
- **Session point:** module spec 210, Unresolved Questions, item A, and module spec 410, decision `410.5`.

## D28. Import Tests Use A Scratch Database, Never The Shipped One

- **Time:** Sun Dec 13 2026 - 11:41 AM (MST)
- **What:** a test of an import that needs a changed source builds a scratch database of its own inside the shipped `db` container, as a copy of the tables the import reads, changes that copy, points the import at it, and drops it when it ends, pass or fail. No test writes to the shipped `wp` database or changes a row of it. This holds for the content import (module `220`) and the account import (module `320`).
- **Why:** the lead: "yes: the import tests create and drop their own scratch database inside the shipped `db` container, and never write to the shipped `wp` database or its rows". The shipped data is what every proof in the audit was run on, and the dump's row counts match the live tables ([finding `P`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-p)). A test that changed a shipped row and failed before changing it back would leave every later proof reading different data. A scratch copy costs one more database in a server that is already running; the other way was a second MariaDB container only for tests.
- **Proof:** [the lead's answers on issue #9](https://github.com/flavioespinoza/ca-wp-to-django/issues/9#issuecomment-7678037981), item B. The rule is decision `220.17` of [module spec 220](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions). Not yet proven: no import test has run; the build shows the scratch database made and dropped in its evidence file.
- **Session point:** module spec 220, Unresolved Questions, item A.

## D29. Semantic Versioning For What Ships

- **Time:** Sun Dec 13 2026 - 12:30 PM (MST)
- **What:** the shared library, `service-auth`, carries a semantic version that starts at `1.0.0`. A patch release fixes without changing what a caller sees; a minor release adds; a major release removes or changes. Every change to the package is a new version number. Specs and this log keep whole-number revisions (`v1`, `v2`). Documents written for readers keep their semantic versions.
- **Why:** the lead: "yes: SemVer for what ships, the shared library; specs and the decision log keep whole-number revisions; reader docs keep their semantic versions". The library is the one thing here that two services install, and each pins it to one exact version. pip keeps the old code when new code arrives under a version number that did not move ([finding `AO`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ao)), so a number that moves on every change is what makes an upgrade reach a service at all. The three parts of the number tell the service that changes its pin what it is taking: a fix, an addition, or a break. A spec or a log entry is not installed by anything, so a whole number is enough for it.
- **Proof:** [the lead's answers on issue #9](https://github.com/flavioespinoza/ca-wp-to-django/issues/9#issuecomment-7678037981), item C. The rule is decision `300.12` of [module spec 300](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions). Not yet proven: no version of the package has been built. Criterion `I35-AC20` of that spec reads the version from the built wheel; nothing fails a change that forgot to raise the number (that spec's Not Proven, item C).
- **Session point:** module spec 300, Unresolved Questions, item A.

## D30. Tokens Are Issued With The Ready-Made Package First

- **Time:** Sun Dec 13 2026 - 12:53 PM (MST)
- **What:** the auth service issues its tokens with `djangorestframework-simplejwt` 5.5.1, set the way module spec 310 says: signed RS256 with the service's own key pair, rotation on, the used refresh token blacklisted, the subject taken from the account's `uuid`, and the claims taken from the shared library's `access_claims`. If the package cannot be set that way, Option B is two small views of our own: the access token signed with PyJWT, and the refresh token a random value stored hashed and used once. The eighteen criteria of that spec are the same for both.
- **Why:** the lead approved issuing tokens with the ready-made package. The reason is the rule "Off-the-shelf first", item `H` of [the Architect's brief](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/briefs/BRIEF__architect--ca-wp-to-django--2026-12-12.md). `CHALLENGE.md` leaves both choices to us: line 58, "Stack choice (DRF, Django Ninja, plain views returning JSON) is yours.", and line 86, "Token format (JWT, opaque + introspection, session) is your call." The package is the one the audit ran ([Version Facts](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#version-facts)), and its defaults are where the audit's warnings about tokens come from: HS256 with the project's own secret key and a `user_id` claim ([finding `AJ`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aj)); the old role issued again on refresh, and a used refresh token accepted when the blacklist app is not installed ([finding `AK`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ak)); a refresh token accepted as an access token ([finding `AM`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am)). Each of those is the planted fault of a criterion in the spec, so the tests fail if a default is left as it ships. Writing our own views first would trade a known package with known traps for new code with unknown ones.
- **Proof:** [the lead's approval on issue #34](https://github.com/flavioespinoza/ca-wp-to-django/issues/34#issuecomment-7678351433). The rule is decision `310.14` of [module spec 310](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions), and the fallback is the first row of [its Option B](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#option-b). Not yet proven: the package has not run in this repository, and it is dated before Django 6.1 (that spec's Not Proven, item G); the build finds out, and taking Option B is written in the evidence file.
- **Session point:** module spec 310, Unresolved Questions, item A.

## D31. The Brand List Is Checked In A Headless Browser

- **Time:** Sun Dec 13 2026 - 01:57 PM (MST)
- **What:** the criteria of module spec 420 are run in a real headless browser, from a container of its own under a compose profile, against the running stack. Playwright is the first choice. Pure functions keep their tests on Node's built-in runner, so this adds to D24 and does not replace it. Option B is the component tested on Node's runner with a simulated page; four criteria (`I29-AC12`, `I29-AC17`, `I29-AC18`, and `I29-AC20`) then cannot be shown and move to Not Proven.
- **Why:** the lead approved a headless browser run from its own container, with a simulated page as Option B. D24 left open whether the component needs a browser. It does: what the Back button does, where focus is after a page change, what the Tab key reaches, and how the page lays out at 375 pixels are things a browser does, and the spec claims each of them. The browser runs in a container because `CHALLENGE.md` line 20 says "You need Docker. Nothing else.", so a reviewer installs no browser and no Node to see the checks pass.
- **Proof:** [the lead's approval on issue #9](https://github.com/flavioespinoza/ca-wp-to-django/issues/9#issuecomment-7678540639), item D. The rule is decision `420.15` of [module spec 420](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions), and the fallback is the second row of [its Option B](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#option-b). Not yet proven: no browser tool has been read or pinned, and no browser has run against this stack; the build confirms the version before pinning, and taking Option B is written in the evidence file.
- **Session point:** module spec 420, Unresolved Questions, item A.

## D32. The Component Runs As Part Of The Stack

- **Time:** Sun Dec 13 2026 - 01:57 PM (MST)
- **What:** the React component is built into the `web` image and served by Django at `/brand/`. Running it locally means `docker compose up -d` and opening that page. No separate development server is specified, documented, or tested.
- **Why:** the lead approved running the list as part of the stack, not on a development server of its own. `CHALLENGE.md` line 159 asks the README to say "How to run the Django app, the auth service, and the React component locally."; one way to run it answers that with the same page the criteria test. A development server would be a second origin for the page: it needs a proxy or cross-origin headers to reach `/api/brands/`, it needs instructions of its own, and no criterion would run against it. The cost is that there is no hot reload: a change to the component is seen after the image is built again.
- **Proof:** [the lead's approval on issue #9](https://github.com/flavioespinoza/ca-wp-to-django/issues/9#issuecomment-7678540639), item E. The rule is decision `420.17` of [module spec 420](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions). Not yet proven: nothing of the component is built; criterion `I29-AC22` of that spec shows the script served by the app.
- **Session point:** module spec 420, Unresolved Questions, item B.

## D33. The Fresh-Clone Test Removes Only Its Own Throwaway Project

- **Time:** Sun Dec 13 2026 - 02:20 PM (MST)
- **What:** the test that proves the README (module spec 500, decision `500.4`) makes a new clone in a temporary folder and brings it up under a compose project name of its own, with the working stack stopped first. When the run ends, pass or fail, it removes that project's containers and volumes and the clone, and starts the working stack again. It never removes a container or a volume of the working stack.
- **Why:** the lead approved removing the containers and volumes of the test's own throwaway compose project only, never the working stack's. The repository's rule is to ask the lead before a database volume is wiped ([`.claude/CLAUDE.md`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/.claude/CLAUDE.md), item `H`), so this needed his word. The throwaway volumes hold only what the test loaded minutes before; left behind, they would pile up on every run. A README can only be proved on a clone that starts from nothing, which is the first thing a reviewer does ([Not Required](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#not-required), item `M`).
- **Proof:** [the lead's approval on issue #9](https://github.com/flavioespinoza/ca-wp-to-django/issues/9#issuecomment-7678540639), item A. The rule is decision `500.4` and build rule `B` of [module spec 500](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#decisions). Not yet proven: the test is not written. Criterion `I28-AC15` of that spec compares the working stack's volumes before and after the run, with the planted fault "the clean-up removes the working stack's volumes".
- **Session point:** module spec 500, Unresolved Questions, item A.

## D34. Three Findings About The Shipped Notes

- **Time:** Sun Dec 13 2026 - 02:20 PM (MST)
- **What:** three statements in the shipped files differ from what the shipped site holds. They are recorded here as findings, each with its proof in the audit. The README of this build does not repeat them and does not correct them.
  - The site has 4 published pages and 1 draft. `README.md` line 94 says "3 static pages (Home/About/Contact)". Proof: [Not Required](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#not-required), item `M` (run 4 F04; run 5 F01, F05; run 6 F01; run 7 S13 to S15).
  - A brand has 10 `wp_postmeta` rows and a review has 8. `CHALLENGE.md` line 105 says "~30 fields per brand". Proof: [Disproven](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#disproven), item `A` (run 4 F10; run 5 F04; run 7 S13).
  - `scripts/seed.sh` is not safe to run twice: it keys on titles, returns early without updating review meta, rewrites brand ACF meta every run, and exits 1 at its plugin-install line on the shipped stack. Its line 3 says "Idempotent: safe to re-run after `make reset && make up`." Proof: [Not Required](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#not-required), item `C` (run 1 N07 in part; run 5 F03; run 7 S15; run 10 C05, N01, N08).
- **Why:** the lead approved keeping the three facts, each with its audit proof, in this log as plain findings, out of the README, and naming no one. They bear on the design: the postmeta count is the premise of the second question in `CHALLENGE.md`, and the postmeta strategy of [spec 000](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#2-postmeta-strategy) is built on the rows that exist. The audit's own note on item `M` is that "the rebuild's README should not repeat the wrong claims". The shipped lines stay as shipped ([D15](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d15-additions-to-two-shipped-files-and-nothing-else)), so nothing is corrected in place.
- **Proof:** [the lead's approval on issue #9](https://github.com/flavioespinoza/ca-wp-to-django/issues/9#issuecomment-7678540639), item B. The three audit items above. The first draft of module spec 500 had a README section for these (its decision `500.9` and criterion `I28-AC10`); both are withdrawn in [its second version](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#change-log). Not re-run here: the audit's runs are the proof, and no criterion of this build runs them again.
- **Session point:** module spec 500, Unresolved Questions, item B.

## D35. The Lead Writes His Own Part Of The README

- **Time:** Sun Dec 13 2026 - 02:20 PM (MST)
- **What:** the third part of the README's Decisions section, on where an AI default was chosen over a personal preference, is written by the lead in his own words. He dictates it when module 500 is built. The build does not draft it, and the module is not done while that part is empty.
- **Why:** the lead approved this. `CHALLENGE.md` line 163 asks for "any places you deliberately chose AI's default over your own preference (and why)". A preference is the person's own: only he can say what his was and why he let it go. A paragraph drafted by the build would be the tool describing its own defaults in his voice. Line 16 of the same file says "Use AI freely; own the result."
- **Proof:** [the lead's approval on issue #9](https://github.com/flavioespinoza/ca-wp-to-django/issues/9#issuecomment-7678540639), item C. The rule is decision `500.10` and rule `D` of [module spec 500](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#decisions). Not yet proven: the part is not written. Criterion `I28-AC11` of that spec fails while it is a placeholder.
- **Session point:** module spec 500, Unresolved Questions, item C.

## D36. Every Module Spec Declares A Test Budget

- **Time:** Sun Dec 13 2026 - 02:31 PM (MST)
- **What:** every module spec carries a `Budget` section straight after its criteria, with two numbers. `test_count_max` is the most tests the module may have: its criteria count plus half again, rounded up, and never below the criteria count. `runtime_seconds_max` is the longest one green run of the module's tests may take. A build that goes over either one stops and is looked at; a number is raised only in a new version of the spec that says why. The spec method page carries the rule (version 5, item `g1`), and all twelve module specs carry the section. The numbers, tests then seconds: `100` 12 and 60, `200` 33 and 180, `210` 29 and 150, `220` 35 and 540, `300` 33 and 330, `310` 27 and 270, `320` 23 and 360, `330` 29 and 300, `400` 20 and 120, `410` 39 and 210, `420` 39 and 390, `500` 21 and 3600.
- **Why:** the lead approved a test budget for every module, asked for in issue #48. A suite can go bad with every test green: it grows until nobody reads it, when each doubt is answered with one more test, or it slows until nobody runs it. A ceiling on each makes that visible on the day it happens. The ceiling sits above the criteria count on purpose: every criterion keeps its test, so the budget can never be met by deleting one. Only one run time here is measured: the 8 tests of module 100 ran green in 14.43, 14.65, and 14.50 seconds. Every other run time is an estimate, marked as one in its spec, and is tuned after that module's build.
- **Proof:** [issue #48](https://github.com/flavioespinoza/ca-wp-to-django/issues/48), the item on the method page's fifth version. The rule is item `g1` of [the spec method page](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--directive--spec-format.md#the-sections). The measured runs are in [the module 100 evidence file](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/evidence/EVIDENCE__ca-wp-to-django--module-100--2026-12-13.md#commands). Not yet proven: the check that reads the two numbers is not in this repository as this entry is written, and eleven of the twelve run times are estimates.
- **Session point:** issue #48, the item named "Method Page v5: A Test Budget Per Module".

## D37. Two Directives: How An Issue Is Written, And The Initial Prompt It Carries

- **Time:** Sun Dec 13 2026 - 03:56 PM (MST)
- **What:** two directive specs join the spec method page. [`SPEC__ca-wp-to-django--directive--issue-format.md`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--directive--issue-format.md) says when an issue is opened and how it is titled, laid out, and ended. [`SPEC__ca-wp-to-django--directive--initial-prompt.md`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--directive--initial-prompt.md) says how the `Initial Prompt` section at the end of an issue is written: who it is for, the opening words "Your task is", tests first, the fences, and what to report. Every piece of work starts as an issue, however small, and every issue ends with the prompt for the agent who does the work.
- **Why:** issue #56 asks for the two specs. Item `K` of [`.claude/CLAUDE.md`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/.claude/CLAUDE.md) already says every piece of work starts as an issue. It left two gaps: an issue could be opened with no prompt for the agent who does the work, and a small change could be talked into skipping the issue. A prompt kept in the issue sits on the public record beside the work it started, so a reader sees what the agent was asked and not only what it did; `CHALLENGE.md` line 12 names that as something a reader looks for: "How you brief and steer the AI (context, prompts, when you accept output, when you push back)." The format is written once, in two specs, so item `K` can point to it and no issue has to restate it.
- **Proof:** [issue #56](https://github.com/flavioespinoza/ca-wp-to-django/issues/56). The two specs arrive in [pull request #60](https://github.com/flavioespinoza/ca-wp-to-django/pull/60), and the lead's approval of them is his merge of that pull request. Not yet in place as this entry is written: item `K` does not yet point to the two specs, and 0 of the 11 module issues carry an `Initial Prompt` section.
- **Session point:** issue #56, items A to C and K.

## D38. The Seed Activates The Plugins The Repository Already Holds

- **Time:** Mon Dec 14 2026 - 06:37 AM (MST)
- **What:** line 32 of the shipped `scripts/seed.sh` changes from `$WP plugin install advanced-custom-fields wordpress-seo --activate` to `$WP plugin activate advanced-custom-fields wordpress-seo`. Nothing else in the file changes; line 31 still prints "Installing & activating plugins...". This is a third shipped file changed, an exception to [D15](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d15-additions-to-two-shipped-files-and-nothing-else), which allowed additions to `docker-compose.yml` and `README.md` only. D15 still holds for every other shipped file.
- **Why:** `make bootstrap` stopped on a fresh clone with "No plugins installed". The install line fetches the newest Yoast from the plugin directory, and that release needs WordPress 7.0 while the shipped image is `wordpress:6.9-php8.3-apache`. The plugins committed in `wp-content/plugins/` work on that image: Yoast `27.6` ("Requires at least: 6.8") and ACF `6.8.1`. Activating what the repository holds makes the seed independent of what the plugin directory serves that day, and a reviewer who clones the repository reaches the site before anything else. The same line is the one [D34](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d34-three-findings-about-the-shipped-notes) records as exiting 1 on the shipped stack.
- **Proof:** [issue #89](https://github.com/flavioespinoza/ca-wp-to-django/issues/89); the lead's approval of the change is his merge of its pull request. A fresh clone of the branch at `986b6dc`, run under its own compose project with no volume of its own beforehand, `cp .env.example .env`, `make up`, then `make bootstrap`: exit 0, line 32 printed "Success: Plugins already activated." (the shipped `db/dump.sql` already marks both active), and the summary read `brands:  5  reviews: 60  users:   9  theme:   consumer-reviews`. Then `docker compose up -d` and the sealed suites in that clone: `backend/.venv/bin/pytest tests/acceptance -q` printed `49 passed in 120.94s`; the shared-auth `core` group `18 passed, 1 deselected in 1.46s`, the `drf` group `6 passed in 0.32s`, and `shared/tests/core/test_i35_module_300_readme.py` `1 passed in 43.42s`; module 400's host suite `tests 2`, `pass 2`, `fail 0` (its first run, made while the `drf` image was still building, failed once with an exit code of 1 and passed when run again alone), and its containerized suite `tests 11`, `pass 11`, `fail 0`. Not re-run here: the failure of the old line, which is in the issue.
- **Session point:** issue #89, items A to C.

## D39. Agents Draft The Lead's Part Of The README, And He Approves It

- **Time:** Mon Dec 14 2026 - 04:38 PM (MST)
- **What:** the third part of the README's Decisions section, on where an AI default was chosen over a personal preference, is drafted by the build in the lead's first person. It states only what the decision log, a spec, or an evidence file shows, with a link to it; it invents no opinion, experience, or reason; and what only the lead knows is put to him as a marked question. The pull request marks the part for his review, and it merges only once he approves it and no question is left. This replaces [D35](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d35-the-lead-writes-his-own-part-of-the-readme), which stays as it was written.
- **Why:** the lead decided it on Dec 14 2026: the agents write his section too, and he approves it before it merges. D35 kept the part his because a preference is the person's own. That still holds, and it is why the draft is limited to the record and asks him for the rest: the facts of where a proposal was taken are in the log (for example [D18](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d18-ruff-is-the-gate-pytest-runs-the-tests) and [D30](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d30-tokens-are-issued-with-the-ready-made-package-first)), while what he preferred, and why he let it go, is his to say or approve. `CHALLENGE.md` line 16 says "Use AI freely; own the result."; his approval is how he owns it.
- **Proof:** the lead's word on Dec 14 2026, carried by the agent that relays his orders, with the change to [module spec 500](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#decisions), version 4: Non-Goal `D`, decision `500.10`, rule `D`, criterion `I28-AC11`, and Not Proven `D`. Approved by the merge of the pull request that adds this entry. Not yet proven: the part is not drafted.
- **Session point:** issue #28, spec 500 version 4.

## D40. The Top Review Rule Is A Proposal, And Waits On The Company's Sign-Off

- **Time:** Mon Dec 14 2026 - 08:52 PM (MST)
- **What:** the rule as built: a brand's top review is the newest published review whose plain text, trimmed, is at least 200 characters long. When none of the brand's reviews is that long, the same pick is made among all of them. A tie goes to the longer text, then the higher rating, the title, the reviewer's name, and the record id. The rule is a proposal: it does not reach production until the company's leadership signs off. The README says so.
- **Why:** which customer review a company features on its brand cards is company policy, not an engineering call ([the audit, leadership policy ownership](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-b)). The rule itself is the audit's [proposed definition](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-d), chosen as the canonical spec's [row `4.6`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#4-api-contract). [D16](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d16-the-derived-rating-is-built-and-waits-on-the-companys-sign-off) put the derived rating under the same sign-off; this entry records it for the top review.
- **Proof:** the query is [`top_review_subquery`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/backend/catalog/views.py#L20-L54) with the length in [line 17](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/backend/catalog/views.py#L17), the decisions are `210.1` to `210.3` of [module spec 210](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#decisions), and [its evidence file](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/evidence/EVIDENCE__ca-wp-to-django--module-210--2026-12-13.md) holds the runs. The lead's word on Dec 14 2026 to add this entry, carried by the agent that relays his orders; approved by the merge of the pull request that adds it. Not yet proven: the company has not signed off.
- **Session point:** issue #28, the build of module 500, on criterion `I28-AC9`.

## D41. The SCSS Keeps The Theme's Own Class Names, And Django Compiles It

- **Time:** Tue Dec 15 2026 - 06:09 AM (MST)
- **What:** three things.
  - The stylesheet is rebuilt on the class names of `reference/theme.css`. The theme layer holds the theme's rules, with its names and its values, and compiles on its own. A separate app layer holds what the theme never had: the industry filter, the sort control, the messages, a class for each inline style of the old templates, and a visible outline for the keyboard. It also adds to five of the theme's own blocks, so that a long word wraps ([issue #106](https://github.com/flavioespinoza/ca-wp-to-django/issues/106)). It may add, and it may not change what the theme sets: a test holds the written list of additions (`I31-AC14`).
  - Django compiles it: `python manage.py compile_scss`, on the Python package `sass-embedded`. The stylesheet needs no Node.js and no npm. React's bundle is still built by Vite, inside Docker.
  - This replaces the naming part of [D22](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d22-the-component-uses-the-scss-trees-class-names): the theme's elements carry the theme's names, not the block, element, modifier names of [finding `AZ`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-az). The rest of D22 stands: one styling system serves the pages and the component, and the component uses no other. The app layer keeps block, element, modifier.
- **Why:** the lead's decision, said on Tue Dec 15 2026 at about 05:50 AM (MST): "I want to go with the Django approach to CSS or SCSS per the issue 111, and so I rejected the other one." The other one was an earlier, unposted draft for a design pass on the old SCSS. The team's reason is in [issue #111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111): the old tree carried the same values under new names, so placed on the original pages it styled nothing, and a person could not see that the two are equal. On the theme's own names the proof is one swap. The trade-off is that the theme layer keeps the theme's nesting, which [finding `AZ`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-az) counts against it: an `h3` inside a card is styled because it is an `h3`. The app layer shows how new work avoids that.
- **Proof:** [issue #111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111). Built as [module spec 400](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md), version 7, with the runs in [its evidence file](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/evidence/EVIDENCE__ca-wp-to-django--issue-111--2026-12-15.md): 36 pairs of pictures, nine WordPress pages at four widths, and no pixel changed. Approved by the merge of the pull request that adds this entry.
- **Session point:** issue #111.

## D42. Silent Connections Meet Threads, And The Limit Is Written Down

- **Time:** Tue Dec 15 2026 - 08:11 AM (MST)
- **What:** both services start gunicorn with `--workers 2 --threads 16`, in `backend/entrypoint.sh` and `authservice/entrypoint.sh`. Before, the main app ran one plain worker and the auth service two. The limit is written down: 15 silent connections, which is one fewer than a worker's threads, never delay a page, whichever worker takes them. More than that is not promised. In front of gunicorn, a proxy is the usual protection, and the README says so in one line. What two editors saving at once get is written in decision `330.9`: both are told `200`, one whole text stays, and the other editor's text is lost with no notice.
- **Why:** [issue #115](https://github.com/flavioespinoza/ca-wp-to-django/issues/115). A plain worker serves one connection at a time and waits for it to speak. A connection that stays silent, which a browser may open ahead of need, held the only worker for 30 seconds. gunicorn 27's threaded worker gives each new connection to a thread that waits at most 5 seconds for a first byte (`DEFAULT_WORKER_DATA_TIMEOUT` in `gunicorn/workers/gthread.py`, read from the pinned `27.0.1`), then sets the connection aside, so a silent connection costs a thread 5 seconds in place of the server 30. The number of threads was chosen by measuring, not by guessing. `scripts/idle-connections/measure.py` held N silent connections on a gunicorn started with each setting, and timed `/brand/` three times for each N, the plain worker included. Slowest answer in seconds, and how many of the 3 answered under 1 second:

| Setting | 1 silent | 6 silent | 20 silent | 40 silent |
|---------|----------|----------|-----------|-----------|
| 1 plain worker (before) | 31.6, 0 of 3 | no answer in 45, 0 of 3 | no answer in 45, 0 of 3 | not tried |
| 2 workers of 4 threads | 0.03, 3 of 3 | 4.01, 2 of 3 | 14.02, 1 of 3 | 34.03, 0 of 3 |
| 2 workers of 8 threads | 0.01, 3 of 3 | 0.02, 3 of 3 | 9.03, 1 of 3 | 24.02, 0 of 3 |
| 2 workers of 16 threads (chosen) | 0.02, 3 of 3 | 0.01, 3 of 3 | 0.01, 3 of 3 | 9.02, 0 of 3 |
| 2 workers of 32 threads | 0.01, 3 of 3 | 0.02, 3 of 3 | 0.01, 3 of 3 | 0.02, 3 of 3 |

  - Why 16: a worker with `T` threads cannot be filled by `T - 1` silent connections, so `T - 1` is a limit that holds whichever worker takes them. 8 threads gives 7, which is more than the 6 the issue asks for but too close to it; 16 gives 15. Inside the container it also held 20 in 8 of 8 tries, but on the running stack from the host, through Docker's port forwarding, 20 silent connections gave 4.0 seconds in 1 try of 3 on each service, so 20 is not promised. 32 holds more, but every thread may hold a database connection, and 2 workers of 32 is 64 of the 100 PostgreSQL allows by default, for each service; 16 is 32. A number past the limit only moves it: a client that opens connections without end gets past any number, and so does one that sends a first byte and then stops, because the threaded worker sets no time limit after the first byte (32 such connections left 4 of 5 page requests without an answer for 20 seconds on both services; 15 did no harm). Setting that limit is the proxy's work.
  - Why 2 workers: a second worker is a second process, so a crash or a long Python task in one does not take the other with it. The auth service already ran two.
  - The main app and the auth service use the same setting, so there is one number to remember and one limit to state.
  - After, on the running stack from the host, three tries each, slowest answer: `/brand/` on the main app, 1 silent 0.13 seconds, 6 silent 0.01, 15 silent 0.14, 20 silent 4.00 (2 of 3 under 1 second); `/healthz/` on the auth service, 0.21, 0.02, 0.01, and 4.01 (2 of 3). Before, on the same stack: the main app took 31.66 seconds with 1 silent connection and gave no answer in 45 seconds with 20; the auth service took 0.20 seconds with 1 and gave no answer in 45 seconds with 20.
- **Proof:** the tests `I115-AC1` to `I115-AC6` in `backend/tests/acceptance/test_i115_idle_connections.py`, red on the plain workers and green on these, with every planted fault caught, in [the evidence file](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/evidence/EVIDENCE__ca-wp-to-django--issue-115--2026-12-15.md). Specs: [100](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#silent-connections) v5, [310](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions) v4, [330](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions) v4. Approved by the merge of the pull request that adds this entry.
- **Session point:** issue #115.

## D43. Catalog Rows Can Be Created In Django Without WordPress

- **Time:** Tue Dec 15 2026 - 12:35 PM (MST)
- **What:** `Industry.wp_term_id`, `Reviewer.wp_user_id`, `Brand.wp_post_id`, and `Review.wp_post_id` are nullable unique integers (`unique=True, null=True, blank=True`). Saving a `Brand` or `Review` always derives `body_text` from `body_html` whenever `body_html` is written (no extra query), and saving a `Brand` with an empty `short_description` fills it from the first 22 words capped at 500 characters. `import_wordpress` ignores `wp_*_id IS NULL` rows when checking empty-source `--prune` refusal, counting `missing`, or pruning, refuses to cascade-delete a missing WordPress brand that still holds Django-native reviews, and rejects WordPress slug collisions with a plain-language message.
- **Why:** after cut-over (D11), Django owns the catalog and must be able to create new industries, reviewers, brands, and reviews without inventing synthetic WordPress IDs, while keeping repeated WordPress imports idempotent and safe for native content.
- **Proof:** [issue #125](https://github.com/flavioespinoza/ca-wp-to-django/issues/125) and [module spec 230](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#decisions), amending [module spec 200](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models) and [module spec 220](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions).
- **Session point:** issue #125, items C to E and I.

## D44. ENVIRONMENT Is Only A Label

- **Time:** Tue Dec 15 2026 - 01:20 PM (MST)
- **What:** `ENVIRONMENT` accepts only `development`, `preview`, or `production` (checked at startup in `backend/config/settings.py` with `ImproperlyConfigured` when missing or misspelled), and turns no other setting on or off. `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, and every secret keep their own variables.
- **Why:** separating where the app runs from how it behaves avoids silent defaults (which could hide a preview watermark or leak a development watermark in production) and keeps debugging, host allow-lists, and credentials independent per Twelve-Factor App configuration ([issue #116](https://github.com/flavioespinoza/ca-wp-to-django/issues/116)).
- **Proof:** `backend/config/settings.py` (`ENVIRONMENT = _environment()`) and criteria `I116-AC1`, `I116-AC2` of module spec 100.
- **Session point:** issue #116.

## D45. An Import Frees A Slug, Without Deleting Unless Prune Is Given

- **Time:** Thu Dec 17 2026 - 11:20 PM (MST)
- **What:** one import run frees a slug that a stale row still holds. A stale row is one whose WordPress post is gone or no longer published.
  - A new post on that slug takes the stale row over: same address, the new WordPress id and values, and the short description kept if it was edited in Django. The run prints `replaced`. Reviews that WordPress does not give the new brand stay on it and count in its average, are counted `missing`, and are named in a `kept on brand` line until `--prune` deletes them.
  - A post the catalog already holds, renamed to that slug, needs one of two rows to go. With `--prune` it gets the slug in that same run. Without it, the row is rejected, and the line names the stale row and says `--prune` frees the slug.
  - A stale brand that holds reviews made in this app is not deleted, as in D43, so a known brand that wants its slug is rejected with that reason.
  - Posts that swap slugs, or pass them round, are written together in one savepoint, all or none.
- **Why:** the lead decided on Thu Dec 17 2026 that one run frees the slug. Before, a brand made again was rejected until a later run, and two brands that swapped slugs were rejected on every run. Decision `220.14` says that only `--prune` deletes, so a plain run must not free a slug by deleting. Taking the row over keeps both. The trade-off is that a plain run shows the old reviews under the brand made again, which is what a plain run already does with any missing review. The other way, deleting the stale row on a plain run and naming its reviews, was not taken: it would also lose a short description edited in Django.
- **Proof:** `I179-AC9` to `I179-AC12` in `backend/tests/acceptance/test_i179_importer.py`, and decision `220.22` of [module spec 220](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions).
- **Session point:** [issue #179](https://github.com/flavioespinoza/ca-wp-to-django/issues/179), holes 36 and 26.

## D46. A Script In The Company's Data Is Reported, Not Changed, And Never Run

- **Time:** Fri Dec 18 2026 - 12:59 AM (MST)
- **What:** three rules for a script found in the text that comes from WordPress.
  - We do not change the data. The text is stored as it came, never cleaned, rewritten, or refused because of the script. A slug cannot hold a script, for brands, reviews, and since [issue #211](https://github.com/flavioespinoza/ca-wp-to-django/issues/211) industries: such a row is refused for the shape of its slug, not for the script.
  - We report it. `import_wordpress` prints one line for each field that holds a script tag, an inline event handler, or a `javascript:` address, with the table, the row, and the field, and never the script itself. The counts and the exit code stay as they are.
  - No page runs it. A body is cleaned through an allow-list each time it is shown, and every other text is escaped. That is the protection; the report is not.
- **Why:** the lead's policy for [issue #186](https://github.com/flavioespinoza/ca-wp-to-django/issues/186). The data belongs to the company, and cleaning it is the company's decision; a script may be an attack, or an embed code somebody pasted. The old site printed a planted script unescaped on the review page ([finding `BE`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-be)). The shipped data holds none ([finding `I`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-i)), so a run on it prints nothing new. Rejecting such a row was not chosen: it would drop a real review over a line the pages never run. The trade-off is that the report can miss a script written in a way it does not look for, and [module spec 220](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#scripts-in-the-data) lists those ways.
- **Proof:** `I186-H1` to `I186-H4` in `backend/tests/acceptance/test_i186_import_names_a_script.py`, and for the pages `I30-AC14` to `I30-AC17` and `I30-AC19` of [module spec 410](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria).
- **Session point:** issue #186, items E, F, and H.

## D47. Every Role WordPress Ships Gets An Account

- **Time:** Fri Dec 18 2026 - 03:25 AM (MST)
- **What:** the account import maps the five roles WordPress ships. `administrator` and `editor` become `editor`; `author`, `contributor`, and `subscriber` become `reader`. The stored value is read strictly, as PHP's serialized array of role names to true or false, and exactly one role must be true. A malformed value, any other role, more than one, or none is rejected and named. This replaces decision `320.6` of [module spec 320](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions), which mapped `administrator` and `subscriber` only and searched the text for the name. One sealed test changed with it: `I33-AC12` planted `author` as its unknown role, and now plants `moderator`, a role WordPress does not have.
- **Why:** `CHALLENGE.md` line 85 asks that the `wp_users` accounts exist in the auth service after migration, and an editor, an author, or a contributor had none. An editor keeps the right to edit; an author and a contributor get the role that can change nothing, and an operator can raise it. The search took a role's name from inside another string, or from a value WordPress itself could not read, and made an `editor` of it; three reviews of the finished build showed that. A reader for this one shape is some forty lines and uses plain string methods ([D13](#d13-two-code-conventions-for-this-repository)), so no package was added. The shipped data holds only administrators and subscribers, each well formed ([finding `AG`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ag)), so a run on it gives the same nine accounts as before.
- **Proof:** [issue #180](https://github.com/flavioespinoza/ca-wp-to-django/issues/180), which holds the lead's decision on the roles, and `authservice/tests/acceptance/test_i180_roles_module_320.py`. The change to the sealed test, with the lead's answer, is item `AE` of [the evidence of module 320](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/evidence/EVIDENCE__ca-wp-to-django--module-320--2026-12-14.md#the-seal-break).
- **Session point:** issue #180, item B.
