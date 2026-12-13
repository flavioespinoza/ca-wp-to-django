#!/bin/sh
# Start the main app: apply migrations, then run gunicorn on every interface.
# Migrations run first so a fresh database is ready before the first request
# (decision 100.9). gunicorn is told 0.0.0.0:8000 because left alone it
# listens on 127.0.0.1:8000, which nothing outside the container can reach
# (decision 100.5). gunicorn 27's control socket is turned off: nothing here
# uses it, and its default path is under $HOME, which the app user lacks.
# See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb
set -eu

python manage.py migrate --noinput

exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --no-control-socket
