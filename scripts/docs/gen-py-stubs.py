#!/usr/bin/env python3
"""Copy root docs pages and generate Python stub pages for backend/, authservice/, and shared/.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--510-docs-from-comments.md#piece-1----python-mkdocstrings-python
"""
import argparse
import os
import shutil
from pathlib import Path

SCAN_DIRS = ("backend", "authservice", "shared")
SKIP_DIRS = {"__pycache__", ".venv", "venv", ".pytest_cache", ".mypy_cache", "node_modules", "dist"}
ROOT_PAGE_SOURCES = (
    ("docs/DOC__ca-wp-to-django--docs-first-page.md", "index.md"),
    ("docs/DOC__ca-wp-to-django--why-we-did-it-this-way.md", "why-we-did-it-this-way.md"),
)


def iter_python_files(root: Path):
    """Yield sorted relative Paths for .py files under SCAN_DIRS."""
    for top in SCAN_DIRS:
        base = root / top
        if not base.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
            for name in sorted(filenames):
                if name.endswith(".py"):
                    yield (Path(dirpath) / name).relative_to(root)


def module_path_for(rel: Path) -> str:
    """Return dotted module path from repository root for a Python file."""
    if rel.name == "__init__.py":
        return ".".join(rel.parent.parts)
    return ".".join(rel.with_suffix("").parts)


def is_test_file(rel: Path) -> bool:
    """Return True if the file lives under a tests/ directory."""
    return "tests" in rel.parts


def copy_root_pages(root: Path, out_dir: Path) -> None:
    """Copy first page and stories Markdown from docs/ into out_dir, failing if either is missing."""
    for src_rel, dst_name in ROOT_PAGE_SOURCES:
        src = root / src_rel
        if not src.is_file():
            raise FileNotFoundError(f"Required documentation source file not found: {src}")
        shutil.copyfile(src, out_dir / dst_name)


def write_stubs(root: Path, out_dir: Path) -> tuple[int, int]:
    """Copy root pages and write Python stub pages under out_dir/python/, app code before tests."""
    out_dir.mkdir(parents=True, exist_ok=True)
    copy_root_pages(root, out_dir)

    app_dir = out_dir / "python" / "01-app"
    tests_dir = out_dir / "python" / "02-tests"
    app_dir.mkdir(parents=True, exist_ok=True)
    tests_dir.mkdir(parents=True, exist_ok=True)

    app_links = []
    test_links = []

    for rel in iter_python_files(root):
        mod = module_path_for(rel)
        slug = mod.replace(".", "_") + ".md"
        if is_test_file(rel):
            target = tests_dir / slug
            test_links.append((mod, rel.as_posix(), f"02-tests/{slug}"))
        else:
            target = app_dir / slug
            app_links.append((mod, rel.as_posix(), f"01-app/{slug}"))
        target.write_text(f"# `{rel.as_posix()}`\n\n::: {mod}\n", encoding="utf-8")

    lines = [
        "# Python Reference",
        "",
        "## Application Code",
        "",
    ]
    for mod, rel_s, href in app_links:
        lines.append(f"- [`{mod}`]({href}) (`{rel_s}`)")
    lines.extend(["", "## Tests", ""])
    for mod, rel_s, href in test_links:
        lines.append(f"- [`{mod}`]({href}) (`{rel_s}`)")
    lines.append("")
    (out_dir / "python" / "index.md").write_text("\n".join(lines), encoding="utf-8")
    return len(app_links), len(test_links)


def main() -> int:
    """CLI entrypoint for copying root docs pages and generating Python documentation stubs."""
    ap = argparse.ArgumentParser(description="Generate Python mkdocstrings stub pages.")
    ap.add_argument("--root", default=".", help="Repository root directory")
    ap.add_argument("--out", default=".docs-build", help="Staging docs directory")
    args = ap.parse_args()
    app_count, test_count = write_stubs(Path(args.root).resolve(), Path(args.out).resolve())
    print(f"python stubs generated: {app_count} app modules, {test_count} test modules ({app_count + test_count} total)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
