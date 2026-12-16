#!/usr/bin/env python3
"""
Static CSS Forensic Audit Probe

Zero-dependency Python 3 script for auditing legacy CSS stylesheets before
refactoring to SCSS or migrating frameworks (e.g., WordPress -> Django/React).

Checks:
  1. :root custom property definitions vs. var(...) reference counts (dead tokens)
  2. Hardcoded hex color literals outside :root (with line numbers)
  3. Border-radius consistency
  4. Font-size proliferation
  5. Interactive pseudo-classes (:hover vs. :focus / :focus-visible)

Usage:
  python3 audit_css.py path/to/theme.css
  python3 audit_css.py path/to/theme.css --json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path


def audit_css(css_text: str) -> dict:
    lines = css_text.splitlines()

    # Locate :root block end (best-effort) to separate token declarations from rules
    root_match = re.search(r":root\s*\{[^}]*\}", css_text, re.DOTALL)
    root_end_line = (
        css_text[: root_match.end()].count("\n") + 1 if root_match else 0
    )

    # 1. CSS custom properties
    defined_vars = re.findall(r"(--[a-zA-Z0-9_-]+)\s*:", css_text)
    used_vars = re.findall(r"var\(\s*(--[a-zA-Z0-9_-]+)", css_text)
    var_usage = {v: used_vars.count(v) for v in dict.fromkeys(defined_vars)}
    unused_vars = [v for v, count in var_usage.items() if count == 0]

    # 2. Hardcoded hex colors outside :root
    hardcoded_hex_locations: list[dict] = []
    hex_counter: Counter[str] = Counter()
    for line_no, line in enumerate(lines, 1):
        if line_no <= root_end_line:
            continue
        stripped = line.strip()
        if stripped.startswith("/*") or stripped.startswith("*"):
            continue
        found = re.findall(r"#[0-9a-fA-F]{3,8}\b", line)
        if found:
            hex_counter.update(h.lower() for h in found)
            hardcoded_hex_locations.append(
                {"line": line_no, "hexes": found, "code": stripped}
            )

    # 3. Border-radius values
    border_radii = [
        {"line": i, "rule": line.strip()}
        for i, line in enumerate(lines, 1)
        if "border-radius" in line
    ]

    # 4. Font-size values
    font_size_values: list[str] = []
    font_sizes: list[dict] = []
    for i, line in enumerate(lines, 1):
        m = re.search(r"font-size\s*:\s*([^;]+);", line)
        if m:
            val = m.group(1).strip()
            font_size_values.append(val)
            font_sizes.append({"line": i, "value": val, "rule": line.strip()})

    # 5. Pseudo-classes (accessibility / interaction coverage)
    pseudo_classes: Counter[str] = Counter()
    for line in lines:
        for match in re.findall(
            r":(hover|focus-visible|focus|active|visited)\b", line
        ):
            pseudo_classes[f":{match}"] += 1

    return {
        "total_lines": len(lines),
        "defined_tokens": len(var_usage),
        "token_usage": var_usage,
        "unused_tokens": unused_vars,
        "hardcoded_hex_total": sum(hex_counter.values()),
        "hardcoded_hex_counts": dict(hex_counter.most_common()),
        "hardcoded_hex_locations": hardcoded_hex_locations,
        "border_radii": border_radii,
        "font_size_count": len(font_sizes),
        "unique_font_sizes": sorted(set(font_size_values)),
        "pseudo_classes": dict(pseudo_classes),
    }


def print_report(path: Path, report: dict) -> None:
    print(f"=== CSS Forensic Audit: {path.name} ({report['total_lines']} lines) ===\n")

    print(f"1. :root Custom Properties ({report['defined_tokens']} defined)")
    for token, count in report["token_usage"].items():
        flag = "  [UNUSED]" if count == 0 else ""
        print(f"   {token:<22} -> {count:>2} ref(s){flag}")

    print(
        f"\n2. Hardcoded Hexes Outside :root ({report['hardcoded_hex_total']} total)"
    )
    for hx, count in report["hardcoded_hex_counts"].items():
        print(f"   {hx:<10} x{count}")
    for loc in report["hardcoded_hex_locations"]:
        print(f"   Line {loc['line']:>3}: {loc['hexes']}  {loc['code']}")

    print(f"\n3. Border-Radius Declarations ({len(report['border_radii'])})")
    for item in report["border_radii"]:
        print(f"   Line {item['line']:>3}: {item['rule']}")

    print(
        f"\n4. Font-Size Scale ({report['font_size_count']} declarations, "
        f"{len(report['unique_font_sizes'])} unique values)"
    )
    print(f"   Values: {', '.join(report['unique_font_sizes'])}")

    print("\n5. Interactive Pseudo-Classes")
    if report["pseudo_classes"]:
        for pseudo, count in report["pseudo_classes"].items():
            print(f"   {pseudo:<15} {count}")
    else:
        print("   None found.")
    if ":focus" not in report["pseudo_classes"] and ":focus-visible" not in report["pseudo_classes"]:
        print("   [WARN] Zero :focus / :focus-visible rules detected.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Forensic audit probe for CSS files.")
    parser.add_argument("css_file", type=Path, help="Path to the .css file to audit.")
    parser.add_argument(
        "--json", action="store_true", help="Emit machine-readable JSON output."
    )
    args = parser.parse_args()

    if not args.css_file.is_file():
        print(f"Error: file not found: {args.css_file}", file=sys.stderr)
        return 1

    report = audit_css(args.css_file.read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_report(args.css_file, report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())