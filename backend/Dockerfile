# The main app image (module 100, decision 100.4).
# Built with the repository root as its context, so every COPY path starts at
# the root. Packages are installed while the image is built, never when the
# container starts, and the process runs as a user that is not root.
# See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aq
# See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ar
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY backend/requirements.txt /app/requirements.txt
RUN pip install -r /app/requirements.txt

RUN groupadd --system app && useradd --system --gid app --no-create-home app

COPY backend/manage.py backend/entrypoint.sh /app/
COPY backend/config /app/config
COPY backend/catalog /app/catalog
RUN chmod 0755 /app/entrypoint.sh

USER app

EXPOSE 8000

ENTRYPOINT ["/app/entrypoint.sh"]
