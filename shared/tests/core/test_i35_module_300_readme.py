"""I35-AC21: the README's shared-library commands, run on a copy of the repository with Docker only.

This test runs on the host, where Docker is: it copies the working tree as a
fresh clone would hold it, runs each command of the README section on the
shared library from that copy, and reads their output. Inside the test images
it is deselected (`-k "not i35_ac21"`), since Docker is not there.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#acceptance-criteria
"""

import re
import shutil
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
HEADING = "## The Shared Auth Library"


def readme_commands(readme):
    """Return the lines of the first `bash` block under the shared library heading, comments left out.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#files
    """
    if HEADING not in readme:
        raise AssertionError(f"the README has no section {HEADING!r}")
    section = readme.split(HEADING, 1)[1].split("\n## ", 1)[0]
    match = re.search(r"```bash\n(.*?)```", section, re.S)
    assert match, "the section has no bash block"
    commands = [line.strip() for line in match.group(1).splitlines()]
    return [line for line in commands if line and not line.startswith("#")]


def copy_working_tree(target):
    """Copy every tracked file, and every new file not ignored, into `target`, as a clone would hold them.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-an
    """
    listed = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=REPO_ROOT,
        capture_output=True,
        check=True,
    ).stdout.split(b"\0")
    for raw in listed:
        if not raw:
            continue
        source = REPO_ROOT / raw.decode()
        if not source.is_file():
            continue
        destination = target / raw.decode()
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)


def test_i35_ac21_the_readme_commands_run_with_docker_only(tmp_path):
    """I35-AC21: every README command exits `0`; the core group passes with no Django, and so does the adapter.

    Planted fault: the README names a target the `Dockerfile` does not define.
    Source: ported from run 5 F58 (the library's tests run in a clean container with only Docker).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-an
    """
    clone = tmp_path / "service-auth-clone"
    copy_working_tree(clone)
    commands = readme_commands((clone / "README.md").read_text())
    assert commands, "the section lists no command"
    outputs = []
    try:
        for command in commands:
            done = subprocess.run(command, shell=True, cwd=clone, capture_output=True, text=True, timeout=900)
            output = done.stdout + done.stderr
            assert done.returncode == 0, f"{command!r} exited {done.returncode}: {output[-1500:]}"
            outputs.append((command, output))
    finally:
        subprocess.run(
            "docker compose --profile shared-auth down",
            shell=True,
            cwd=clone,
            capture_output=True,
            text=True,
            timeout=300,
        )
    summaries = {}
    for command, output in outputs:
        for group in ("core", "drf"):
            if f"SHARED_AUTH_TARGET={group}" in command:
                summaries[group] = output
    assert set(summaries) == {"core", "drf"}, f"no command runs both groups: {[c for c, _ in outputs]}"
    for group, output in summaries.items():
        assert re.search(r"^=* ?\d+ passed", output, re.M), f"{group}: no passing pytest summary: {output[-800:]}"
        assert not re.search(r"\d+ (failed|error)", output), f"{group}: {output[-800:]}"
    assert not re.search(r"^Django==", summaries["core"], re.M), "the core group's package list holds Django"
    assert re.search(r"^Django==", summaries["drf"], re.M), "the adapter group's package list holds no Django"
