#!/usr/bin/env python3
"""Extract opening // or /* doc comments and See: links from frontend/scss/ into Markdown pages.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--510-docs-from-comments.md#piece-3----scss-header-comment-extractor
"""
import argparse
import importlib.util
import sys
from pathlib import Path


def _load_check_docstrings(root: Path):
    """Load scripts/trust-gates/check-docstrings.py as a module."""
    path = root / "scripts" / "trust-gates" / "check-docstrings.py"
    spec = importlib.util.spec_from_file_location("check_docstrings", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def extract_scss(root: Path, out_dir: Path) -> int:
    """Emit one Markdown page per .scss file under frontend/scss/; exit non-zero on missing comment or See:."""
    cd = _load_check_docstrings(root)
    scss_files = list(cd.iter_scss_files(str(root)))
    scss_out = out_dir / "scss"
    scss_out.mkdir(parents=True, exist_ok=True)

    errors = []
    links = []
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

        sub_rel = rel.relative_to("frontend/scss")
        page_rel = sub_rel.with_suffix(".md")
        target = scss_out / page_rel
        target.parent.mkdir(parents=True, exist_ok=True)

        body = "\n".join(lines).strip()
        target.write_text(f"# `{rel_str}`\n\n{body}\n", encoding="utf-8")
        links.append((rel_str, page_rel.as_posix()))

    if errors:
        for err in errors:
            sys.stderr.write(err + "\n")
        return 1

    index_lines = ["# SCSS Reference", ""]
    for rel_str, href in links:
        index_lines.append(f"- [`{rel_str}`]({href})")
    index_lines.append("")
    (scss_out / "index.md").write_text("\n".join(index_lines), encoding="utf-8")
    print(f"scss pages generated: {len(links)} files")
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
