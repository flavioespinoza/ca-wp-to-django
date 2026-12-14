# The shared library's test images (module 300, decision 300.15). Two targets:
#   core -- the package and its core tests, where Django is not installed
#   drf  -- the same, with the extra "drf" (Django and Django REST Framework)
# The package is built to a wheel and installed from it, as a service would install it
# (decision 300.14). Every test package is pinned, and every one is taken from a ready-built
# wheel (--only-binary), so the image never compiles cryptography.
# Built with this folder, shared/, as its context.
# See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
FROM python:3.13-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_ROOT_USER_ACTION=ignore

WORKDIR /lib

COPY pyproject.toml ./
COPY src ./src
RUN pip wheel --no-deps --wheel-dir /wheels .

RUN pip install --only-binary=:all: \
    PyJWT==2.15.1 cryptography==51.0.1 cffi==2.1.1 pycparser==3.12 \
    pytest==9.2.0 iniconfig==2.3.1 packaging==26.4 pluggy==1.7.0 Pygments==2.21.0

COPY tests ./tests

FROM base AS core
RUN pip install --no-deps /wheels/service_auth-*.whl && pip check
CMD ["sh", "-c", "pip freeze && python -m pytest -q tests/core -k 'not i35_ac21'"]

FROM base AS drf
RUN pip install --only-binary=:all: Django==6.1.4 djangorestframework==3.18.3 asgiref==3.13.0 sqlparse==0.6.1 \
    && pip install --no-deps /wheels/service_auth-*.whl && pip check
CMD ["sh", "-c", "pip freeze && python -m pytest -q tests/drf"]
