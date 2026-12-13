#!/usr/bin/env python3
"""blind-review-worktree.py -- Assemble a clean review worktree holding only spec, target files, and DIFF.patch (issue #24, A)."""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile


def main(argv=None):
    ap = argparse.ArgumentParser(description="Create a clean blind-review directory with only spec, changed files, and DIFF.patch.")
    ap.add_argument("--repo", required=True, help="Git repository root")
    ap.add_argument("--base", default="main", help="Base branch or commit for diff")
    ap.add_argument("--spec", action="append", required=True, help="Spec path relative to repo root (repeatable)")
    ap.add_argument("--out", default=None, help="Output directory (default: mkdtemp)")
    args = ap.parse_args(argv)

    repo = os.path.abspath(args.repo)
    dest = os.path.abspath(args.out) if args.out else tempfile.mkdtemp(prefix="blind-review-")
    os.makedirs(dest, exist_ok=True)

    diff = subprocess.run(["git", "-C", repo, "diff", f"{args.base}..HEAD"], capture_output=True, text=True)
    if diff.returncode != 0:
        sys.stderr.write(diff.stderr)
        return diff.returncode
    with open(os.path.join(dest, "DIFF.patch"), "w", encoding="utf-8") as f:
        f.write(diff.stdout)

    names = subprocess.run(["git", "-C", repo, "diff", "--name-only", f"{args.base}..HEAD"], capture_output=True, text=True)
    changed = [n.strip() for n in names.stdout.splitlines() if n.strip()]
    allowed_prefixes = ("backend/", "frontend/", "authservice/", "shared/", "scripts/", "src/", "tests/")
    for rel in list(args.spec) + [p for p in changed if p.startswith(allowed_prefixes)]:
        src = os.path.join(repo, rel)
        if os.path.isfile(src):
            out_path = os.path.join(dest, rel)
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            shutil.copy2(src, out_path)

    print(dest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
