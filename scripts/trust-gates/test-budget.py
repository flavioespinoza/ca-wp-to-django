#!/usr/bin/env python3
"""test-budget.py -- Enforce per-module test count and runtime budgets (issue #48, D)."""
import argparse
import re
import subprocess
import sys
import time

DEFAULT_COUNT_MAX = 30
DEFAULT_SECONDS_MAX = 60.0


def parse_budget(spec_path):
    text = open(spec_path, "r", encoding="utf-8", errors="replace").read()
    m_cnt = re.search(r"test_count_max`?\s*[:|]\s*(\d+)", text)
    m_sec = re.search(r"runtime_seconds_max`?\s*[:|]\s*([0-9]+(?:\.[0-9]+)?)", text)
    if not m_cnt or not m_sec:
        sys.stderr.write(
            f"warning: {spec_path} does not declare both test_count_max and "
            f"runtime_seconds_max; using defaults ({DEFAULT_COUNT_MAX} tests, {DEFAULT_SECONDS_MAX}s)\n"
        )
    count_max = int(m_cnt.group(1)) if m_cnt else DEFAULT_COUNT_MAX
    seconds_max = float(m_sec.group(1)) if m_sec else DEFAULT_SECONDS_MAX
    return count_max, seconds_max


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check module test count and runtime against spec budget.")
    ap.add_argument("--spec", required=True, help="Path to module spec markdown")
    ap.add_argument("--count", type=int, required=True, help="Number of tests in module")
    ap.add_argument("--seconds", type=float, default=None, help="Measured runtime in seconds")
    ap.add_argument("--run", default=None, help="Optional command to run and time")
    args = ap.parse_args(argv)

    count_max, seconds_max = parse_budget(args.spec)
    elapsed = args.seconds
    if args.run is not None:
        t0 = time.monotonic()
        r = subprocess.run(args.run, shell=True)
        elapsed = time.monotonic() - t0
        if r.returncode != 0:
            sys.stderr.write(f"test command failed with exit {r.returncode}\n")
            return r.returncode
    if elapsed is None:
        sys.stderr.write("either --seconds or --run is required\n")
        return 2

    failures = []
    if args.count > count_max:
        failures.append(f"test_count_max exceeded: {args.count} > {count_max}")
    if elapsed > seconds_max:
        failures.append(f"runtime_seconds_max exceeded: {elapsed:.2f}s > {seconds_max:.2f}s")
    if failures:
        for msg in failures:
            sys.stderr.write(msg + "\n")
        return 1
    print(f"budget ok: {args.count}/{count_max} tests, {elapsed:.2f}s/{seconds_max:.2f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
