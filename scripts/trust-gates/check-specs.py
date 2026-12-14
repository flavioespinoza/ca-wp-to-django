#!/usr/bin/env python3
"""check-specs.py -- Spec gate and cross-spec sealed-test check (issue #49, A and B)."""
import argparse
import os
import re
import sys

REPO_BLOB_PREFIX = "https://github.com/flavioespinoza/ca-wp-to-django/blob/main/"
AUDIT_REL = "docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md"
DECISIONS_REL = "docs/logs/LOG__ca-wp-to-django--decisions.md"

CRIT_RE = re.compile(r"^\s*-\s+\*\*`(I\d+-AC\d+)`\*\*:\s+(.*)$")
REF_DEF_RE = re.compile(r"^\s*\[([A-Za-z0-9_.-]+)\]:\s*(\S+)\s*$")
REF_USE_RE = re.compile(r"\[[^\]]*\]\[([A-Za-z0-9_.-]+)\]")
INLINE_URL_RE = re.compile(r"\[[^\]]+\]\((https://github\.com/flavioespinoza/ca-wp-to-django/blob/main/[^)\s]+)\)")
HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+(.*?)\s*#*\s*$")
HTML_ANCHOR_RE = re.compile(r'<a\s+(?:id|name)=["\']([^"\']+)["\']', re.I)
LEAD_ATTR_RE = re.compile(r"\b(?:the lead (?:said|approved|decided|chose)|flavio (?:said|approved|decided)|--\s*flavio espinoza)\b", re.I)


def github_anchor(heading_text):
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", heading_text)
    text = text.replace("`", "").strip().lower()
    out = []
    for ch in text:
        if ch.isalnum() or ch in ("_", "-", " "):
            out.append("-" if ch == " " else ch)
    return "".join(out)


def file_anchors(path, cache):
    if path in cache:
        return cache[path]
    anchors = set()
    counts = {}
    in_fence = False
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            stripped = line.lstrip()
            if stripped.startswith("```") or stripped.startswith("~~~"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            for aid in HTML_ANCHOR_RE.findall(line):
                anchors.add(aid)
            m = HEADING_RE.match(line)
            if not m:
                continue
            base = github_anchor(m.group(1))
            if not base:
                continue
            n = counts.get(base, 0)
            counts[base] = n + 1
            anchors.add(base if n == 0 else f"{base}-{n}")
    cache[path] = anchors
    return anchors


def strip_fences_and_code(lines):
    out = []
    in_fence = False
    for idx, line in enumerate(lines, 1):
        stripped = line.lstrip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if not in_fence:
            cleaned = re.sub(r"`[^`]*`", "", line)
            out.append((idx, line, cleaned))
    return out


def check_repo_url(url, root, cache):
    if not url.startswith(REPO_BLOB_PREFIX):
        return None
    rest = url[len(REPO_BLOB_PREFIX):]
    if "#" in rest:
        rel, anchor = rest.split("#", 1)
    else:
        rel, anchor = rest, ""
    target = os.path.join(root, rel)
    if not os.path.exists(target):
        return f"target does not exist: {rel}"
    if anchor and os.path.isfile(target):
        m_line = re.match(r"^L(\d+)(?:-L(\d+))?$", anchor)
        if m_line:
            line_count = sum(1 for _ in open(target, "r", encoding="utf-8", errors="replace"))
            end_line = int(m_line.group(2) or m_line.group(1))
            if end_line < 1 or end_line > line_count:
                return f"line anchor #{anchor} out of range (1..{line_count}) in {rel}"
        elif anchor not in file_anchors(target, cache):
            return f"anchor #{anchor} not found in {rel}"
    return None


def check_criteria(rel, lines, audit_text):
    errors = []
    in_ac = False
    for idx, line in enumerate(lines, 1):
        if re.match(r"^##\s+Acceptance Criteria\b", line):
            in_ac = True
            continue
        if in_ac and re.match(r"^##\s+", line):
            in_ac = False
            continue
        if not in_ac:
            continue
        m = CRIT_RE.match(line)
        if not m:
            continue
        cid, body = m.group(1), m.group(2)
        for kw in ("Given ", "When ", "Then ", "Planted fault:", "Prior proof:"):
            if kw not in body:
                errors.append(f"{rel}:{idx}: {cid}: missing '{kw.strip()}'")
        pm = re.search(r"Prior proof:\s*(.+)$", body)
        if pm:
            pval = pm.group(1).strip().rstrip(".")
            if pval.lower() != "none":
                parens = re.findall(r"\(([^)]+)\)", pval)
                if not parens:
                    errors.append(f"{rel}:{idx}: {cid}: Prior proof missing parenthesized id list ({pval})")
                else:
                    for id_list in parens:
                        if id_list not in audit_text:
                            errors.append(f"{rel}:{idx}: {cid}: Prior proof id list not found word for word in audit: {id_list}")
    return errors


def check_links_and_text(rel, lines, root, cache):
    errors = []
    text = "\n".join(lines)
    if "\u2014" in text:
        for idx, line in enumerate(lines, 1):
            if "\u2014" in line:
                errors.append(f"{rel}:{idx}: em dash found (use --)")

    defs = {}
    uses = set()
    parsed = strip_fences_and_code(lines)
    for idx, raw, cleaned in parsed:
        dm = REF_DEF_RE.match(raw)
        if dm:
            label, url = dm.group(1), dm.group(2)
            defs[label] = (idx, url)
            err = check_repo_url(url, root, cache)
            if err:
                errors.append(f"{rel}:{idx}: [{label}] {err}")
            continue
        for um in REF_USE_RE.finditer(cleaned):
            uses.add(um.group(1))
        for im in INLINE_URL_RE.finditer(raw):
            err = check_repo_url(im.group(1), root, cache)
            if err:
                errors.append(f"{rel}:{idx}: {err}")

    for label in sorted(uses):
        if label not in defs:
            errors.append(f"{rel}: undefined link label [{label}]")
    for label, (idx, _) in sorted(defs.items()):
        if label not in uses:
            errors.append(f"{rel}:{idx}: unused link label [{label}]")

    # Check unverified lead attribution (ignore Change Log and headings)
    in_changelog = False
    has_proof_in_entry = False
    for idx, raw, cleaned in parsed:
        if re.match(r"^##\s+Change Log\b", raw):
            in_changelog = True
            continue
        if in_changelog and re.match(r"^##\s+", raw):
            in_changelog = False
        if in_changelog:
            continue
        if re.match(r"^##\s+", raw):
            has_proof_in_entry = False
            continue
        if "**Proof:**" in raw or "http://" in raw or "https://" in raw or REF_USE_RE.search(cleaned):
            has_proof_in_entry = True
        if LEAD_ATTR_RE.search(cleaned):
            has_inline_link = ("http://" in raw or "https://" in raw or bool(REF_USE_RE.search(cleaned)))
            if not has_inline_link and not has_proof_in_entry:
                # Look ahead up to 5 lines for a **Proof:** line in decision log entries
                lookahead = "\n".join(lines[idx:min(len(lines), idx + 5)])
                if "**Proof:**" not in lookahead and "http" not in lookahead:
                    errors.append(f"{rel}:{idx}: phrase attributed to the lead without proof link")
    return errors


def extract_criteria_map(text):
    """Return list of (cid, body) from Acceptance Criteria, excluding Planted fault."""
    out = []
    in_ac = False
    for line in text.splitlines():
        if re.match(r"^##\s+Acceptance Criteria\b", line):
            in_ac = True
            continue
        if in_ac and re.match(r"^##\s+", line):
            break
        if not in_ac:
            continue
        m = CRIT_RE.match(line)
        if m:
            body = re.sub(r"Planted fault:.*$", "", m.group(2))
            out.append((m.group(1), body))
    return out


def strip_changelog_and_faults(text):
    out = []
    for line in text.splitlines():
        if re.match(r"^##\s+Change Log\b", line):
            break
        out.append(re.sub(r"Planted fault:.*$", "", line))
    return "\n".join(out)


def check_cross_spec(rel, text, root):
    errors = []
    specs_dir = os.path.join(root, "docs", "specs")
    if not os.path.isdir(specs_dir):
        return errors
    clean_text = strip_changelog_and_faults(text)
    design_only = clean_text.split("## Acceptance Criteria", 1)[0]
    others = {}
    for name in sorted(os.listdir(specs_dir)):
        if name.startswith("SPEC__") and name.endswith(".md"):
            full = os.path.join(specs_dir, name)
            orel = os.path.relpath(full, root).replace(os.sep, "/")
            if orel != rel:
                others[orel] = open(full, "r", encoding="utf-8", errors="replace").read()

    for orel, otext in others.items():
        for cid, cbody in extract_criteria_map(otext):
            # 1. Forbidden-element invariant: "hold(s) no `<elem>` element"
            for fm in re.finditer(r"holds?\s+no\s+`([a-z0-9_-]+)`\s+element", cbody, re.I):
                elem = fm.group(1).lower()
                introduces = re.search(rf"<{re.escape(elem)}\b|\badds?\s+(?:an?\s+)?`?{re.escape(elem)}`?\s+element", design_only, re.I)
                preserves = re.search(rf"hold\s+no\s+`?{re.escape(elem)}`?", clean_text, re.I)
                if introduces and not preserves:
                    errors.append(f"{rel}: cross-spec conflict with {orel} ({cid} forbids <{elem}> element)")

            # 2. Closed-set invariant: "no <noun> outside ..." or "every <noun> appears in ..."
            cm = re.search(r"(?:no\s+([a-z]+)\s+outside|every\s+([a-z]+)\s+appears\s+in)", cbody, re.I)
            if cm:
                noun = (cm.group(1) or cm.group(2)).lower()
                adds_noun = re.search(rf"###\s+{re.escape(noun)}(?:es|s)?\s+this\s+module\s+adds|\badds?\s+new\s+{re.escape(noun)}", design_only, re.I)
                if adds_noun:
                    errors.append(f"{rel}: cross-spec conflict with {orel} ({cid} asserts closed set of {noun})")

            # 3. Closed-key invariant: "keys are only ..." / "no extra keys"
            if re.search(r"keys\s+are\s+only|no\s+extra\s+keys", cbody, re.I):
                if re.search(r"\badds?\s+(?:a\s+)?(?:new\s+)?key\b|\bseventh\s+key\b", design_only, re.I):
                    errors.append(f"{rel}: cross-spec conflict with {orel} ({cid} asserts closed key list)")

    return errors


def check_added_model_fields(rel, text, root):
    """Flag specs adding a model field without default/empty unless earlier sealed tests name it.

    See: https://github.com/flavioespinoza/ca-wp-to-django/issues/81
    """
    errors = []
    m_mod = re.search(r"--module--(\d+)-", rel)
    if not m_mod:
        return errors
    cur_mod = int(m_mod.group(1))
    acc_dir = os.path.join(root, "backend", "tests", "acceptance")
    if not os.path.isdir(acc_dir):
        return errors

    earlier_tests = []
    for name in sorted(os.listdir(acc_dir)):
        if name.startswith("test_") and name.endswith(".py"):
            tm = re.search(r"module_(\d+)", name)
            if tm and int(tm.group(1)) >= cur_mod:
                continue
            full = os.path.join(acc_dir, name)
            earlier_tests.append((
                os.path.relpath(full, root).replace(os.sep, "/"),
                open(full, "r", encoding="utf-8", errors="replace").read(),
            ))
    if not earlier_tests:
        return errors

    design_only = strip_changelog_and_faults(text).split("## Acceptance Criteria", 1)[0]
    add_pat = re.compile(
        r"\badds?\s+(?:(?:that|a|an|the|new)\s+)?(?:`([a-z_][a-z0-9_]*)`\s+)?field\b[^.\n]*\bto\b[^.\n]*\bmodels?\b",
        re.I,
    )
    safe_pat = re.compile(
        r"\b(?:may\s+be\s+empty|is\s+empty|can\s+be\s+empty|empty\s+on|nullable|null\s*=\s*True|blank\s*=\s*True|optional|has\s+a\s+default|default\s*=|with\s+a\s+default)\b",
        re.I,
    )
    for line in design_only.splitlines():
        m_add = add_pat.search(line)
        if not m_add:
            continue
        field = m_add.group(1)
        if not field:
            # Look for the nearest backticked snake_case identifier before "adds ... field" on the same line
            prefix = line[:m_add.start()]
            ids = re.findall(r"`([a-z][a-z0-9_]+)`", prefix)
            if ids:
                field = ids[-1]
        if not field:
            continue
        if safe_pat.search(line):
            continue
        # Also allow if a Files line for models.py mentions the field as empty/default
        if any(field in fl and safe_pat.search(fl) for fl in design_only.splitlines()):
            continue
        missing = [trel for trel, tbody in earlier_tests if not re.search(rf"\b{re.escape(field)}\b", tbody)]
        if missing:
            errors.append(
                f"{rel}: adds field '{field}' to existing model without empty/default allowance, and earlier sealed test {missing[0]} does not name it"
            )
    return errors


def check_one(root, rel, audit_text, cache, run_cross=True):
    full = os.path.join(root, rel)
    text = open(full, "r", encoding="utf-8", errors="replace").read()
    lines = text.splitlines()
    errors = []
    errors.extend(check_criteria(rel, lines, audit_text))
    errors.extend(check_links_and_text(rel, lines, root, cache))
    if run_cross and rel.startswith("docs/specs/"):
        errors.extend(check_cross_spec(rel, text, root))
        errors.extend(check_added_model_fields(rel, text, root))
    return errors


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check specs and decision log (issue #49).")
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    ap.add_argument("--spec", action="append", default=[], help="Relative path to spec or decision log")
    ap.add_argument("--all", action="store_true", help="Check all specs under docs/specs/ and the decision log")
    args = ap.parse_args(argv)
    root = os.path.abspath(args.root)

    audit_path = os.path.join(root, AUDIT_REL)
    audit_text = open(audit_path, "r", encoding="utf-8", errors="replace").read() if os.path.isfile(audit_path) else ""

    targets = list(args.spec)
    if args.all:
        sdir = os.path.join(root, "docs", "specs")
        if os.path.isdir(sdir):
            for name in sorted(os.listdir(sdir)):
                if name.endswith(".md"):
                    targets.append(f"docs/specs/{name}")
        if os.path.isfile(os.path.join(root, DECISIONS_REL)):
            targets.append(DECISIONS_REL)
    if not targets:
        ap.error("pass --spec or --all")

    cache = {}
    all_errors = []
    for rel in targets:
        all_errors.extend(check_one(root, rel, audit_text, cache))
    if all_errors:
        for e in all_errors:
            sys.stderr.write(e + "\n")
        return 1
    print(f"specs ok: {len(targets)} files checked")
    return 0


if __name__ == "__main__":
    sys.exit(main())
