#!/usr/bin/env python3
"""Compare the built site with the code and with the list of files that have a page, shown-pages.json.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--510-docs-from-comments.md#decisions
"""
import argparse
import ast
import importlib.util
import json
import os
import re
from pathlib import Path

SCAN_DIRS = ("backend", "authservice", "shared")
SKIP_DIRS = {"__pycache__", ".venv", "venv", ".pytest_cache", ".mypy_cache", "node_modules", "dist"}

SHOWN_PAGES = "scripts/docs/shown-pages.json"

WRITTEN_REASONS = {
    "not_listed": "The site shows the files a reader needs first; the others keep their comments in the code.",
    "python_private": "The name, or the class it is in, starts with an underscore; the site shows public names only.",
    "python_nested_scope": "Nested class/function defined inside a function body; Griffe documents module- and class-level members only.",
}


def _load_check_docstrings(root: Path):
    """Load scripts/trust-gates/check-docstrings.py as a module."""
    path = root / "scripts" / "trust-gates" / "check-docstrings.py"
    spec = importlib.util.spec_from_file_location("check_docstrings", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def shown_files(root: Path, lang: str) -> set[str]:
    """Return the files of one language that have a page."""
    return {item["file"] for item in json.loads((root / SHOWN_PAGES).read_text(encoding="utf-8"))[lang]}


def print_left_out(lang: str, every_file: set[str], shown: set[str]) -> None:
    """Print how many files have no page, and the written reason."""
    print(f"[{lang}] files={len(every_file)} shown={len(shown)}")
    print(f"[{lang}] left out: {len(every_file - shown)}: {WRITTEN_REASONS['not_listed']}")


def is_private(qname: str, mod: str) -> bool:
    """Return True if a name inside the module, or a class around it, starts with an underscore."""
    return any(part.startswith("_") for part in qname[len(mod) + 1 :].split("."))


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


def collect_python_ast_entries(root: Path):
    """Return (top_and_class_entries, nested_entries) across the listed Python files."""
    top_entries = []
    nested_entries = []
    shown = shown_files(root, "python")
    for rel in (Path(name) for name in sorted(shown)):
        mod = ".".join(rel.parent.parts) if rel.name == "__init__.py" else ".".join(rel.with_suffix("").parts)
        top_entries.append(("module", mod, rel.as_posix()))
        tree = ast.parse((root / rel).read_text(encoding="utf-8", errors="replace"), filename=rel.as_posix())

        def walk(body, prefix: str, in_function: bool, rel_str: str):
            for node in body:
                if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    qname = f"{prefix}.{node.name}" if prefix else node.name
                    kind = "class" if isinstance(node, ast.ClassDef) else "function"
                    if in_function:
                        nested_entries.append((kind, qname, rel_str))
                    else:
                        top_entries.append((kind, qname, rel_str))
                    walk(node.body, qname, in_function or isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)), rel_str)

        walk(tree.body, mod, False, rel.as_posix())
    return top_entries, nested_entries


def collect_python_site_ids(site_dir: Path) -> set[str]:
    """Return set of documented Python qualified IDs in site_dir/python."""
    site_ids = set()
    py_site = site_dir / "python"
    if not py_site.is_dir():
        return site_ids
    id_re = re.compile(r'id="((?:backend|authservice|shared)\.[^"]+)"')
    for html_file in sorted(py_site.rglob("index.html")):
        if html_file.parent == py_site:
            continue
        text = html_file.read_text(encoding="utf-8", errors="replace")
        for m in id_re.finditer(text):
            site_ids.add(m.group(1))
    return site_ids


def check_python(root: Path, site_dir: Path) -> bool:
    """Print Python code vs site counts and named differences; return True if all differences are explained."""
    shown = shown_files(root, "python")
    top_entries, nested_entries = collect_python_ast_entries(root)
    site_ids = collect_python_site_ids(site_dir)
    modules = {rel: qname for kind, qname, rel in top_entries if kind == "module"}

    print_left_out("python", {rel.as_posix() for rel in iter_python_files(root)}, shown)
    private = [e for e in top_entries if e[0] != "module" and is_private(e[1], modules[e[2]])]
    public = {qname: (kind, rel) for kind, qname, rel in top_entries if (kind, qname, rel) not in private}
    print(f"[python] code_entries={len(top_entries) + len(nested_entries)} (public={len(public)})")
    print(f"[python] site_entries={len(set(public) & site_ids)} (total_site_ids={len(site_ids)})")
    for entries, reason in ((private, "python_private"), (nested_entries, "python_nested_scope")):
        print(f"[python] not on the site: {len(entries)}: {WRITTEN_REASONS[reason]}")

    ok = True
    for qname in sorted(set(public) - site_ids):
        kind, rel = public[qname]
        print(f"  - {qname} ({kind}, {rel}) (missing on site): NO WRITTEN REASON")
        ok = False
    pages = {page.parent.name for page in (site_dir / "python").glob("*/index.html")}
    for page in sorted(pages - {qname.replace(".", "_") for qname in modules.values()}):
        print(f"  - python/{page} (extra on site): NO WRITTEN REASON")
        ok = False
    return ok


def collect_ts_code_entries(root: Path):
    """Return (file_modules, exported_callables) matching check-docstrings.py."""
    cd = _load_check_docstrings(root)
    ts_files = list(cd.iter_ts_files(str(root)))
    modules = []
    callables = []
    shown = shown_files(root, "typescript")
    for rel in (name for name in ts_files if name in shown):
        mod = rel[len("frontend/src/"):]
        mod_no_ext = re.sub(r"\.(?:ts|tsx)$", "", mod)
        modules.append(mod_no_ext)
        source = (root / rel).read_text(encoding="utf-8", errors="replace")
        _, masked = cd.scan_comments_and_mask(source)
        local_decls = {}
        offset = 0
        depth = 0
        for mline in masked.splitlines(keepends=True):
            line_start = offset
            offset += len(mline)
            if depth == 0:
                if (m := cd.TS_DIRECT_FN_RE.match(mline)) or (m := cd.TS_DIRECT_CLASS_RE.match(mline)):
                    callables.append((mod_no_ext, m.group(1) or "default"))
                elif (m := cd.TS_DIRECT_VAR_RE.match(mline)):
                    if cd.is_callable_or_component_const(masked, line_start + m.end()):
                        callables.append((mod_no_ext, m.group(1)))
                elif (m := cd.TS_REEXPORT_DEFAULT_RE.match(mline)):
                    if m.group(1) in local_decls:
                        callables.append((mod_no_ext, m.group(1)))
                elif (m := cd.TS_REEXPORT_NAMED_RE.match(mline)):
                    for part in m.group(1).split(","):
                        orig = part.strip().split(" as ", 1)[0].strip()
                        if orig in local_decls:
                            callables.append((mod_no_ext, orig))
                elif (m := cd.TS_LOCAL_FN_RE.match(mline)) or (m := cd.TS_LOCAL_CLASS_RE.match(mline)) or (m := cd.TS_LOCAL_VAR_RE.match(mline)) and cd.is_callable_or_component_const(masked, line_start + m.end()):
                    local_decls[m.group(1)] = True
            depth += mline.count("{") - mline.count("}")
    return modules, callables


def check_typescript(root: Path, site_dir: Path) -> bool:
    """Print TypeScript code vs built site counts; each listed file is one page that holds its exported callables."""
    every_file = set(_load_check_docstrings(root).iter_ts_files(str(root)))
    print_left_out("typescript", every_file, shown_files(root, "typescript"))
    modules, callables = collect_ts_code_entries(root)
    ts_site = site_dir / "typescript"
    present = {p.parent.relative_to(ts_site).as_posix() for p in ts_site.rglob("index.html") if p != ts_site / "index.html"}

    print(f"[typescript] code_checked={len(modules) + len(callables)} (files={len(modules)}, exported_callables={len(callables)})")
    print(f"[typescript] site_pages={len(present)}")

    problems = [f"{item} (missing on site)" for item in sorted(set(modules) - present)]
    problems += [f"{item} (extra on site)" for item in sorted(present - set(modules))]
    for mod, name in callables:
        page = ts_site / mod / "index.html"
        if page.is_file() and f'id="{name.lower()}"' not in page.read_text(encoding="utf-8", errors="replace"):
            problems.append(f"{mod}: {name} (missing on its page)")
    for item in problems:
        print(f"  - {item}: NO WRITTEN REASON")
    return not problems


def check_scss(root: Path, site_dir: Path) -> bool:
    """Print SCSS code vs built site page counts and named differences."""
    cd = _load_check_docstrings(root)
    scss_files = list(cd.iter_scss_files(str(root)))
    shown = shown_files(root, "scss")
    print_left_out("scss", set(scss_files), shown)
    expected = {Path(f).relative_to("frontend/scss").with_suffix("").as_posix() for f in shown}
    scss_site = site_dir / "scss"
    if not scss_site.is_dir():
        print(f"[scss] ERROR: site directory does not exist: {scss_site}")
        return False

    present = {
        p.parent.relative_to(scss_site).as_posix()
        for p in scss_site.rglob("index.html")
        if p != scss_site / "index.html"
    }

    print(f"[scss] code_entries={len(expected)}")
    print(f"[scss] site_pages={len(present)}")

    missing = sorted(expected - present)
    extra = sorted(present - expected)
    if missing or extra:
        for item in missing:
            print(f"  - {item} (missing on site): NO WRITTEN REASON")
        for item in extra:
            print(f"  - {item} (extra on site): NO WRITTEN REASON")
        return False
    return True


def main() -> int:
    """CLI entrypoint."""
    ap = argparse.ArgumentParser(description="Verify doc counts between code and built site.")
    ap.add_argument("--root", default=".", help="Repository root directory")
    ap.add_argument("--site", default="site", help="Built site directory")
    ap.add_argument("--lang", choices=("python", "typescript", "scss", "all"), default="all", help="Language to check")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    site_dir = Path(args.site).resolve()
    ok = True
    if args.lang in ("python", "all"):
        ok = check_python(root, site_dir) and ok
    if args.lang in ("typescript", "all"):
        ok = check_typescript(root, site_dir) and ok
    if args.lang in ("scss", "all"):
        ok = check_scss(root, site_dir) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
