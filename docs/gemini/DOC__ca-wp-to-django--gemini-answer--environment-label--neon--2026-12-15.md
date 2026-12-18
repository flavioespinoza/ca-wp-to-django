# **Neon — Django Environment Label Research**

**Date:** December 15, 2026  
**Stack Context:** Django 6.1, Python 3.13, Gunicorn, WhiteNoise, Docker Compose, server-rendered templates, one React bundle built by Vite 8, plus a separate unchanged WordPress site compared side by side.

# **1. Recommendation (Five Lines)**

1.  **Name:** Use ENVIRONMENT (or DJANGO_ENV if you want explicit Django namespacing in a multi-service Docker Compose stack); avoid ENV (POSIX shell startup collision) and do not overload SENTRY_ENVIRONMENT as the app's primary variable.
2.  **Values:** Use development, preview, and production for Django (and pass the same value to Sentry if used); on the separate WordPress site, do **not** put "existing" into WP_ENVIRONMENT_TYPE—use a custom constant/env var for the "existing" watermark because WordPress silently resets unlisted values to 'production'.
3.  **When missing:** Refuse to start at boot (ImproperlyConfigured) rather than assuming development or silently assuming production, while keeping DEBUG independently defaulting to False.
4.  **When wrong (misspelled or unlisted):** Refuse to start at boot (ImproperlyConfigured) by validating against an explicit allowlist of the three allowed values.
5.  **How to show it:** Use a small custom Django context processor and base-template snippet (not a third-party admin-only banner package), rendered on all non-production environments with pointer-events: none, @media print { display: none !important; }, non-disruptive ARIA (aria-hidden="true" only if decorative/duplicated; otherwise plain text or role="note"—never role="status" or role="banner"), and hidden via screenshot-tool CSS (stylePath / percyCSS) in visual regression tests.

## **Where the Proposal Matches Convention and Where It Differs**

  - **Matches convention:** Using a single label variable purely for display/identification while keeping DEBUG, ALLOWED_HOSTS, SECRET_KEY, and backing-service settings independent aligns with [The Twelve-Factor App (III. Config)](https://12factor.net/config) and [Node.js's own guidance on NODE_ENV](https://nodejs.org/learn/getting-started/nodejs-the-difference-between-development-and-production). The value set (development, preview, production) matches [Vercel's VERCEL_ENV](https://vercel.com/docs/environment-variables/system-environment-variables). Using ENVIRONMENT has no confirmed collision with Django, POSIX, Gunicorn, WhiteNoise, Vite, Vercel, Heroku, or Render, and appears in Django community examples such as [Fly.io Django Beats](https://fly.io/django-beats/dry-template-rendering-with-context-processors/).
  - **Differs from convention:** Django has no built-in NODE_ENV equivalent—it uses DJANGO_SETTINGS_MODULE and DEBUG. Most Django/PaaS ecosystems (Heroku, Sentry examples, WordPress, django-environ) use staging rather than preview (which comes from Vercel/PR-preview workflows). Treating the label as a master switch for behavior (the Node.js NODE_ENV habit) would violate Twelve-Factor config principles; keeping it strictly as a label resolves that tension. Finally, WordPress's built-in WP_ENVIRONMENT_TYPE rejects "existing" and falls back to 'production', so the WordPress comparison label must be stored separately.

# **2. Research Answers**

## **1. Does Django have a built-in equivalent of** **NODE_ENV****? What do** **DJANGO_SETTINGS_MODULE****,** **DEBUG****, and** **manage.py check --deploy** **each do, and what does Django's deployment checklist say?**

### **Official Documentation**

  - **No built-in** **NODE_ENV** **equivalent:** Django 6.1 documentation is live at [Django 6.1 Documentation](https://docs.djangoproject.com/en/6.1/) (no date shown; © 2005–2026 Django Software Foundation). Django does not define a single built-in environment-mode variable like NODE_ENV. Instead, it separates module selection (DJANGO_SETTINGS_MODULE) from debug behavior (DEBUG).
  - **DJANGO_SETTINGS_MODULE****:** Per [Django 6.1 Settings Topic Guide](https://docs.djangoproject.com/en/6.1/topics/settings/) (no date shown), DJANGO_SETTINGS_MODULE specifies the Python dotted import path to the settings module (e.g., mysite.settings), which must be on sys.path. Django first loads defaults from django/conf/global_settings.py and then overrides them with the specified module. You must use either DJANGO_SETTINGS_MODULE or settings.configure()—not both, and not neither. Per [Django 6.1 django-admin and manage.py Reference](https://docs.djangoproject.com/en/6.1/ref/django-admin/) (no date shown), manage.py sets DJANGO_SETTINGS_MODULE to your project's settings.py, and --settings overrides it on the CLI. Per [Django 6.1 WSGI Deployment Guide](https://docs.djangoproject.com/en/6.1/howto/deployment/wsgi/) (no date shown), the default wsgi.py also falls back to mysite.settings if DJANGO_SETTINGS_MODULE is unset.
  - **DEBUG****:** Per [Django 6.1 Settings Reference](https://docs.djangoproject.com/en/6.1/ref/settings/) (no date shown), DEBUG defaults to False in global_settings.py, though django-admin startproject sets DEBUG = True in the generated settings.py for convenience. When True, Django shows detailed tracebacks and settings metadata on errors (filtering out names containing 'API', 'KEY', 'PASS', 'SECRET', 'SIGNATURE', or 'TOKEN'), records every SQL query in memory (which rapidly consumes memory in production), and allows ['.localhost', '127.0.0.1', '[::1]'] when ALLOWED_HOSTS is empty. When False, ALLOWED_HOSTS must be populated or every request returns HTTP 400 (SuspiciousOperation), the cached template loader (django.template.loaders.cached.Loader) is enabled automatically, and HTTP 500 errors go to AdminEmailHandler.
  - **manage.py check --deploy****:** Per [Django 6.1 django-admin Reference](https://docs.djangoproject.com/en/6.1/ref/django-admin/) (no date shown) and [Django 6.1 System Check Reference](https://docs.djangoproject.com/en/6.1/ref/checks/) (no date shown), check --deploy runs standard system checks plus deployment-only security and configuration checks. Its --fail-level option defaults to ERROR, meaning WARNING-level security checks (most security.W* checks) do not return a non-zero exit code unless --fail-level WARNING is passed. Django explicitly states that security checks are an automated low-hanging-fruit checklist, not a full security audit. Verified Django 6.1 deploy checks include security.W001–W025 and E023/E024 (checking SecurityMiddleware, XFrameOptionsMiddleware, CsrfViewMiddleware, HSTS, SECURE_SSL_REDIRECT, SECRET_KEY length/entropy/django-insecure- prefix, SECRET_KEY_FALLBACKS, SESSION_COOKIE_SECURE/HTTPONLY, CSRF_COOKIE_SECURE, DEBUG = True, X_FRAME_OPTIONS, ALLOWED_HOSTS, SECURE_REFERRER_POLICY, SECURE_CROSS_ORIGIN_OPENER_POLICY), mail.E001 (new/updated for Django 6.1 MAILERS catching development-only email backends), and async.E001 (catching DJANGO_ALLOW_ASYNC_UNSAFE in deployment).
  - **Django 6.1 Deployment Checklist:** Per [Django 6.1 Deployment Checklist](https://docs.djangoproject.com/en/6.1/howto/deployment/checklist/) (no date shown):
      
      - Run manage.py check --deploy against production settings and use a production WSGI/ASGI server instead of runserver.
      - **Critical settings:** Keep SECRET_KEY large, random, unique to production, and outside version control (load from an env var such as os.environ["SECRET_KEY"] or file; use SECRET_KEY_FALLBACKS for rotation); Django refuses to start if SECRET_KEY is empty. Never enable DEBUG = True in production.
      - **Environment-specific settings:** Set ALLOWED_HOSTS (and reject unknown hosts at the front-end web server); configure production CACHES (replacing per-process LocMemCache) and DATABASES with restricted network access and backups; configure MAILERS (introduced in Django 6.1, deprecating EMAIL_BACKEND), DEFAULT_FROM_EMAIL, and SERVER_EMAIL; set STATIC_ROOT/STATIC_URL and MEDIA_ROOT/MEDIA_URL (ensuring untrusted media uploads are never executed by the web server).
      - **HTTPS and security:** Enforce site-wide HTTPS, set CSRF_COOKIE_SECURE = True and SESSION_COOKIE_SECURE = True, and configure HSTS and security headers.
      - **Performance and error reporting:** Tune CONN_MAX_AGE and session storage; configure LOGGING, ADMINS/MANAGERS, custom error templates (400.html, 403.html, 404.html, 500.html), and consider an error-monitoring service such as Sentry because email error reporting does not scale.

### **Blog / Forum / Community**

  - Django core contributor Adam Johnson contrasts Django with Flask in [Django versus Flask with Single-File Applications](https://adamj.eu/tech/2019/04/03/django-versus-flask-with-single-file-applications/) (2019-04-03): whereas Flask historically used FLASK_ENV=development, Django only checks the DEBUG setting to activate development mode, leaving projects to decide whether to use separate settings modules or environment variables.

## **2. Which variable name is most used and least likely to collide:** **ENVIRONMENT****,** **DJANGO_ENV****,** **APP_ENV****,** **ENV****, or** **SENTRY_ENVIRONMENT****? What do cookiecutter-django, Sentry, Vercel, Heroku, and Render do?**

### **Official Documentation**

  - **Cookiecutter Django:** Per [Cookiecutter Django Settings Documentation](https://cookiecutter-django.readthedocs.io/en/latest/1-getting-started/settings.html) (v2026.49.4, no date shown), Cookiecutter Django splits settings into base, local, and production modules selected via DJANGO_SETTINGS_MODULE, and uses SENTRY_ENVIRONMENT (defaulting to 'production') for Sentry tagging. It does not define ENVIRONMENT, DJANGO_ENV, APP_ENV, or ENV as a core setting.
  - **Sentry:** Per [Sentry Python SDK Environments Documentation](https://docs.sentry.io/platforms/python/configuration/environments/) (Last updated: July 1, 2026) and [Sentry Python SDK Options Documentation](https://docs.sentry.io/platforms/python/configuration/options/) (Last updated: December 14, 2026), Sentry reads SENTRY_ENVIRONMENT automatically when environment is not passed to sentry_sdk.init(...), defaulting to production. The value is case-sensitive, freeform, max 64 characters, and cannot contain newlines, spaces, forward slashes, or the string "None".
  - **Vercel:** Per [Vercel System Environment Variables](https://vercel.com/docs/environment-variables/system-environment-variables) (Last updated: July 15, 2026), Vercel automatically sets VERCEL_ENV (both build and runtime) to production, preview, or development, and VERCEL_TARGET_ENV to production, preview, development, or a custom environment name.
  - **Heroku:** Per [Heroku Managing Multiple Environments for an App](https://devcenter.heroku.com/articles/multiple-environments) (Last updated: October 20, 2025) and [Heroku Configuration and Config Vars](https://devcenter.heroku.com/articles/config-vars) (Last updated: October 1, 2025), Heroku does not inject a generic environment-name variable for Python/Django apps; it recommends running staging and production as separate Heroku apps with per-app config vars (and warns that for Ruby/Rails, staging should still use RAILS_ENV=production or RACK_ENV=production to minimize surprises).
  - **Render:** Per [Render Default Environment Variables](https://render.com/docs/environment-variables) (no date shown), Render sets RENDER=true, IS_PULL_REQUEST ("true" or "false"), RENDER_GIT_BRANCH, and RENDER_SERVICE_NAME across all runtimes. For Node.js it sets NODE_ENV=production (runtime only) and for Ruby RAILS_ENV=production, but for Python 3 and Docker it sets **no** environment-name variable.
  - **POSIX / Bash collision with** **ENV****:** Per [The Open Group Base Specifications Issue 8 (IEEE Std 1003.1-2024), Chapter 8: Environment Variables](https://pubs.opengroup.org/onlinepubs/9699919799/basedefs/V1_chap08.html) (Copyright 2001–2024) and [GNU Bash Reference Manual: Bash Startup Files](https://www.gnu.org/software/bash/manual/html_node/Bash-Startup-Files.html) (no date shown), ENV is a reserved POSIX shell variable: interactive POSIX shells (including sh and Bash invoked as sh or with --posix) expand $ENV and execute the file at that path on startup. Setting ENV=development or ENV=production in a container environment directly collides with POSIX shells.
  - **PHP ecosystem (****APP_ENV****):** Per [Symfony Configuration Documentation](https://symfony.com/doc/current/configuration.html) (Symfony 8.2, no date shown) and [Laravel Configuration Documentation](https://laravel.com/docs/5.5/configuration) (Laravel 5.5 docs; note older version banner, no date shown), APP_ENV is the standard environment variable in Symfony and Laravel. Notably, Symfony 8 also separates configuration environment (APP_ENV=prod) from deployment label (APP_RUNTIME_ENV=staging) so the same compiled production configuration can run on staging servers while still knowing where it is deployed.
  - **django-environ** **example:** [django-environ Tips Documentation](https://django-environ.readthedocs.io/en/latest/tips.html) (no date shown) uses APP_ENV in its choices example (env.str("APP_ENV", choices=("dev", "prod", "staging"))).

### **Blog / Forum / Community**

  - In [Fly.io Django Beats: DRY Template Rendering with Context Processors](https://fly.io/django-beats/dry-template-rendering-with-context-processors/) (May 11, 2023), Django Fellow Mariusz Felisiak uses ENVIRONMENT = "staging" as the Django setting name for a site-wide environment banner.
  - In [Twelve-Factor Methodology Applied to a Django App](https://hector.dev/2021/03/16/twelve-factor-methodology-applied-to-a-django-app/) (March 16, 2021), Hector Castro uses DJANGO_ENV in Docker Compose examples.
  - **Collision verdict:** ENV has a confirmed POSIX shell collision and should not be used. SENTRY_ENVIRONMENT is vendor-specific and couples UI labeling to Sentry. ENVIRONMENT, APP_ENV, and DJANGO_ENV have no confirmed collisions with Django, Python, Gunicorn, WhiteNoise, Vite, POSIX, Vercel, Heroku, or Render. DJANGO_ENV is the most explicitly namespaced in a multi-service Docker Compose stack; ENVIRONMENT is widely understood and matches the team's proposal.

## **3. The Twelve-Factor App warns against grouping settings into named environments. How do respected sources square that with a simple label? Is it right to use the name only as a label and keep separate variables for** **DEBUG****, hosts, and secrets?**

### **Official Documentation**

  - **What Twelve-Factor says:** [The Twelve-Factor App — III. Config](https://12factor.net/config) (Last updated: 2017) explicitly warns against batching configuration into named environment groups (like Rails's development, test, production), arguing it does not scale cleanly as deploys multiply (staging, qa, joes-staging), creating a combinatorial explosion of brittle config. Instead, *"env vars are granular controls, each fully orthogonal to other env vars. They are never grouped together as 'environments', but instead are independently managed for each deploy."*
  - **Node.js official docs agree with Twelve-Factor:** [Node.js Learn: The difference between development and production](https://nodejs.org/learn/getting-started/nodejs-the-difference-between-development-and-production) (no date shown) includes a dedicated section titled **"Why is** **NODE_ENV** **considered an antipattern?"** It explains that branching code on NODE_ENV (development, staging, production) makes staging differ from production and breaks reliable testing, concluding that setting NODE_ENV to anything other than production in deployed environments is an antipattern and pointing to Twelve-Factor methodology.
  - **Symfony's explicit separation of config mode vs. deployment label:** [Symfony Configuration Documentation](https://symfony.com/doc/current/configuration.html) (Symfony 8.2, no date shown) formalizes the exact distinction by separating APP_ENV=prod (how the app behaves) from APP_RUNTIME_ENV=staging (*"names the place where the application is deployed... independent of the configuration environment, so you can run the* *prod* *configuration on several servers and still tell them apart"*).
  - **Heroku's parity guidance:** [Heroku Managing Multiple Environments](https://devcenter.heroku.com/articles/multiple-environments) (Last updated: October 20, 2025) similarly instructs running staging with production framework flags (RAILS_ENV=production) while changing backing-service credentials independently via config vars.

### **Blog / Forum / Community**

  - **Matt Layman** in [12-factor Django apps](https://mattlayman.com/blog/12-factor-django-apps) (2017-03-07) advocates wiring each Django setting (SECRET_KEY, database, etc.) directly to its own environment variable so every deploy is configured orthogonally without baking environment groups into code.
  - **Adam Johnson** in [Django settings patterns to avoid](https://adamj.eu/tech/2022/11/24/django-settings-patterns-to-avoid/) (2022-11-24) recommends reading all environment variables centrally in settings.py and matching env var names to settings rather than scattering environment checks across application code.
  - **Disagreement / contrasting practice:** Some Django tutorials still branch DEBUG off an environment name—for example, [Hector Castro's Twelve-Factor Django post](https://hector.dev/2021/03/16/twelve-factor-methodology-applied-to-a-django-app/) (2021-03-16) writes DEBUG = os.getenv("DJANGO_ENV") == "Development". However, official Twelve-Factor, Node.js, Heroku, and Symfony guidance all warn against coupling behavior to environment names.
  - **Conclusion:** Yes—using ENVIRONMENT **strictly as an identification/display label** (for the watermark and telemetry such as Sentry) while keeping DEBUG, ALLOWED_HOSTS, SECRET_KEY, and DATABASE_URL as independent, orthogonal environment variables squares Twelve-Factor III with real-world operational safety.

## **4. When the variable is missing or misspelled, should the app assume production, assume development, or refuse to start? What do Django and well-known projects do?**

### **Official Documentation**

  - **Security standards (fail securely / abort on invalid config):**
      
      - [OWASP Developer Guide — Security Principles](https://devguide.owasp.org/en/02-foundations/03-security-principles/) (no date shown) states under *Fail Safe* and *Security by Default* that on error conditions applications must default to a secure state rather than an unsafe one.
      - [OWASP MASTG Best Practice MASTG-BEST-0021](https://mas.owasp.org/MASTG/best-practices/MASTG-BEST-0021/) (no date shown; © 2026) states: *"Validate strictly and abort on errors: Unexpected formats or values should be treated as errors. Do not continue in a partially verified state."*
      - [MITRE CWE-636: Not Failing Securely ('Failing Open')](https://cwe.mitre.org/data/definitions/636.html) (Page Last Updated: Oct 28, 2026) classifies falling back to a less secure state on error as a weakness and lists CWE-455 (*Non-exit on Failed Initialization*) as a child weakness.
  - **Django core:**
      
      - DJANGO_SETTINGS_MODULE: Refuses to start when unset and settings.configure() was not called. Note a documentation/code mismatch: [Django 6.1 Settings Topic Guide](https://docs.djangoproject.com/en/6.1/topics/settings/) (no date shown) says ImportError, whereas LazySettings._setup() actually raises ImproperlyConfigured (tracked in [Django Trac Ticket #32894](https://code.djangoproject.com/ticket/32894), no exact date shown). Default manage.py and wsgi.py from startproject supply a fallback (mysite.settings).
      - SECRET_KEY: Refuses to start if empty ([Django 6.1 Deployment Checklist](https://docs.djangoproject.com/en/6.1/howto/deployment/checklist/)).
      - DEBUG and ALLOWED_HOSTS: Fail closed in global_settings.py (DEBUG = False, ALLOWED_HOSTS = [], causing HTTP 400 until configured), though startproject generates DEBUG = True ([Django 6.1 Settings Reference](https://docs.djangoproject.com/en/6.1/ref/settings/)).
      - ImproperlyConfigured: Documented in [Django 6.1 Exceptions Reference](https://docs.djangoproject.com/en/6.1/ref/exceptions/) (no date shown) as the standard exception when a setting value is incorrect or unparseable.
  - **django-environ** **(v0.13.0):** Per [django-environ Quickstart](https://django-environ.readthedocs.io/en/latest/quickstart.html), [Tips](https://django-environ.readthedocs.io/en/latest/tips.html), and [API Reference](https://django-environ.readthedocs.io/en/latest/api.html) (no dates shown), missing variables without a default raise ImproperlyConfigured, and passing choices=(...) raises ImproperlyConfigured on any misspelled/unlisted value (e.g., ENVIRONMENT = env.str("ENVIRONMENT", choices=("development", "preview", "production"))). Its quickstart sets DEBUG with a safe default of False.
  - **Cookiecutter Django:** Per [Cookiecutter Django Settings](https://cookiecutter-django.readthedocs.io/en/latest/1-getting-started/settings.html) (v2026.49.4, no date shown), production settings fail fast on missing critical variables (DATABASE_URL, DJANGO_SECRET_KEY, DJANGO_ADMIN_URL, SENTRY_DSN), while failing closed on security booleans (DJANGO_DEBUG defaults to False, HTTPS flags default to True) and defaulting SENTRY_ENVIRONMENT to 'production'.
  - **Sentry Python SDK (v3.1.0):** Per [Sentry Python Options](https://docs.sentry.io/platforms/python/configuration/options/) (Last updated: December 14, 2026), SENTRY_ENVIRONMENT defaults to 'production', SENTRY_DEBUG defaults to False, and missing SENTRY_DSN disables sending rather than crashing the host app.
  - **WordPress:** Per [WordPress wp_get_environment_type() Reference](https://developer.wordpress.org/reference/functions/wp_get_environment_type/) (no date shown), both missing and unrecognized values silently fall back to 'production' (fail-closed).

### **Blog / Forum / Community (Including Disagreements)**

  - **Fail-fast advocates:** [Matt Layman](https://mattlayman.com/blog/12-factor-django-apps) (2017-03-07) and [Reinout van Rees's review of *Two Scoops of Django*](https://reinout.vanrees.org/weblog/2013/05/15/two-scoops-of-django.html) (2013-05-15) favor raising KeyError or ImproperlyConfigured on missing required env vars so incomplete deploys fail immediately.
  - **Safe-default / dev-default disagreements:** [LearnDjango's Fly.io deployment tutorial](https://learndjango.com/tutorials/deploy-django-postgresql-flyio) (Updated Jun 2, 2025) defaults DEBUG to False (env.bool("DEBUG", default=False)) but leaves a django-insecure- fallback for SECRET_KEY for local convenience. On the Django Forum ([Differential settings for production vs development](https://forum.djangoproject.com/t/differential-settings-for-production-vs-development/45101), May 13, 2026), one developer defaulted wsgi.py to production settings while another contributor recommended defaulting to development; in an earlier thread ([Setting the DJANGO_SETTINGS_MODULE value](https://forum.djangoproject.com/t/setting-the-django-settings-module-value/1661), March–April 2020), Matt Layman recommended setting it explicitly in every OS environment.
  - **Applying this to a watermark label:** Silently defaulting a missing or misspelled ENVIRONMENT to 'production' hides the watermark on a misconfigured preview/staging server (defeating its safety purpose), while defaulting to 'development' risks showing a dev watermark on production. **Refusing to start (****ImproperlyConfigured****) on both missing and misspelled values** is the safest choice for ENVIRONMENT, paired with DEBUG independently defaulting to False.

## **5. Which Django packages show an environment banner? For each: last release, who maintains it, and whether it works on public pages or only in the admin. Is a small context processor the usual way instead?**

### **Official Documentation & Package Registries**

No dedicated, actively maintained PyPI package specifically designed to render an environment banner on **public-facing** Django pages was confirmed. The verified packages all target **Django Admin only**:

  

  - **django-admin-env-notice** ([PyPI](https://pypi.org/project/django-admin-env-notice/), release date Oct 19, 2024; [GitHub](https://github.com/dizballanze/django-admin-env-notice), latest commit ~2 years ago):
      
      - **Last release:** 1.0.1 (Oct 19, 2024).
      - **Maintainer:** Author Iurii Shikanov; PyPI maintainer dizballanze.
      - **Scope:** **Django Admin only** (overrides admin template; must be placed before django.contrib.admin in INSTALLED_APPS).
      - **Django 6.1 compatibility:** Not confirmed (README says Django 1.9+; PyPI Python classifiers stop at 3.11; also note license metadata discrepancy: GitHub shows MIT while PyPI lists BSD).
  - **django-helusers** ([PyPI](https://pypi.org/project/django-helusers/), release date Aug 24, 2026):
      
      - **Last release:** 1.3.0 (Aug 24, 2026).
      - **Maintainer:** City of Helsinki.
      - **Scope:** Primarily an OAuth2/OIDC auth package; its built-in HELUSERS_ENVIRONMENT banner works in **Django Admin only** (via helusers.apps.HelusersAdminConfig).
      - **Django 6.1 compatibility:** Not confirmed (classifiers list Django 5.2 and 6.0).
  - **django-unfold** ([PyPI](https://pypi.org/project/django-unfold/), release date Dec 7, 2026; [GitHub Issue #1012](https://github.com/unfoldadmin/django-unfold/issues/1012), Jan 27 – May 11, 2025, Community):
      
      - **Last release:** 0.112.0 (Dec 7, 2026).
      - **Maintainer:** lukas / unfoldadmin.
      - **Scope:** Full Tailwind replacement theme for **Django Admin only**. Issue #1012 requesting an environment stripe was closed pointing to Unfold Studio's site banner feature; availability in the free base package is not confirmed. Lists Django :: 6.1 and Python >=3.13.
  - **Other package names checked:** PyPI searches for django-env-banner, django-environment-banner, django-staging-banner, and django-admin-env-banner returned no results (not confirmed). django-admin-ribbon and django-umd-lib-style appeared in search snippets but their pages could not be opened, so their details are not confirmed.
  - **Custom context processor as the standard approach:** Yes. [Django 6.1 Templates Topic Guide](https://docs.djangoproject.com/en/6.1/topics/templates/) (no date shown) defines context processors specifically for adding common data shared by all templates without repeating code in every view, and [Django 6.1 Template API Reference](https://docs.djangoproject.com/en/6.1/ref/templates/api/) (no date shown) shows exposing a setting via a custom context processor registered in TEMPLATES[...]["OPTIONS"]["context_processors"]. **Caveat:** If using Jinja2 instead of Django's default template engine (DTL), Django's Templates guide explicitly discourages context processors and recommends Jinja2 environment globals instead.

### **Blog / Forum / Community**

  - [Fly.io Django Beats — DRY: Template Rendering with Context Processors](https://fly.io/django-beats/dry-template-rendering-with-context-processors/) (May 11, 2023, by Django Fellow Mariusz Felisiak) uses a site-wide environment/version banner rendered in base/main.html when environment != "production" as the canonical example of a custom Django context processor.
  - [Haki Benita — 5 Ways to Make Django Admin Safer](https://hakibenita.com/5-ways-to-make-django-admin-safer) (June 9, 2017) uses the same custom context processor pattern (which originally inspired django-admin-env-notice).

## **6. Accessibility and testing for a watermark: screen readers, clicks passing through it, printing, and automated screenshots**

### **Official Documentation**

  - **Screen readers:**
      
      - **When to hide (****aria-hidden="true"****):** Per [MDN aria-hidden](https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Attributes/aria-hidden) (Last modified: Nov 16, 2026) and [W3C APG — Hiding Semantics](https://www.w3.org/WAI/ARIA/apg/practices/hiding-semantics/) (no date shown; © 2026 W3C), aria-hidden="true" removes an element and all descendants from the accessibility tree and is appropriate for purely decorative or duplicated visual elements (such as a tiled background watermark repeating text already conveyed elsewhere). Never apply aria-hidden="true" to a focusable element or an ancestor of one. MDN cautions against hiding meaningful visible content when no accessible equivalent exists, because sighted assistive-technology users expect visible information to be exposed.
      - **When to expose (and which roles to avoid):**
          
          - Avoid role="status" for a static watermark present on initial page load: per [MDN status role](https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Roles/status_role) (Last modified: Jun 23, 2025) and [W3C WCAG 2.2 Technique ARIA22](https://www.w3.org/WAI/WCAG22/Techniques/aria/ARIA22) (Updated: Jan 12, 2026), role="status" is a polite live region intended for dynamic updates injected after page load.
          - Avoid role="banner": per [MDN banner role](https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Roles/banner_role) (Last modified: Nov 20, 2026) and [W3C WAI-ARIA 1.2](https://www.w3.org/TR/wai-aria-1.2/) (Published: Jun 6, 2023), banner is reserved for the single global site header.
          - Avoid unnecessary role="region" landmarks unless warranted: per [MDN region role](https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Roles/region_role) (Last modified: Nov 20, 2026), regions require an accessible name and should be used sparingly to avoid landmark clutter. If the watermark is the sole indicator of a non-production environment, expose it once as plain semantic text or role="note" (*"parenthetic or ancillary to the main content"*, per [W3C WAI-ARIA 1.2](https://www.w3.org/TR/wai-aria-1.2/)).
  - **Clicks passing through (****pointer-events: none****):** Per [MDN pointer-events](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/pointer-events) (Last modified: Aug 14, 2026), pointer-events: none (Widely Available since July 2015) lets clicks pass through an overlay to underlying elements. Two documented caveats: (1) pointer-events is inherited, so any interactive child (such as a close button) requires pointer-events: auto, and events on that child still bubble through the parent; (2) pointer-events: none does **not** prevent keyboard Tab focus, so a non-interactive watermark must not contain focusable elements.
  - **Printing (****@media print****):** Per [MDN Printing Guide](https://developer.mozilla.org/en-US/docs/Web/CSS/Guides/Media_queries/Printing) (Last modified: Nov 7, 2025), hide non-content overlays in print/PDF output using @media print { .env-watermark { display: none !important; } } (noting that normal cascade/specificity rules still apply, so place it late in the stylesheet or use !important).
  - **Automated screenshots & visual regression testing:**
      
      - **Playwright:** Per [Playwright Visual Comparisons](https://playwright.dev/docs/test-snapshots) (no date shown; © 2026 Microsoft) and [Playwright PageAssertions API](https://playwright.dev/docs/api/class-pageassertions) (no date shown; © 2026 Microsoft), toHaveScreenshot supports stylePath (injects a screenshot-only CSS file to hide the watermark cleanly, piercing Shadow DOM and inner frames) and mask (draws a solid box over matched locators; caveat: also masks invisible matched elements unless filtered).
      - **Percy:** Per [Percy-specific CSS](https://www.browserstack.com/docs/percy/advanced-snapshots/percy-css) and [Percy Config Options](https://www.browserstack.com/docs/percy/references/config-options) (no dates shown), use percyCSS / snapshot.percy-css or @media only percy (cannot be combined with other media queries) to hide overlays during snapshots; Percy on Automate also supports ignore-region-selectors.
      - **Chromatic:** Per [Chromatic Ignoring Elements](https://www.chromatic.com/docs/ignoring-elements/) (no date shown), add .chromatic-ignore, data-chromatic="ignore", or ignoreSelectors. Caveat: dimension or position shifts of ignored elements still trigger diffs, and nested \<iframe> contents are not detected.

## **7. How Vite 8 handles modes, and whether the React bundle needs to know the environment when the page template prints the label**

### **Official Documentation**

  - **Vite 8 release status:** [Announcing Vite 8.0](https://vite.dev/blog/announcing-vite8) (March 12, 2026) introduced Rolldown and Oxc; subsequent releases include [Vite 8.1](https://vite.dev/blog/announcing-vite8-1) (June 23, 2026) and Vite 8.4 listed on the [Vite Blog](https://vite.dev/blog) (Nov 26, 2026; docs currently show v8.4.2). Per [Vite Migration from v7](https://vite.dev/guide/migration) (no date shown; v8.4.2), mode and .env semantics did not have breaking changes in Vite 8.
  - **Modes vs.** **NODE_ENV****:** Per [Vite Env Variables and Modes](https://vite.dev/guide/env-and-mode) (no date shown; v8.4.2), vite dev defaults to development mode and vite build defaults to production mode, both overridable with --mode \<name>. Crucially, Vite treats **NODE_ENV** **and** **mode** **as separate concepts**: running vite build --mode staging (or --mode preview) sets import.meta.env.MODE to "staging"/"preview" while keeping NODE_ENV as "production" (import.meta.env.PROD === true, import.meta.env.DEV === false) unless NODE_ENV is explicitly overridden on the CLI or in .env.[mode].
  - **.env** **loading and build-time baking:** Vite loads .env, .env.local, .env.[mode], and .env.[mode].local (OS shell env vars always win; mode-specific files override generic ones). Only VITE_-prefixed variables are exposed to client code (as strings), and import.meta.env.* references are **statically replaced at build time** (so secrets must never be placed in VITE_*).
  - **Does the React bundle need to know the environment?** **No.** Per [Vite Backend Integration](https://vite.dev/guide/backend-integration) (no date shown; v8.4.2) and [The Twelve-Factor App — V. Build, release, run](https://12factor.net/build-release-run) (Last updated: 2017), Django serves the local Vite dev server during local development and serves a single hashed production vite build bundle via .vite/manifest.json (and WhiteNoise) across deployed environments (preview, production). Because the Django template prints the watermark at request time, baking preview vs. production into Vite would needlessly break build-once-deploy-many.

## **8. WordPress:** **WP_ENVIRONMENT_TYPE** **and** **wp_get_environment_type()****. Which values are allowed, and what happens with a value that is not on the list?**

### **Official Documentation**

  - **Exact allowed values:** Per [WordPress Developer Resources: wp_get_environment_type()](https://developer.wordpress.org/reference/functions/wp_get_environment_type/) (no date shown), [WordPress wp-config.php Handbook](https://developer.wordpress.org/advanced-administration/wordpress/wp-config/) (First published March 28, 2023; Last updated October 14, 2026), and [Make WordPress Core: WordPress Environment Types](https://make.wordpress.org/core/2020/08/27/wordpress-environment-types/) (URL dated 2020-08-27), wp_get_environment_type() allows **exactly four values**: 'local', 'development', 'staging', and 'production'.
  - **Default and resolution order:** If unset, it defaults to 'production'. It checks the WP_ENVIRONMENT_TYPE environment variable first, then the PHP constant WP_ENVIRONMENT_TYPE (which overrides the env var if defined and truthy). When it returns 'development', WordPress automatically sets WP_DEBUG to true if undefined.
  - **What happens with** **"existing"** **(or any unlisted value):** The core source code in wp-includes/load.php (published on [WordPress Developer Resources](https://developer.wordpress.org/reference/functions/wp_get_environment_type/)) checks strict membership in the hardcoded $wp_environments array; if not found, it **silently ignores the value and resets** **$current_env = 'production'**—it throws no error and does not return "existing".
  - **No filter or custom allowlist:** Per [Make WordPress Core (5.5 dev note, updated 7/28/2020 and 8/28/2020)](https://make.wordpress.org/core/2020/07/24/new-wp_get_environment_type-function-in-wordpress-5-5/) and the [5.5.1 dev note](https://make.wordpress.org/core/2020/08/27/wordpress-environment-types/), pre-release filters were removed before 5.5 shipped, and the WP_ENVIRONMENT_TYPES constant was removed in WordPress 5.5.1 (defining it now does nothing and triggers a _deprecated_argument notice). Therefore, to display an "existing" watermark on the unchanged WordPress comparison site without modifying WP_ENVIRONMENT_TYPE semantics, use a separate custom env var or constant (e.g., SITE_WATERMARK_LABEL=existing).

# **3. Variable Name Comparison Table**

|  |  |  |  |  |
| :-: | :-: | :-: | :-: | :-: |
| **Variable Name** | **Adoption & Ecosystem Precedent** | **Collision Risk** | **Coupling / Semantics** | **Platform Behavior (cookiecutter-django / Sentry / Vercel / Heroku / Render)** |
| **ENVIRONMENT** *(proposed)* | Used in Django community examples ([Fly.io Django Beats](https://fly.io/django-beats/dry-template-rendering-with-context-processors/)). Clear and readable. | Low (no confirmed collision with Django, Python, POSIX, Vite, Vercel, Heroku, or Render; generic name could collide if a future third-party tool reads ENVIRONMENT). | Vendor-neutral; clean when restricted strictly to a display/telemetry label. | None of the five platforms set ENVIRONMENT by default. |
| **DJANGO\\_ENV** | Used in Django Docker/12-factor tutorials ([Hector Castro](https://hector.dev/2021/03/16/twelve-factor-methodology-applied-to-a-django-app/)). | Very low (explicitly namespaced to Django; safe in multi-service Docker Compose stacks). | Signals Django scope; risk of developers assuming it acts like NODE\\_ENV unless documented as label-only. | None of the five platforms set DJANGO\\_ENV by default. |
| **APP\\_ENV** | Standard in PHP ([Symfony](https://symfony.com/doc/current/configuration.html), [Laravel](https://laravel.com/docs/5.5/configuration)); shown in [django-environ Tips](https://django-environ.readthedocs.io/en/latest/tips.html). | Low in Python/Django (no confirmed Python/POSIX collision; collides only if sharing env files with Symfony/Laravel). | Framework-agnostic; clearly application-level. | None of the five platforms set APP\\_ENV by default. |
| **ENV** | Common shorthand in informal scripts. | **High — DO NOT USE.** Reserved POSIX shell startup variable ([IEEE Std 1003.1-2024](https://pubs.opengroup.org/onlinepubs/9699919799/basedefs/V1_chap08.html), [GNU Bash Manual](https://www.gnu.org/software/bash/manual/html_node/Bash-Startup-Files.html)); interactive sh tries to execute $ENV as a file. | Ambiguous and unsafe in container shells. | None of the five platforms set ENV by default. |
| **SENTRY\\_ENVIRONMENT** | Official [Sentry Python SDK](https://docs.sentry.io/platforms/python/configuration/environments/) variable; used by [Cookiecutter Django](https://cookiecutter-django.readthedocs.io/en/latest/1-getting-started/settings.html) (defaults to 'production'). | Low (Sentry-namespaced). | **Vendor-coupled:** ties UI watermark to Sentry; defaults to 'production' when unset and accepts freeform strings. Better populated from ENVIRONMENT in sentry\\_sdk.init() rather than used as the app's primary var. | Read automatically by Sentry SDK; used in Cookiecutter Django; not set by Vercel, Heroku, or Render. |

  

*Platform summary:* **Cookiecutter Django** uses DJANGO_SETTINGS_MODULE + SENTRY_ENVIRONMENT; **Sentry** reads SENTRY_ENVIRONMENT; **Vercel** sets VERCEL_ENV (production/preview/development) and VERCEL_TARGET_ENV; Heroku sets no generic Python env-name var (uses separate apps + config vars); Render sets RENDER=true and IS_PULL_REQUEST (no Python/Docker env-name var).

# **4. What Could Not Be Confirmed**

  - **Exact Django 6.1 release date and latest 6.1.x patch version:** The Django 6.1 release notes and download pages could not be opened directly; only the live docs.djangoproject.com/en/6.1/ documentation pages were verified.
  - **Cookiecutter Django generated** **manage.py** **/** **wsgi.py** **fallback target:** Only Cookiecutter Django's Read the Docs pages were opened, not the raw GitHub template files.
  - **Self-hosted Sentry server (****getsentry/sentry****) Django startup behavior:** Only the official Sentry Python SDK (sentry-sdk) documentation was verified.
  - **Exact text/code from** ***Two Scoops of Django*****:** Verified only indirectly via Reinout van Rees's 2013 review.
  - **PyPI banner packages not found or inaccessible:** Exact-name PyPI searches for django-env-banner, django-environment-banner, django-staging-banner, and django-admin-env-banner returned 0 results. django-admin-ribbon and django-umd-lib-style could not be opened directly, so their versions, maintainers, and scope are not confirmed.
  - **Django 6.1 compatibility of** **django-admin-env-notice** **and** **django-helusers****:** Neither lists Django :: 6.1 on PyPI. Whether django-unfold's free base package includes an environment banner outside Unfold Studio is also not confirmed.
  - **Exact release date of Vite** **v8.4.2****:** The live docs badge shows v8.4.2 and the blog lists Vite 8.4 on November 26, 2026, but the patch release date of 8.4.2 was not confirmed.
  - **Project-specific third-party collisions with** **ENVIRONMENT****:** Whether any specific third-party Python package or container tool in the Neon repository reads ENVIRONMENT was not audited and is not confirmed.

# **5. Every Link (Official Sources First)**

## **Official Documentation & Specifications**

1.  [Django 6.1 Documentation](https://docs.djangoproject.com/en/6.1/) — no date shown (© 2005–2026)
2.  [Django 6.1 Deployment Checklist](https://docs.djangoproject.com/en/6.1/howto/deployment/checklist/) — no date shown (© 2005–2026)
3.  [Django 6.1 Settings Topic Guide](https://docs.djangoproject.com/en/6.1/topics/settings/) — no date shown (© 2005–2026)
4.  [Django 6.1 Settings Reference](https://docs.djangoproject.com/en/6.1/ref/settings/) — no date shown (© 2005–2026)
5.  [Django 6.1 django-admin and manage.py Reference](https://docs.djangoproject.com/en/6.1/ref/django-admin/) — no date shown (© 2005–2026)
6.  [Django 6.1 System Check Reference](https://docs.djangoproject.com/en/6.1/ref/checks/) — no date shown (© 2005–2026)
7.  [Django 6.1 Exceptions Reference](https://docs.djangoproject.com/en/6.1/ref/exceptions/) — no date shown (© 2005–2026)
8.  [Django 6.1 WSGI Deployment Guide](https://docs.djangoproject.com/en/6.1/howto/deployment/wsgi/) — no date shown (© 2005–2026)
9.  [Django 6.1 Templates Topic Guide](https://docs.djangoproject.com/en/6.1/topics/templates/) — no date shown (© 2005–2026)
10. [Django 6.1 Template API Reference](https://docs.djangoproject.com/en/6.1/ref/templates/api/) — no date shown (© 2005–2026)
11. [Django Trac Ticket #32894](https://code.djangoproject.com/ticket/32894) — no exact date shown
12. [The Twelve-Factor App — III. Config](https://12factor.net/config) — Last updated 2017
13. [The Twelve-Factor App — V. Build, release, run](https://12factor.net/build-release-run) — Last updated 2017
14. [Node.js Learn: The difference between development and production](https://nodejs.org/learn/getting-started/nodejs-the-difference-between-development-and-production) — no date shown
15. [Cookiecutter Django — Settings](https://cookiecutter-django.readthedocs.io/en/latest/1-getting-started/settings.html) — v2026.49.4, no date shown
16. [Sentry Python SDK — Environments](https://docs.sentry.io/platforms/python/configuration/environments/) — Last updated: July 1, 2026
17. [Sentry Python SDK — Options](https://docs.sentry.io/platforms/python/configuration/options/) — Last updated: December 14, 2026
18. [Vercel — System Environment Variables](https://vercel.com/docs/environment-variables/system-environment-variables) — Last updated: July 15, 2026
19. [Heroku Dev Center — Managing Multiple Environments for an App](https://devcenter.heroku.com/articles/multiple-environments) — Last updated: October 20, 2025
20. [Heroku Dev Center — Configuration and Config Vars](https://devcenter.heroku.com/articles/config-vars) — Last updated: October 1, 2025
21. [Render Docs — Default Environment Variables](https://render.com/docs/environment-variables) — no date shown
22. [The Open Group Base Specifications Issue 8 (POSIX.1-2024) — Chapter 8: Environment Variables](https://pubs.opengroup.org/onlinepubs/9699919799/basedefs/V1_chap08.html) — Copyright 2001–2024
23. [GNU Bash Reference Manual — Bash Startup Files](https://www.gnu.org/software/bash/manual/html_node/Bash-Startup-Files.html) — no date shown
24. [Symfony Documentation — Configuring Symfony](https://symfony.com/doc/current/configuration.html) — Symfony 8.2, no date shown
25. [Laravel 5.5 Documentation — Configuration](https://laravel.com/docs/5.5/configuration) — no date shown
26. [django-environ — Quickstart](https://django-environ.readthedocs.io/en/latest/quickstart.html) — no date shown (© 2013–2026)
27. [django-environ — Tips](https://django-environ.readthedocs.io/en/latest/tips.html) — no date shown (© 2013–2026)
28. [django-environ — API Reference](https://django-environ.readthedocs.io/en/latest/api.html) — v0.13.0, no date shown
29. [OWASP Developer Guide — Security Principles](https://devguide.owasp.org/en/02-foundations/03-security-principles/) — no date shown
30. [OWASP MASTG — MASTG-BEST-0021](https://mas.owasp.org/MASTG/best-practices/MASTG-BEST-0021/) — no date shown (© 2026)
31. [MITRE CWE-636 — Not Failing Securely ('Failing Open')](https://cwe.mitre.org/data/definitions/636.html) — Last updated: October 28, 2026
32. [PyPI — django-admin-env-notice](https://pypi.org/project/django-admin-env-notice/) — Release date: October 19, 2024
33. [GitHub — dizballanze/django-admin-env-notice](https://github.com/dizballanze/django-admin-env-notice) — no exact date shown
34. [PyPI — django-helusers](https://pypi.org/project/django-helusers/) — Release date: August 24, 2026
35. [PyPI — django-unfold](https://pypi.org/project/django-unfold/) — Release date: December 7, 2026
36. [MDN — aria-hidden](https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Attributes/aria-hidden) — Last modified: November 16, 2026
37. [W3C WAI-ARIA APG — Hiding Semantics](https://www.w3.org/WAI/ARIA/apg/practices/hiding-semantics/) — no date shown (© 2026)
38. [MDN — ARIA: status role](https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Roles/status_role) — Last modified: June 23, 2025
39. [W3C WCAG 2.2 Technique ARIA22](https://www.w3.org/WAI/WCAG22/Techniques/aria/ARIA22) — Updated: January 12, 2026
40. [MDN — ARIA: banner role](https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Roles/banner_role) — Last modified: November 20, 2026
41. [MDN — ARIA: region role](https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Roles/region_role) — Last modified: November 20, 2026
42. [W3C WAI-ARIA 1.2](https://www.w3.org/TR/wai-aria-1.2/) — Published: June 6, 2023
43. [MDN — pointer-events](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/pointer-events) — Last modified: August 14, 2026
44. [MDN — Printing (Media Queries Guide)](https://developer.mozilla.org/en-US/docs/Web/CSS/Guides/Media_queries/Printing) — Last modified: November 7, 2025
45. [Playwright — Visual Comparisons](https://playwright.dev/docs/test-snapshots) — no date shown (© 2026)
46. [Playwright — PageAssertions API](https://playwright.dev/docs/api/class-pageassertions) — no date shown (© 2026)
47. [BrowserStack Percy — Percy-specific CSS](https://www.browserstack.com/docs/percy/advanced-snapshots/percy-css) — no date shown
48. [BrowserStack Percy — Config Options](https://www.browserstack.com/docs/percy/references/config-options) — no date shown
49. [Chromatic — Ignoring Elements](https://www.chromatic.com/docs/ignoring-elements/) — no date shown
50. [Vite — Env Variables and Modes](https://vite.dev/guide/env-and-mode) — v8.4.2, no date shown
51. [Vite Blog — Announcing Vite 8.0](https://vite.dev/blog/announcing-vite8) — March 12, 2026
52. [Vite Blog — Announcing Vite 8.1](https://vite.dev/blog/announcing-vite8-1) — June 23, 2026
53. [Vite Blog](https://vite.dev/blog) — Latest post listed: November 26, 2026
54. [Vite — Migration from v7](https://vite.dev/guide/migration) — v8.4.2, no date shown
55. [Vite — Backend Integration](https://vite.dev/guide/backend-integration) — v8.4.2, no date shown
56. [WordPress Developer Resources — wp_get_environment_type()](https://developer.wordpress.org/reference/functions/wp_get_environment_type/) — no date shown
57. [WordPress Handbook — Editing wp-config.php](https://developer.wordpress.org/advanced-administration/wordpress/wp-config/) — First published March 28, 2023; Last updated October 14, 2026
58. [Make WordPress Core — New wp_get_environment_type() function in WordPress 5.5](https://make.wordpress.org/core/2020/07/24/new-wp_get_environment_type-function-in-wordpress-5-5/) — 2020-07-24 (edited 7/28/2020 and 8/28/2020)
59. [Make WordPress Core — WordPress Environment Types](https://make.wordpress.org/core/2020/08/27/wordpress-environment-types/) — 2020-08-27

## **Blogs, Forums, and Community Sources**

1.  [Adam Johnson — Django versus Flask with Single-File Applications](https://adamj.eu/tech/2019/04/03/django-versus-flask-with-single-file-applications/) — April 3, 2019
2.  [Adam Johnson — Django settings patterns to avoid](https://adamj.eu/tech/2022/11/24/django-settings-patterns-to-avoid/) — November 24, 2022
3.  [Matt Layman — 12-factor Django apps](https://mattlayman.com/blog/12-factor-django-apps) — March 7, 2017
4.  [Hector Castro — Twelve-Factor Methodology Applied to a Django App](https://hector.dev/2021/03/16/twelve-factor-methodology-applied-to-a-django-app/) — March 16, 2021
5.  [Reinout van Rees — Two Scoops of Django (review)](https://reinout.vanrees.org/weblog/2013/05/15/two-scoops-of-django.html) — May 15, 2013
6.  [LearnDjango (Will Vincent) — Deploy Django with PostgreSQL on Fly.io](https://learndjango.com/tutorials/deploy-django-postgresql-flyio) — Updated June 2, 2025
7.  [Django Forum — Differential settings for production vs development](https://forum.djangoproject.com/t/differential-settings-for-production-vs-development/45101) — May 13, 2026
8.  [Django Forum — Setting the DJANGO_SETTINGS_MODULE value](https://forum.djangoproject.com/t/setting-the-django-settings-module-value/1661) — March 25 – April 14, 2020
9.  [Fly.io Django Beats (Mariusz Felisiak) — DRY: Template Rendering with Context Processors](https://fly.io/django-beats/dry-template-rendering-with-context-processors/) — May 11, 2023
10. [Haki Benita — 5 Ways to Make Django Admin Safer](https://hakibenita.com/5-ways-to-make-django-admin-safer) — June 9, 2017
11. [GitHub Issue — unfoldadmin/django-unfold #1012](https://github.com/unfoldadmin/django-unfold/issues/1012) — January 27 – May 11, 2025

  