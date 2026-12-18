"""Paragraphs for a body written in WordPress's classic editor, which stores blank lines, not `p` tags (decision 410.8).

WordPress adds the paragraphs each time it prints such a body. The stored body
is never changed, and the result here is not safe to print: it goes through the
cleaner like any other body.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
"""

import re

# A body that has paragraphs already, or that the block editor wrote, is printed as it is.
HAS_PARAGRAPHS = re.compile(r"<p[\s>]|<!-- wp:", re.IGNORECASE)
# A part that holds one of these is a block of its own, or code the cleaner drops, so it gets no `p` around it.
BLOCK = re.compile(
    r"</?(?:ul|ol|li|blockquote|div|h[1-6]|table|thead|tbody|tr|td|th|pre|hr|figure|section|article|script|style)\b"
    r"|^<!--.*-->$",
    re.IGNORECASE | re.DOTALL,
)
# A tag is kept whole, so a line break inside one is never replaced; a break after a `br` adds no second one.
TAG_OR_BREAK = re.compile(r"<br\s*/?>[ \t]*\n|(<[a-zA-Z/][^<>]*>)|\n", re.IGNORECASE)


def add_paragraphs(body):
    """Return `body` with each part between blank lines in a `p`, and each single line break a `br`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    body = (body or "").replace("\r\n", "\n").replace("\r", "\n")
    if HAS_PARAGRAPHS.search(body):
        return body
    parts = [part.strip() for part in re.split(r"\n\s*\n", body)]
    return "\n".join(
        part if BLOCK.search(part) else f"<p>{TAG_OR_BREAK.sub(lambda match: match[1] or '<br>', part)}</p>"
        for part in parts
        if part
    )
