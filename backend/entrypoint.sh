#!/bin/sh
# Start the main app: apply migrations, then run gunicorn on every interface.
# Migrations run first so a fresh database is ready before the first request
# (decision 100.9). gunicorn is told 0.0.0.0:8000 because left alone it
# listens on 127.0.0.1:8000, which nothing outside the container can reach
# (decision 100.5). gunicorn 27's control socket is turned off: nothing here
# uses it, and its default path is under $HOME, which the app user lacks.
# Two workers of 16 threads (decision 100.11): one plain worker serves one connection at
# a time, so a connection that sent nothing held every visitor for 30 seconds (issue
# #115). A thread waits at most 5 seconds for a silent connection; 15 of them never delay
# a page, whichever worker takes them (decision D42).
# See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb
# See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d42-silent-connections-meet-threads-and-the-limit-is-written-down
set -eu

python manage.py migrate --noinput

exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 2 --threads 16 --no-control-socket
