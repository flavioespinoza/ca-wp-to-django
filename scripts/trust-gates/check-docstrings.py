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
SCSS_SCAN_DIRS = ("frontend/scss",)
TS_SCAN_DIRS = ("frontend/src",)
SKIP_DIRS = {"__pycache__", ".venv", "venv", ".pytest_cache", ".mypy_cache", "node_modules", "dist"}
SEE_RE = re.compile(r"^\s*See:\s*(\S+)")
HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+(.*?)\s*#*\s*$")
HTML_ANCHOR_RE = re.compile(r'<a\s+(?:id|name)=["\']([^"\']+)["\']', re.I)
REACT_FC_RE = re.compile(
    r"\b(?:React\.)?(?:FC|FunctionComponent|VFC|ForwardRefExoticComponent|MemoExoticComponent|NamedExoticComponent)\b"
)
TS_DIRECT_FN_RE = re.compile(r"^[ \t]*export(?:\s+default)?(?:\s+async)?\s+function(?:\s*\*)?(?:\s+([A-Za-z_$][\w$]*))?\b")
TS_DIRECT_CLASS_RE = re.compile(r"^[ \t]*export(?:\s+default)?(?:\s+abstract)?\s+class(?:\s+([A-Za-z_$][\w$]*))?\b")
TS_DIRECT_VAR_RE = re.compile(r"^[ \t]*export\s+(?:const|let|var)\s+([A-Za-z_$][\w$]*)\b")
TS_LOCAL_FN_RE = re.compile(r"^[ \t]*(?:async\s+)?function(?:\s*\*)?\s+([A-Za-z_$][\w$]*)\b")
TS_LOCAL_CLASS_RE = re.compile(r"^[ \t]*(?:abstract\s+)?class\s+([A-Za-z_$][\w$]*)\b")
TS_LOCAL_VAR_RE = re.compile(r"^[ \t]*(?:const|let|var)\s+([A-Za-z_$][\w$]*)\b")
TS_REEXPORT_DEFAULT_RE = re.compile(r"^[ \t]*export\s+default\s+([A-Za-z_$][\w$]*)\s*(?:;|$)")
TS_REEXPORT_NAMED_RE = re.compile(r"^[ \t]*export\s*\{([^}]*)\}(?!\s*from\b)")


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


def iter_files(root, scan_dirs, suffixes):
    """Yield sorted relative file paths matching suffixes under scan_dirs.

    See: https://github.com/flavioespinoza/ca-wp-to-django/issues/58
    """
    for top in scan_dirs:
        base = os.path.join(root, top)
        if not os.path.isdir(base):
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
            for name in sorted(filenames):
                if name.endswith(suffixes):
                    full = os.path.join(dirpath, name)
                    yield os.path.relpath(full, root).replace(os.sep, "/")


def iter_python_files(root):
    """Yield relative paths of Python files under backend/, authservice/, and shared/.

    See: https://github.com/flavioespinoza/ca-wp-to-django/issues/52
    """
    yield from iter_files(root, SCAN_DIRS, (".py",))


def iter_scss_files(root):
    """Yield relative paths of SCSS partials and entrypoints under frontend/scss/.

    See: https://github.com/flavioespinoza/ca-wp-to-django/issues/58
    """
    yield from iter_files(root, SCSS_SCAN_DIRS, (".scss",))


def iter_ts_files(root):
    """Yield relative paths of TypeScript files under frontend/src/.

    See: https://github.com/flavioespinoza/ca-wp-to-django/issues/58
    """
    yield from iter_files(root, TS_SCAN_DIRS, (".ts", ".tsx"))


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


def scan_comments_and_mask(source):
    """Scan comments and replace comment and string interiors with spaces.

    See: https://github.com/flavioespinoza/ca-wp-to-django/issues/58
    """
    comments = []
    out = []
    n = len(source)
    i = 0
    line = 1
    while i < n:
        ch = source[i]
        nxt = source[i + 1] if i + 1 < n else ""
        if ch == "/" and nxt == "/":
            start = i
            start_line = line
            i += 2
            while i < n and source[i] != "\n":
                i += 1
            raw = source[start:i]
            comments.append({
                "start": start, "end": i, "start_line": start_line, "end_line": line,
                "is_block": False, "is_jsdoc": False, "raw": raw,
            })
            out.extend(" " * (i - start))
            continue
        if ch == "/" and nxt == "*":
            start = i
            start_line = line
            i += 2
            while i < n and not (source[i] == "*" and i + 1 < n and source[i + 1] == "/"):
                if source[i] == "\n":
                    line += 1
                i += 1
            if i < n:
                i += 2
            raw = source[start:i]
            is_jsdoc = raw.startswith("/**") and not raw.startswith("/***")
            comments.append({
                "start": start, "end": i, "start_line": start_line, "end_line": line,
                "is_block": True, "is_jsdoc": is_jsdoc, "raw": raw,
            })
            out.extend("\n" if c == "\n" else " " for c in raw)
            continue
        if ch in ("'", '"', "`"):
            quote = ch
            out.append(ch)
            i += 1
            while i < n:
                c = source[i]
                if c == "\\":
                    out.append(" ")
                    if i + 1 < n:
                        out.append("\n" if source[i + 1] == "\n" else " ")
                        if source[i + 1] == "\n":
                            line += 1
                        i += 2
                    else:
                        i += 1
                    continue
                if c == quote:
                    out.append(c)
                    i += 1
                    break
                out.append("\n" if c == "\n" else " ")
                if c == "\n":
                    line += 1
                i += 1
            continue
        out.append(ch)
        if ch == "\n":
            line += 1
        i += 1
    return comments, "".join(out)


def clean_comment_lines(raw, is_block):
    """Strip comment delimiters and leading asterisks or slashes into plain lines.

    See: https://github.com/flavioespinoza/ca-wp-to-django/issues/58
    """
    if is_block:
        inner = raw[2:-2] if raw.endswith("*/") else raw[2:]
        lines = []
        for ln in inner.splitlines():
            s = ln.lstrip()
            if s.startswith("*"):
                s = s[1:]
                if s.startswith(" "):
                    s = s[1:]
            lines.append(s)
        return lines
    s = raw[2:]
    if s.startswith("/"):
        s = s[1:]
    if s.startswith(" "):
        s = s[1:]
    return [s]


def extract_leading_doc(source, comments):
    """Return (start, end, lines) for the opening doc comment at file start, or None.

    See: https://github.com/flavioespinoza/ca-wp-to-django/issues/58
    """
    pos = 1 if source.startswith("\ufeff") else 0
    while pos < len(source) and source[pos].isspace():
        pos += 1
    for idx, c in enumerate(comments):
        if c["start"] != pos:
            continue
        if c["is_block"]:
            return c["start"], c["end"], clean_comment_lines(c["raw"], True)
        lines = clean_comment_lines(c["raw"], False)
        end = c["end"]
        for nxt in comments[idx + 1:]:
            if nxt["is_block"]:
                break
            between = source[end:nxt["start"]]
            if between.count("\n") != 1 or not between.replace("\r", "").replace("\n", "").strip() == "":
                break
            lines.extend(clean_comment_lines(nxt["raw"], False))
            end = nxt["end"]
        return c["start"], end, lines
    return None


def check_see_lines(lines, root, cache, missing_label):
    """Validate that comment lines carry a See: URL pointing to an existing anchor.

    See: https://github.com/flavioespinoza/ca-wp-to-django/issues/58
    """
    urls = [m.group(1) for ln in lines if (m := SEE_RE.match(ln))]
    if not urls:
        return missing_label
    return validate_see_urls(urls, root, cache)


def check_scss_file(root, relpath, cache):
    """Verify an SCSS file opens with a doc comment holding a valid See: link.

    See: https://github.com/flavioespinoza/ca-wp-to-django/issues/58
    """
    full = os.path.join(root, relpath)
    source = open(full, "r", encoding="utf-8", errors="replace").read()
    comments, _ = scan_comments_and_mask(source)
    lead = extract_leading_doc(source, comments)
    if lead is None:
        return [f"{relpath}:1: <file>: missing opening doc comment"]
    reason = check_see_lines(lead[2], root, cache, "doc comment missing See: line")
    if reason:
        return [f"{relpath}:1: <file>: {reason}"]
    return []


def is_callable_or_component_const(masked, after_name_pos):
    """Return True when a const/let/var declaration defines a function or React component.

    See: https://github.com/flavioespinoza/ca-wp-to-django/issues/58
    """
    depth_brace = 0
    depth_paren = 0
    depth_bracket = 0
    eq_pos = -1
    end_pos = len(masked)
    i = after_name_pos
    while i < len(masked):
        ch = masked[i]
        if ch == "(":
            depth_paren += 1
        elif ch == ")" and depth_paren > 0:
            depth_paren -= 1
        elif ch == "[":
            depth_bracket += 1
        elif ch == "]" and depth_bracket > 0:
            depth_bracket -= 1
        elif ch == "{":
            depth_brace += 1
        elif ch == "}" and depth_brace > 0:
            depth_brace -= 1
        elif depth_brace == 0 and depth_paren == 0 and depth_bracket == 0:
            if ch == "=" and (i + 1 >= len(masked) or masked[i + 1] != ">") and eq_pos == -1:
                eq_pos = i
            elif ch == ";" or (ch == "\n" and eq_pos != -1):
                # End simple single-line declarations on newline after '=' if balanced
                tail = masked[eq_pos + 1:i].strip() if eq_pos != -1 else ""
                if ch == ";" or (tail and not tail.endswith(("=", "=>", "(", ","))):
                    end_pos = i
                    break
        i += 1
    if eq_pos == -1:
        return False
    ann = masked[after_name_pos:eq_pos]
    if REACT_FC_RE.search(ann):
        return True
    rhs = masked[eq_pos + 1:end_pos].lstrip()
    if re.match(r"^(?:async\s+)?(?:function\b|(?:React\.)?(?:memo|forwardRef)\s*(?:<[^>]*>)?\s*\(|[A-Za-z_$][\w$]*\s*=>)", rhs):
        return True
    if rhs.startswith("(") or re.match(r"^<[^>]+>\s*\(", rhs):
        return "=>" in rhs.split("{", 1)[0]
    return False


def check_ts_file(root, relpath, cache):
    """Verify a TS/TSX file opening doc comment and JSDoc with See: on exported functions, classes, and components.

    See: https://github.com/flavioespinoza/ca-wp-to-django/issues/58
    """
    full = os.path.join(root, relpath)
    source = open(full, "r", encoding="utf-8", errors="replace").read()
    comments, masked = scan_comments_and_mask(source)
    errors = []

    lead = extract_leading_doc(source, comments)
    file_span = None
    if lead is None:
        errors.append(f"{relpath}:1: <file>: missing opening doc comment")
    else:
        file_span = (lead[0], lead[1])
        reason = check_see_lines(lead[2], root, cache, "doc comment missing See: line")
        if reason:
            errors.append(f"{relpath}:1: <file>: {reason}")

    def preceding_jsdoc(decl_start):
        """Return the JSDoc dict directly before decl_start, or None.

        See: https://github.com/flavioespinoza/ca-wp-to-django/issues/58
        """
        best = None
        for c in comments:
            if c["end"] > decl_start:
                break
            if c["is_jsdoc"] and (c["start"], c["end"]) != file_span:
                best = c
        if best is None or source[best["end"]:decl_start].strip() != "":
            return None
        return best

    def validate_symbol(lineno, name, comment_obj):
        """Check one exported TypeScript declaration's JSDoc and See: URL.

        See: https://github.com/flavioespinoza/ca-wp-to-django/issues/58
        """
        if comment_obj is None:
            errors.append(f"{relpath}:{lineno}: {name}: missing JSDoc comment")
            return
        lines = clean_comment_lines(comment_obj["raw"], True)
        reason = check_see_lines(lines, root, cache, "JSDoc missing See: line")
        if reason:
            errors.append(f"{relpath}:{lineno}: {name}: {reason}")

    local_decls = {}
    offset = 0
    depth = 0
    for lineno, mline in enumerate(masked.splitlines(keepends=True), 1):
        line_start = offset
        offset += len(mline)
        if depth == 0:
            stripped = mline.lstrip()
            decl_offset = line_start + (len(mline) - len(stripped))
            if (m := TS_DIRECT_FN_RE.match(mline)):
                validate_symbol(lineno, m.group(1) or "default", preceding_jsdoc(decl_offset))
            elif (m := TS_DIRECT_CLASS_RE.match(mline)):
                validate_symbol(lineno, m.group(1) or "default", preceding_jsdoc(decl_offset))
            elif (m := TS_DIRECT_VAR_RE.match(mline)):
                if is_callable_or_component_const(masked, line_start + m.end()):
                    validate_symbol(lineno, m.group(1), preceding_jsdoc(decl_offset))
            elif (m := TS_REEXPORT_DEFAULT_RE.match(mline)):
                name = m.group(1)
                if name in local_decls:
                    loc_line, loc_off = local_decls[name]
                    validate_symbol(loc_line, name, preceding_jsdoc(loc_off) or preceding_jsdoc(decl_offset))
            elif (m := TS_REEXPORT_NAMED_RE.match(mline)):
                for part in m.group(1).split(","):
                    orig = part.strip().split(" as ", 1)[0].strip()
                    if orig in local_decls:
                        loc_line, loc_off = local_decls[orig]
                        validate_symbol(loc_line, orig, preceding_jsdoc(loc_off) or preceding_jsdoc(decl_offset))
            elif (m := TS_LOCAL_FN_RE.match(mline)):
                local_decls[m.group(1)] = (lineno, decl_offset)
            elif (m := TS_LOCAL_CLASS_RE.match(mline)):
                local_decls[m.group(1)] = (lineno, decl_offset)
            elif (m := TS_LOCAL_VAR_RE.match(mline)):
                if is_callable_or_component_const(masked, line_start + m.end()):
                    local_decls[m.group(1)] = (lineno, decl_offset)
        depth += mline.count("{") - mline.count("}")
    return errors


def main(argv=None):
    """Run the doc-comment gate across Python, SCSS, and TypeScript source trees.

    See: https://github.com/flavioespinoza/ca-wp-to-django/issues/52
    """
    ap = argparse.ArgumentParser(description="Check Python docstrings and SCSS/TS doc comments with See: links.")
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
    for relpath in iter_scss_files(root):
        checked += 1
        all_errors.extend(check_scss_file(root, relpath, cache))
    for relpath in iter_ts_files(root):
        checked += 1
        all_errors.extend(check_ts_file(root, relpath, cache))
    if all_errors:
        for err in all_errors:
            sys.stderr.write(err + "\n")
        return 1
    print(f"docstrings ok: {checked} files checked")
    return 0


if __name__ == "__main__":
    sys.exit(main())
