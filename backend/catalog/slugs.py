"""The one way a slug from a request is matched with a stored one (decision 410.19).

WordPress stores a permalink's non-Latin letters percent-encoded: each byte of
their UTF-8 form as `%` and two lower case hex digits. Django decodes an
address before a view sees it, so the decoded text has to be written back in
WordPress's form before it is looked up. The stored slug is never changed.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
"""


def wordpress_slug(text):
    """Return `text` with every non-ASCII character percent-encoded as WordPress's `utf8_uri_encode` writes it.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    return "".join(char if char.isascii() else "".join(f"%{byte:02x}" for byte in char.encode()) for char in text)


def slug_forms(text):
    """Return the stored slugs that `text` may name: WordPress's form, and the text itself for a row made in Django.

    A NUL character names nothing: no slug holds one, and PostgreSQL refuses the query.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    return [] if "\x00" in text else [wordpress_slug(text), text]
