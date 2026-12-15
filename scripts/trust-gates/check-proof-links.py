#!/usr/bin/env python3
"""check-proof-links.py -- Verify every audit finding row and every evidence row links to a valid public proof."""
import argparse
import glob
import os
import re
import sys

GITHUB_BLOB_PREFIX = "https://github.com/flavioespinoza/ca-wp-to-django/blob/main/"
PRIVATE_RECORD_PHRASE = (
    "private records (raw runs live outside this repository; see "
    "[how each criterion is proven](DOC__ca-wp-to-django--how-each-criterion-is-proven.md#why-the-audits-raw-runs-are-not-linked))"
)
AUDIT_REL = "docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md"
AUDIT_ROW_RE = re.compile(r"^\|\s*<a id=\"(f-[a-z]+)\"></a>`([A-Z]+)`")
CRIT_RE = re.compile(r"\b(I\d+-AC\d+)\b")
MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)\s]+)\)")
HEADING_RE = re.compile(r"^#{1,6}\s+(.*?)\s*$", re.M)
HTML_ID_RE = re.compile(r'<a\s+id="([^"]+)"')


def github_slug(heading: str) -> str:
    s = heading.strip().lower()
    s = re.sub(r"[`*_]", "", s)
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"\s+", "-", s)
    return s


def resolve_target(repo_root: str, source_file: str, target: str):
    """Return None if target resolves inside repo_root, else an error string."""
    if target.startswith("http://") or target.startswith("https://"):
        if not target.startswith(GITHUB_BLOB_PREFIX):
            return f"external or non-repo URL not allowed: {target}"
        rel_and_frag = target[len(GITHUB_BLOB_PREFIX):]
        path_part, _, frag = rel_and_frag.partition("#")
        full_path = os.path.normpath(os.path.join(repo_root, path_part))
    else:
        path_part, _, frag = target.partition("#")
        base_dir = os.path.dirname(source_file) if path_part else source_file
        full_path = os.path.normpath(os.path.join(base_dir, path_part)) if path_part else os.path.abspath(source_file)

    repo_abs = os.path.abspath(repo_root)
    if not (full_path == repo_abs or full_path.startswith(repo_abs + os.sep)):
        return f"link escapes repository root: {target}"
    if not os.path.isfile(full_path):
        return f"target file missing: {target}"

    if frag:
        lines = open(full_path, "r", encoding="utf-8", errors="replace").read().splitlines()
        m_line = re.match(r"^L(\d+)(?:-L?\d+)?$", frag)
        if m_line:
            line_no = int(m_line.group(1))
            if line_no < 1 or line_no > len(lines):
                return f"line anchor out of range ({line_no} > {len(lines)}): {target}"
        else:
            text = "\n".join(lines)
            anchors = set(HTML_ID_RE.findall(text))
            anchors.update(github_slug(h) for h in HEADING_RE.findall(text))
            if frag not in anchors:
                return f"anchor #{frag} not found in {os.path.relpath(full_path, repo_abs)}"
    return None


def check_audit(repo_root: str, audit_path: str) -> tuple[int, list[str]]:
    if not os.path.isfile(audit_path):
        return 0, [f"missing audit file: {audit_path}"]
    lines = open(audit_path, "r", encoding="utf-8", errors="replace").read().splitlines()
    failures = []
    count = 0
    for idx, line in enumerate(lines, 1):
        m = AUDIT_ROW_RE.match(line)
        if not m:
            continue
        count += 1
        fid, code = m.group(1), m.group(2)
        parts = [p.strip() for p in line.strip().strip("|").split("|")]
        if len(parts) < 5:
            failures.append(f"audit {code} (L{idx}): expected 5 table columns")
            continue
        proof_cell = parts[4]
        links = MD_LINK_RE.findall(proof_cell)
        for tgt in links:
            err = resolve_target(repo_root, audit_path, tgt)
            if err:
                failures.append(f"audit {code} (L{idx}): {err}")
        has_private = PRIVATE_RECORD_PHRASE in proof_cell
        has_public_link = any(
            not tgt.endswith("#why-the-audits-raw-runs-are-not-linked") for tgt in links
        )
        if not has_private and not has_public_link:
            failures.append(
                f"audit {code} ({fid}, L{idx}): Proof cell has neither a public proof link nor the private-records phrase"
            )
    return count, failures


def check_evidence_files(repo_root: str, evidence_dir: str) -> tuple[int, list[str]]:
    files = sorted(glob.glob(os.path.join(evidence_dir, "EVIDENCE__*.md")))
    if not files:
        return 0, [f"no evidence files found in {evidence_dir}"]
    failures = []
    total_rows = 0
    for path in files:
        rel = os.path.relpath(path, repo_root)
        lines = open(path, "r", encoding="utf-8", errors="replace").read().splitlines()
        for idx, line in enumerate(lines, 1):
            if not line.lstrip().startswith("|"):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 4:
                continue
            m = CRIT_RE.search(cells[0])
            if not m or line.startswith("| Criterion"):
                continue
            cid = m.group(1)
            total_rows += 1
            spec_links = MD_LINK_RE.findall(cells[0])
            all_links = MD_LINK_RE.findall(line)
            if not spec_links:
                failures.append(f"{rel} {cid} (L{idx}): criterion cell missing spec link")
            has_test_link = any(
                "backend/tests/" in tgt or "frontend/tests/" in tgt or "test_" in tgt or "test-" in tgt
                for tgt in all_links
            )
            if not has_test_link:
                failures.append(f"{rel} {cid} (L{idx}): row missing link to proving test")
            for tgt in all_links:
                err = resolve_target(repo_root, path, tgt)
                if err:
                    failures.append(f"{rel} {cid} (L{idx}): {err}")
    return total_rows, failures


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Verify proof links in the Delta audit and all module evidence files.")
    ap.add_argument("--repo", default=".", help="Repository root (default: .)")
    args = ap.parse_args(argv)
    repo_root = os.path.abspath(args.repo)
    audit_path = os.path.join(repo_root, AUDIT_REL)
    evidence_dir = os.path.join(repo_root, "docs", "evidence")

    audit_count, audit_failures = check_audit(repo_root, audit_path)
    ev_count, ev_failures = check_evidence_files(repo_root, evidence_dir)
    failures = audit_failures + ev_failures

    if failures:
        for f in failures:
            sys.stderr.write(f + "\n")
        sys.stderr.write(
            f"proof links failed: {len(failures)} issues (audit rows={audit_count}, evidence rows={ev_count})\n"
        )
        return 1

    print(f"proof links ok: {audit_count} audit rows, {ev_count} evidence rows verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
