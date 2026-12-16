"""The one function that makes `body_text` from a stored body (decision 220.9).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-i
"""

from html.parser import HTMLParser


class _TextCollector(HTMLParser):
    """Collect the text of an HTML body, with a space wherever a tag or comment stood.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """

    def __init__(self):
        """Start with no text; character references are decoded as the text is read.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
        """
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_starttag(self, tag, attrs):
        """Put a space where an opening tag stood.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
        """
        self.parts.append(" ")

    def handle_endtag(self, tag):
        """Put a space where a closing tag stood, so two paragraphs never run together.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-i
        """
        self.parts.append(" ")

    def handle_startendtag(self, tag, attrs):
        """Put a space where a self-closing tag stood.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
        """
        self.parts.append(" ")

    def handle_comment(self, data):
        """Put a space where a comment stood.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
        """
        self.parts.append(" ")

    def handle_data(self, data):
        """Keep the text itself.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
        """
        self.parts.append(data)


def plain_text(html):
    """Return the plain text of `html`: tags become spaces, references are decoded, white space is one space.

    The ends are trimmed. The stored HTML itself is never changed; this text is
    made from `body_html` on save and at import (decision 220.9, decision 230.2).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-i
    """
    collector = _TextCollector()
    collector.feed(html or "")
    collector.close()
    return " ".join("".join(collector.parts).split())
