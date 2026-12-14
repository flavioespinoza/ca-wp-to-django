#!/usr/bin/env python3
"""blind-review-guard.py -- Allowlist PreToolUse hook for blind-reviewer sessions (issue #48, A)."""
import json
import os
import re
import sys

ALLOWED_PATH = re.compile(
    r"^(?:.*/)?(?:docs/specs/|docs/logs/|_specs/|backend/|frontend/|authservice/|shared/|scripts/|src/|tests/|DIFF\.patch$)"
)
ALLOWED_BASH = re.compile(r"^\s*git\s+(?:-C\s+\S+\s+)?(?:diff|status|log)\b[^;&|`$<>]*$")
DENIED_SEGMENTS = ("docs/evidence/", "_records/", ".jsonl")


def deny(reason):
    out = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }
    print(json.dumps(out))
    sys.exit(0)


def path_allowed(raw_path):
    if not raw_path:
        return False
    norm = os.path.normpath(raw_path).replace("\\", "/")
    if ".." in norm.split("/"):
        return False
    if any(seg in norm for seg in ("docs/evidence/", "_records/", ".jsonl")):
        return False
    return bool(ALLOWED_PATH.match(norm))


def main():
    if os.environ.get("TRUST_GATE_ROLE") != "blind-reviewer":
        sys.exit(0)
    try:
        payload = json.load(sys.stdin)
    except Exception:
        deny("blind-review-guard: failed closed on unreadable hook payload")

    tool = payload.get("tool_name") or ""
    inp = payload.get("tool_input") or {}

    if tool in ("Read", "Grep", "Glob"):
        target = inp.get("file_path") or inp.get("path") or ""
        if not path_allowed(target):
            deny(f"blind-review-guard: path outside allowlist ({target!r})")
        sys.exit(0)

    if tool == "Bash":
        cmd = inp.get("command") or ""
        if (
            not ALLOWED_BASH.match(cmd)
            or any(seg in cmd for seg in DENIED_SEGMENTS)
            or re.search(r"(?:^|\s)(?:-p|--patch)\b", cmd)
            or re.search(r"\S+:\S+", cmd)
        ):
            deny("blind-review-guard: only read-only git diff/status/log (without -p/--patch, rev:path, or denied paths) are allowed")
        sys.exit(0)

    deny(f"blind-review-guard: tool {tool!r} is not in the blind-reviewer allowlist")


if __name__ == "__main__":
    main()
