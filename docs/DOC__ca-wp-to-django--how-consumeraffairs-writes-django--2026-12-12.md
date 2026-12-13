# How ConsumerAffairs Writes Django

**File:** `docs/DOC__ca-wp-to-django--how-consumeraffairs-writes-django--2026-12-12.md`

v1.0.1 | Sat Dec 12 2026 - 04:27 PM (MST)

# Scope and Framing

This document summarizes Python and Django engineering conventions observed in ConsumerAffairs' public open-source repositories (django-eventlog-ca, django-mailchimp, and django-rest-framework-cache). Because these repositories are reusable library forks rather than a production web application, this reference captures observed library standards (tooling, testing, linting, migrations, and packaging) and explicitly separates modern conventions to adopt from legacy fork debt to avoid in a greenfield Django build.

# 1. Modern Standards Observed (Adopt in New Code)

## Runtime and Framework Targets

  - **Django and Python matrix:** Active modernization targets Django 4.2 LTS (Python 3.11–3.12) and Django 5.2 LTS (Python 3.11–3.13), with migrations generated on Django 5.2 (django-eventlog-ca/tox.ini, 0002 migration).
  - **Timezone awareness:** USE_TZ = True with django.utils.timezone.now as model timestamp defaults (django-eventlog-ca/tests/settings.py, eventlog/models.py).

## Testing and Coverage

  - **Test runner and plugins:** pytest>=7.0.0, pytest-django>=4.5.0, and pytest-cov>=4.0.0 (django-eventlog-ca/requirements/requirements-test.txt).
  - **Pytest discipline:** Strict marker enforcement (--strict-markers), concise tracebacks (--tb=short), verbose output (--verbose), and coverage reporting with missing lines (--cov-report=term-missing and --cov-report=html), while excluding migrations from test discovery and coverage (django-eventlog-ca/pytest.ini).
  - **Test clarity:** Descriptive docstrings on test classes and methods, plain assert statements, isolated test settings using in-memory SQLite, and external integrations explicitly disabled in test settings (tests/settings.py, tests/test_models.py).
  - **Schema verification:** Explicit tests checking model indexes and ordering behavior rather than assuming ORM defaults (tests/test_models.py).

## Linting and Formatting

  - **Single-tool gate:** Pinned ruff (ruff==0.11.0) running both ruff check . and ruff format --check . as a dedicated check environment (django-eventlog-ca/tox.ini).
  - **Minimalist toolchain:** No separate Black, Flake8, or isort layers in modernized code, Ruff handles both linting and formatting.

## Models, Queries, and Migrations

  - **Clean relational modeling:** Standard models.Model subclasses with explicit on_delete policies (e.g., models.SET_NULL for nullable user references), Meta.ordering, and modern Meta.indexes definitions (models.Index(fields=[...])) replacing deprecated index_together (eventlog/models.py).
  - **Readable ORM queries:** Standard QuerySet chaining (.filter(), .exclude(), .distinct(), .count()) without unnecessary abstraction (eventlog/stats.py).
  - **Non-destructive migrations:** Committed migrations using migrations.RenameIndex when modernizing index definitions so production databases do not unnecessarily drop and rebuild existing indexes (eventlog/migrations/0002_rename_log_action_timestamp_eventlog_lo_action_f1a503_idx.py).

## Packaging and Dependency Hygiene

  - **Separated requirement sets:** Runtime dependencies and test dependencies split cleanly (requirements-common.txt vs. requirements-test.txt).
  - **Deterministic test environments:** Multi-environment tox configuration using use_frozen_constraints=true and constrain_package_deps=true so package metadata does not override pinned test dependencies (django-eventlog-ca/tox.ini).
  - **Loose library bounds, lightweight metadata:** Reusable libraries avoid overly tight pins on shared dependencies (e.g., requests~=2.0 in django-mailchimp/setup.py) so host applications control exact versions, and isolate package version metadata in a lightweight module (meta.py in django-rest-framework-cache) so build tools can read versions without importing Django.
  - **Greenfield packaging upgrade:** For a new shared Python package, use pyproject.toml with explicit versioning and standalone tests runnable without a Django project, rather than legacy setup.py.

# 2. Legacy Fork Patterns Observed (Do Not Copy)

Several patterns in the public repositories are artifacts of older upstream forks maintained for backward compatibility and should be avoided in new code:

  - **Legacy packaging and test runners:** setup.py, test_suite='tests', and nose/django-nose on Python 3.8–3.9 / Django 2.2–3.2 (django-mailchimp, django-rest-framework-cache). Use pyproject.toml and pytest instead.
  - **Third-party JSONField:** django_extensions.db.fields.json.JSONField (django-eventlog-ca/eventlog/models.py). Use Django's built-in models.JSONField.
  - **Hardcoded concrete User model:** Direct imports of django.contrib.auth.models.User (django-eventlog-ca). Use settings.AUTH_USER_MODEL / get_user_model() within an auth-owning app, or decoupled external user identifiers across service boundaries.
  - **Naive datetimes under USE_TZ = True :** datetime.now() in ORM filters (eventlog/stats.py) and datetime.utcnow() (eventlog/models.py). Always use timezone-aware django.utils.timezone.now().
  - **Redundant indexes:** Combining db_index=True on a field that is already the leading column of a composite B-tree Meta.indexes entry (eventlog/models.py). Define only the indexes required by actual query patterns.
  - **Untested optional branches and timing-sensitive tests:** Skipping test coverage on helper modules (stats.py) or disabled integrations (PUSHER_CONFIG = None), and relying on rapid sequential creation timestamps without explicit timestamps in ordering tests (tests/test_models.py).
  - **Redundant test markers:** Decorating django.test.TestCase subclasses with @pytest.mark.django_db (tests/test_models.py). Choose either clean pytest functions/fixtures with @pytest.mark.django_db or standard TestCase classes consistently.

# 3. Practical Checklist for the Greenfield Build

  - ConsumerAffairs' public libraries target **Python 3.12+ and Django 5.2 LTS**, while Delta proved the destination on **Django 6.1.4, DRF 3.18.3, Python 3.13.18 or 3.14.11, and PostgreSQL 18.7** (see Version Facts in the Delta Live-Fire Audit). The Architect picks the version and pins it, with the reason in the decision log. Whichever it picks, use USE_TZ = True and timezone-aware datetimes everywhere.
  - Enforce **Ruff ( ruff check + ruff format --check )** across both Django services and the shared library.
  - Run **pytest + pytest-django + pytest-cov** (--strict-markers, --tb=short, --cov-report=term-missing) for the Django services, and pure **pytest** (no Django dependency) for the shared package.
  - Commit clean, **non-destructive migrations** with explicit Meta.indexes and database-level unique constraints aligned to actual query and idempotency needs.
  - Package the shared library with **pyproject.toml**, semantic versioning, and loose dependency bounds so host services control their own pinned environment.
