#!/usr/bin/env python3
"""mutation-gate.py -- Run mutmut==3.10.0 over a module and record survivors (issue #90).

Supports two execution modes:
1. Local command mode (`--test-cmd`): mutates target files in place (restored in
   `finally`) and runs the given test command for each mutant.
2. Throwaway Docker Compose mode (`--docker-tests`): copies `--mount-src` into an
   isolated work directory, starts a throwaway `web` + `web-db` compose project on
   an ephemeral localhost port, reloads `gunicorn` via `SIGHUP` for each mutant,
   runs `--docker-tests`, and tears down the throwaway stack in `finally`.

See: https://github.com/flavioespinoza/ca-wp-to-django/issues/90
"""

from __future__ import annotations

import argparse
import concurrent.futures
import difflib
import http.client
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from mutmut.mutation.file_mutation import create_mutations, deep_replace


@dataclass
class MutantSpec:
    """One generated mutant for a target file."""

    rel_path: str
    abs_path: Path
    index: int
    line: int
    summary: str
    mutated_code: str


@dataclass
class MutantOutcome:
    """Result of running tests against one mutant."""

    spec: MutantSpec
    killed: bool
    timed_out: bool = False


def _free_port() -> int:
    """Return an unused localhost TCP port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _diff_summary(rel_path: str, original: str, mutated: str) -> tuple[int, str]:
    """Return (first_changed_line, one_line_diff_summary) between original and mutated code."""
    orig_lines = original.splitlines()
    mut_lines = mutated.splitlines()
    diff = list(difflib.unified_diff(orig_lines, mut_lines, n=0, lineterm=""))
    line_num = 1
    removed = []
    added = []
    for entry in diff:
        if entry.startswith("@@"):
            m = re.search(r"-(\d+)", entry)
            if m:
                line_num = int(m.group(1))
        elif entry.startswith("-") and not entry.startswith("---"):
            removed.append(entry[1:].strip())
        elif entry.startswith("+") and not entry.startswith("+++"):
            added.append(entry[1:].strip())
    old_txt = " / ".join(removed) if removed else "<empty>"
    new_txt = " / ".join(added) if added else "<empty>"
    summary = f"`{rel_path}:{line_num}` (`{old_txt}` -> `{new_txt}`)"
    return line_num, summary


def _generate_mutants(targets: list[Path], base_dir: Path, work_dir: Path) -> dict[Path, tuple[str, list[MutantSpec]]]:
    """Generate mutmut==3.10.0 mutants for each target file."""
    work_dir.mkdir(parents=True, exist_ok=True)
    (work_dir / "setup.cfg").write_text("[mutmut]\nsource_paths=.\n", encoding="utf-8")
    prev_cwd = Path.cwd()
    os.chdir(work_dir)
    results: dict[Path, tuple[str, list[MutantSpec]]] = {}
    try:
        for target in targets:
            resolved = target.resolve()
            code = resolved.read_text(encoding="utf-8")
            try:
                rel = str(resolved.relative_to(base_dir.resolve()))
            except ValueError:
                rel = resolved.name
            module, mutations, _, _ = create_mutations(rel, code)
            specs: list[MutantSpec] = []
            for idx, mut in enumerate(mutations, start=1):
                new_mod = deep_replace(module, mut.original_node, mut.mutated_node)
                mutated_code = new_mod.code
                line_num, summary = _diff_summary(rel, code, mutated_code)
                specs.append(
                    MutantSpec(
                        rel_path=rel,
                        abs_path=resolved,
                        index=idx,
                        line=line_num,
                        summary=summary,
                        mutated_code=mutated_code,
                    )
                )
            results[resolved] = (code, specs)
    finally:
        os.chdir(prev_cwd)
    return results


def _run_local_mode(
    generated: dict[Path, tuple[str, list[MutantSpec]]],
    test_cmd: str,
    timeout: int,
) -> list[MutantOutcome]:
    """Run `--test-cmd` locally for each mutant, restoring every target file afterward."""
    outcomes: list[MutantOutcome] = []
    for target, (original_code, specs) in generated.items():
        try:
            for spec in specs:
                target.write_text(spec.mutated_code, encoding="utf-8")
                timed_out = False
                try:
                    proc = subprocess.run(
                        test_cmd,
                        shell=True,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=timeout,
                    )
                    killed = proc.returncode != 0
                except subprocess.TimeoutExpired:
                    killed = True
                    timed_out = True
                outcomes.append(MutantOutcome(spec=spec, killed=killed, timed_out=timed_out))
        finally:
            target.write_text(original_code, encoding="utf-8")
    return outcomes


def _wait_http_ready(port: int, timeout_s: float = 30.0, allow_500: bool = False) -> None:
    """Wait until the throwaway web container answers over HTTP."""
    deadline = time.monotonic() + timeout_s
    last_err = ""
    while time.monotonic() < deadline:
        try:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=2.0)
            conn.request("GET", "/api/brands/")
            resp = conn.getresponse()
            resp.read()
            conn.close()
            if allow_500 or resp.status < 500:
                return
            last_err = f"status {resp.status}"
        except OSError as exc:
            last_err = str(exc)
        time.sleep(0.25)
    raise RuntimeError(f"throwaway web on 127.0.0.1:{port} did not become ready: {last_err}")


def _compose_cmd(project: str, repo_root: Path, override_file: Path, *args: str) -> list[str]:
    """Build a `docker compose` command targeting the throwaway project."""
    return [
        "docker",
        "compose",
        "-p",
        project,
        "-f",
        str(repo_root / "docker-compose.yml"),
        "-f",
        str(override_file),
        *args,
    ]


def _write_override_compose(override_file: Path, port: int, mount_src: Path, mount_dst: str) -> None:
    """Write a throwaway compose override that isolates ports, mounts, and services."""
    content = (
        "services:\n"
        "  web:\n"
        "    ports: !override\n"
        f"      - \"127.0.0.1:{port}:8000\"\n"
        "    volumes:\n"
        f"      - {mount_src}:{mount_dst}\n"
        "  db:\n"
        "    profiles: [\"mutgate-skip\"]\n"
        "  wordpress:\n"
        "    profiles: [\"mutgate-skip\"]\n"
        "  phpmyadmin:\n"
        "    profiles: [\"mutgate-skip\"]\n"
    )
    override_file.write_text(content, encoding="utf-8")


def _reload_web(project: str, repo_root: Path, override_file: Path, port: int) -> None:
    """Reload gunicorn in the throwaway web container and wait until HTTP is ready."""
    subprocess.run(
        _compose_cmd(
            project,
            repo_root,
            override_file,
            "exec",
            "-T",
            "web",
            "python",
            "-c",
            "import os, signal; os.kill(1, signal.SIGHUP)",
        ),
        cwd=repo_root,
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=15,
    )
    time.sleep(0.3)
    _wait_http_ready(port, timeout_s=10.0, allow_500=True)


def _run_docker_pytest(project: str, port: int, repo_root: Path, docker_tests: str, timeout: int) -> tuple[bool, bool]:
    """Run acceptance tests against the throwaway compose project. Returns (killed, timed_out)."""
    env = os.environ.copy()
    env["COMPOSE_PROJECT_NAME"] = project
    env["BASE_URL"] = f"http://127.0.0.1:{port}"
    pytest_bin = Path(sys.executable).parent / "pytest"
    if not pytest_bin.exists():
        pytest_bin = repo_root / "backend" / ".venv" / "bin" / "pytest"
    cmd = [str(pytest_bin), "-x", "--tb=no", "-q", docker_tests]
    try:
        proc = subprocess.run(
            cmd,
            cwd=repo_root,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=timeout,
        )
        return proc.returncode != 0, False
    except subprocess.TimeoutExpired:
        return True, True


def _run_docker_worker(
    worker_id: int,
    specs: list[MutantSpec],
    originals: dict[Path, str],
    repo_root: Path,
    mount_src: Path,
    mount_dst: str,
    docker_tests: str,
    work_dir: Path,
    timeout: int,
    prove_only: bool = False,
) -> list[MutantOutcome]:
    """Start one throwaway compose stack, run its assigned mutants, and tear down."""
    run_tag = f"mutgate-{os.getpid()}-w{worker_id}"
    worker_dir = work_dir / f"worker-{worker_id}"
    worker_dir.mkdir(parents=True, exist_ok=True)
    mounted_copy = worker_dir / "mounted_src"
    if mounted_copy.exists():
        shutil.rmtree(mounted_copy)
    shutil.copytree(mount_src, mounted_copy)

    port = _free_port()
    override_file = worker_dir / "docker-compose.mutgate.yml"
    _write_override_compose(override_file, port, mounted_copy, mount_dst)

    outcomes: list[MutantOutcome] = []
    try:
        subprocess.run(
            _compose_cmd(run_tag, repo_root, override_file, "up", "-d", "--wait", "web"),
            cwd=repo_root,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            timeout=120,
        )
        _wait_http_ready(port, timeout_s=45.0)

        # Map each original target path to its corresponding path inside mounted_copy.
        mount_root = mount_src.resolve()
        for spec in specs:
            rel_to_mount = spec.abs_path.relative_to(mount_root)
            target_in_mount = mounted_copy / rel_to_mount
            target_in_mount.write_text(spec.mutated_code, encoding="utf-8")
            try:
                try:
                    _reload_web(run_tag, repo_root, override_file, port)
                except (RuntimeError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
                    killed, timed_out = True, False
                    target_in_mount.write_text(originals[spec.abs_path], encoding="utf-8")
                    subprocess.run(
                        _compose_cmd(run_tag, repo_root, override_file, "up", "-d", "--wait", "web"),
                        cwd=repo_root,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=60,
                    )
                else:
                    killed, timed_out = _run_docker_pytest(run_tag, port, repo_root, docker_tests, timeout)
            finally:
                target_in_mount.write_text(originals[spec.abs_path], encoding="utf-8")
            outcomes.append(MutantOutcome(spec=spec, killed=killed, timed_out=timed_out))
            if prove_only:
                break
    finally:
        subprocess.run(
            _compose_cmd(run_tag, repo_root, override_file, "down", "-v", "--remove-orphans"),
            cwd=repo_root,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=60,
        )
    return outcomes


def _update_evidence(
    evidence_path: Path,
    killed: int,
    total: int,
    pct: float,
    runtime_s: float,
    survivors: list[MutantOutcome],
) -> None:
    """Insert or replace the mutation gate summary and survivors under `## Not Proven`."""
    text = evidence_path.read_text(encoding="utf-8")
    header = "## Not Proven"
    if header not in text:
        raise ValueError(f"{evidence_path} does not contain `{header}`")

    # Remove any previous Mutation Gate block if re-run.
    text = re.sub(
        r"\n- \*\*`Mutation Gate`\*\*:.*?(?=\n## |\Z)",
        "",
        text,
        flags=re.DOTALL,
    )

    lines = [
        f"- **`Mutation Gate`**: `mutmut==3.10.0` -- killed {killed}/{total} ({pct:.1f}%), runtime: {runtime_s:.2f}s."
    ]
    if survivors:
        for item in survivors:
            lines.append(f"  - Survivor: {item.spec.summary}")
    else:
        lines.append("  - No survivors.")
    block = "\n" + "\n".join(lines) + "\n"

    idx = text.index(header)
    next_sec = text.find("\n## ", idx + len(header))
    if next_sec == -1:
        updated = text.rstrip() + "\n" + block
    else:
        updated = text[:next_sec].rstrip() + "\n" + block + text[next_sec:]
    evidence_path.write_text(updated, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for mutation-gate.py."""
    parser = argparse.ArgumentParser(description="Run mutmut==3.10.0 mutation gate on a module.")
    parser.add_argument("--targets", nargs="+", required=True, help="Target Python files to mutate")
    parser.add_argument("--test-cmd", default=None, help="Local test command for each mutant")
    parser.add_argument("--docker-tests", default=None, help="Acceptance test path for throwaway compose stack")
    parser.add_argument("--repo-root", default=None, help="Repository root (defaults to two levels above trust-gates)")
    parser.add_argument("--mount-src", default=None, help="Host directory to mount into web container")
    parser.add_argument("--mount-dst", default="/app/catalog", help="Container mount destination")
    parser.add_argument("--work-dir", default=None, help="Working directory for temporary mutation artifacts")
    parser.add_argument("--evidence", default=None, help="Evidence markdown file to update under ## Not Proven")
    parser.add_argument("--workers", type=int, default=1, help="Parallel throwaway compose workers")
    parser.add_argument("--timeout", type=int, default=60, help="Per-mutant test timeout in seconds")
    parser.add_argument("--prove-fault", action="store_true", help="Run one known-bad change on throwaway stack and exit 0 if caught")
    args = parser.parse_args(argv)

    if not args.test_cmd and not args.docker_tests:
        parser.error("either --test-cmd or --docker-tests is required")

    repo_root = Path(args.repo_root).resolve() if args.repo_root else Path(__file__).resolve().parents[2]
    work_dir = (
        Path(args.work_dir).resolve()
        if args.work_dir
        else (Path(__file__).resolve().parent / ".mutgate-work" / f"run-{os.getpid()}")
    )
    targets = [Path(t).resolve() for t in args.targets]

    t0 = time.monotonic()
    generated = _generate_mutants(targets, repo_root, work_dir)
    all_specs = [spec for _, specs in generated.values() for spec in specs]
    originals = {path: orig for path, (orig, _) in generated.items()}

    if args.prove_fault:
        if not args.docker_tests or not args.mount_src:
            parser.error("--prove-fault requires --docker-tests and --mount-src")
        mount_src = Path(args.mount_src).resolve()
        # Pick the first mutant in views.py (or first available) as a live-reload probe.
        probe = next((s for s in all_specs if s.abs_path.name == "views.py"), all_specs[0])
        outcomes = _run_docker_worker(
            0, [probe], originals, repo_root, mount_src, args.mount_dst, args.docker_tests, work_dir, args.timeout, prove_only=True
        )
        elapsed = time.monotonic() - t0
        o = outcomes[0]
        status = "CAUGHT" if o.killed else "SURVIVED"
        print(f"live-code proof: {status} {o.spec.summary} (runtime: {elapsed:.2f}s)")
        return 0 if o.killed else 1

    if args.test_cmd:
        outcomes = _run_local_mode(generated, args.test_cmd, args.timeout)
    else:
        if not args.mount_src:
            parser.error("--docker-tests requires --mount-src")
        mount_src = Path(args.mount_src).resolve()
        workers = max(1, min(args.workers, len(all_specs) or 1))
        buckets: list[list[MutantSpec]] = [[] for _ in range(workers)]
        for i, spec in enumerate(all_specs):
            buckets[i % workers].append(spec)
        outcomes = []
        if workers == 1:
            outcomes = _run_docker_worker(
                0, buckets[0], originals, repo_root, mount_src, args.mount_dst, args.docker_tests, work_dir, args.timeout
            )
        else:
            with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
                futs = [
                    pool.submit(
                        _run_docker_worker,
                        wid,
                        bucket,
                        originals,
                        repo_root,
                        mount_src,
                        args.mount_dst,
                        args.docker_tests,
                        work_dir,
                        args.timeout,
                    )
                    for wid, bucket in enumerate(buckets)
                    if bucket
                ]
                for fut in concurrent.futures.as_completed(futs):
                    outcomes.extend(fut.result())

    elapsed = time.monotonic() - t0
    total = len(outcomes)
    killed = sum(1 for o in outcomes if o.killed)
    survivors = [o for o in outcomes if not o.killed]
    pct = (killed / total * 100.0) if total else 100.0

    print(f"mutation gate: killed {killed}/{total} ({pct:.1f}%), survivors {len(survivors)}, runtime: {elapsed:.2f}s")
    for item in survivors:
        print(f"SURVIVOR {item.spec.summary}")

    if args.evidence:
        _update_evidence(Path(args.evidence).resolve(), killed, total, pct, elapsed, survivors)

    return 0


if __name__ == "__main__":
    sys.exit(main())
