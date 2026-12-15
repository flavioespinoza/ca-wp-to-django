# Build stage for the SCSS stylesheet (module 410, decision 410.13).
FROM node:24.21.0-slim AS css-build

WORKDIR /repo/frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/scss ./scss
COPY frontend/tsconfig.json frontend/vite.config.ts ./
COPY frontend/src ./src
RUN npm run build:css && npm run build:js

# Module 330 (decision 330.12): a first stage builds the shared library's wheel
# from shared/, and service-auth is installed from that wheel only (--no-index),
# at the version backend/requirements.txt pins; a pin the wheel is not fails the
# build. No key is made or copied here, and no key folder is created: the public
# key arrives at run time through a read-only volume.
# See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
FROM python:3.13-slim AS shared-wheel

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_ROOT_USER_ACTION=ignore

WORKDIR /lib

COPY shared/pyproject.toml ./
COPY shared/src ./src
RUN pip wheel --no-deps --wheel-dir /wheels .

# The main app image (module 100, decision 100.4; staticfiles collected at build, decision 410.13).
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

COPY --from=shared-wheel /wheels /wheels
COPY backend/requirements.txt /app/requirements.txt
RUN grep -i '^service-auth' requirements.txt > own.txt \
    && grep -iv '^service-auth' requirements.txt > third-party.txt \
    && pip install --no-index --find-links /wheels --no-deps -r own.txt \
    && pip install --only-binary=:all: -r third-party.txt \
    && pip check \
    && rm -rf /wheels own.txt third-party.txt

RUN groupadd --system app && useradd --system --gid app --no-create-home app

COPY backend/manage.py backend/entrypoint.sh /app/
COPY backend/config /app/config
COPY backend/catalog /app/catalog
COPY --from=css-build /repo/frontend/dist/main.css /app/static/catalog/main.css
COPY --from=css-build /repo/frontend/dist/brand-list.js /app/static/catalog/brand-list.js

RUN DJANGO_SECRET_KEY=build-only-collectstatic \
    DJANGO_ALLOWED_HOSTS=localhost \
    WEB_DB_HOST=localhost \
    WEB_DB_NAME=web \
    WEB_DB_USER=web \
    WEB_DB_PASSWORD=web \
    AUTH_TOKEN_ISSUER=build-only \
    AUTH_TOKEN_AUDIENCE=build-only \
    python manage.py collectstatic --noinput && \
    chown -R app:app /app/staticfiles && \
    chmod 0755 /app/entrypoint.sh

USER app

EXPOSE 8000

ENTRYPOINT ["/app/entrypoint.sh"]
