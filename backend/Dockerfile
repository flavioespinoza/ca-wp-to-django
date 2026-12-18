# The brand list's script (module 420, decision 420.3): TypeScript, so Vite builds it, on Node.
# The stylesheet does not pass through here.
FROM node:24.21.0-slim AS js-build

WORKDIR /frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/tsconfig.json frontend/vite.config.ts ./
COPY frontend/src ./src
RUN npm run build:js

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
FROM python:3.13-slim AS app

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

# The stylesheet (module 400, decisions 400.2 and 400.3). Django compiles it, here and
# for the README's command: the compose service `frontend` runs this same stage. The
# compiler is installed in this stage only, so the final image never holds it, and an
# error in the SCSS fails the build at the compile step.
# See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#the-compile-command
FROM app AS css-build

# The settings refuse to load without these; nothing in this stage uses a key or a database.
ENV ENVIRONMENT=production \
    DJANGO_SECRET_KEY=build-only-compile-scss \
    DJANGO_ALLOWED_HOSTS=localhost \
    WEB_DB_HOST=localhost \
    WEB_DB_NAME=web \
    WEB_DB_USER=web \
    WEB_DB_PASSWORD=web \
    AUTH_TOKEN_ISSUER=build-only \
    AUTH_TOKEN_AUDIENCE=build-only

COPY backend/requirements-scss.txt /app/requirements-scss.txt
RUN pip install --only-binary=:all: -r requirements-scss.txt && pip check

COPY frontend/scss /frontend/scss
RUN python manage.py compile_scss
CMD ["python", "manage.py", "compile_scss"]

# The stylesheet's tests (module 400): the same compiler, with Node's test runner and
# postcss beside it. Only `FRONTEND_TARGET=test` builds this stage.
FROM css-build AS css-test

ENV MANAGE_PY=/app/manage.py
COPY --from=js-build /usr/local/bin/node /usr/local/bin/node
COPY --from=js-build /frontend/node_modules /frontend/node_modules
COPY reference/theme.css /reference/theme.css
COPY frontend/tests /frontend/tests
CMD ["sh", "-c", "python manage.py compile_scss && node --test /frontend/tests/acceptance/test-i31-module-400-scss.test.mjs /frontend/tests/acceptance/test-i185-scss-guard.test.mjs"]

FROM app

COPY --from=css-build /frontend/dist/main.css /app/static/catalog/main.css
COPY --from=js-build /frontend/dist/brand-list.js /app/static/catalog/brand-list.js

RUN ENVIRONMENT=production \
    DJANGO_SECRET_KEY=build-only-collectstatic \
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
