#!/usr/bin/env python3
"""Copy root docs pages and generate a Python stub page for each file listed in shown-pages.json.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--510-docs-from-comments.md#piece-1----python-mkdocstrings-python
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

SHOWN_PAGES = "scripts/docs/shown-pages.json"
ROOT_PAGE_SOURCES = (
    ("docs/DOC__ca-wp-to-django--docs-first-page.md", "index.md"),
    ("docs/DOC__ca-wp-to-django--why-we-did-it-this-way.md", "why-we-did-it-this-way.md"),
)


def shown_python_files(root: Path) -> list[dict]:
    """Return the listed Python files with what each one is, failing if one does not exist."""
    shown = json.loads((root / SHOWN_PAGES).read_text(encoding="utf-8"))["python"]
    for item in shown:
        if not (root / item["file"]).is_file():
            raise FileNotFoundError(f"{SHOWN_PAGES} lists a file that does not exist: {item['file']}")
    return shown


def module_path_for(rel: Path) -> str:
    """Return dotted module path from repository root for a Python file."""
    if rel.name == "__init__.py":
        return ".".join(rel.parent.parts)
    return ".".join(rel.with_suffix("").parts)


def copy_root_pages(root: Path, out_dir: Path) -> None:
    """Copy first page and stories Markdown from docs/ into out_dir, failing if either is missing."""
    for src_rel, dst_name in ROOT_PAGE_SOURCES:
        src = root / src_rel
        if not src.is_file():
            raise FileNotFoundError(f"Required documentation source file not found: {src}")
        shutil.copyfile(src, out_dir / dst_name)


def write_stubs(root: Path, out_dir: Path) -> int:
    """Copy root pages and write one stub page per listed file under out_dir/python/, with an index."""
    shown = shown_python_files(root)
    py_dir = out_dir / "python"
    py_dir.mkdir(parents=True, exist_ok=True)
    copy_root_pages(root, out_dir)

    lines = ["# Python Reference", ""]
    for item in shown:
        mod = module_path_for(Path(item["file"]))
        slug = mod.replace(".", "_") + ".md"
        (py_dir / slug).write_text(f"# `{item['file']}`\n\n::: {mod}\n", encoding="utf-8")
        lines.append(f"- [`{item['file']}`]({slug}) -- {item['what']}")
    lines.append("")
    (py_dir / "index.md").write_text("\n".join(lines), encoding="utf-8")
    return len(shown)


def main() -> int:
    """CLI entrypoint for copying root docs pages and generating Python documentation stubs."""
    ap = argparse.ArgumentParser(description="Generate Python mkdocstrings stub pages.")
    ap.add_argument("--root", default=".", help="Repository root directory")
    ap.add_argument("--out", default=".docs-build", help="Staging docs directory")
    args = ap.parse_args()
    try:
        count = write_stubs(Path(args.root).resolve(), Path(args.out).resolve())
    except FileNotFoundError as exc:
        sys.stderr.write(f"{exc}\n")
        return 1
    print(f"python stubs generated: {count} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
