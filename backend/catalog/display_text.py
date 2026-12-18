"""What a stored text reads as: the one place that decodes entities for display (decision 410.9).

WordPress stores some names and titles already encoded: a term name always, and
a title written by an author who may not post raw HTML. `AT&amp;T` in the
database is the name AT&T. These functions return plain text, never markup:
nothing here marks text safe, so a template still escapes it, once. The stored
value is never changed.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
"""

import re
from html import unescape
from html.entities import html5

REFERENCE = re.compile(r"&(#[0-9]+;|#[xX][0-9a-fA-F]+;|[a-zA-Z][a-zA-Z0-9]*;)")
# A Yoast variable: `%%title%%`, `%%cf_color%%`, or `%%ct_color%%single%%`.
YOAST_VARIABLE = re.compile(r"%%([^%]+)%%(?:single%%)?")
YOAST_SEPARATOR = "-"


def decode_entities(text):
    """Decode each complete character reference in `text` once, and leave every other `&` as it is.

    Only a reference that ends in `;` and that HTML knows is decoded, as
    WordPress's own escaping leaves only those alone: `R&D`, `&copy stuff`, and
    `&nothing;` stay. One pass only, so `&amp;lt;` reads `&lt;`, not `<`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """

    def decoded(match):
        """Return the character a known reference names, or the reference unchanged.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
        """
        name = match[1]
        return unescape(match[0]) if name.startswith("#") or name in html5 else match[0]

    return REFERENCE.sub(decoded, text or "")


def fill_yoast_variables(text, title, site_name):
    """Return a stored Yoast title or description as a reader sees it, its `%%variables%%` filled.

    `%%title%%` is the brand's name, `%%sitename%%` the site's, and `%%sep%%`
    the dash the old site is set to. Any other variable is dropped, and
    separators left with nothing between them become one, as Yoast does. A text
    with no variable is only decoded.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    text = decode_entities(text)
    if not YOAST_VARIABLE.search(text):
        return text
    values = {"title": decode_entities(title), "sitename": site_name, "sep": YOAST_SEPARATOR}
    filled = YOAST_VARIABLE.sub(lambda match: values.get(match[1].lower(), ""), text)
    if "%%sep%%" in text.lower():
        filled = re.sub(rf"{YOAST_SEPARATOR}(?:\s*{YOAST_SEPARATOR})+", YOAST_SEPARATOR, filled)
    return " ".join(filled.split())
