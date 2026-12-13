#!/usr/bin/env python3
"""Verify that every Python module, class, and function carries a docstring with a valid See: link.

See: https://github.com/flavioespinoza/ca-wp-to-django/issues/52
"""
import argparse
import ast
import os
import re
import sys

REPO_BLOB_PREFIX = "https://github.com/flavioespinoza/ca-wp-to-django/blob/main/"
SCAN_DIRS = ("backend", "authservice", "shared")
SKIP_DIRS = {"__pycache__", ".venv", "venv", ".pytest_cache", ".mypy_cache", "node_modules"}
SEE_RE = re.compile(r"^\s*See:\s*(\S+)")
HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+(.*?)\s*#*\s*$")
HTML_ANCHOR_RE = re.compile(r'<a\s+(?:id|name)=["\']([^"\']+)["\']', re.I)


def github_anchor(heading_text):
    """Convert a Markdown heading into its GitHub anchor slug.

    See: https://github.com/flavioespinoza/ca-wp-to-django/issues/52
    """
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", heading_text)
    text = text.replace("`", "").strip().lower()
    out = []
    for ch in text:
        if ch.isalnum() or ch in ("_", "-", " "):
            out.append("-" if ch == " " else ch)
    return "".join(out)


def file_anchors(path, cache):
    """Return the set of Markdown heading anchors in a repository file, with caching.

    See: https://github.com/flavioespinoza/ca-wp-to-django/issues/52
    """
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


def iter_python_files(root):
    """Yield relative paths of Python files under backend/, authservice/, and shared/.

    See: https://github.com/flavioespinoza/ca-wp-to-django/issues/52
    """
    for top in SCAN_DIRS:
        base = os.path.join(root, top)
        if not os.path.isdir(base):
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
            for name in sorted(filenames):
                if name.endswith(".py"):
                    full = os.path.join(dirpath, name)
                    yield os.path.relpath(full, root).replace(os.sep, "/")


def iter_ast_targets(tree):
    """Yield (lineno, symbol_name, node) for the module and every class, function, and method.

    See: https://github.com/flavioespinoza/ca-wp-to-django/issues/52
    """
    yield 1, "<module>", tree

    def walk(body, prefix):
        """Walk AST statements recursively to collect classes, functions, and methods.

        See: https://github.com/flavioespinoza/ca-wp-to-django/issues/52
        """
        for node in body:
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                qname = f"{prefix}.{node.name}" if prefix else node.name
                yield node.lineno, qname, node
                yield from walk(node.body, qname)

    yield from walk(tree.body, "")


def validate_see_urls(urls, root, cache):
    """Check whether at least one See: URL targets this repository with an existing anchor.

    See: https://github.com/flavioespinoza/ca-wp-to-django/issues/52
    """
    last_reason = "missing See: URL"
    for url in urls:
        if not url.startswith(REPO_BLOB_PREFIX):
            last_reason = f"See: URL outside repository ({url})"
            continue
        rest = url[len(REPO_BLOB_PREFIX):]
        if "#" not in rest:
            last_reason = f"See: URL missing #anchor ({url})"
            continue
        rel_target, anchor = rest.split("#", 1)
        if not rel_target or not anchor:
            last_reason = f"See: URL has empty target or anchor ({url})"
            continue
        target_path = os.path.join(root, rel_target)
        if not os.path.isfile(target_path):
            last_reason = f"See: target file does not exist ({rel_target})"
            continue
        if anchor not in file_anchors(target_path, cache):
            last_reason = f"See: anchor #{anchor} not found in {rel_target}"
            continue
        return None
    return last_reason


def check_file(root, relpath, cache):
    """Parse one Python file with ast and return a list of docstring/link violation strings.

    See: https://github.com/flavioespinoza/ca-wp-to-django/issues/52
    """
    full = os.path.join(root, relpath)
    source = open(full, "r", encoding="utf-8", errors="replace").read()
    try:
        tree = ast.parse(source, filename=relpath)
    except SyntaxError as exc:
        return [f"{relpath}:{exc.lineno or 1}: <module>: syntax error ({exc.msg})"]

    errors = []
    for lineno, name, node in iter_ast_targets(tree):
        doc = ast.get_docstring(node)
        if not doc or not doc.strip():
            errors.append(f"{relpath}:{lineno}: {name}: missing docstring")
            continue
        urls = [m.group(1) for line in doc.splitlines() if (m := SEE_RE.match(line))]
        if not urls:
            errors.append(f"{relpath}:{lineno}: {name}: docstring missing See: line")
            continue
        reason = validate_see_urls(urls, root, cache)
        if reason:
            errors.append(f"{relpath}:{lineno}: {name}: {reason}")
    return errors


def main(argv=None):
    """Run the docstring gate across backend/, authservice/, and shared/.

    See: https://github.com/flavioespinoza/ca-wp-to-django/issues/52
    """
    ap = argparse.ArgumentParser(description="Check PEP 257 docstrings and See: links.")
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                    help="Repository root directory")
    args = ap.parse_args(argv)
    root = os.path.abspath(args.root)
    cache = {}
    all_errors = []
    checked = 0
    for relpath in iter_python_files(root):
        checked += 1
        all_errors.extend(check_file(root, relpath, cache))
    if all_errors:
        for err in all_errors:
            sys.stderr.write(err + "\n")
        return 1
    print(f"docstrings ok: {checked} files checked")
    return 0


if __name__ == "__main__":
    sys.exit(main())
