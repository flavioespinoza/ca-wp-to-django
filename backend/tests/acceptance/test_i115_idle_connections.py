"""Acceptance tests for issue #115: a silent connection must not freeze either service.

Each test checks one criterion, I115-AC1 to I115-AC6, from outside. A "silent
connection" is a TCP connection that is opened and never sends a byte, which a
browser may open ahead of need. The tests open some, keep them open, then ask
the running service for one page and time the answer. Nothing here imports from
`backend/` or `authservice/`, so a test cannot pass by reading the code it is
meant to check.

The main app is asked for `/brand/`. The auth service has no such page, so it
is asked for `/healthz/`, which it answers from its own database.

Two editors saving at once (I115-AC5, I115-AC6) plant the brand `acme-insurance`
as module 330's tests do, and get tokens from the auth service over HTTP.

The compose project name is never written here: export `COMPOSE_PROJECT_NAME`
in the shell that runs the tests when more than one stack shares the machine.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#silent-connections
"""

import contextlib
import http.client
import json
import os
import secrets
import socket
import subprocess
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000")
AUTH_URL = os.environ.get("AUTH_URL", "http://localhost:8001")
REPO_ROOT = Path(__file__).resolve().parents[3]
START_LIMIT_SECONDS = 60
PAGE_LIMIT_SECONDS = 1.0
SETTLE_SECONDS = 1.0
GIVEN_SILENT = 1
SIX_SILENT = 6
# Pages asked for together while the written limit of silent connections is held (I115-AC4).
PAGES_AT_ONCE = 8
# The number of silent connections the main app and the auth service are written to hold
# without a delay, whichever worker takes them (decision D42): one fewer than a worker's threads.
WRITTEN_LIMIT = 15
SLUG = "acme-insurance"
WRITE_PATH = f"/api/brands/{SLUG}/"
LIST_PATH = "/api/brands/"
ORIGINAL_NAME = "Acme Insurance"
ORIGINAL_SHORT = "Acme Insurance short description."
ORIGINAL_HEADQUARTERS = "Springfield"
SECOND_SLUG = "beta-insurance"
SECOND_NAME = "Beta Insurance"
SECOND_SHORT = "Beta Insurance short description."
STAMP = "2026-01-01T00:00:00Z"
ROUNDS = 40
EDITORS_AT_ONCE = 2


@dataclass
class Reply:
    """One HTTP answer: status, lower-cased headers, raw body, and the seconds it took.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#silent-connections
    """

    status: int
    headers: dict
    body: bytes
    seconds: float

    def json(self):
        """Decode the body as JSON; return None when it is not JSON.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#silent-connections
        """
        try:
            return json.loads(self.body)
        except ValueError:
            return None


def try_request(method, path, *, base=BASE_URL, token=None, payload=None, timeout=15.0):
    """Send one request on a fresh connection; return None when nothing answers, else a timed `Reply`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#silent-connections
    """
    parts = urlsplit(base)
    headers = {}
    body = None
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    if payload is not None:
        body = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    started = time.monotonic()
    conn = http.client.HTTPConnection(parts.hostname, parts.port or 80, timeout=timeout)
    try:
        conn.request(method, path, body=body, headers=headers)
        resp = conn.getresponse()
        data = resp.read()
        return Reply(resp.status, {k.lower(): v for k, v in resp.getheaders()}, data, time.monotonic() - started)
    except (OSError, http.client.HTTPException):
        return None
    finally:
        conn.close()


def request(method, path, **kwargs):
    """Send one request and fail the test when nothing answers.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#silent-connections
    """
    reply = try_request(method, path, **kwargs)
    assert reply is not None, f"no HTTP answer from {kwargs.get('base', BASE_URL)}{path}"
    return reply


def wait_for_status(path, status, *, base=BASE_URL, limit=START_LIMIT_SECONDS):
    """Poll a path until it answers `status` or the limit passes; return the last reply.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#acceptance-criteria
    """
    deadline = time.monotonic() + limit
    reply = None
    while time.monotonic() < deadline:
        reply = try_request("GET", path, base=base, timeout=5.0)
        if reply is not None and reply.status == status:
            return reply
        time.sleep(1)
    return reply


@contextlib.contextmanager
def silent_connections(count, base):
    """Hold `count` connections to `base` open without sending a byte, and let the server take them up.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#silent-connections
    """
    parts = urlsplit(base)
    held = []
    try:
        for _ in range(count):
            held.append(socket.create_connection((parts.hostname, parts.port or 80), timeout=5))
        time.sleep(SETTLE_SECONDS)
        yield held
    finally:
        for sock in held:
            sock.close()


def get_together(path, base, count):
    """Ask for `path` `count` times at the same moment, each on its own connection; return the replies in order.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#silent-connections
    """
    start = threading.Barrier(count)
    replies = [None] * count

    def one(index):
        """Wait for the others, then ask for the page and keep the reply.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#silent-connections
        """
        start.wait(timeout=10)
        replies[index] = try_request("GET", path, base=base, timeout=45.0)

    threads = [threading.Thread(target=one, args=(i,)) for i in range(count)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=60)
    return replies


def assert_page_is_quick_with(silent, base, path, pages=1):
    """Given the service is up and answers fast alone, hold `silent` silent connections and time `pages` requests.

    The Given is checked first, so a slow cold start is not blamed on the connections.
    With more than one page, they are asked for at the same moment and every one must be quick.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#silent-connections
    """
    alone = wait_for_status(path, 200, base=base)
    got = "no answer" if alone is None else alone.status
    assert alone is not None and alone.status == 200, f"Given failed: {base}{path} gave {got}"
    warm = request("GET", path, base=base)
    assert warm.seconds < PAGE_LIMIT_SECONDS, (
        f"Given failed: {path} took {warm.seconds:.2f} s with no silent connection"
    )
    with silent_connections(silent, base):
        replies = get_together(path, base, pages)
    for reply in replies:
        assert reply is not None, f"{path} got no answer with {silent} silent connection(s) open"
        assert reply.status == 200, f"{path} answered {reply.status} with {silent} silent connection(s) open"
        assert reply.seconds < PAGE_LIMIT_SECONDS, (
            f"{base}{path} took {reply.seconds:.2f} s with {silent} silent connection(s) open; "
            f"the limit is {PAGE_LIMIT_SECONDS} s"
        )


def test_i115_ac1_one_silent_connection_does_not_delay_the_main_app():
    """I115-AC1: with one silent connection open, `/brand/` answers 200 in under one second.

    Planted fault: the single plain worker, which `entrypoint.sh` started before this issue.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#silent-connections
    """
    assert_page_is_quick_with(GIVEN_SILENT, BASE_URL, "/brand/")


def test_i115_ac2_six_silent_connections_do_not_delay_the_main_app():
    """I115-AC2: with six silent connections open, `/brand/` answers 200 in under one second.

    Planted fault: the single plain worker.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#silent-connections
    """
    assert_page_is_quick_with(SIX_SILENT, BASE_URL, "/brand/")


def test_i115_ac3_six_silent_connections_do_not_delay_the_auth_service():
    """I115-AC3: with six silent connections open, the auth service's `/healthz/` answers 200 in under one second.

    Planted fault: the two plain workers the auth service started with before this issue.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    assert_page_is_quick_with(SIX_SILENT, AUTH_URL, "/healthz/")


def test_i115_ac4_the_written_limit_holds_on_both_services():
    """I115-AC4: with the written limit of silent connections open, 8 pages asked for together answer in under 1 s.

    The limit is one fewer than a worker's threads, so even when every silent
    connection is taken by one worker, that worker keeps a thread free. One page
    can be answered by that free thread, even on workers of 8 threads, so 8 are
    asked for together on each service: they need more threads than the faulty
    setting has left. Planted fault: `--threads` lowered to 8, which holds six
    but not the written limit.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d42-silent-connections-meet-threads-and-the-limit-is-written-down
    """
    assert_page_is_quick_with(WRITTEN_LIMIT, BASE_URL, "/brand/", pages=PAGES_AT_ONCE)
    assert_page_is_quick_with(WRITTEN_LIMIT, AUTH_URL, "/healthz/", pages=PAGES_AT_ONCE)


def run(args, *, stdin=None, cwd=REPO_ROOT, timeout=600):
    """Run a command and return the finished process; never raises on a non-zero exit.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#rules-for-the-build
    """
    try:
        return subprocess.run(args, cwd=cwd, input=stdin, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return subprocess.CompletedProcess(args, 255, "", str(exc))


def compose(*args, stdin=None):
    """Run `docker compose` from the repository root.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#rules-for-the-build
    """
    return run(["docker", "compose", *args], stdin=stdin)


def explain(done):
    """Describe a finished command for an assertion message.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#rules-for-the-build
    """
    return f"{' '.join(str(a) for a in done.args)} exited {done.returncode}: {(done.stdout + done.stderr)[-800:]}"


def brand_row(pk, slug, name, short):
    """Return the fixture row of one brand, with fixed values in every column.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#planting-rows-in-a-test
    """
    return {
        "model": "catalog.brand",
        "pk": pk,
        "fields": {
            "wp_post_id": 3000 + pk,
            "name": name,
            "slug": slug,
            "industry": 1,
            "body_html": f"<p>{name} body.</p>",
            "body_text": f"{name} body.",
            "short_description": short,
            "website_url": f"https://{slug}.example.com/",
            "founded_year": 1990 + pk,
            "headquarters": ORIGINAL_HEADQUARTERS,
            "wp_average_rating": None,
            "seo_title": f"{name} SEO title",
            "seo_description": f"{name} SEO description",
            "published_at": STAMP,
            "created_at": STAMP,
            "updated_at": STAMP,
        },
    }


def plant_brand():
    """Empty the catalog and plant one industry and two brands, `acme-insurance` and `beta-insurance`.

    Every column of both brands has a value, so a save that writes one it
    should not is seen. As module 200's tests do.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#planting-rows-in-a-test
    """
    rows = [
        {
            "model": "catalog.industry",
            "pk": 1,
            "fields": {"wp_term_id": 1001, "name": "Insurance", "slug": "insurance"},
        },
        brand_row(1, SLUG, ORIGINAL_NAME, ORIGINAL_SHORT),
        brand_row(2, SECOND_SLUG, SECOND_NAME, SECOND_SHORT),
    ]
    done = compose(
        "exec",
        "-T",
        "web",
        "sh",
        "-c",
        "python manage.py flush --noinput && python manage.py loaddata --format=json -",
        stdin=json.dumps(rows),
    )
    assert done.returncode == 0, f"Given failed: the brand could not be planted: {explain(done)}"


def stored_brand(slug=SLUG):
    """Return every column of the brand `slug` as a dict, read from the database.

    The list endpoint does not show every column, so the row is read with the
    Django shell inside `web`, as module 200's tests do. The columns are the
    model's own, so a column added later is read back too.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#planting-rows-in-a-test
    """
    script = (
        "import json\n"
        "from catalog.models import Brand\n"
        f"b = Brand.objects.get(slug={slug!r})\n"
        "print(json.dumps({f.attname: getattr(b, f.attname) for f in Brand._meta.concrete_fields}, default=str))\n"
    )
    done = compose("exec", "-T", "web", "python", "manage.py", "shell", "--no-imports", "-c", script)
    assert done.returncode == 0, f"could not read the brand: {explain(done)}"
    return json.loads(done.stdout.strip().splitlines()[-1])


_ACCOUNT = {}


def editor_token():
    """Make one editor account with module 310's `create_account`, log in, and return its access token.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    if "token" not in _ACCOUNT:
        username = f"i115-editor-{secrets.token_hex(5)}"
        password = f"Pw-{secrets.token_urlsafe(18)}"
        done = compose(
            "exec",
            "-T",
            "auth",
            "python",
            "manage.py",
            "create_account",
            username,
            "--role",
            "editor",
            stdin=password + "\n",
        )
        assert done.returncode == 0, f"Given failed: create_account did not run: {explain(done)}"
        assert any(_is_uuid(w) for w in done.stdout.split()), f"Given failed: no uuid printed: {done.stdout[-300:]!r}"
        reply = request("POST", "/api/token/", base=AUTH_URL, payload={"username": username, "password": password})
        assert reply.status == 200, f"Given failed: login gave {reply.status}: {reply.body[:200]!r}"
        _ACCOUNT["token"] = (reply.json() or {})["access"]
    return _ACCOUNT["token"]


def _is_uuid(word):
    """Return whether `word` is a UUID in its usual form.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ah
    """
    try:
        return str(uuid.UUID(word)) == word.lower()
    except ValueError:
        return False


def save_together(token, saves):
    """Send one `PATCH` per `(slug, text)` pair at the same moment, each in its own thread; return the replies in order.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ae
    """
    start = threading.Barrier(len(saves))
    replies = [None] * len(saves)

    def one(index):
        """Wait for the others, then send this editor's `PATCH` and keep the reply.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ae
        """
        slug, text = saves[index]
        start.wait(timeout=10)
        replies[index] = try_request("PATCH", f"/api/brands/{slug}/", token=token, payload={"short_description": text})

    threads = [threading.Thread(target=one, args=(i,)) for i in range(len(saves))]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=60)
    return replies


def listed_brands():
    """Return `{slug: (name, short_description)}` for every brand `GET /api/brands/` lists.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#contract
    """
    reply = request("GET", LIST_PATH)
    assert reply.status == 200, f"the list answered {reply.status}"
    return {
        row["slug"]: (row.get("name"), row.get("short_description")) for row in (reply.json() or {}).get("results", [])
    }


def test_i115_ac5_editors_saving_at_once_leave_each_brand_one_whole_text_of_its_own():
    """I115-AC5: four editors save two brands at once, forty times; each brand keeps one whole text of its own.

    Two editors save each brand, so the last write wins on each (decision
    `330.9`), and the two brands are saved at the same moment, so a text kept
    where the threads share it would turn up on the other brand. Never an
    error, never a blend of two texts, never a text of the other brand. The
    names are unchanged and the time of the change moves forward.

    Planted faults: the endpoint joins the new text to the old one, so what is
    stored is neither editor's text; and the view class keeps the text in an
    attribute that every thread shares, so one brand shows another's text.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
    """
    plant_brand()
    token = editor_token()
    first_stamp = stored_brand()["updated_at"]
    for round_number in range(ROUNDS):
        mine = {
            slug: [f"Round {round_number}, {slug}, editor {i}, {secrets.token_hex(6)}." for i in range(EDITORS_AT_ONCE)]
            for slug in (SLUG, SECOND_SLUG)
        }
        saves = [(slug, text) for i in range(EDITORS_AT_ONCE) for slug in mine for text in [mine[slug][i]]]
        statuses = [None if r is None else r.status for r in save_together(token, saves)]
        assert statuses == [200] * len(saves), f"round {round_number}: statuses {statuses}"
        listed = listed_brands()
        for slug, texts in mine.items():
            name, short = listed[slug]
            assert short in texts, f"round {round_number}: {slug} stored {short!r}, which is neither of {texts!r}"
        assert listed[SLUG][0] == ORIGINAL_NAME, f"round {round_number}: the name is now {listed[SLUG][0]!r}"
        assert listed[SECOND_SLUG][0] == SECOND_NAME, (
            f"round {round_number}: the name is now {listed[SECOND_SLUG][0]!r}"
        )
    assert stored_brand()["updated_at"] > first_stamp, "the time of the change did not move"


CHANGER = """
import json, time
from catalog.models import Brand
rows = Brand.objects.filter(slug={slug!r})
print("ready", flush=True)
changes = clobbered = 0
last = {{}}
deadline = time.monotonic() + {seconds}
while time.monotonic() < deadline:
    changes += 1
    last = {{
        "headquarters": "HQ %d" % changes,
        "name": "Name %d" % changes,
        "website_url": "https://changed.example.com/%d" % changes,
    }}
    rows.update(**last)
    time.sleep(0.004)
    row = rows.get()
    if any(getattr(row, column) != value for column, value in last.items()):
        clobbered += 1
print(json.dumps({{"changes": changes, "clobbered": clobbered, "last": last}}))
"""
CHANGER_SECONDS = 10


def test_i115_ac6_a_save_writes_the_short_description_and_its_time_and_nothing_else():
    """I115-AC6: while editors save, no save puts an old headquarters back, and no other column changes.

    The endpoint names the two columns it writes, so a save never puts back an
    old copy of a column it did not mean to touch. Another part of the system, a
    process inside `web`, changes the headquarters every few milliseconds and
    reads each one back while two editors save, and does the same with the name
    and the website address. None may be overwritten. After the saves, every
    other column of the brand except the short description and the time of the
    change is read back and equals what was planted.

    Planted faults: the endpoint saves the whole row, which writes back the
    columns it read a moment before; and a save that also writes the name and
    the website address, with the values it read; and a save that also writes
    the SEO title, which only the read-back of the other columns sees.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
    """
    plant_brand()
    token = editor_token()
    before = stored_brand()
    script = CHANGER.format(slug=SLUG, seconds=CHANGER_SECONDS)
    changer = subprocess.Popen(
        ["docker", "compose", "exec", "-T", "web", "python", "manage.py", "shell", "--no-imports", "-c", script],
        cwd=REPO_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        ready = changer.stdout.readline().strip()
        assert ready == "ready", f"Given failed: the process that changes the headquarters said {ready!r}"
        rounds = 0
        while changer.poll() is None:
            saves = [(SLUG, f"Round {rounds}, editor {i}.") for i in range(EDITORS_AT_ONCE)]
            statuses = [None if r is None else r.status for r in save_together(token, saves)]
            assert statuses == [200] * EDITORS_AT_ONCE, f"round {rounds}: statuses {statuses}"
            rounds += 1
        out, err = changer.communicate(timeout=60)
    finally:
        if changer.poll() is None:
            changer.kill()
    assert changer.returncode == 0, f"the process that changes the headquarters failed: {err[-500:]!r}"
    result = json.loads(out.strip().splitlines()[-1])
    assert result["changes"] > 100 and rounds >= 10, (
        f"Given failed: too little happened together: {result}, {rounds} rounds"
    )
    assert result["clobbered"] == 0, (
        f"{result['clobbered']} of {result['changes']} headquarters were overwritten by a save"
    )
    after = stored_brand()
    for column, value in result["last"].items():
        assert after[column] == value, (
            f"a save changed {column!r}: the last change made it {value!r}, it is {after[column]!r}"
        )
    for column, was in before.items():
        if column not in ("short_description", "updated_at", *result["last"]):
            assert after[column] == was, f"a save changed {column!r}: it was {was!r} and is {after[column]!r}"
    assert after["short_description"].startswith("Round "), f"the short description is {after['short_description']!r}"
