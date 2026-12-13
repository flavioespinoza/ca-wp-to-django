#!/usr/bin/env python3
"""blind-first-reader.py -- Blind AI first reader on every PR, specs and code alike (issue #49, C)."""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ALLOWED_PREFIXES = (
    "backend/",
    "frontend/",
    "authservice/",
    "shared/",
    "scripts/",
    "docs/specs/",
    "docs/logs/",
)
FORBIDDEN_PREFIXES = ("docs/evidence/", "_records/", "_drafts/")


def load_issue_text(repo, issue_num, issue_file):
    if issue_file:
        return open(issue_file, "r", encoding="utf-8", errors="replace").read()
    if issue_num:
        res = subprocess.run(
            ["gh", "issue", "view", str(issue_num), "--comments"],
            cwd=repo, capture_output=True, text=True, timeout=15,
        )
        if res.returncode == 0:
            return res.stdout
        return f"(gh issue view {issue_num} failed: {res.stderr.strip()})\n"
    return "(no issue provided)\n"


def assemble_workspace(repo, base, specs, issue_text, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "ISSUE.md"), "w", encoding="utf-8") as f:
        f.write(issue_text)

    diff = subprocess.run(["git", "-C", repo, "diff", f"{base}..HEAD"], capture_output=True, text=True)
    if diff.returncode != 0:
        raise RuntimeError(diff.stderr.strip() or "git diff failed")
    with open(os.path.join(out_dir, "DIFF.patch"), "w", encoding="utf-8") as f:
        f.write(diff.stdout)

    names = subprocess.run(["git", "-C", repo, "diff", "--name-only", f"{base}..HEAD"], capture_output=True, text=True)
    changed = [n.strip() for n in names.stdout.splitlines() if n.strip()]

    copied = []
    for rel in list(specs) + [p for p in changed if p.startswith(ALLOWED_PREFIXES)]:
        if any(rel.startswith(bad) for bad in FORBIDDEN_PREFIXES):
            continue
        src = os.path.join(repo, rel)
        if os.path.isfile(src) and rel not in copied:
            dst = os.path.join(out_dir, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            copied.append(rel)
    return changed, copied


def run_checks(repo, changed):
    findings = []
    check_lines = []

    spec_targets = [p for p in changed if p.startswith("docs/specs/") or p == "docs/logs/LOG__ca-wp-to-django--decisions.md"]
    if spec_targets and os.path.isfile(os.path.join(HERE, "check-specs.py")):
        cmd = [sys.executable, os.path.join(HERE, "check-specs.py"), "--root", repo]
        for s in spec_targets:
            cmd.extend(["--spec", s])
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode == 0:
            check_lines.append(f"- `check-specs.py`: PASS ({r.stdout.strip()})")
        else:
            check_lines.append("- `check-specs.py`: FAIL")
            findings.extend(f"- {line}" for line in r.stderr.strip().splitlines() if line.strip())

    py_targets = [p for p in changed if p.endswith(".py") and p.startswith(("backend/", "authservice/", "shared/"))]
    if py_targets and os.path.isfile(os.path.join(HERE, "check-docstrings.py")):
        r = subprocess.run([sys.executable, os.path.join(HERE, "check-docstrings.py"), "--root", repo], capture_output=True, text=True)
        if r.returncode == 0:
            check_lines.append(f"- `check-docstrings.py`: PASS ({r.stdout.strip()})")
        else:
            check_lines.append("- `check-docstrings.py`: FAIL")
            findings.extend(f"- {line}" for line in r.stderr.strip().splitlines() if line.strip())

    env_hits = [p for p in changed if os.path.basename(p) == ".env"]
    if env_hits:
        findings.append(f"- Forbidden `.env` file in diff: {', '.join(env_hits)}")

    if not check_lines:
        check_lines.append("- No spec or service Python files changed in diff.")
    if not findings:
        findings.append("- No automated blind-review issues found.")
    return check_lines, findings


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run blind first reader on a PR.")
    ap.add_argument("--repo", required=True, help="Git repository root")
    ap.add_argument("--base", default="main", help="Base branch or commit")
    ap.add_argument("--spec", action="append", default=[], help="Spec path relative to repo root")
    ap.add_argument("--issue", type=int, default=None, help="Issue number to fetch")
    ap.add_argument("--issue-file", default=None, help="Local issue markdown file")
    ap.add_argument("--worktree-out", default=None, help="Clean review folder (default: mkdtemp)")
    ap.add_argument("--out", default=None, help="Write report markdown to this path")
    ap.add_argument("--pr", type=int, default=None, help="Pull request number to comment on")
    ap.add_argument("--post", action="store_true", help="Post findings on --pr with gh pr comment")
    args = ap.parse_args(argv)

    repo = os.path.abspath(args.repo)
    ws = os.path.abspath(args.worktree_out) if args.worktree_out else tempfile.mkdtemp(prefix="blind-first-reader-")
    issue_text = load_issue_text(repo, args.issue, args.issue_file)
    changed, copied = assemble_workspace(repo, args.base, args.spec, issue_text, ws)
    check_lines, findings = run_checks(repo, changed)

    report = "\n".join([
        "# Blind First Reader",
        "",
        "## Scope",
        f"- Clean workspace: `{ws}` (evidence and builder notes excluded)",
        f"- Changed files in diff: {len(changed)} (`{', '.join(changed) if changed else 'none'}`)",
        f"- Spec/code files copied: {len(copied)}",
        "",
        "## Checks",
        *check_lines,
        "",
        "## Findings",
        *findings,
        "",
    ])

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(report)
    else:
        print(report)

    if args.post and args.pr:
        r = subprocess.run(
            ["gh", "pr", "comment", str(args.pr), "--body", report],
            cwd=repo, capture_output=True, text=True, timeout=15,
        )
        if r.returncode != 0:
            sys.stderr.write(r.stderr)
            return r.returncode

    return 0


if __name__ == "__main__":
    sys.exit(main())
