#!/usr/bin/env python3
"""check-evidence.py -- Verify every spec criterion is in the PR evidence table and test seal is intact (issue #48, C)."""
import argparse
import re
import subprocess
import sys

CRIT_RE = re.compile(r"\b(I\d+-AC\d+)\b")
CRIT_DEF_RE = re.compile(r"^\s*-\s+\*\*`?(I\d+-AC\d+)`?\*\*", re.M)


def extract_spec_criteria(spec_path):
    text = open(spec_path, "r", encoding="utf-8", errors="replace").read()
    m = re.search(r"^##\s+Acceptance Criteria\b(.*?)(?=^##\s+|\Z)", text, re.M | re.S)
    section = m.group(1) if m else text
    matches = CRIT_DEF_RE.findall(section) or CRIT_RE.findall(section)
    seen = []
    for cid in matches:
        if cid not in seen:
            seen.append(cid)
    return seen


def parse_evidence(evidence_path):
    text = open(evidence_path, "r", encoding="utf-8", errors="replace").read()
    rows = {}
    for line in text.splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
        if len(cells) < 4:
            continue
        m = CRIT_RE.search(cells[0])
        if m:
            cid = m.group(1)
            rows[cid] = [c.lower() for c in cells[1:4]]
    not_proven = {}
    m_np = re.search(r"^##\s+Not Proven\b(.*?)(?=^##\s+|\Z)", text, re.M | re.S)
    if m_np:
        for line in m_np.group(1).splitlines():
            m = CRIT_RE.search(line)
            if m:
                cid = m.group(1)
                reason = line.split(cid, 1)[1].strip(" `:*|-")
                if reason:
                    not_proven[cid] = reason
    return rows, not_proven


def check_seal(repo, red_commit, test_dir):
    r = subprocess.run(
        ["git", "-C", repo, "diff", "--name-only", f"{red_commit}..HEAD", "--", test_dir],
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        return None, r.stderr.strip() or f"git diff failed with {r.returncode}"
    changed = [line.strip() for line in r.stdout.splitlines() if line.strip()]
    return changed, None


def main(argv=None):
    ap = argparse.ArgumentParser(description="Verify spec criteria coverage in evidence and test seal integrity.")
    ap.add_argument("--spec", required=True, help="Path to module spec markdown")
    ap.add_argument("--evidence", required=True, help="Path to evidence or PR body markdown")
    ap.add_argument("--repo", default=None, help="Git repository root for seal check")
    ap.add_argument("--red-commit", default=None, help="Red-gate commit SHA")
    ap.add_argument("--test-dir", default=None, help="Sealed test directory relative to repo root")
    ap.add_argument("--allow-seal-break", default=None, help="Explicit reason if seal break is documented")
    args = ap.parse_args(argv)

    criteria = extract_spec_criteria(args.spec)
    if not criteria:
        sys.stderr.write(f"no criteria found in {args.spec}\n")
        return 1

    rows, not_proven = parse_evidence(args.evidence)
    failures = []
    for cid in criteria:
        if cid in rows:
            fb, pn, cf = rows[cid]
            if fb == "yes" and pn == "yes" and cf == "yes":
                continue
            if cid in not_proven:
                continue
            failures.append(f"{cid}: incomplete evidence row ({fb}, {pn}, {cf}) and not in Not Proven")
        elif cid in not_proven:
            continue
        else:
            failures.append(f"{cid}: missing from evidence table and Not Proven")

    if args.repo and args.red_commit and args.test_dir and not args.allow_seal_break:
        changed, err = check_seal(args.repo, args.red_commit, args.test_dir)
        if err:
            failures.append(f"seal check error: {err}")
        elif changed:
            failures.append("sealed tests modified after red commit: " + ", ".join(changed))

    if failures:
        for f in failures:
            sys.stderr.write(f + "\n")
        return 1

    print(f"evidence ok: {len(criteria)}/{len(criteria)} criteria verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
