#!/usr/bin/env python3
"""Compare code comment/AST entry counts against built site entries per language.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--510-docs-from-comments.md#decisions
"""
import argparse
import ast
import importlib.util
import os
import re
import sys
from pathlib import Path

SCAN_DIRS = ("backend", "authservice", "shared")
SKIP_DIRS = {"__pycache__", ".venv", "venv", ".pytest_cache", ".mypy_cache", "node_modules", "dist"}

WRITTEN_REASONS = {
    "python_nested_scope": "Nested class/function defined inside a function body; Griffe documents module- and class-level members only.",
    "ts_non_callable_exports": "Exported TypeScript interface, type alias, or constant variable documented by TypeDoc (check-docstrings.py checks file headers and exported callables/components only).",
    "ts_root_readme": "TypeDoc root package index README.md.",
}


def _load_check_docstrings(root: Path):
    """Load scripts/trust-gates/check-docstrings.py as a module."""
    path = root / "scripts" / "trust-gates" / "check-docstrings.py"
    spec = importlib.util.spec_from_file_location("check_docstrings", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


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
    """Return (top_and_class_entries, nested_entries) across all Python files."""
    top_entries = []
    nested_entries = []
    for rel in iter_python_files(root):
        mod = ".".join(rel.parent.parts) if rel.name == "__init__.py" else ".".join(rel.with_suffix("").parts)
        top_entries.append(("module", mod, rel.as_posix()))
        tree = ast.parse((root / rel).read_text(encoding="utf-8", errors="replace"), filename=rel.as_posix())

        def walk(body, prefix: str, in_function: bool):
            for node in body:
                if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    qname = f"{prefix}.{node.name}" if prefix else node.name
                    kind = "class" if isinstance(node, ast.ClassDef) else "function"
                    if in_function:
                        nested_entries.append((kind, qname, rel.as_posix()))
                    else:
                        top_entries.append((kind, qname, rel.as_posix()))
                    walk(node.body, qname, in_function or isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)))

        walk(tree.body, mod, False)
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
    top_entries, nested_entries = collect_python_ast_entries(root)
    site_ids = collect_python_site_ids(site_dir)

    top_map = {qname: (kind, rel) for kind, qname, rel in top_entries}
    code_total = len(top_entries) + len(nested_entries)
    matched_count = len(set(top_map.keys()) & site_ids)

    print(f"[python] code_entries={code_total} (module_and_class_scope={len(top_entries)}, nested={len(nested_entries)})")
    print(f"[python] site_entries={matched_count} (total_site_ids={len(site_ids)})")

    unexplained = []
    if nested_entries:
        reason = WRITTEN_REASONS.get("python_nested_scope")
        print(f"[python] difference (in code, not on site): {len(nested_entries)}")
        for kind, qname, rel in nested_entries:
            if reason:
                print(f"  - {qname} ({kind}, {rel}): {reason}")
            else:
                print(f"  - {qname} ({kind}, {rel}): NO WRITTEN REASON")
                unexplained.append(qname)

    missing_on_site = sorted(set(top_map.keys()) - site_ids)
    if missing_on_site:
        print(f"[python] ERROR: {len(missing_on_site)} module/class-scope entries missing from site:")
        for qname in missing_on_site:
            kind, rel = top_map[qname]
            print(f"  - {qname} ({kind}, {rel}): NO WRITTEN REASON")
        return False

    return len(unexplained) == 0


def collect_ts_code_entries(root: Path):
    """Return (file_modules, exported_callables) matching check-docstrings.py."""
    cd = _load_check_docstrings(root)
    ts_files = list(cd.iter_ts_files(str(root)))
    modules = []
    callables = []
    for rel in ts_files:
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
                if (m := cd.TS_DIRECT_FN_RE.match(mline)):
                    callables.append((mod_no_ext, m.group(1) or "default"))
                elif (m := cd.TS_DIRECT_CLASS_RE.match(mline)):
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
                elif (m := cd.TS_LOCAL_FN_RE.match(mline)) or (m := cd.TS_LOCAL_CLASS_RE.match(mline)):
                    local_decls[m.group(1)] = True
                elif (m := cd.TS_LOCAL_VAR_RE.match(mline)):
                    if cd.is_callable_or_component_const(masked, line_start + m.end()):
                        local_decls[m.group(1)] = True
            depth += mline.count("{") - mline.count("}")
    return modules, callables


def check_typescript(root: Path, ts_dir: Path) -> bool:
    """Print TypeScript code vs TypeDoc Markdown/site counts and named differences."""
    modules, callables = collect_ts_code_entries(root)
    if not ts_dir.is_dir():
        print(f"[typescript] ERROR: output directory does not exist: {ts_dir}")
        return False

    md_files = sorted(p.relative_to(ts_dir).as_posix() for p in ts_dir.rglob("*.md"))
    expected_files = {f"{m}/README.md" for m in modules} | {f"{m}/functions/{name}.md" for m, name in callables}
    present_set = set(md_files)

    print(f"[typescript] code_checked={len(modules) + len(callables)} (files={len(modules)}, exported_callables={len(callables)})")
    print(f"[typescript] site_pages={len(md_files)} (matched_checked={len(expected_files & present_set)})")

    missing = sorted(expected_files - present_set)
    if missing:
        print(f"[typescript] ERROR: {len(missing)} checked entries missing from TypeDoc output:")
        for item in missing:
            print(f"  - {item}: NO WRITTEN REASON")
        return False

    extras = sorted(present_set - expected_files)
    if extras:
        print(f"[typescript] difference (on site, beyond check-docstrings.py): {len(extras)}")
        for item in extras:
            if item == "README.md":
                reason = WRITTEN_REASONS.get("ts_root_readme")
            elif "/interfaces/" in item or "/type-aliases/" in item or "/variables/" in item:
                reason = WRITTEN_REASONS.get("ts_non_callable_exports")
            else:
                reason = None
            if reason:
                print(f"  - {item}: {reason}")
            else:
                print(f"  - {item}: NO WRITTEN REASON")
                return False

    return True


def check_scss(root: Path, scss_dir: Path) -> bool:
    """Print SCSS code vs generated page counts and named differences."""
    cd = _load_check_docstrings(root)
    scss_files = list(cd.iter_scss_files(str(root)))
    expected = {Path(f).relative_to("frontend/scss").with_suffix(".md").as_posix() for f in scss_files}
    if not scss_dir.is_dir():
        print(f"[scss] ERROR: output directory does not exist: {scss_dir}")
        return False

    present = {
        p.relative_to(scss_dir).as_posix()
        for p in scss_dir.rglob("*.md")
        if p.relative_to(scss_dir).as_posix() != "index.md"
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
    ap.add_argument("--ts-dir", default=".docs-build/typescript", help="Generated TypeDoc Markdown directory")
    ap.add_argument("--scss-dir", default=".docs-build/scss", help="Generated SCSS Markdown directory")
    ap.add_argument("--lang", choices=("python", "typescript", "scss", "all"), default="all", help="Language to check")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    site_dir = Path(args.site).resolve()
    ts_dir = Path(args.ts_dir).resolve()
    scss_dir = Path(args.scss_dir).resolve()
    ok = True
    if args.lang in ("python", "all"):
        ok = check_python(root, site_dir) and ok
    if args.lang in ("typescript", "all"):
        ok = check_typescript(root, ts_dir) and ok
    if args.lang in ("scss", "all"):
        ok = check_scss(root, scss_dir) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
