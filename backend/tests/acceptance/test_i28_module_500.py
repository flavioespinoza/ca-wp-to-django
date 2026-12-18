"""Acceptance tests for module 500, the README and run book (issue #28).

Each test checks one criterion, I28-AC1 to I28-AC9 and I28-AC11 to I28-AC16,
and one more holds Rule C: what the README says a command prints is what it
printed. The commands are never written here: they are read from the fenced
shell blocks under "The Django Rebuild" in `README.md` (decision 500.3).

The criteria about a running system share one run. It stops the working stack
(the compose project of this checkout), clones this checkout into a temporary
folder, lays the working copy's `README.md` over the clone's, and runs the
README's blocks in page order in one shell, as a reader's terminal would, under
a compose project of its own, `<working project>-i28-fresh`. Then it removes
that project's containers and volumes and the clone, and starts the working
stack again (decision 500.4, D33). It refuses to start if that project already
has a container or a volume, so it only ever removes what it made.

The run needs Docker, git, curl, Python 3.13, and Node 24. Set `I28_TRANSCRIPT`
to a file path to keep every block and its output.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#acceptance-criteria
"""

import functools
import http.client
import json
import os
import re
import select
import shlex
import shutil
import signal
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
README = REPO_ROOT / "README.md"
CANONICAL_SPEC = "docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md"
DECISION_LOG = "docs/logs/LOG__ca-wp-to-django--decisions.md"
GITHUB_FILES = re.compile(r"https://github\.com/flavioespinoza/ca-wp-to-django/(?:blob|tree)/main/")
BASE_COMMIT = "f9a0e4d"
TITLE = "The Django Rebuild"
SHARED_HEADING = "The Shared Auth Library"
CHECKS_HEADING = "Run The Checks"
ORDER = [
    "What This Is",
    "Run Everything",
    "Run The Migration",
    "Get A Token And Call The Protected Endpoint",
    "The Pages And The Brand List",
    "Compile The SCSS",
    SHARED_HEADING,
    CHECKS_HEADING,
    "What Waits On The Company",
    "Decisions",
    "How This Was Built",
]
OWN_TEST = "test_i28_module_500.py"
SHELL_LANGUAGES = {"bash", "sh", "shell", "zsh", "console"}
MODULE_MARKERS = {
    100: ["test_i19_module_100.py"],
    200: ["test_i26_module_200.py"],
    210: ["test_i37_module_210.py"],
    220: ["test_i36_module_220.py"],
    300: ["test_i35_module_300_readme.py", "passed, 1 deselected"],
    310: ["test_i34_module_310.py"],
    320: ["test_i33_module_320.py"],
    330: ["test_i32_module_330.py"],
    400: ["I31-AC1:", "I31-AC2:"],
    410: ["test_i30_module_410.py"],
    420: ["parseListParams", "fixture group: g4"],
}
DESTRUCTIVE = re.compile(
    r"make\s+reset|\bdown\b[^\n]*(?:\s-v\b|--volumes)|volume\s+(?:rm|prune)|system\s+prune"
    r"|COMPOSE_PROJECT_NAME|--project-name"
)
HOST_TOOL = re.compile(r"(?:python(?:\d(?:\.\d+)?)?|pip3?|node|npm|npx)")
ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
BLOCK_SECONDS = 2400


@dataclass
class Block:
    """One fenced shell block of the section, and the output the README states for it.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#decisions
    """

    number: int
    line: int
    heading: str
    body: str
    stated: list = field(default_factory=list)


@dataclass
class Page:
    """`README.md` read as the section under "The Django Rebuild".

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#what-each-section-holds
    """

    title_line: int | None = None
    headings: list = field(default_factory=list)
    text: str = ""
    sections: dict = field(default_factory=dict)
    blocks: list = field(default_factory=list)

    def under(self, heading):
        """Return the shell blocks under one level-2 heading, in page order.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#option-b
        """
        return [block for block in self.blocks if block.heading == heading]


@dataclass
class Result:
    """What one block did: its exit code and everything it printed.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#rules
    """

    code: int
    output: str


@dataclass
class Run:
    """Everything one fresh-clone run saw, kept for the criteria that judge it.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#acceptance-criteria
    """

    error: str | None = None
    results: dict = field(default_factory=dict)
    addresses: dict = field(default_factory=dict)
    upgraded: dict = field(default_factory=dict)
    restored: dict = field(default_factory=dict)
    changes: list = field(default_factory=list)
    kept_before: dict = field(default_factory=dict)
    kept_after: dict = field(default_factory=dict)
    answers_after: dict = field(default_factory=dict)
    left: list = field(default_factory=list)


def read_page(markdown):
    """Split the README into the section's headings, texts, shell blocks, and stated outputs.

    A `text` fence that follows a shell block, before the next shell block or
    heading, states lines that block must print.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#option-b
    """
    page = Page()
    lines = markdown.split("\n")
    inside = False
    heading = ""
    fence = None
    language = ""
    body = []
    start = 0
    last_shell = None
    section = []
    for index, line in enumerate(lines):
        bare = line.strip()
        if fence is None and line.startswith("# "):
            inside = line.rstrip() == f"# {TITLE}"
            if inside:
                page.title_line = index
        if not inside:
            fence_match = re.match(r"(`{3,}|~{3,})", bare)
            if fence_match:
                fence = None if fence else fence_match.group(1)
            continue
        section.append(line)
        if heading:
            page.sections[heading].append(line)
        if fence is not None:
            if bare == fence:
                if language in SHELL_LANGUAGES:
                    last_shell = Block(len(page.blocks), start, heading, "\n".join(body) + "\n")
                    page.blocks.append(last_shell)
                elif language == "text" and last_shell is not None:
                    last_shell.stated.extend(text.strip() for text in body if text.strip())
                fence = None
            else:
                body.append(line)
            continue
        fence_match = re.match(r"(`{3,}|~{3,})\s*([\w-]*)", bare)
        if fence_match:
            fence = fence_match.group(1)
            language = fence_match.group(2).lower()
            body = []
            start = index + 1
        elif line.startswith("## "):
            heading = line[3:].strip()
            page.headings.append(heading)
            page.sections[heading] = []
            last_shell = None
        elif line.startswith("### "):
            last_shell = None
    page.text = "\n".join(section)
    page.sections = {name: "\n".join(rows) for name, rows in page.sections.items()}
    return page


def the_section():
    """Read the README and require the section.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#decisions
    """
    page = read_page(README.read_text(encoding="utf-8"))
    assert page.title_line is not None, f"README.md has no heading '# {TITLE}'"
    return page


def runs_own_test(body):
    """Say whether a block would run this module's test: `pytest` on the file, or on its whole folder.

    A block that only names the file, as the gate of this module does, does not run it (issue #209).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#decisions
    """
    joined = body.replace("\\\n", " ")
    ignored = re.compile(r"--ignore[= ]\S*" + re.escape(OWN_TEST))
    for command in joined.split("\n"):
        if re.search(r"\bpytest\b.*" + re.escape(OWN_TEST), ignored.sub("", command)):
            return True
        whole_folder = re.search(
            r"pytest\b.*\stests/acceptance/?(?=\s|\)|$)|pytest\b.*/tests/acceptance/?(?=\s|\)|$)", command
        )
        backend = "backend" in joined and "authservice/tests/acceptance" not in command
        if whole_folder and backend and not ignored.search(command):
            return True
    return False


def host_commands(body):
    """Return the name of every program a block starts on the host, quoted text set aside.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#decisions
    """
    quoted = re.compile(r"'[^']*'|\"(?:\\.|[^\"\\])*\"")
    text = body.replace("\\\n", " ")
    text = quoted.sub(
        lambda match: match.group(0) if match.group(0)[0] == '"' and "$(" in match.group(0) else "Q", text
    )
    wrappers = {"env", "xargs", "time", "exec", "command", "sudo", "nohup", "if", "then", "do", "while", "else", "!"}
    names = []
    for segment in re.split(r"\$\(|\|\||&&|[|;&\n(){}`]", text):
        words = segment.replace('"', " ").split()
        while words and (words[0] in wrappers or re.match(r"[A-Za-z_]\w*=", words[0])):
            words = words[1:]
        if words:
            names.append(words[0].rsplit("/", 1)[-1])
    return names


def clean_environment(project):
    """Build a reader's environment for the clone: nothing of this stack, and its own project name.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#decisions
    """
    dropped = (
        "COMPOSE_",
        "DJANGO_",
        "AUTH_",
        "WEB_DB_",
        "WP_",
        "WORDPRESS_",
        "SHARED_AUTH_",
        "FRONTEND_",
        "PYTHON",
        "PYTEST_",
        "NODE_PATH",
        "BASE_URL",
        "VIRTUAL_ENV",
    )
    environment = {key: value for key, value in os.environ.items() if not key.startswith(dropped)}
    environment["COMPOSE_PROJECT_NAME"] = project
    environment["I28_INSIDE"] = "1"
    return environment


def command(arguments, cwd=REPO_ROOT, environment=None, timeout=900):
    """Run one host command and return it finished, never raising on its exit code.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#rules-for-the-build
    """
    return subprocess.run(arguments, cwd=cwd, env=environment, capture_output=True, text=True, timeout=timeout)


def required(arguments, cwd=REPO_ROOT, environment=None, timeout=900):
    """Run one host command that the run cannot go on without, and return its output.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#rules-for-the-build
    """
    done = command(arguments, cwd, environment, timeout)
    assert done.returncode == 0, f"{shlex.join(arguments)} exited {done.returncode}: {done.stderr[-2000:]}"
    return done.stdout


def labelled(kind, project):
    """List the containers or volumes Docker holds for one compose project.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#rules-for-the-build
    """
    listing = ["docker", "ps", "-a"] if kind == "container" else ["docker", "volume", "ls"]
    return required([*listing, "-q", "--filter", f"label=com.docker.compose.project={project}"]).split()


def volume_ages(project):
    """Map each volume of a project to when it was made, so a volume removed and made again shows.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#rules-for-the-build
    """
    names = labelled("volume", project)
    if not names:
        return {}
    rows = required(["docker", "volume", "inspect", "--format", "{{.Name}} {{.CreatedAt}}", *names]).splitlines()
    return dict(row.split(" ", 1) for row in rows)


def status_of(port, path):
    """Read one local address once; return the status, or None when nothing answers.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#acceptance-criteria
    """
    try:
        with urllib.request.urlopen(f"http://localhost:{port}{path}", timeout=10) as reply:
            return reply.status
    except urllib.error.HTTPError as error:
        return error.code
    except (OSError, http.client.HTTPException):
        return None


def read_address(port, limit):
    """Read a port until it answers `200` or the limit passes: WordPress resets its first connections.

    Port `8000` and `8001` are read at `/healthz/`, every other port at `/`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#not-required
    """
    path = "/" if port in (8080, 8081) else "/healthz/"
    deadline = time.monotonic() + limit
    while True:
        status = status_of(port, path)
        if status == 200 or time.monotonic() > deadline:
            return status
        time.sleep(2)


class ReaderShell:
    """One bash session that the blocks are typed into, so a variable set in one is there in the next.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#rules
    """

    def __init__(self, cwd, environment, scratch):
        """Start the shell in the clone, and record any failing command, not only a block's last.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#rules
        """
        self.scratch = scratch
        self.process = subprocess.Popen(
            ["bash", "--noprofile", "--norc"],
            cwd=cwd,
            env=environment,
            bufsize=0,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        self.send("set -E -o pipefail\ntrap 'BLOCK_RC=$?' ERR\n")

    def send(self, text):
        """Type text into the shell.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#rules
        """
        self.process.stdin.write(text.encode())

    def run(self, block):
        """Run one block to its end and return what it did; a dead or hung shell is a failed block.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#rules
        """
        script = self.scratch / f"block-{block.number}.sh"
        output = self.scratch / f"block-{block.number}.out"
        script.write_text(block.body, encoding="utf-8")
        output.write_text("", encoding="utf-8")
        if self.process.poll() is not None:
            return Result(-1, "not run: the shell had already ended")
        self.send(
            f"BLOCK_RC=0\nsource {shlex.quote(str(script))} </dev/null >{shlex.quote(str(output))} 2>&1\n"
            'echo "__block__ $? $BLOCK_RC"\n'
        )
        deadline = time.monotonic() + BLOCK_SECONDS
        code = None
        while code is None:
            ready, _, _ = select.select([self.process.stdout], [], [], max(0.0, deadline - time.monotonic()))
            if not ready:
                self.close()
                code = 124
                break
            line = self.process.stdout.readline().decode(errors="replace")
            if not line:
                code = self.process.wait() or 1
            elif line.startswith("__block__"):
                _, last, failed = line.split()
                code = int(failed) or int(last)
        return Result(code, ANSI.sub("", output.read_text(encoding="utf-8", errors="replace")))

    def close(self):
        """End the shell and anything a block left running in it.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#rules-for-the-build
        """
        if self.process.poll() is None:
            os.killpg(self.process.pid, signal.SIGKILL)
            self.process.wait()


def installed_versions(clone, environment):
    """Ask each service's image which `service-auth` it has installed.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ao
    """
    ask = "import importlib.metadata as m; print(m.version('service-auth'))"
    versions = {}
    for service in ("web", "auth"):
        done = command(
            ["docker", "compose", "run", "--rm", "-T", "--no-deps", "--entrypoint", "python", service, "-c", ask],
            clone,
            environment,
        )
        versions[service] = done.stdout.strip() if done.returncode == 0 else f"unreadable: {done.stderr[-500:]}"
    return versions


def upgrade_blocks(page):
    """Find the shared library's upgrade block and the block that puts the version back after it.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#decisions
    """
    blocks = page.under(SHARED_HEADING)
    for position, block in enumerate(blocks):
        if "1.0.2" in block.body:
            return block, blocks[position + 1] if position + 1 < len(blocks) else None
    return None, None


def run_blocks(page, clone, environment, scratch, run):
    """Run the README's blocks in page order, looking at the system where a criterion needs it.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#rules
    """
    setup = page.under("Run Everything")
    upgrade, restore = upgrade_blocks(page)
    listed = page.sections.get("What This Is", "") + page.sections.get("Run Everything", "")
    ports = sorted({int(port) for port in re.findall(r"localhost:(\d+)", listed)})
    transcript = os.environ.get("I28_TRANSCRIPT")
    shell = ReaderShell(clone, environment, scratch)
    try:
        for block in page.blocks:
            if runs_own_test(block.body):
                continue
            began = time.monotonic()
            result = run.results[block.number] = shell.run(block)
            if transcript:
                with open(transcript, "a", encoding="utf-8") as record:
                    record.write(
                        f"\n===== block {block.number} [{block.heading}] exit {result.code} "
                        f"took {time.monotonic() - began:.0f}s\n{block.body}----- output\n{result.output}"
                    )
            if setup and block is setup[-1]:
                run.addresses = {port: read_address(port, 60) for port in ports}
            if block is upgrade:
                run.upgraded = installed_versions(clone, environment)
            if block is restore:
                run.restored = installed_versions(clone, environment)
                run.changes = required(["git", "status", "--porcelain"], clone).splitlines()
    finally:
        shell.close()


def remove_fresh(clone, project):
    """Remove the throwaway project's containers and volumes, and nothing of any other project.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d33-the-fresh-clone-test-removes-only-its-own-throwaway-project
    """
    assert project.endswith("-i28-fresh"), f"refusing to remove volumes of {project}"
    if (clone / "docker-compose.yml").exists():
        profiles = [word for name in ("tools", "frontend", "shared-auth", "e2e") for word in ("--profile", name)]
        command(
            ["docker", "compose", *profiles, "down", "--volumes", "--remove-orphans"], clone, clean_environment(project)
        )


def fresh_clone(page, run):
    """Stop the working stack, run the page on a fresh clone, remove the clone, and start the stack again.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#rules-for-the-build
    """
    working = json.loads(required(["docker", "compose", "config", "--format", "json"]))["name"]
    fresh = f"{working}-i28-fresh"
    assert not labelled("container", fresh) and not labelled("volume", fresh), (
        f"project {fresh} already has containers or volumes; this run did not make them, so it will not remove them"
    )
    if any(read_address(port, 0) != 200 for port in (8080, 8000, 8001)):
        required(["docker", "compose", "up", "-d", "--wait"])
    for port in (8080, 8000, 8001):
        assert read_address(port, 120) == 200, f"the working stack does not answer on port {port} before the run"
    running = required(["docker", "compose", "ps", "--services", "--status", "running"]).split()
    run.kept_before = volume_ages(working) | volume_ages("ca-wp-to-django")
    scratch = Path(tempfile.mkdtemp(prefix="ca-500-"))
    clone = scratch / "fresh-clone"
    try:
        required(["docker", "compose", "stop"])
        required(["git", "clone", "--quiet", "--no-hardlinks", str(REPO_ROOT), str(clone)])
        shutil.copyfile(README, clone / "README.md")
        run_blocks(page, clone, clean_environment(fresh), scratch, run)
    finally:
        try:
            remove_fresh(clone, fresh)
            run.left = labelled("container", fresh) + labelled("volume", fresh)
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
            command(["docker", "compose", "start", *running])
            run.answers_after = {port: read_address(port, 180) for port in (8080, 8000, 8001)}
            run.kept_after = volume_ages(working) | volume_ages("ca-wp-to-django")


@functools.cache
def fresh_run():
    """Make the one fresh-clone run, once, and keep what it saw, a failure included.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#decisions
    """
    run = Run()
    try:
        fresh_clone(read_page(README.read_text(encoding="utf-8")), run)
    except Exception as error:  # noqa: BLE001
        run.error = f"{type(error).__name__}: {error}"
    return run


def completed_run():
    """Return the section and its run, after refusing a page that must not be run.

    A block is never run if it removes volumes or names a compose project, or if
    it would run this module's test from inside this module's test.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#rules
    """
    page = the_section()
    assert page.blocks, "the section has no shell block"
    for block in page.blocks:
        assert not DESTRUCTIVE.search(block.body), f"README line {block.line}: this block must not be run by a test"
        own_block = block.heading == CHECKS_HEADING and OWN_TEST in block.body and "--ignore" not in block.body
        assert own_block or not runs_own_test(block.body), (
            f"README line {block.line}: this block would run module 500's own test inside itself"
        )
    assert "I28_INSIDE" not in os.environ, "this test is running inside its own fresh clone"
    run = fresh_run()
    assert run.error is None, f"the fresh-clone run did not finish: {run.error}"
    return page, run


def failed(run, blocks):
    """Describe each block that did not exit `0`, with the end of what it printed.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#rules
    """
    reports = []
    for block in blocks:
        result = run.results.get(block.number, Result(-1, "not run"))
        if result.code != 0:
            tail = "\n".join(result.output.splitlines()[-25:])
            reports.append(f"README line {block.line} [{block.heading}] exited {result.code}:\n{block.body}{tail}")
    return "\n\n".join(reports)


def output_of(run, block):
    """Return what a block printed.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#rules
    """
    return run.results.get(block.number, Result(-1, "")).output


def test_i28_ac1_every_block_outside_the_checks_exits_0():
    """I28-AC1: on a fresh clone, every shell block outside Run The Checks exits `0`, in page order.

    Planted fault: the migration block leaves out `WP_IMPORT_ENABLED`, so the import refuses to run.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#not-required
    """
    page, run = completed_run()
    outside = [block for block in page.blocks if block.heading != CHECKS_HEADING]
    assert outside, "no shell block outside Run The Checks"
    report = failed(run, outside)
    assert not report, report


def test_i28_ac1_every_stated_output_is_what_was_printed():
    """I28-AC1, Rule C: every line a `text` fence states under a block is a line that block printed.

    Planted fault: the README states a count the command does not print.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#rules
    """
    page, run = completed_run()
    stated = [block for block in page.blocks if block.stated]
    assert stated, "the section states no output"
    wrong = []
    for block in stated:
        printed = [line.strip() for line in output_of(run, block).splitlines()]
        for expected in block.stated:
            whole = re.compile(r"(?<![\w.])" + re.escape(expected) + r"(?![\w.])")
            found = expected in printed if expected.isdigit() else any(whole.search(line) for line in printed)
            if not found:
                wrong.append(
                    f"README line {block.line} [{block.heading}] states {expected!r}, not printed:\n"
                    + "\n".join(printed[-25:])
                )
    assert not wrong, "\n\n".join(wrong)


def test_i28_ac2_the_eleven_headings_in_order():
    """I28-AC2: the section's level-2 headings are the eleven of decision 500.2, in that order.

    Planted fault: the section on the shared library is left out.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#decisions
    """
    page = the_section()
    assert page.headings == ORDER, f"headings under '{TITLE}': {page.headings}"


def test_i28_ac3_the_listed_addresses_answer():
    """I28-AC3: after Run Everything, WordPress answers on `8080` and `/healthz/` on `8000` and `8001`.

    Every address the README lists there is read. Planted fault: the README gives
    the auth service's port as `8002`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#not-required
    """
    _, run = completed_run()
    assert {8080, 8000, 8001} <= set(run.addresses), f"addresses read: {run.addresses}"
    assert all(status == 200 for status in run.addresses.values()), f"addresses read: {run.addresses}"


def test_i28_ac4_running_the_imports_again_changes_nothing():
    """I28-AC4: the block that runs both imports again reads created `0`, updated `0`, and existing `9`.

    Planted fault: the README tells the reader to empty the database before running the migration again.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-j
    """
    page, run = completed_run()
    imports = [
        block
        for block in page.under("Run The Migration")
        if "import_wordpress" in block.body and "import_wp_users" in block.body and "--prune" not in block.body
    ]
    assert len(imports) == 2, f"blocks that run both imports: {len(imports)}, expected a first run and a second"
    printed = output_of(run, imports[1])
    counts = re.findall(r"^(industries|reviewers|brands|reviews): created (\d+), updated (\d+),", printed, re.M)
    assert [name for name, _, _ in counts] == ["industries", "reviewers", "brands", "reviews"], printed
    assert all(created == "0" and updated == "0" for _, created, updated in counts), printed
    assert "accounts: created 0, existing 9," in printed, printed


def test_i28_ac5_the_three_calls_answer_401_403_200():
    """I28-AC5: the three calls of the token section answer `401`, `403`, `200`, as the README says.

    Planted fault: the reader's call is made with the editor's token.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am
    """
    page, run = completed_run()
    calls = [block for block in page.under("Get A Token And Call The Protected Endpoint") if "-X PATCH" in block.body]
    assert calls, "the token section has no PATCH call"
    printed = "\n".join(output_of(run, block) for block in calls)
    answered = [line.strip() for line in printed.splitlines() if re.fullmatch(r"\s*\d{3}\s*", line)]
    assert answered == ["401", "403", "200"], f"the calls answered {answered}:\n{printed}"
    stated = [line for block in calls for line in block.stated]
    assert stated == ["401", "403", "200"], f"the README says {stated}"


def test_i28_ac6_both_groups_of_library_tests_pass():
    """I28-AC6: the shared library's test blocks report both groups passed.

    Planted fault: the README names a target that does not exist.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-an
    """
    page, run = completed_run()
    blocks = page.under(SHARED_HEADING)
    assert blocks, "the shared library section has no shell block"
    report = failed(run, blocks[:1])
    assert not report, report
    printed = output_of(run, blocks[0])
    assert "SHARED_AUTH_TARGET=core" in blocks[0].body and "SHARED_AUTH_TARGET=drf" in blocks[0].body, blocks[0].body
    assert len(re.findall(r"\b\d+ passed\b", printed)) == 2, printed
    assert not re.search(r"\b\d+ (failed|errors?)\b", printed), printed


def test_i28_ac7_the_three_upgrade_steps_reach_both_services():
    """I28-AC7: the upgrade steps, `1.0.1` to `1.0.2`, build both images, and each has `1.0.2`.

    The block after them puts the version back, so the later checks see the
    library as it is committed. Planted fault: the README leaves out the step
    that changes each service's pin, so the build fails.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ao
    """
    page, run = completed_run()
    upgrade, restore = upgrade_blocks(page)
    assert upgrade is not None and restore is not None, "no upgrade block to 1.0.2 with a block after it"
    report = failed(run, [upgrade])
    assert not report, report
    assert run.upgraded == {"web": "1.0.2", "auth": "1.0.2"}, f"installed after the upgrade: {run.upgraded}"
    report = failed(run, [restore])
    assert not report, report
    assert run.restored == {"web": "1.0.1", "auth": "1.0.1"}, f"installed after putting it back: {run.restored}"
    assert set(run.changes) <= {" M README.md"}, f"the upgrade left the clone changed: {run.changes}"


def test_i28_ac8_the_checks_run_every_module():
    """I28-AC8: Run The Checks exits `0`, names the tests of modules `100` to `420`, and keeps this one apart.

    Planted fault: one module's tests are left out of the block.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#decisions
    """
    page, run = completed_run()
    blocks = page.under(CHECKS_HEADING)
    assert blocks, "Run The Checks has no shell block"
    before_first = "\n".join(README.read_text(encoding="utf-8").split("\n")[page.title_line : blocks[0].line])
    above = before_first.split(f"## {CHECKS_HEADING}")[-1]
    assert "Python 3.13" in above and "Node 24" in above, "Run The Checks does not say what the host needs first"
    own = [block for block in blocks if runs_own_test(block.body)]
    assert len(own) == 1 and own[0] is not blocks[0], (
        "this module's test is not in one block of its own after the checks"
    )
    report = failed(run, [block for block in blocks if block is not own[0]])
    assert not report, report
    printed = output_of(run, blocks[0])
    missing = {module: marks for module, marks in MODULE_MARKERS.items() if not all(mark in printed for mark in marks)}
    assert not missing, f"the checks block's output does not name modules {sorted(missing)}: {missing}"


def heading_anchors(path):
    """Return the anchors a Markdown file offers: its headings as GitHub names them, and its `<a id>` marks.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#decisions
    """
    anchors = {}
    fenced = False
    heading = None
    marks = {}
    for line in path.read_text(encoding="utf-8", errors="replace").split("\n"):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
        match = None if fenced else re.match(r"#{1,6}\s+(.*?)\s*#*\s*$", line)
        if match:
            text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", match.group(1)).replace("`", "").lower()
            base = "".join("-" if char == " " else char for char in text if char.isalnum() or char in "_- ")
            heading = base if base not in anchors else f"{base}-{sum(key.startswith(base) for key in anchors)}"
            anchors[heading] = []
        elif heading:
            anchors[heading].append(line)
        for mark in re.findall(r'<a\s+(?:id|name)="([^"]+)"', line):
            marks[mark] = [line]
    return {name: "\n".join(body) for name, body in (anchors | marks).items()}


def repository_links(text):
    """Return every link in the text that points at a file of this repository, as (target, path, anchor).

    Links inside fenced blocks and code spans are not links, and are not read.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#decisions
    """
    prose = re.sub(r"^\s*(```|~~~).*?^\s*\1\s*$", "", text, flags=re.M | re.S)
    prose = re.sub(r"`[^`\n]*`", "code", prose)
    links = []
    for target in re.findall(r"\]\(<?([^)\s>]+)>?\)", prose) + re.findall(r"^\[[^\]]+\]:\s*(\S+)", prose, re.M):
        local = GITHUB_FILES.sub("", target)
        if re.match(r"[a-z]+:", local):
            continue
        path, _, anchor = local.partition("#")
        links.append((target, REPO_ROOT / path if path else README, anchor))
    return links


def test_i28_ac9_what_waits_on_the_company():
    """I28-AC9: the section says both things wait on sign-off, and links a decision log entry for each.

    Planted fault: the section is left out.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-a
    """
    page = the_section()
    text = page.sections.get("What Waits On The Company", "")
    assert text.strip(), "no 'What Waits On The Company' section"
    flat = " ".join(text.split())
    assert re.search(r"computed\b.*\breviews\b", flat, re.I), "does not say the rating is computed from the reviews"
    assert re.search(r"\bproposal\b", flat, re.I), "does not say the top review rule is a proposal"
    assert re.search(r"\bneither\b[^.]*\bproduction\b[^.]*\bsigns?[ -]off", flat, re.I), (
        "does not say neither reaches production before the company's sign-off"
    )
    entries = heading_anchors(REPO_ROOT / DECISION_LOG)
    items = [" ".join(item.split()) for item in re.split(r"^- ", text, flags=re.M)[1:]]
    for subject in ("rating", "top review"):
        about = [item for item in items if subject in item.lower()[:60]]
        assert about, f"no list item about the {subject}"
        linked = [
            entries.get(anchor, "")
            for _, path, anchor in repository_links(about[0])
            if path == REPO_ROOT / DECISION_LOG
        ]
        assert any(
            subject in body.lower() and re.search(r"sign-off|signs off|proposal|proposed", body, re.I)
            for body in linked
        ), f"the {subject} item links no decision log entry about it waiting on sign-off"


def test_i28_ac11_decisions_has_three_finished_parts():
    """I28-AC11: Decisions has three parts, each with text, at most 350 words, and nothing left open.

    Every line of the first part links a row of spec 000. Planted fault: the third
    part is left as a placeholder.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d39-agents-draft-the-leads-part-of-the-readme-and-he-approves-it
    """
    text = the_section().sections.get("Decisions", "")
    assert text.strip(), "no 'Decisions' section"
    parts = [
        part.partition("\n")[2].strip() for part in re.split(r"^(?=### )", text, flags=re.M) if part.startswith("### ")
    ]
    assert len(parts) == 3, f"Decisions has {len(parts)} parts, not three"
    assert all(len(part.split()) >= 10 for part in parts), "a part of Decisions has no text"
    words = [word for word in re.sub(r"\]\([^)]*\)", "]", text).split() if re.search(r"\w", word)]
    assert len(words) <= 350, f"Decisions is {len(words)} words"
    rows = set(re.findall(r"^\| `(\d+\.\d+)`", (REPO_ROOT / CANONICAL_SPEC).read_text(encoding="utf-8"), re.M))
    for line in filter(None, (line.strip() for line in parts[0].split("\n"))):
        links = re.findall(r"\[([^\]]*)\]\(([^)]*)\)", line)
        named = [
            number
            for label, target in links
            if CANONICAL_SPEC in target and "#" in target
            for number in re.findall(r"\d+\.\d+", label)
        ]
        assert named and set(named) <= rows, f"this line links no row of spec 000: {line}"
    open_marks = re.search(
        r"\[@|@Flavio|@Lead|\?|TODO|TBD|FIXME|placeholder|to be written|to be added|coming soon"
        r"|FOR THE LEAD|DRAFT|<[^>\n]+>",
        text,
        re.I,
    )
    assert not open_marks, f"Decisions still holds a placeholder or a question: {open_marks.group(0)!r}"


def test_i28_ac12_no_shipped_line_is_removed_or_changed():
    """I28-AC12: every line of the shipped README is still there, in order, and the section is below them.

    Planted fault: the shipped line about static pages is corrected in place.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d15-additions-to-two-shipped-files-and-nothing-else
    """
    page = the_section()
    shipped = required(["git", "show", f"{BASE_COMMIT}:README.md"]).rstrip("\n").split("\n")
    current = README.read_text(encoding="utf-8").split("\n")
    position = 0
    for number, line in enumerate(shipped, 1):
        while position < len(current) and current[position] != line:
            position += 1
        assert position < len(current), f"shipped README line {number} is removed or changed: {line!r}"
        position += 1
    assert page.title_line >= position, "the section starts above the end of the shipped text"


def test_i28_ac13_every_repository_link_resolves():
    """I28-AC13: every link in the section to a file of this repository finds the file and its heading.

    Planted fault: a link names a spec by an old file name.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d5-deltas-findings-reworked-for-people-and-the-reason-behind-every-line-of-code
    """
    links = repository_links(the_section().text)
    assert links, "the section links no file of this repository"
    broken = []
    for target, path, anchor in links:
        if not path.exists():
            broken.append(f"{target}: no such file")
        elif anchor and not re.fullmatch(r"L\d+(-L?\d+)?", anchor) and anchor not in heading_anchors(path):
            broken.append(f"{target}: no such heading")
    assert not broken, "\n".join(broken)


def test_i28_ac14_no_secret_and_no_written_password():
    """I28-AC14: the section holds no private key, token, or written password; a password is a variable.

    `choose-a-long-password` is nowhere in the README. Planted fault: a login example
    carries a real password.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#not-required
    """
    text = the_section().text
    assert "choose-a-long-password" not in README.read_text(encoding="utf-8"), "choose-a-long-password is in README.md"
    for name, pattern in {
        "a private key": r"-----BEGIN",
        "a token": r"eyJ[A-Za-z0-9_-]{8,}\.",
        "a shipped or placeholder password": r"changeme|local-only-insecure",
        "a password on a command line": r"--password[= ]\S|\s-u\s+\S+:\S+",
    }.items():
        found = re.search(pattern, text)
        assert not found, f"the section holds {name}: {found.group(0)!r}"
    values = re.findall(r"[\"']password\\?[\"']\s*:\s*\\?[\"']?([^\"'\\\s,}]*)", text, re.I)
    values += re.findall(r"\w*(?:password|secret_key|token)\w*=[\"']?([^\s\"']*)", text, re.I)
    written = [value for value in values if value and not value.startswith("$")]
    assert not written, f"a password, key, or token is written out: {written}"
    for line in text.split("\n"):
        if re.search(r"(echo|printf)\b[^|]*\|.*\b(set_password|create_account)\b", line):
            assert "$" in line, f"a password is written into this command: {line}"
        if line.startswith("|") and re.search(r"PASSWORD|SECRET_KEY", line):
            values = re.findall(r"`([^`]*)`", line.split("|")[2])
            assert set(values) <= {"docker-compose.yml"}, f"this settings row writes out a value: {line}"


def test_i28_ac15_the_working_stack_is_left_as_it_was():
    """I28-AC15: after the run, the working stack answers again with its own volumes, and no leftovers.

    Planted fault: the clean-up removes the working stack's volumes.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d33-the-fresh-clone-test-removes-only-its-own-throwaway-project
    """
    _, run = completed_run()
    assert run.kept_before, "no volume of the working stack was seen before the run"
    assert run.kept_after == run.kept_before, f"volumes before: {run.kept_before}\nvolumes after: {run.kept_after}"
    assert run.answers_after == {8080: 200, 8000: 200, 8001: 200}, f"the working stack answers: {run.answers_after}"
    assert run.left == [], f"left behind by the fresh clone: {run.left}"


def test_i28_ac16_no_host_python_or_node_outside_the_checks():
    """I28-AC16: no shell block outside Run The Checks runs Python, pip, Node, or npm on the host.

    Planted fault: the protected endpoint example reads the access token with `python3` on the host.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d31-the-brand-list-is-checked-in-a-headless-browser
    """
    outside = [block for block in the_section().blocks if block.heading != CHECKS_HEADING]
    assert outside, "no shell block outside Run The Checks"
    found = [
        f"README line {block.line}: {name}"
        for block in outside
        for name in host_commands(block.body)
        if HOST_TOOL.fullmatch(name)
    ]
    assert not found, f"run on the host outside the checks: {found}"
