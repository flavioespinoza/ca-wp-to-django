# **Neon — Docs Generated From Code Comments**

**Research Date:** December 15, 2026  
**Scope:** One-command, Docker-runnable documentation build from code comments across two Django 6.1 projects + one Python 3.13 package (PEP 257 docstrings with See: lines), a React + TypeScript 7 component (Vite 8, JSDoc with See: lines), and a Dart Sass / SCSS tree (// header comments with See: lines).

# **1. Recommendation (Five Lines)**

1.  **The tools:** Use [Zensical](https://github.com/zensical/zensical/releases/) (0.1.6) or [ProperDocs](https://github.com/orgs/ProperDocs/discussions/33) as the Markdown site shell with [mkdocstrings](https://pypi.org/project/mkdocstrings/) (1.0.8) and [mkdocstrings-python](https://pypi.org/project/mkdocstrings-python/) (2.0.11, docstring\_style: null) for Python/Django; [TypeDoc](https://github.com/TypeStrong/typedoc/releases) (v0.28.20) plus [typedoc-plugin-markdown](https://github.com/typedoc2md/typedoc-plugin-markdown/releases) (4.14.1) paired with Microsoft's side-by-side @typescript/typescript6 alias (until TypeDoc's TypeScript 7.1 port ships) for TypeScript/React; a \~50-line repo script to convert the SCSS // headers and See: links into Markdown pages; and drf-spectacular (as recommended by [Django REST Framework](https://www.django-rest-framework.org/api-guide/schemas/)) for OpenAPI once you verify it against Django 6.1 in tests.
2.  **The one command:** docker compose run --rm docs (invoking one scripts/build\_docs.sh inside a Python 3.13 + Node container) that runs typedoc --treatWarningsAsErrors, the SCSS //-to-Markdown script, and properdocs build --strict (or zensical build), failing on any broken comment, link, or build warning.
3.  **Where the output goes:** Static HTML builds into a gitignored site/ directory locally (never committed to git) and deploys to GitHub Pages from main via GitHub Actions artifacts (actions/upload-pages-artifact and actions/deploy-pages).
4.  **What runs by itself:** One GitHub Actions workflow runs the Dockerized docs build on every pull request (blocking merges on broken comments or warnings) and automatically publishes to GitHub Pages on pushes to main at $0 cost for a public repository.
5.  **The rough setup work:** Roughly 4–8 hours (half a day to one day) to wire up one Python+Node Dockerfile.docs, mkdocs.yml, typedoc.json with the TS 6 alias, the small SCSS header script, scripts/build\_docs.sh, .github/workflows/docs.yml, and the GitHub Pages source toggle.

# **2. Research Answers**

## **1. Python with Django: Sphinx + autodoc vs. pdoc vs. MkDocs + mkdocstrings**

**Baseline (Django 6.1 & Python 3.13):** [Django 6.1 release notes](https://docs.djangoproject.com/en/6.1/releases/6.1/) (August 5, 2026) confirm Django 6.1 supports Python 3.12, 3.13, 3.14, and 3.15 (as of 6.1.3), with mainstream support ending April 2027 and extended support ending December 2027. The newest patch release is [Django 6.1.4](https://pypi.org/project/Django/) (released December 2, 2026), whose PyPI metadata specifies Requires: Python \>=3.12 and lists Python :: 3.13.

  

  - **Sphinx with** **sphinx.ext.autodoc****:**
      
      - *Version & maintenance:* [Sphinx 9.2.0](https://pypi.org/project/Sphinx/) (released October 20, 2026; see also [Sphinx GitHub Releases](https://github.com/sphinx-doc/sphinx/releases)), actively maintained with full PyPI provenance. Requires Python \>=3.13 and explicitly lists Python :: 3.13 through 3.16.
      - *Django 6.1 & settings:* [sphinx.ext.autodoc documentation](https://www.sphinx-doc.org/en/master/usage/extensions/autodoc.html) warns that autodoc imports modules at parse time and requires modules either installed in the environment or added to sys.path in conf.py (with autodoc\_mock\_imports available for missing dependencies). Because importing Django models/views requires configured settings, projects either set DJANGO\_SETTINGS\_MODULE and call django.setup() in conf.py, or use [sphinxcontrib-django](https://github.com/sphinx-doc/sphinxcontrib-django) (latest release v2.5, 3 years ago, last commit 5 months ago), which configures django\_settings = "myapp.settings" and calls django.setup(). On Sphinx 9+, sphinxcontrib-django requires autodoc\_use\_legacy\_class\_based = True. Explicit Django 6.1 compatibility for sphinxcontrib-django is **not confirmed**.
      - *Setup & strict failure:* Highest setup effort (conf.py, .rst files with .. automodule:: directives, and docstrings parsed as reStructuredText by default unless napoleon is enabled). [sphinx-build documentation](https://www.sphinx-doc.org/en/master/man/sphinx-build.html) confirms -W / --fail-on-warning turns warnings into errors and exits with status 1 after completing the build.
  - **pdoc (****pdoc****, distinct from** **pdoc3****):**
      
      - *Version & maintenance:* [pdoc 16.0.0](https://pypi.org/project/pdoc/) (released October 27, 2025), maintained by Maximilian Hils at a slower release cadence ([mitmproxy/pdoc](https://github.com/mitmproxy/pdoc) shows commits \~8 months ago, no 2026 PyPI release). Requires Python \>=3.10 and explicitly lists Python :: 3.13 and Python :: 3.14 on PyPI. The official README explicitly distances pdoc from the separate pdoc3 fork.
      - *Django 6.1 & settings:* [pdoc API documentation](https://pdoc.dev/docs/pdoc.html) states that pdoc uses dynamic analysis and imports/executes Python modules. Because importing Django modules requires initialized settings, pdoc documents calling pdoc.pdoc() programmatically *"to do custom adjustments to your Python code before pdoc is used"* (i.e., a short Python wrapper that sets DJANGO\_SETTINGS\_MODULE and calls django.setup() before invoking pdoc). Explicit Django 6.1 testing is **not confirmed**.
      - *Setup & strict failure:* Lowest setup effort (zero config files for plain Python; outputs standalone HTML only). [pdoc.docstrings documentation](https://pdoc.dev/docs/pdoc/docstrings.html) shows it converts restructuredtext (default), google, numpy, or plain markdown (--docformat markdown) via regexes. A native CLI --strict flag to fail the build on docstring warnings is **not confirmed**.
  - **MkDocs with** **mkdocstrings** **and** **mkdocstrings-python****:**
      
      - *Versions & 2026 maintenance split:* [mkdocs 1.6.1](https://pypi.org/project/mkdocs/) (released August 30, 2024; see [mkdocs Releases](https://github.com/mkdocs/mkdocs/releases)) has had no stable release in over 2 years (Python \>=3.8, classifiers stop at 3.12), though 2.0.dev0–2.0.dev6 pre-releases appeared in Aug–Sep 2026. Both [Zensical's November update](https://zensical.org/upcoming-changes/) (published September 16, 2026; updated November 5, 2026) and [ProperDocs Discussion \#33](https://github.com/orgs/ProperDocs/discussions/33) (March 2026) warn that MkDocs 1.x is unmaintained and MkDocs 2.0 breaks existing plugins and themes. [Material for MkDocs](https://github.com/squidfunk/mkdocs-material/releases) (9.8.2, November 19, 2026) is in maintenance mode until its **May 5, 2027** EOL; its creators launched MIT-licensed [Zensical](https://github.com/zensical/zensical/releases/) (0.1.6, December 8, 2026), which reads mkdocs.yml, while former MkDocs maintainers created [ProperDocs](https://github.com/orgs/ProperDocs/discussions/33) as a drop-in MkDocs 1.x fork. Meanwhile, [mkdocstrings 1.0.8](https://pypi.org/project/mkdocstrings/) (October 19, 2026; [GitHub Releases](https://github.com/mkdocstrings/mkdocstrings/releases)) and [mkdocstrings-python 2.0.11](https://pypi.org/project/mkdocstrings-python/) (November 12, 2026; [GitHub Releases](https://github.com/mkdocstrings/python/releases)) are actively maintained, require Python \>=3.11, explicitly list Python :: 3.13 (and 3.14), and support both MkDocs and Zensical.
      - *Django 6.1 & settings:* [mkdocstrings-python General options](https://mkdocstrings.github.io/python/usage/configuration/general/) (updated October 20, 2026) confirm it uses **Griffe** for static AST analysis by default (force\_inspection: false; allow\_inspection: false forbids runtime imports entirely). As a result, documenting standard Django source modules does **not** require DJANGO\_SETTINGS\_MODULE or django.setup(). Explicit Django 6.1 testing (or handling dynamically generated Django model attributes without inspection) is **not confirmed**.
      - *Setup & strict failure:* Moderate setup (mkdocs.yml + Markdown pages with ::: module.path directives). [mkdocstrings-python Docstrings options](https://mkdocstrings.github.io/python/usage/configuration/docstrings/) (updated June 19, 2026) confirm docstring\_style: null (or \~) parses docstrings as regular text with no style-parser errors—ideal for plain-text PEP 257 docstrings with See: lines. [MkDocs CLI documentation](https://www.mkdocs.org/user-guide/cli/) confirms mkdocs build --strict (-s) aborts the build on any warning.

## **2. TypeScript 7 and React (Vite 8): TypeDoc and Serious Alternatives**

**Baseline (TypeScript 7 status as of December 15, 2026):** Microsoft announced [TypeScript 7.0](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/) (July 8, 2026), the native Go port (v7.0.2 stable tagged August 20, 2026 on microsoft/TypeScript Releases; staging repo microsoft/typescript-go archived September 1, 2026). Crucially, TypeScript 7.0.x does not ship with a JavaScript/TypeScript compiler API, which breaks most compiler-backed doc tools. [TypeScript 7.1 RC](https://devblogs.microsoft.com/typescript/announcing-typescript-7-1-rc/) (December 4, 2026; v7.1-rc December 3, 2026) introduces the new modular programmatic API (typescript/sync, typescript/async, typescript/ast, etc.). Until tools migrate, Microsoft provides @typescript/typescript6 for side-by-side npm aliasing alongside TypeScript 7.

  

  - **TypeDoc (****typedoc****):**
      
      - *Version & maintenance:* [TypeDoc v0.28.20](https://github.com/TypeStrong/typedoc/releases) (released July 5, 2026), actively maintained (feature freeze while porting to TS 7.1).
      - *TypeScript 7 support:* **Not yet released.** Tracked in [TypeStrong/typedoc\#3098](https://github.com/TypeStrong/typedoc/issues/3098) (opened April 24, 2026; active as of \~December 10, 2026). Current v0.28.x supports TypeScript 6.0; using it on a TS 7 project requires @typescript/typescript6 side-by-side or waiting for the TS 7.1 port.
      - *React, JSDoc* *See:**, and strict failure:* Natively parses .tsx React components (verified in [TypeDoc Example](https://typedoc.org/example/) and [EasyFormDialog](https://typedoc.org/example/functions/EasyFormDialog.html)). [TypeDoc @see documentation](https://typedoc.org/documents/Tags._see.html) confirms @see requires explicit {@link ...} or Markdown links (a plain See: line without @ is treated as ordinary Markdown prose). [TypeDoc Validation options](https://typedoc.org/documents/Options.Validation.html) and [Comments options](https://typedoc.org/documents/Options.Comments.html) confirm --treatWarningsAsErrors fails the build on broken tags, invalid links, or validation warnings.
  - **Serious Alternatives:**
      
      - **TypeDoc +** **typedoc-plugin-markdown****:** [v4.14.1](https://github.com/typedoc2md/typedoc-plugin-markdown/releases) (October 19, 2026; [Release notes](https://typedoc-plugin-markdown.org/docs/releases) updated November 19, 2026), actively maintained. Outputs Markdown for MkDocs/Zensical/Sphinx, but inherits TypeDoc's TS 6.0 limitation (no TS 7 yet).
      - **Microsoft API Extractor (****@microsoft/api-extractor****):** [v7.61.0](https://github.com/microsoft/rushstack/blob/master/apps/api-extractor/CHANGELOG.md) (December 9, 2026), actively maintained. **No TS 7 support yet** (upgraded bundled TS to 6.0.3 in v7.60.0; tracked in [microsoft/rushstack\#6033](https://github.com/microsoft/rushstack/issues/6033), September 2026).
      - **Storybook (****storybook****):** [v11.0.5](https://github.com/storybookjs/storybook/releases) (\~December 12, 2026), actively maintained. Added Vite 8 support in [Storybook 10.3](https://storybook.js.org/releases/10.3) (March 2026). **Supports TypeScript 7** ([Storybook TypeScript docs](https://github.com/storybookjs/storybook/blob/next/docs/configure/integration/typescript.mdx); [Discussion \#35515](https://github.com/storybookjs/storybook/discussions/35515), Jul–Aug 2026): on TS 7.0 it auto-falls back to react-docgen; on TS 7.1+ it uses TS 7.1+ server-side docgen natively. Heavyweight if you only need comment-to-doc reference pages.
      - **react-docgen****:** [v8.0.4](https://github.com/reactjs/react-docgen/releases) (September 20, 2026), actively maintained. Babel-based, so it **works on TS 7 projects** without needing the TS compiler API, though with lower TS type fidelity.
      - **react-docgen-typescript****:** [v2.4.0](https://github.com/styleguidist/react-docgen-typescript/releases) (June 5, 2025), slow/low maintenance. **Broken on TS 7.0.x** ([issue \#538](https://github.com/styleguidist/react-docgen-typescript/issues/538), opened July 8, 2026, active \~December 11, 2026).
      - **JSDoc (****jsdoc****):** [v4.0.4](https://github.com/jsdoc/jsdoc/releases) (October 19, 2024), stagnant. **No TypeScript support** ([jsdoc\#1917](https://github.com/jsdoc/jsdoc/issues/1917), open since May 2021).

## **3. SCSS / Dart Sass: SassDoc and What People Use Instead**

  - **Is SassDoc maintained?** **No.** [SassDoc/sassdoc](https://github.com/SassDoc/sassdoc) shows its latest commit (Release 2.7.4) is **4 years old** (exact day/month **not confirmed**), while its GitHub Releases sidebar still lists **2.7.2** from **6 years ago** (source discrepancy). Downstream users such as [GOV.UK Frontend (\#7239)](https://github.com/alphagov/govuk-frontend/issues/7239) (opened July 2, 2026) are actively evaluating vendoring, forking, or migrating off sassdoc due to 4 years of inactivity and transitive dependency security issues.
  - **Does SassDoc read Dart Sass module syntax (****@use****,** **@forward****)?** **Not confirmed / no documented support.** SassDoc's official docs do not document @use or @forward module resolution, namespaces, or as prefixes, and the package has had no active development for \~4 years.
  - **Does SassDoc read plain** **//** **comments?** **No.** Both [SassDoc's FAQ](http://sassdoc.com/frequently-asked-questions/) and [SassDoc's Getting Started guide](http://sassdoc.com/getting-started/) confirm SassDoc parses **only** **///** **(triple-slash)** comments and ignores plain // comments. [Dart Sass's official Comments documentation](https://sass-lang.com/documentation/syntax/comments/) (Dart Sass 1.109.0, © 2006–2026) confirms the same convention: // comments are silent comments, while /// comments are documentation comments.
  - **What people use instead (Official tools & repositories):**
      
      - [**Herman (****sassdoc-theme-herman****)**](https://github.com/oddbird/sassdoc-theme-herman/releases)**:** v7.0.1 (January 6, 2026), actively maintained by OddBird ([Herman Docs](https://www.oddbird.net/herman/docs/), [Rendered Examples](https://www.oddbird.net/herman/docs/demo_examples)). Supports Dart Sass @use and loadPaths for live previews, but still depends on unmaintained sassdoc underneath and still ignores plain // comments.
      - [**Some Sass**](https://github.com/wkillerud/some-sass)**:** v4.3.11 (\~December 11, 2026), actively maintained LSP with full @use/@forward support—provides IDE hover docs rather than an HTML site.
      - **Dart Sass** **sass-parser****:** Official PostCSS-compatible AST parser being developed in [sass/dart-sass\#88](https://github.com/sass/dart-sass/issues/88) (active June–September 2026; exact npm version **not confirmed**) to enable custom Sass doc/lint tooling.
      - **Component workshops or custom Markdown extraction:** Teams increasingly use [Storybook](https://github.com/storybookjs/storybook/releases) (v11.0.5) for UI/style documentation (whereas [react-styleguidist](https://github.com/styleguidist/react-styleguidist/releases) v13.1.4, January 7, 2025, has stalled) or generate Markdown directly from SCSS comments.
  - **Community discussions (separate from official docs):** In a [Reddit r/Sass thread](https://www.reddit.com/r/Sass/comments/1de362r/looking_for_recommendations_modern_scss/) (June 2024), developers observe that legacy CSS/Sass doc generators (SassDoc, StyleDocco, KSS) have stalled for years and teams either use Herman, PostCSS/Stylelint-based scripts, or move to component workshops and Markdown docs.

## **4. Can One Site Hold All Three? (With a Real Public Project)**

**Yes.** No single parser extracts Python, TypeScript, and SCSS comments natively, so teams pair one unified site shell with language-specific extractors that output shared Markdown or static HTML subpaths:

  

1.  **Markdown-first unified site:** Zensical (0.1.6) or MkDocs/ProperDocs + mkdocstrings-python (2.0.11) for Python/Django + typedoc-plugin-markdown (4.14.1) writing .md files into docs/ + a small script writing SCSS Markdown pages into docs/.
2.  **Sphinx unified site:** [Sphinx](https://github.com/sphinx-doc/sphinx/releases) (v9.2.0) + autodoc + [MyST-Parser](https://github.com/executablebooks/MyST-Parser/releases) (v5.2.0, November 10, 2026) + either [sphinx-js](https://github.com/pyodide/sphinx-js) (5.0.3, maintained under Pyodide; note: does not understand inline JSDoc {@link foo}) or pre-built TypeDoc HTML mounted inside the Sphinx build.

  

**Verified real public project — JupyterLab:**

  

  - [jupyterlab/.readthedocs.yml](https://github.com/jupyterlab/jupyterlab/blob/main/.readthedocs.yml) installs both Python and Node.js, runs jlpm, jlpm build:packages, and jlpm docs (explicitly commenting \# avoid the lengthy typedoc build inside sphinx for cleaner logs), and builds the unified site with Sphinx (docs/source/conf.py).
  - The live [JupyterLab API Reference](https://jupyterlab.readthedocs.io/en/latest/developer/api.html) and [services module page](https://jupyterlab.readthedocs.io/en/4.3.x/api/modules/services.html) serve TypeDoc-generated TypeScript API docs directly under jupyterlab.readthedocs.io alongside Python/Sphinx docs.
  - The live [JupyterLab CSS Patterns](https://jupyterlab.readthedocs.io/en/latest/developer/css.html) page (© 2018–2026) sits in the same Develop Extensions navigation alongside React and UI guides, documenting --jp- CSS variables and jp-\* class APIs. *(Note: JupyterLab uses native CSS rather than SCSS.)*

## **5. Docsify: What It Does and Code-Comment Support**

  - **Version & maintenance:** [Docsify v5.1.0](https://github.com/docsifyjs/docsify/releases) (released October 29, 2026; v5.0.0 released July 22, 2026; v4 no longer supported) and [docsify-cli v5.0.0](https://github.com/docsifyjs/docsify-cli/releases) (July 28, 2026). **Actively maintained.**
  - **What it does:** As stated on [docsify.js.org](https://docsify.js.org/), Docsify is a client-side runtime Markdown renderer with **no static HTML build step**—it dynamically fetches and parses .md files in the browser from a minimal index.html + README.md ([quickstart.md](https://github.com/docsifyjs/docsify/blob/develop/docs/quickstart.md)).
  - **Code comments vs. hand-written Markdown:** Docsify **cannot** extract code comments itself (no source-code parser exists in core or [official plugins](https://github.com/docsifyjs/docsify/blob/develop/docs/plugins.md)). However, it **can** render .md files generated from code comments by another tool (such as typedoc-plugin-markdown or a custom script) as long as those .md files are placed in the served directory and linked via \_sidebar.md or routes ([configuration.md](https://github.com/docsifyjs/docsify/blob/develop/docs/configuration.md)).
  - **Limitations for this repo:** Default hash routing (/\#/) is documented as *"not so search-engine friendly"*; v5 removed SSR (\#2105); per-page \<meta\> tag support remains open ([issue \#1235](https://github.com/docsifyjs/docsify/issues/1235), opened June 21, 2020); full-text search runs client-side in IndexedDB and only indexes linked/configured paths; and because there is no static build step, Docsify provides **no build-time broken-link or strict-warning failure check** (a key requirement here).

## **6. Custom Comment-to-Markdown Script: When Reasonable vs. a Mistake**

  - **Official & authoritative documentation perspectives:**
      
      - [Diátaxis — Reference](https://diataxis.fr/reference/) notes that auto-generating API reference from code keeps it accurate to the implementation, while warning that auto-generated reference alone is not complete documentation.
      - [Write the Docs — Docs as Code](https://www.writethedocs.org/guide/docs-as-code/) and [Tools](https://www.writethedocs.org/guide/tools/) recommend established static generators (Sphinx, MkDocs, Docusaurus, Hugo) paired with CI quality gates (build errors, link checks, style linting).
      - [Software Engineering at Google, Chapter 10](https://abseil.io/resources/swe-book/html/ch10.html) advocates single-sourcing reference docs from code comments and clear ownership; notably, it diverges from traditional SSG advice by noting that Google internally uses code-adjacent Markdown (g3doc) and Code Search rather than separate generated HTML sites, and warns against rigid boilerplate comment tags when plain prose is clearer.
  - **Engineering blogs & forums (separate from official docs):**
      
      - *When reasonable:* [Tom Johnson (I'd Rather Be Writing)](https://idratherbewriting.com/learnapidoc/pubapis_docs_as_code.html) (updated October 17, 2026) recommends established SSGs paired with **small custom scripts for validation and glue** rather than building a full generator. [Cristian Medina (tryexceptpass)](https://tryexceptpass.org/article/how-to-write-your-own-python-documentation-generator/) (October 24, 2016) shows a narrow Python inspect-based script can emit Markdown for MkDocs, though even a small script immediately hits edge cases (imported symbols, re-export collisions, Markdown escaping) and he notes Sphinx/Doxygen already solve this. For this repo, a \~50-line script is reasonable **only** for the SCSS // file headers (a tiny, fixed, already-linted format with no maintained off-the-shelf parser), not for Python or TypeScript.
      - *When a mistake:* [Stack Overflow Q\#49779932](https://stackoverflow.com/questions/49779932/parsing-python-function-declaration) (April 11, 2018) illustrates why regex parsing of programming languages breaks on multi-line signatures, nesting, and annotations. [Jonathan Müller's standardese post-mortem](https://www.foonathan.net/2019/11/standardese-post-mortem/) (November 5, 2019) documents how custom doc generators snowball into unsustainable AST, cross-reference, and serializer maintenance traps.

## **7. Automating Builds on PRs and Publishing from** **main** **(GitHub Actions & GitHub Pages)**

  - **Official workflow pattern:** [GitHub Docs — Using custom workflows with GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages) (© 2026) defines a two-job **build → deploy** workflow triggered on pull\_request, push to main, and workflow\_dispatch. The build job runs on every PR and push (catching broken comments/builds) and uploads the static output via actions/upload-pages-artifact; the deploy job (needs: build, targeting environment: github-pages with url: ${{ steps.deployment.outputs.page\_url }}) runs **only** on pushes to main (skipped on PRs) using actions/deploy-pages.
  - **Action version discrepancy:** GitHub Docs shows actions/checkout@v6, actions/configure-pages@v5, actions/upload-pages-artifact@v4, and actions/deploy-pages@v4, whereas GitHub's official starter workflow [actions/starter-workflows/pages/static.yml](https://github.com/actions/starter-workflows/blob/main/pages/static.yml) (last commit \~9 months ago) uses actions/checkout@v4, actions/configure-pages@v5, actions/upload-pages-artifact@v3, and actions/deploy-pages@v5.
  - **Required YAML settings:** Minimum permissions: contents: read, pages: write, id-token: write; plus concurrency: { group: "pages", cancel-in-progress: false } so in-progress production deploys are not canceled.
  - **What must be switched on in Repository Settings:**

<!-- end list -->

1.  **Settings → Pages → Build and deployment → Source:** select **GitHub Actions** ([Configuring a publishing source](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)).
2.  **Deployment protection:** Add a protection rule on the github-pages environment restricting deploys to main.
3.  **Settings → Actions → General:** Ensure Actions are enabled and GitHub-authored actions (actions/\*) are allowed; note that GITHUB\_TOKEN defaults to read-only on new repos (making explicit workflow permissions: mandatory), and first-time fork PRs require maintainer approval ([Managing GitHub Actions settings](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository)).

<!-- end list -->

  - **Cost & limits for a public repository:**

<!-- end list -->

  - **Cost: $0** for standard GitHub-hosted runners ([GitHub Actions billing](https://docs.github.com/billing/managing-billing-for-github-actions/about-billing-for-github-actions); [Billing and usage](https://docs.github.com/en/actions/concepts/billing-and-usage)) and GitHub Pages hosting ([GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)). *(Larger runners are billed even on public repos.)*
  - **Limits:** Published site size max **1 GB** (recommended repo size 1 GB; upload tar max 10 GB), deployment timeout **10 minutes**, soft bandwidth limit **100 GB/month**, and the soft 10 builds/hour limit **explicitly does not apply** to custom GitHub Actions workflows. Free-tier pooled artifact/package storage is **500 MB** (plus 10 GB/repo Actions cache).

## **8. Should Generated Docs Be Committed to the Repository?**

**No.** Official guidance from [MkDocs Getting Started](https://www.mkdocs.org/getting-started/) (add site/ to .gitignore), [Sphinx Deploying Online](https://www.sphinx-doc.org/en/master/tutorial/deploying.html) (do not upload docs/build), [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) (use GitHub Actions so no branch holds compiled static files), and [Read the Docs PR Previews](https://docs.readthedocs.com/platform/stable/pull-requests.html) all advise committing only source files and building HTML in CI.

  

**Verified on four major Python repositories (none commit built HTML to their default branch):**

  

1.  **Django (****django/django****):** [.gitignore](https://github.com/django/django/blob/main/.gitignore) ignores docs/\_build/ and docs/locale/; [.readthedocs.yml](https://github.com/django/django/blob/main/.readthedocs.yml) builds Sphinx (docs/conf.py) on Read the Docs with fail\_on\_warning: true.
2.  **Django REST Framework (****encode/django-rest-framework****):** [.gitignore](https://github.com/encode/django-rest-framework/blob/main/.gitignore) ignores /site/ and /build/; [repo root](https://github.com/encode/django-rest-framework) holds docs/ and mkdocs.yml, and [.readthedocs.yaml](https://github.com/encode/django-rest-framework/blob/main/.readthedocs.yaml) builds MkDocs on Python 3.13.
3.  **Flask (****pallets/flask****):** [.gitignore](https://github.com/pallets/flask/blob/main/.gitignore) ignores docs/\_build/; [repo root](https://github.com/pallets/flask/) contains docs/ and .readthedocs.yaml with no built output committed.
4.  **FastAPI (****fastapi/fastapi****):** [.gitignore](https://github.com/fastapi/fastapi/blob/master/.gitignore) ignores site, site\_zensical\_src, docs\_build, site\_build, and docs.zip; [.github/workflows/build-docs.yml](https://github.com/fastapi/fastapi/blob/master/.github/workflows/build-docs.yml) builds into ./site/\*\* on PRs and pushes to master and uploads build artifacts.

## **9. REST API OpenAPI Page:** **drf-spectacular** **and Django 6.1**

  - **Is** **drf-spectacular** **the current standard for DRF?** **Yes.** [Django REST Framework's official Schemas guide](https://www.django-rest-framework.org/api-guide/schemas/) formally deprecates DRF's built-in OpenAPI schema generator and states: *"As a full-fledged replacement, we recommend the drf-spectacular package. It has extensive support for generating OpenAPI 3 schemas from REST framework APIs, with both automatic and customizable options available."*
  - **Django REST Framework itself:** [DRF Release Notes](https://www.django-rest-framework.org/community/release-notes/) confirm the newest version is **3.18.3** (released **October 6, 2026**, actively maintained), and **3.18.0** (released **August 7, 2026**) added official **Django 6.1 support** (\#10003 and \#9978).
  - **drf-spectacular** **newest version, release date, maintenance status, and Django 6.1 support:** **Not confirmed.** Direct browsing of drf-spectacular's PyPI, GitHub, and Read the Docs pages was blocked by a tool policy restriction in this environment; per the research rules, unopened pages are not cited and those version/compatibility specifics are marked **not confirmed** (verify drf-spectacular's latest release and run its schema generation test against Django 6.1 in your Docker container).

# **3. Tool Comparison Table**

|  |  |  |  |  |  |
| :-: | :-: | :-: | :-: | :-: | :-: |
| \*\*Tool\*\* | \*\*Stack / Role\*\* | \*\*Newest Version\*\* | \*\*Release Date\*\* | \*\*Actively Maintained?\*\* | \*\*Fit for This Repo (Py 3.13 / Django 6.1 / TS 7 / Dart Sass)\*\* |
| Sphinx (Sphinx) |  Python / Django API & site | 9.2.0 | Oct 20, 2026 |  Yes | Py 3.13+ confirmed; needs django.setup() or sphinxcontrib-django (v2.5, legacy flag on Sphinx 9+); -W fails on warnings; heaviest setup. |
| pdoc |  Python API HTML | 16.0.0 | Oct 27, 2025 |  Yes (low cadence) | Py 3.10–3.14 confirmed; needs small django.setup() wrapper; HTML-only; CLI --strict not confirmed. |
| MkDocs (mkdocs) |  Markdown site shell | 1.6.1 (2.0.dev6 pre) | Aug 30, 2024 |  No (1.x unmaintained) | Ecosystem moving to Zensical or ProperDocs; --strict fails on warnings; PyPI classifiers stop at 3.12. |
| Zensical (zensical) |  Markdown site shell | 0.1.6 | Dec 8, 2026 |  Yes | MIT successor to Material for MkDocs (EOL May 5, 2027); reads mkdocs.yml; works with mkdocstrings 1.0+. |
| mkdocstrings + mkdocstrings-python |  Python / Django AST extractor | 1.0.8 / 2.0.11 | Oct 19, 2026 / Nov 12, 2026 |  Yes | Py 3.13 confirmed; static AST (Griffe) needs no django.setup(); docstring\\\_style: null fits PEP 257 + See:. |
| TypeDoc (typedoc) |  TS / React API docs | v0.28.20 | Jul 5, 2026 |  Yes (TS 7 port freeze) | Handles .tsx & --treatWarningsAsErrors; \*\*no TS 7 yet\*\* (\\\#3098)—needs @typescript/typescript6 side-by-side alias. |
| typedoc-plugin-markdown |  TS / React Markdown output | 4.14.1 | Oct 19, 2026 |  Yes | Emits .md into unified site; inherits TypeDoc's TS 6.0 requirement until TypeDoc ships TS 7.1 support. |
| Microsoft API Extractor |  TS API docs & rollup | 7.61.0 | Dec 9, 2026 |  Yes | \*\*No TS 7 yet\*\* (rushstack\\\#6033; bundled TS 6.0.3). |
| Storybook (storybook) |  React / Vite 8 workshop | v11.0.5 | \\\~Dec 12, 2026 |  Yes | Supports Vite 8 & TS 7 (falls back to react-docgen on TS 7.0; native TS 7.1+); heavy for comment-only reference docs. |
| react-docgen |  React prop extractor | v8.0.4 | Sep 20, 2026 |  Yes | Works on TS 7 (Babel-based), lower TS type fidelity than compiler-backed tools. |
| react-docgen-typescript |  React TS prop extractor | v2.4.0 | Jun 5, 2025 |  Low / slow | \*\*Broken on TS 7.0.x\*\* (\\\#538); no TS 7.1 support yet. |
| JSDoc (jsdoc) |  JS API docs | v4.0.4 | Oct 19, 2024 |  Minimal / stagnant | \*\*No TypeScript support\*\* (\\\#1917). |
| SassDoc (sassdoc) |  SCSS API docs | 2.7.4 (commit) / 2.7.2 (release) | Not confirmed (\\\~4y / \\\~6y ago) |  No | Ignores plain // (requires ///); @use/@forward not confirmed; unmaintained. |
| Herman (sassdoc-theme-herman) |  SassDoc theme / previews | v7.0.1 | Jan 6, 2026 |  Yes | Supports Dart Sass @use in live previews, but still depends on unmaintained sassdoc and /// comments. |
| Docsify (docsify) |  Client-side Markdown shell | v5.1.0 | Oct 29, 2026 |  Yes | Cannot parse code comments itself; no build-time broken-link check; SSR removed in v5. |
| Django REST Framework |  Django REST API | 3.18.3 | Oct 6, 2026 |  Yes | Confirmed Django 6.1 support (since 3.18.0, Aug 7, 2026); officially recommends drf-spectacular for OpenAPI. |
| drf-spectacular |  DRF OpenAPI 3 generator | Not confirmed | Not confirmed |  Not confirmed | Officially recommended by DRF; version, release date, and Django 6.1 support not confirmed (pages blocked from direct opening). |

# **4. What Could Not Be Confirmed**

  - **drf-spectacular** **version, release date, maintenance status, and explicit Django 6.1 support:** Direct browsing of drf-spectacular pages on PyPI, GitHub, and Read the Docs was blocked by a tool policy restriction, so no unopened pages were cited.
  - **npm-only package metadata (****npmjs.com** **blocked from direct browsing):** Exact day/month release date of sassdoc@2.7.4 (GitHub commit shows only "4 years ago" while GitHub Releases still lists 2.7.2), whether jsdoc@4.0.5 exists on npm (GitHub Releases confirms v4.0.4), and the exact version/release date of Dart Sass's sass-parser package.
  - **SassDoc** **@use** **/** **@forward** **module resolution support:** No official documentation or merged PR confirming support was found.
  - **pdoc** **native CLI** **--strict** **flag:** Not confirmed in opened pdoc docs whether a built-in CLI flag turns docstring warnings into non-zero exit codes.
  - **sphinxcontrib-django** **Django 6.1 compatibility and** **mkdocstrings-python** **Django 6.1 dynamic model attribute handling:** Neither project's opened docs explicitly confirmed Django 6.1 testing.
  - **Exact repository CI details not opened directly:** GitHub UI steps for branch protection rulesets, Django's .github/workflows/docs.yml, Flask's .readthedocs.yaml contents, and FastAPI's .github/workflows/deploy-docs.yml.

# **5. Every Link (Official Sources First)**

## **Official Documentation, Package Registries & Official Repositories**

  - [Django 6.1 release notes](https://docs.djangoproject.com/en/6.1/releases/6.1/) — Official documentation (August 5, 2026)
  - [Django · PyPI](https://pypi.org/project/Django/) — PyPI (Released December 2, 2026)
  - [Sphinx · PyPI](https://pypi.org/project/Sphinx/) — PyPI (Released October 20, 2026)
  - [Sphinx GitHub Releases](https://github.com/sphinx-doc/sphinx/releases) — Official GitHub repo (October 20, 2026)
  - [sphinx.ext.autodoc — Sphinx documentation](https://www.sphinx-doc.org/en/master/usage/extensions/autodoc.html) — Official documentation (© 2007–2026)
  - [sphinx-build — Sphinx documentation](https://www.sphinx-doc.org/en/master/man/sphinx-build.html) — Official documentation (© 2007–2026)
  - [Deploying a Sphinx project online](https://www.sphinx-doc.org/en/master/tutorial/deploying.html) — Official documentation (© 2007–2026)
  - [sphinx-doc/sphinxcontrib-django](https://github.com/sphinx-doc/sphinxcontrib-django) — Official GitHub repo (v2.5, 3 years ago; latest commit 5 months ago)
  - [pdoc · PyPI](https://pypi.org/project/pdoc/) — PyPI (Released October 27, 2025)
  - [mitmproxy/pdoc](https://github.com/mitmproxy/pdoc) — Official GitHub repo (latest commit \~8 months ago)
  - [pdoc API documentation](https://pdoc.dev/docs/pdoc.html) — Official documentation (pdoc 16.0.0)
  - [pdoc.docstrings API documentation](https://pdoc.dev/docs/pdoc/docstrings.html) — Official documentation (pdoc 16.0.0)
  - [mkdocs · PyPI](https://pypi.org/project/mkdocs/) — PyPI (1.6.1 released August 30, 2024; 2.0.dev6 September 15, 2026)
  - [mkdocs/mkdocs Releases](https://github.com/mkdocs/mkdocs/releases) — Official GitHub repo (August 30, 2024)
  - [Getting Started — MkDocs](https://www.mkdocs.org/getting-started/) — Official documentation (no article date)
  - [Command Line Interface — MkDocs](https://www.mkdocs.org/user-guide/cli/) — Official documentation (no article date)
  - [Material for MkDocs Releases](https://github.com/squidfunk/mkdocs-material/releases) — Official GitHub repo (November 19, 2026)
  - [November update — Zensical](https://zensical.org/upcoming-changes/) — Official announcement (Published September 16, 2026; updated November 5, 2026)
  - [zensical/zensical Releases](https://github.com/zensical/zensical/releases/) — Official GitHub repo (December 8, 2026)
  - [ProperDocs Discussion \#33](https://github.com/orgs/ProperDocs/discussions/33) — Official GitHub discussion (March 15–June 16, 2026)
  - [mkdocstrings · PyPI](https://pypi.org/project/mkdocstrings/) — PyPI (Released October 19, 2026)
  - [mkdocstrings Releases](https://github.com/mkdocstrings/mkdocstrings/releases) — Official GitHub repo (October 19, 2026)
  - [mkdocstrings-python · PyPI](https://pypi.org/project/mkdocstrings-python/) — PyPI (Released November 12, 2026)
  - [mkdocstrings-python Releases](https://github.com/mkdocstrings/python/releases) — Official GitHub repo (November 12, 2026)
  - [General — mkdocstrings-python](https://mkdocstrings.github.io/python/usage/configuration/general/) — Official documentation (Updated October 20, 2026)
  - [Docstrings — mkdocstrings-python](https://mkdocstrings.github.io/python/usage/configuration/docstrings/) — Official documentation (Updated June 19, 2026)
  - [Schemas — Django REST framework](https://www.django-rest-framework.org/api-guide/schemas/) — Official documentation (no article date)
  - [Release Notes — Django REST framework](https://www.django-rest-framework.org/community/release-notes/) — Official documentation (3.18.3 dated October 6, 2026)
  - [encode/django-rest-framework](https://github.com/encode/django-rest-framework) — Official GitHub repo (latest commit \~5 days ago)
  - [Announcing TypeScript 7.0](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/) — Official Microsoft announcement (July 8, 2026)
  - [Announcing TypeScript 7.1 RC](https://devblogs.microsoft.com/typescript/announcing-typescript-7-1-rc/) — Official Microsoft announcement (December 4, 2026)
  - [microsoft/TypeScript Releases](https://github.com/microsoft/typescript/releases) — Official GitHub repo (v7.0.2 August 20, 2026; v7.1-rc December 3, 2026)
  - [microsoft/typescript-go](https://github.com/microsoft/typescript-go) — Official GitHub repo (archived September 1, 2026)
  - [TypeStrong/typedoc Releases](https://github.com/TypeStrong/typedoc/releases) — Official GitHub repo (v0.28.20 July 5, 2026)
  - [TypeStrong/typedoc\#3098 (TypeScript 7 support)](https://github.com/TypeStrong/typedoc/issues/3098) — Official GitHub issue (opened April 24, 2026; active \~December 10, 2026)
  - [Validation — TypeDoc](https://typedoc.org/documents/Options.Validation.html) — Official documentation (no date)
  - [Comments — TypeDoc](https://typedoc.org/documents/Options.Comments.html) — Official documentation (no date)
  - [@see — TypeDoc](https://typedoc.org/documents/Tags._see.html) — Official documentation (no date)
  - [TypeDoc Example](https://typedoc.org/example/) and [EasyFormDialog](https://typedoc.org/example/functions/EasyFormDialog.html) — Official documentation (no date)
  - [typedoc-plugin-markdown Releases](https://github.com/typedoc2md/typedoc-plugin-markdown/releases) — Official GitHub repo (October 19, 2026)
  - [typedoc-plugin-markdown Release Docs](https://typedoc-plugin-markdown.org/docs/releases) — Official documentation (Updated November 19, 2026)
  - [API Extractor CHANGELOG](https://github.com/microsoft/rushstack/blob/master/apps/api-extractor/CHANGELOG.md) — Official GitHub repo (December 9, 2026)
  - [microsoft/rushstack\#6033](https://github.com/microsoft/rushstack/issues/6033) — Official GitHub issue (September 15–27, 2026)
  - [storybookjs/storybook Releases](https://github.com/storybookjs/storybook/releases) — Official GitHub repo (v11.0.5 \~December 12, 2026)
  - [Storybook 10.3 Release](https://storybook.js.org/releases/10.3) — Official documentation (March 2026)
  - [Storybook TypeScript Docs](https://github.com/storybookjs/storybook/blob/next/docs/configure/integration/typescript.mdx) — Official documentation (December 2026)
  - [Storybook Discussion \#35515](https://github.com/storybookjs/storybook/discussions/35515) — Official GitHub discussion (July 16–August 20, 2026)
  - [reactjs/react-docgen Releases](https://github.com/reactjs/react-docgen/releases) — Official GitHub repo (September 20, 2026)
  - [styleguidist/react-docgen-typescript Releases](https://github.com/styleguidist/react-docgen-typescript/releases) — Official GitHub repo (June 5, 2025)
  - [styleguidist/react-docgen-typescript\#538](https://github.com/styleguidist/react-docgen-typescript/issues/538) — Official GitHub issue (opened July 8, 2026; active \~December 11, 2026)
  - [jsdoc/jsdoc Releases](https://github.com/jsdoc/jsdoc/releases) — Official GitHub repo (October 19, 2024)
  - [jsdoc/jsdoc\#1917](https://github.com/jsdoc/jsdoc/issues/1917) — Official GitHub issue (opened May 16, 2021)
  - [styleguidist/react-styleguidist Releases](https://github.com/styleguidist/react-styleguidist/releases) — Official GitHub repo (January 7, 2025)
  - [SassDoc/sassdoc](https://github.com/SassDoc/sassdoc) — Official GitHub repo (latest commit \~4 years ago; release 2.7.2 \~6 years ago)
  - [SassDoc FAQ](http://sassdoc.com/frequently-asked-questions/) and [SassDoc Getting Started](http://sassdoc.com/getting-started/) — Official documentation (no date)
  - [Comments — Dart Sass](https://sass-lang.com/documentation/syntax/comments/) — Official documentation (© 2006–2026, Dart Sass 1.109.0)
  - [oddbird/sassdoc-theme-herman Releases](https://github.com/oddbird/sassdoc-theme-herman/releases) — Official GitHub repo (January 6, 2026)
  - [Herman Documentation](https://www.oddbird.net/herman/docs/) and [Rendered Examples](https://www.oddbird.net/herman/docs/demo_examples) — Official documentation (Herman 7.0.1)
  - [wkillerud/some-sass](https://github.com/wkillerud/some-sass) — Official GitHub repo (v4.3.11, \~December 11, 2026)
  - [sass/dart-sass\#88](https://github.com/sass/dart-sass/issues/88) — Official GitHub issue (active June–September 2026)
  - [alphagov/govuk-frontend\#7239](https://github.com/alphagov/govuk-frontend/issues/7239) — Official project GitHub issue (July 2, 2026)
  - [MyST-Parser Releases](https://github.com/executablebooks/MyST-Parser/releases) — Official GitHub repo (November 10, 2026)
  - [pyodide/sphinx-js](https://github.com/pyodide/sphinx-js) — Official GitHub repo (v5.0.3, \~9 months ago)
  - [jupyterlab/.readthedocs.yml](https://github.com/jupyterlab/jupyterlab/blob/main/.readthedocs.yml) — Official GitHub repo (no date)
  - [JupyterLab API Reference](https://jupyterlab.readthedocs.io/en/latest/developer/api.html), [services module](https://jupyterlab.readthedocs.io/en/4.3.x/api/modules/services.html), and [CSS Patterns](https://jupyterlab.readthedocs.io/en/latest/developer/css.html) — Official documentation (© 2018–2026)
  - [docsifyjs/docsify Releases](https://github.com/docsifyjs/docsify/releases) — Official GitHub repo (October 29, 2026)
  - [docsifyjs/docsify-cli Releases](https://github.com/docsifyjs/docsify-cli/releases) — Official GitHub repo (July 28, 2026)
  - [Docsify Homepage](https://docsify.js.org/), [quickstart.md](https://github.com/docsifyjs/docsify/blob/develop/docs/quickstart.md), [plugins.md](https://github.com/docsifyjs/docsify/blob/develop/docs/plugins.md), [configuration.md](https://github.com/docsifyjs/docsify/blob/develop/docs/configuration.md), and [Issue \#1235](https://github.com/docsifyjs/docsify/issues/1235) — Official docs & repo
  - [Diátaxis — Reference](https://diataxis.fr/reference/) — Authoritative documentation framework (no date)
  - [Write the Docs — Docs as Code](https://www.writethedocs.org/guide/docs-as-code/) and [Tools](https://www.writethedocs.org/guide/tools/) — Authoritative community guide (no date)
  - [Software Engineering at Google — Chapter 10](https://abseil.io/resources/swe-book/html/ch10.html) — Official online edition (no date)
  - [Using custom workflows with GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages) — Official GitHub Docs (© 2026)
  - [Configuring a publishing source for GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) — Official GitHub Docs (© 2026)
  - [GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) — Official GitHub Docs (© 2026)
  - [GitHub Actions Billing and usage](https://docs.github.com/en/actions/concepts/billing-and-usage) and [About billing for GitHub Actions](https://docs.github.com/billing/managing-billing-for-github-actions/about-billing-for-github-actions) — Official GitHub Docs (© 2026)
  - [Managing GitHub Actions settings](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository) — Official GitHub Docs (© 2026)
  - [actions/starter-workflows/pages/static.yml](https://github.com/actions/starter-workflows/blob/main/pages/static.yml) — Official GitHub repo (last commit \~9 months ago)
  - [Pull request previews — Read the Docs](https://docs.readthedocs.com/platform/stable/pull-requests.html) — Official documentation (no date)
  - [django/django .gitignore](https://github.com/django/django/blob/main/.gitignore) and [.readthedocs.yml](https://github.com/django/django/blob/main/.readthedocs.yml) — Official GitHub repo
  - [encode/django-rest-framework .gitignore](https://github.com/encode/django-rest-framework/blob/main/.gitignore) and [.readthedocs.yaml](https://github.com/encode/django-rest-framework/blob/main/.readthedocs.yaml) — Official GitHub repo
  - [pallets/flask .gitignore](https://github.com/pallets/flask/blob/main/.gitignore) and [repo root](https://github.com/pallets/flask/) — Official GitHub repo
  - [fastapi/fastapi .gitignore](https://github.com/fastapi/fastapi/blob/master/.gitignore) and [build-docs.yml](https://github.com/fastapi/fastapi/blob/master/.github/workflows/build-docs.yml) — Official GitHub repo

## **Blogs, Technical Writing Courses & Community Forums**

  - [Tom Johnson — Docs-as-code tools (I'd Rather Be Writing)](https://idratherbewriting.com/learnapidoc/pubapis_docs_as_code.html) — Technical writing blog/course (Last updated October 17, 2026)
  - [Jonathan Müller — Standardese Post-Mortem](https://www.foonathan.net/2019/11/standardese-post-mortem/) — Engineering blog (November 5, 2019)
  - [Cristian Medina — How To Write Your Own Python Documentation Generator (tryexceptpass)](https://tryexceptpass.org/article/how-to-write-your-own-python-documentation-generator/) — Engineering blog (October 24, 2016)
  - [Stack Overflow — Parsing Python function declaration](https://stackoverflow.com/questions/49779932/parsing-python-function-declaration) — Forum (April 11, 2018)
  - [Reddit r/Sass — Modern SCSS Documentation Tools](https://www.reddit.com/r/Sass/comments/1de362r/looking_for_recommendations_modern_scss/) — Forum (June 2024)
