"""Template filters for the module 410 server-rendered pages.

`clean_body` is the only place in the templates and views that marks text safe
(decision 410.8, build rule B).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
"""

import math
from datetime import UTC
from urllib.parse import urlsplit

from django import template
from django.utils.safestring import mark_safe

from catalog.clean_html import clean_html
from catalog.display_text import decode_entities, fill_yoast_variables
from catalog.paragraphs import add_paragraphs
from catalog.snippets import cut_words

register = template.Library()


@register.filter
def clean_body(value):
    """Sanitize a stored HTML body through the `nh3` allow-list and mark it safe.

    A classic-editor body gets its paragraphs first, so what is marked safe is
    always the cleaner's own output and nothing added after it.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    return mark_safe(clean_html(add_paragraphs(value)))


@register.filter
def stored_text(value):
    """Decode a stored name or title for display; the template still escapes what this returns, once.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    return decode_entities(value)


@register.filter
def byline_name(value):
    """Return a reviewer's name for a byline, or `Anonymous` when the review has none.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    return decode_entities(value).strip() or "Anonymous"


@register.filter
def page_links(page_obj):
    """Return the page numbers to print: the first, the last, and two on each side, as WordPress's own links do.

    A gap is the paginator's `ELLIPSIS`, which the template prints without a link.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    return page_obj.paginator.get_elided_page_range(page_obj.number, on_each_side=2, on_ends=1)


@register.filter
def stored_names(rows):
    """Decode the `name` of each row, for the industries handed to the brand list as JSON.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    return [{**row, "name": decode_entities(row["name"])} for row in rows]


@register.simple_tag
def seo_text(value, title, site_name):
    """Return a stored Yoast title or description with its variables filled, as plain text the template escapes.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    return fill_yoast_variables(value, title, site_name)


@register.filter
def star_slots(rating):
    """Return full/empty star ranges, aria-label, and formatted score for a rating.

    Full stars use `math.floor` on the average (decision 410.4). An unrated
    brand (`None`) gets five empty stars and "Not yet rated".

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    if rating is None:
        return {
            "rated": False,
            "full": range(0),
            "empty": range(5),
            "label": "Not yet rated",
            "value": "Not yet rated",
        }
    val = float(rating)
    full_count = max(0, min(5, math.floor(val)))
    return {
        "rated": True,
        "full": range(full_count),
        "empty": range(5 - full_count),
        "label": f"Rating: {val:.1f} out of 5",
        "value": f"{val:.1f}",
    }


@register.filter
def excerpt_words(value):
    """Cut plain text to the first 24 words using module 210's snippet function.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    return cut_words(value or "")


@register.filter
def website_host(value):
    """Return the hostname for `http://` or `https://` URLs, or empty string otherwise.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    if not value:
        return ""
    parsed = urlsplit(value.strip())
    if parsed.scheme.lower() in ("http", "https") and parsed.hostname:
        return parsed.hostname
    return ""


@register.filter
def utc_date(value):
    """Format a datetime in UTC as `May 19, 2026` (decision 410.15).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    if value is None:
        return ""
    dt = value.astimezone(UTC)
    return f"{dt.strftime('%B')} {dt.day}, {dt.year}"
