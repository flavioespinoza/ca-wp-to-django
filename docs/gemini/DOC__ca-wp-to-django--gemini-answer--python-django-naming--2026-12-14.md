**A. Project & Directory Structure Naming**

  - **A.1. Visual Directory Tree (Scalable Django Project)**

  

my-django-project/                 \# Outer repo root (kebab-case allowed; not imported by Python)

├── config/                        \# Project config package (preferred over repeating project name)

│   ├── \_\_init\_\_.py

│   ├── asgi.py

│   ├── wsgi.py

│   ├── urls.py                    \# Root URLconf

│   └── settings/                  \# Environment-split settings package

│       ├── \_\_init\_\_.py

│       ├── base.py                \# Shared defaults

│       ├── development.py         \# Local debug settings

│       ├── production.py          \# Hardened prod settings

│       └── test.py                \# Fast test runner settings

├── apps/                          \# Container for local Django apps

│   ├── \_\_init\_\_.py

│   └── orders/                    \# Individual Django app (lowercase, valid Python identifier)

│       ├── \_\_init\_\_.py

│       ├── admin.py               \# Django admin registrations

│       ├── apps.py                \# AppConfig class

│       ├── forms.py               \# Django forms

│       ├── managers.py            \# Custom Managers & QuerySets

│       ├── models.py              \# Database models (or models/ package if large)

│       ├── selectors.py           \# Read-only query logic

│       ├── serializers.py         \# DRF serializers (if using DRF)

│       ├── services.py            \# Write operations & business logic

│       ├── signals.py             \# Signal receivers

│       ├── urls.py                \# App-level URLconf

│       ├── views.py               \# Views or ViewSets

│       ├── migrations/            \# Auto-generated schema migrations

│       │   └── \_\_init\_\_.py

│       ├── management/            \# Custom manage.py commands

│       │   └── commands/

│       │       └── sync\_orders.py

│       ├── templatetags/          \# Custom template tags/filters

│       │   ├── \_\_init\_\_.py

│       │   └── orders\_tags.py

│       └── tests/                 \# App-level test package (replaces single tests.py)

│           ├── \_\_init\_\_.py

│           ├── test\_models.py

│           ├── test\_services.py

│           └── test\_views.py

├── templates/                     \# Project-wide templates

│   ├── base.html

│   └── orders/                    \# App-namespaced templates

│       ├── \_order\_card.html       \# Partial/include (leading underscore)

│       ├── order\_detail.html

│       └── order\_list.html

├── static/                        \# Source static assets (tracked in Git)

│   ├── css/

│   └── orders/                    \# App-namespaced static assets

│       └── css/

├── staticfiles/                   \# collectstatic output (STATIC\_ROOT, gitignored)

├── media/                         \# User-uploaded files (MEDIA\_ROOT, gitignored)

├── tests/                         \# Cross-app integration & end-to-end tests

├── requirements/                  \# Split dependency files (or use pyproject.toml)

│   ├── base.txt

│   ├── development.txt

│   └── production.txt

├── manage.py

├── pyproject.toml                 \# Modern Python packaging, linting & dependency config

└── .env.example                   \# Documented env vars (never commit .env)

  

  - **A.2. Root-Level Layout Rules**
      
      - config/ **vs. project-named folder:** Django's startproject creates nested duplicate folders (myproject/myproject/). Renaming the inner config folder to config/ removes import ambiguity and separates project wiring from domain code.
      - **Dependency management:** Prefer pyproject.toml (PEP 621) with uv or poetry, or split requirements/ into base.txt, development.txt, and production.txt.
      - **Static vs. Media:** Keep source assets in static/, collected production output in staticfiles/ (gitignored), and user uploads in media/ (gitignored).
  - **A.3. Environment-Based Settings Organization**
      
      - Replace the default settings.py with a config/settings/ package (base.py, development.py, production.py, test.py).
      - Load the active environment via the DJANGO\_SETTINGS\_MODULE environment variable (e.g., config.settings.production).
      - Correct: config/settings/production.py | Incorrect: settings\_prod\_v2.py or if DEBUG: blocks inside one giant settings.py.
  - **A.4. Internal Django App Structure**
      
      - **Standard files:** Always keep Django's expected filenames (models.py, views.py, urls.py, admin.py, forms.py, apps.py, migrations/).
      - **Scalable pattern files:** Separate business writes (services.py), complex reads (selectors.py), custom QuerySets (managers.py), and event hooks (signals.py).
      - **Package promotion:** When a single file (like models.py or tests.py) gets too large, convert it into a folder with \_\_init\_\_.py (e.g., models/order.py, models/invoice.py) and re-export the public classes in \_\_init\_\_.py.
  - **A.5. Template & Static File Namespacing**
      
      - Always nest app templates and static assets inside a subfolder matching the app name: templates/\<app\_name\>/ and static/\<app\_name\>/.
      - Django merges all app template and static folders into one flat lookup space. Without namespacing, two apps with list.html or styles.css silently overwrite each other.
      - Correct: templates/orders/order\_list.html, static/orders/css/checkout.css | Incorrect: templates/list.html, static/checkout.css.

**B. Python (PEP 8) Naming in Django Contexts**

  - **B.1. Core PEP 8 Casing Rules**

  

|  |  |  |  |
| :-: | :-: | :-: | :-: |
| Construct | \*\*PEP 8 Rule\*\* | \*\*Correct\*\* | \*\*Incorrect\*\* |
| \*\*Packages (folders)\*\* | Short, lowercase, avoid underscores if possible | orders, billing, accounts | OrderApp, order-items, Order\\\_Items |
| \*\*Modules (\*\*.py \*\*files)\*\* | Short, lowercase snake\\\_case | order\\\_service.py, views.py | OrderService.py, order-service.py |
| \*\*Classes\*\* | CapWords (PascalCase) | OrderItem, OrderListView | order\\\_item, orderListView |
| \*\*Functions & Methods\*\* | snake\\\_case | calculate\\\_total, get\\\_queryset | calculateTotal, CalculateTotal |
| \*\*Variables & Attributes\*\* | snake\\\_case | active\\\_orders, is\\\_paid | activeOrders, ActiveOrders |
| \*\*Constants\*\* | UPPER\\\_SNAKE\\\_CASE | MAX\\\_RETRY\\\_COUNT, DEFAULT\\\_TAX | max\\\_retry\\\_count, MaxRetryCount |
| \*\*Internal / Protected\*\* | Single leading underscore | \\\_build\\\_payload, \\\_cache\\\_key | internal\\\_build\\\_payload |
| \*\*Name-Mangled (Private)\*\* | Double leading underscore | \\\_\\\_secret\\\_token | private\\\_secret\\\_token |
| \*\*Magic / Dunder\*\* | Double leading & trailing underscores | \\\_\\\_str\\\_\\\_, \\\_\\\_init\\\_\\\_ | \\\_\\\_my\\\_custom\\\_method\\\_\\\_ (never invent dunders) |
| \*\*Keyword Conflicts\*\* | Single trailing underscore | class\\\_, type\\\_, from\\\_ | cls\\\_type, type (shadows built-in) |

  

  - **B.2. Strict Identifier Rules for Folders and Files**
      
      - Every Python package folder and .py module must be a valid Python identifier (\[a-z\_\]\[a-z0-9\_\]\*).
      - **No hyphens:** Python treats - as subtraction (order-items/ cannot be imported).
      - **No spaces or leading numbers:** my app/ and 2fa/ are invalid Python module names (use two\_factor/).
      - **No shadowing:** Never name a folder or file after Python standard library modules (email, http, json, logging, calendar, types, test) or installed packages (django, celery, requests, site).

**C. Django-Specific Naming Conventions**

  - **C.1. Projects and Apps**
      
      - **Projects:** Short, lowercase, valid Python identifier if used as a package (config/ preferred inside the repo).
      - **Apps:** Short, single-word lowercase names representing one domain. Use **plural nouns** for object collections (orders, products, accounts) or **singular nouns** for functional domains (billing, shipping, search).
      - Correct: orders, accounts, billing | Incorrect: OrderManagement, user\_app, order-processing.
  - **C.2. Models, Fields, Managers, and QuerySets**
      
      - **Models:** Singular CapWords noun (Order, LineItem -- NOT Orders or OrderModel).
      - **Fields:** snake\_case without repeating the model name (created\_at, email -- NOT order\_created\_at).
      - **ForeignKey:** Singular noun (customer, author -- NOT customer\_id, because Django automatically adds the \_id database column).
      - **ManyToManyField:** Plural noun (tags, categories -- NOT tag).
      - **BooleanField:** Prefix with is\_, has\_, or can\_ (is\_active, has\_shipped -- NOT active\_flag).
      - related\_name**:** Plural noun describing the reverse lookup (orders on a Customer FK -- NOT customer\_orders).
      - **Managers & QuerySets:** \<Model\>Manager and \<Model\>QuerySet (OrderManager, OrderQuerySet). Keep objects as the default manager; name extra managers descriptively (published, active\_objects).
  - **C.3. Views and Django REST Framework (DRF)**
      
      - **Function-Based Views (FBVs):** snake\_case (order\_list, order\_detail, cancel\_order -- NOT OrderList).
      - **Class-Based Views (CBVs):** CapWords ending in View (OrderListView, OrderCreateView -- NOT OrderList or OrdersCBV).
      - **DRF Serializers:** CapWords ending in Serializer (OrderSerializer, OrderCreateSerializer -- NOT OrderSer).
      - **DRF ViewSets & APIViews:** CapWords ending in ViewSet or APIView (OrderViewSet, OrderExportAPIView -- NOT OrderAPI).
  - **C.4. URLs (Path Slugs, Named Patterns, and Namespaces)**
      
      - **URL path slugs:** Lowercase kebab-case with a trailing slash (orders/order-history/ -- NOT orders/order\_history or orders/OrderHistory).
      - **Named URL patterns (**name=**):** Lowercase kebab-case (order-detail) or snake\_case (order\_detail). Pick one style and enforce it across the whole project.
      - **App namespaces (**app\_name**):** Match the app name (app\_name = "orders"), referenced in templates/views as orders:order-detail.
  - **C.5. Templates, Forms, Template Tags, Management Commands, and Tests**
      
      - **Templates:** Lowercase snake\_case matching Django generic view defaults (\<model\>\_list.html, \<model\>\_detail.html, \<model\>\_form.html). Prefix reusable partials with an underscore (\_navbar.html, \_order\_row.html).
      - **Forms:** CapWords ending in Form (CheckoutForm, OrderFilterForm -- NOT Checkout).
      - **Custom template tags:** Live in \<app\_name\>/templatetags/\<descriptive\>\_tags.py (orders\_tags.py -- NEVER \<app\_name\>.py, which collides with the parent app import).
      - **Management commands:** snake\_case files in \<app\_name\>/management/commands/ (sync\_inventory.py, invoked as manage.py sync\_inventory).
      - **Tests:** Files named test\_\<module\>.py (test\_models.py, test\_views.py); classes named \<Subject\>Tests or Test\<Subject\>; methods named test\_\<action\>\_\<expected\_result\> (test\_expired\_coupon\_returns\_400).

**D. Common Anti-Patterns & Pitfalls**

  - **D.1. Naming Collisions (Shadowing)**
      
      - Naming an app email/, logging/, http/, test/, or django/ shadows standard library or framework modules and causes cryptic ImportError or AttributeError failures.
  - **D.2. Circular-Import Traps from Poor Folder Naming**
      
      - Naming a template tag file identically to its app (orders/templatetags/orders.py) prevents importing from the orders app inside that file.
      - Repeating the project name inside itself (shop/shop/) creates ambiguous relative vs. absolute imports.
      - Placing cross-app business logic inside models.py instead of services.py triggers circular imports between apps.
  - **D.3. Overly Granular vs. Monolithic Apps**
      
      - **Monolithic:** Dumping every feature into main/ or core/ creates massive files and tangled database migrations.
      - **Overly granular:** Creating one app per model (order\_items/, order\_notes/, order\_statuses/) causes constant cross-app foreign keys and circular migration dependencies. Group cohesive domain models under one app (orders/).
  - **D.4. Inconsistent Casing Across Layers**
      
      - Mixing camelCase, snake\_case, and kebab-case breaks lookups when deploying from case-insensitive macOS/Windows machines to case-sensitive Linux servers.
      - Lock in one casing per layer: Python modules/variables/templates = snake\_case; Python classes = CapWords; URL path slugs = kebab-case.
  - **D.5. Un-namespaced Templates and Static Files**
      
      - Placing detail.html directly in orders/templates/detail.html instead of orders/templates/orders/detail.html causes Django's template loader to silently serve whichever app appears first in INSTALLED\_APPS.
