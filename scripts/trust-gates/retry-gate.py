#!/usr/bin/env python3
"""retry-gate.py -- One automatic retry on gate failure, then escalate to lead (issue #48, B)."""
import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
MAX_RETRIES = 1


def state_dir():
    return os.environ.get("TRUST_GATE_STATE_DIR") or os.path.join(ROOT, "_records", "trust-gates")


def load_state(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)


def append_log(log_path, record):
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run a gate with at most one automatic retry before escalating.")
    ap.add_argument("--key", required=True, help="State key, e.g. repo:issue:gate")
    ap.add_argument("cmd", nargs=argparse.REMAINDER, help="Command to run (after --)")
    args = ap.parse_args(argv)

    cmd = list(args.cmd)
    if cmd and cmd[0] == "--":
        cmd = cmd[1:]
    if not cmd:
        sys.stderr.write("missing command after --\n")
        return 1

    sdir = state_dir()
    spath = os.path.join(sdir, "state.json")
    lpath = os.path.join(sdir, "retries.jsonl")
    state = load_state(spath)

    r = subprocess.run(cmd, capture_output=True, text=True)
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    if r.returncode == 0:
        if r.stdout:
            sys.stdout.write(r.stdout)
        if args.key in state:
            state.pop(args.key, None)
            save_state(spath, state)
        append_log(lpath, {"ts": ts, "key": args.key, "outcome": "pass", "returncode": 0})
        return 0

    prior = int(state.get(args.key, 0))
    tail = (r.stdout + r.stderr).splitlines()[-20:]
    if prior < MAX_RETRIES:
        state[args.key] = prior + 1
        save_state(spath, state)
        append_log(lpath, {"ts": ts, "key": args.key, "outcome": "retry", "attempt": prior + 1, "returncode": r.returncode})
        sys.stderr.write(f"retry permitted for {args.key} (attempt {prior + 1} of {MAX_RETRIES})\n")
        for line in tail:
            sys.stderr.write(line + "\n")
        return 3

    append_log(lpath, {"ts": ts, "key": args.key, "outcome": "escalate", "attempt": prior + 1, "returncode": r.returncode})
    sys.stderr.write(f"ESCALATE TO LEAD: {args.key} failed after {MAX_RETRIES} retry\n")
    for line in tail:
        sys.stderr.write(line + "\n")
    return 1


if __name__ == "__main__":
    sys.exit(main())
