#!/usr/bin/env python3
"""Check every stylesheet's opening comment, and make a Markdown page of it for each one in shown-pages.json.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--510-docs-from-comments.md#piece-3----scss-header-comment-extractor
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

SHOWN_PAGES = "scripts/docs/shown-pages.json"


def _load_check_docstrings(root: Path):
    """Load scripts/trust-gates/check-docstrings.py as a module."""
    path = root / "scripts" / "trust-gates" / "check-docstrings.py"
    spec = importlib.util.spec_from_file_location("check_docstrings", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def extract_scss(root: Path, out_dir: Path) -> int:
    """Emit one Markdown page per listed .scss file; return non-zero on any file without a comment or See:."""
    cd = _load_check_docstrings(root)
    scss_files = list(cd.iter_scss_files(str(root)))
    scss_out = out_dir / "scss"
    scss_out.mkdir(parents=True, exist_ok=True)

    shown = {item["file"]: item["what"] for item in json.loads((root / SHOWN_PAGES).read_text(encoding="utf-8"))["scss"]}
    errors = [f"{SHOWN_PAGES} lists a file that does not exist: {name}" for name in shown if name not in scss_files]
    links = {}
    for rel_str in scss_files:
        rel = Path(rel_str)
        source = (root / rel).read_text(encoding="utf-8", errors="replace")
        comments, _ = cd.scan_comments_and_mask(source)
        lead = cd.extract_leading_doc(source, comments)
        if lead is None:
            errors.append(f"{rel_str}:1: missing opening doc comment")
            continue
        lines = lead[2]
        see_urls = [m.group(1) for ln in lines if (m := cd.SEE_RE.match(ln))]
        if not see_urls:
            errors.append(f"{rel_str}:1: opening doc comment missing See: line")
            continue

        if rel_str not in shown:
            continue

        sub_rel = rel.relative_to("frontend/scss")
        page_rel = sub_rel.with_suffix(".md")
        target = scss_out / page_rel
        target.parent.mkdir(parents=True, exist_ok=True)

        body = "\n".join(lines).strip()
        target.write_text(f"# `{rel_str}`\n\n{body}\n", encoding="utf-8")
        links[rel_str] = page_rel.as_posix()

    if errors:
        for err in errors:
            sys.stderr.write(err + "\n")
        return 1

    index_lines = ["# SCSS Reference", ""]
    for rel_str, what in shown.items():
        index_lines.append(f"- [`{rel_str}`]({links[rel_str]}) -- {what}")
    index_lines.append("")
    (scss_out / "index.md").write_text("\n".join(index_lines), encoding="utf-8")
    print(f"scss pages generated: {len(links)} files ({len(scss_files)} checked for their comment)")
    return 0


def main() -> int:
    """CLI entrypoint."""
    ap = argparse.ArgumentParser(description="Extract SCSS opening doc comments to Markdown.")
    ap.add_argument("--root", default=".", help="Repository root directory")
    ap.add_argument("--out", default=".docs-build", help="Staging docs directory")
    args = ap.parse_args()
    return extract_scss(Path(args.root).resolve(), Path(args.out).resolve())


if __name__ == "__main__":
    raise SystemExit(main())
