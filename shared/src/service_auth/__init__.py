"""`service-auth`: the token contract, verifier, and role check both services share (module 300).

The version is read from the installed distribution, so it is always the one in
`pyproject.toml` (decision 300.12). Importing the package never imports the
adapter, `service_auth.drf`, so the core loads where Django is not installed
(decision 300.4).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-an
"""

from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _distribution_version

try:
    __version__ = _distribution_version("service-auth")
except PackageNotFoundError:  # run from a source tree that was never installed
    __version__ = "0+unknown"

__all__ = ["__version__"]
