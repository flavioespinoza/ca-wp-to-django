#!/usr/bin/env python3
"""measure.py -- time one page while some connections to the same port stay open and silent (issue #115).

Run it inside a container, against a gunicorn that was started by hand on a spare port, so a
setting can be tried without rebuilding the image:

    docker compose exec -T web python - 127.0.0.1:8100 /brand/ 1 6 20 < scripts/idle-connections/measure.py

The arguments are `host:port`, the path to ask for, and then the numbers of silent connections to try.
Each number is tried `MEASURE_TRIES` times (5 if it is not set). For each number the script prints
three things: the slowest answer in seconds, the fastest answer in seconds, and how many of the tries
got a 200 answer in under 1 second. When the number is more than the server holds without a delay,
the slowest answer is long (several seconds, or no answer at all). The largest number that never gets
a long answer is the limit that the decision log writes down.

Standard library only, so it runs in the image as it is.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d42-silent-connections-meet-threads-and-the-limit-is-written-down
"""

import http.client
import os
import socket
import sys
import time

TRIES = int(os.environ.get("MEASURE_TRIES", "5"))
SETTLE_SECONDS = 1.0
PATIENCE_SECONDS = 45.0
FAST_SECONDS = 1.0


def time_one_page(host, port, path):
    """Ask for `path` on a fresh connection; return `(status, seconds)`, status 0 when nothing answered.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d42-silent-connections-meet-threads-and-the-limit-is-written-down
    """
    started = time.monotonic()
    conn = http.client.HTTPConnection(host, port, timeout=PATIENCE_SECONDS)
    try:
        conn.request("GET", path)
        status = conn.getresponse().status
    except (OSError, http.client.HTTPException):
        status = 0
    finally:
        conn.close()
    return status, time.monotonic() - started


def try_with_silent(host, port, path, silent):
    """Open `silent` connections that send nothing, wait a moment, then time the page once.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d42-silent-connections-meet-threads-and-the-limit-is-written-down
    """
    held = [socket.create_connection((host, port), timeout=5) for _ in range(silent)]
    try:
        time.sleep(SETTLE_SECONDS)
        return time_one_page(host, port, path)
    finally:
        for sock in held:
            sock.close()


def main(argv):
    """Print one line for each number of silent connections named on the command line.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d42-silent-connections-meet-threads-and-the-limit-is-written-down
    """
    address, path, counts = argv[1], argv[2], [int(n) for n in argv[3:]]
    host, port = address.rsplit(":", 1)
    for silent in counts:
        runs = [try_with_silent(host, int(port), path, silent) for _ in range(TRIES)]
        seconds = [s for _, s in runs]
        fast = sum(1 for status, s in runs if status == 200 and s < FAST_SECONDS)
        print(f"silent={silent:<3} slowest={max(seconds):6.2f}s fastest={min(seconds):6.2f}s fast_and_200={fast}/{TRIES}", flush=True)
        time.sleep(8)  # let the server close the silent connections of this round before the next
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
