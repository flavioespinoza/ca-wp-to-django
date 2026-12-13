Lead: Flavio Espinoza

# ca-wp-to-django

**File:** `.claude/CLAUDE.md`

- **`A`**: `What This Repo Is` -- the ConsumerAffairs take-home, cloned at f9a0e4d. CHALLENGE.md is the brief and the source of truth; read it before any design or code.
- **`B`**: `Who Decides` -- the lead's word governs. Every agent reports to Helper - MacBook Pro (adbf8def), and the Helper reports to the lead.
- **`C`**: `The Crew` -- the agents in .claude/agents: the Architect designs, the Blacksmith builds, Sherlock investigates, the Editor writes docs, the Designer handles look and feel.
- **`D`**: `Commits` -- nothing is committed or pushed without the lead's word. Each commit is staged and its message previewed first; pushes are reviewed as pull requests.
- **`E`**: `Files That Shipped Stay As Shipped` -- do not edit or delete any file that came with the challenge unless the lead says so. The lead had `.claude/settings.local.json` removed (issue #7): personal settings never go in the repository.
- **`F`**: `Secrets` -- never read or print .env; use .env.example.
- **`G`**: `Proof` -- every claim cites a file and line, a command and its output, or a commit.
- **`H`**: `The Stack` -- the Makefile runs it: make up, make bootstrap, make logs. make reset wipes the database volume; ask the lead first.
- **`I`**: `Library Source` -- pin the Django and Django REST Framework versions in the repo, and read library source through Context7 (`grep-code`, `read-code`, `find-symbol`) at that tag, never from memory.
- **`J`**: `Link The Reason` -- every spec and every module, class, and function links to the reason it exists: the finding or decision in `docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md` or an entry in `docs/logs/LOG__ca-wp-to-django--decisions.md`, as a full GitHub URL with its anchor. In Python it sits in the docstring (PEP 257), on a `See:` line. Links point at this public repository only.
