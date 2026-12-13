#!/usr/bin/env python3
"""blind-first-reader.py -- Blind AI first reader on every PR, specs and code alike (issue #49, C)."""
import argparse
import os
import shlex
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_MODEL_CMD = "claude -p --model claude-sonnet-4-6"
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
        findings.append("- No automated gate issues found.")
    return check_lines, findings


def run_model_review(ws, specs, model_cmd, explicit):
    cmd_str = model_cmd or os.environ.get("BLIND_READER_CMD") or DEFAULT_MODEL_CMD
    parts = shlex.split(cmd_str)
    if not parts:
        return False, "(empty model command)"
    if not explicit and shutil.which(parts[0]) is None:
        return True, f"(model CLI `{parts[0]}` not on PATH; skipped)"

    prompt = (
        "You are the blind first reader for this pull request. "
        "Read ISSUE.md, DIFF.patch, and the spec/code files in this clean workspace "
        f"(specs: {', '.join(specs) if specs else 'none'}). "
        "Report concrete gaps, missing criteria, or spec-vs-diff mismatches as short bullet points.\n"
    )
    env = dict(os.environ)
    env["TRUST_GATE_ROLE"] = "blind-reviewer"
    try:
        r = subprocess.run(parts, cwd=ws, input=prompt, env=env, capture_output=True, text=True, timeout=60)
    except Exception as exc:
        if explicit:
            return False, f"model command failed: {exc}"
        return True, f"(model CLI unavailable: {exc})"
    if r.returncode != 0:
        err = (r.stderr or r.stdout or "").strip()
        if explicit:
            return False, f"model command exited {r.returncode}: {err}"
        return True, f"(model CLI exited {r.returncode}: {err})"
    return True, (r.stdout.strip() or "(no model findings)")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run blind first reader in a clean worktree and write findings to a local file.")
    ap.add_argument("--repo", required=True, help="Git repository root")
    ap.add_argument("--base", default="main", help="Base branch or commit")
    ap.add_argument("--spec", action="append", default=[], help="Spec path relative to repo root")
    ap.add_argument("--issue", type=int, default=None, help="Issue number to fetch")
    ap.add_argument("--issue-file", default=None, help="Local issue markdown file")
    ap.add_argument("--worktree-out", default=None, help="Clean review folder (default: mkdtemp)")
    ap.add_argument("--out", default=None, help="Write findings markdown to this local file (default: <worktree>/FINDINGS.md)")
    ap.add_argument("--model-cmd", default=None, help=f"Model command to run in clean worktree (default: '{DEFAULT_MODEL_CMD}')")
    args = ap.parse_args(argv)

    repo = os.path.abspath(args.repo)
    ws = os.path.abspath(args.worktree_out) if args.worktree_out else tempfile.mkdtemp(prefix="blind-first-reader-")
    issue_text = load_issue_text(repo, args.issue, args.issue_file)
    changed, copied = assemble_workspace(repo, args.base, args.spec, issue_text, ws)
    check_lines, findings = run_checks(repo, changed)
    ok_model, model_output = run_model_review(ws, args.spec, args.model_cmd, explicit=bool(args.model_cmd))

    out_path = os.path.abspath(args.out) if args.out else os.path.join(ws, "FINDINGS.md")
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
        "## Model Review",
        model_output,
        "",
    ])

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(report)
    print(out_path)
    return 0 if ok_model else 1


if __name__ == "__main__":
    sys.exit(main())
