#!/bin/sh
# Start the auth service: make the key pair if none exists, apply migrations,
# then run gunicorn on every interface (decisions 310.2 and 310.8).
# The key pair is made here, at first start, never when the image is built
# (rule B); an existing pair is kept. gunicorn is told 0.0.0.0:8001 because
# left alone it listens on 127.0.0.1, which nothing outside the container can
# reach. Its control socket is off, as the main app's is. Two workers of 16
# threads, as the main app has (decision 100.11), so one slow password check or one
# connection that sends nothing does not hold up every other login (issue #115).
# See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb
# See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bd
# See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d42-silent-connections-meet-threads-and-the-limit-is-written-down
set -eu

python -m accounts.keys ensure

python manage.py migrate --noinput

exec gunicorn config.wsgi:application --bind 0.0.0.0:8001 --workers 2 --threads 16 --no-control-socket
