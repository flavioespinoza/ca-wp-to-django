# The auth service image (module 310, decisions 310.1, 310.8, and 310.11).
# Built with the repository root as its context, so the first stage can build the
# shared library's wheel from shared/ and every COPY path starts at the root.
# service-auth is installed from that wheel only (--no-index), at the version
# authservice/requirements.txt pins: a pin the wheel is not fails the build here.
# Every other package comes from a ready-built wheel. No key is made here: the
# key pair is made when the container first starts (rule B), and the two key
# folders are left empty, owned by the user the service runs as.
# See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
# See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ao
FROM python:3.13-slim AS shared-wheel

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_ROOT_USER_ACTION=ignore

WORKDIR /lib

COPY shared/pyproject.toml ./
COPY shared/src ./src
RUN pip wheel --no-deps --wheel-dir /wheels .

FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_ROOT_USER_ACTION=ignore

WORKDIR /app

COPY --from=shared-wheel /wheels /wheels
COPY authservice/requirements.txt /app/requirements.txt
RUN grep -i '^service-auth' requirements.txt > own.txt \
    && grep -iv '^service-auth' requirements.txt > third-party.txt \
    && pip install --no-index --find-links /wheels --no-deps -r own.txt \
    && pip install --only-binary=:all: -r third-party.txt \
    && pip check \
    && rm -rf /wheels own.txt third-party.txt

RUN groupadd --system app && useradd --system --gid app --no-create-home app \
    && mkdir -p /keys/private /keys/public \
    && chown app:app /keys/private /keys/public \
    && chmod 0700 /keys/private \
    && chmod 0755 /keys/public

COPY authservice/manage.py authservice/entrypoint.sh /app/
COPY authservice/config /app/config
COPY authservice/accounts /app/accounts
RUN chmod 0755 /app/entrypoint.sh

USER app

EXPOSE 8001

ENTRYPOINT ["/app/entrypoint.sh"]
