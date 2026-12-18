"""What in a stored text could run as a script in a browser: a report for the import, never a filter (decision 220.24).

Nothing here changes, refuses, or cleans a text. The pages stay the wall: a
body goes through the allow-list in `catalog/clean_html.py` and everything
else is escaped (decisions 410.8 and 410.9).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#scripts-in-the-data
"""

import re
from html.parser import HTMLParser

SCRIPT_TAG, EVENT_HANDLER, SCRIPT_ADDRESS = "a script tag", "an inline event handler", "a javascript: address"
SCRIPT_TAG_RE = re.compile(r"<script(?![\w-])", re.IGNORECASE)
EVENT_NAME_RE = re.compile(r"on[a-z]+")
# A browser drops tabs and line breaks anywhere in an address, and control characters and spaces before it.
DROPPED_IN_ADDRESS = str.maketrans("", "", "\t\n\r")
LEADING_IN_ADDRESS = "".join(map(chr, range(0x21)))
# A tag cut off at the end of a text is closed by the page around it, so each way it can end is read.
ENDINGS = ("", ">", '">', "'>")


def is_script_address(value):
    """Say whether a browser would read an address as `javascript:`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#scripts-in-the-data
    """
    return value.translate(DROPPED_IN_ADDRESS).lstrip(LEADING_IN_ADDRESS).lower().startswith("javascript:")


class _AttributeReader(HTMLParser):
    """Collect what the attributes of every opening tag hold: an event handler, a `javascript:` address.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#scripts-in-the-data
    """

    def __init__(self):
        """Start with nothing found.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#scripts-in-the-data
        """
        super().__init__(convert_charrefs=True)
        self.found = set()

    def handle_starttag(self, tag, attrs):
        """Look at each attribute; the parser gives names in lower case and values with their references decoded.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#scripts-in-the-data
        """
        for name, value in attrs:
            if EVENT_NAME_RE.fullmatch(name):
                self.found.add(EVENT_HANDLER)
            if value and is_script_address(value):
                self.found.add(SCRIPT_ADDRESS)


def script_signs(text, is_address=False):
    """Return what a text holds that could run as a script, in plain words and a fixed order; empty when nothing does.

    `is_address` says the whole text is an address. Any other text that starts
    with `javascript:` counts only when no space follows, so a title such as
    "JavaScript: The Good Parts" does not.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#scripts-in-the-data
    """
    found = set()
    if SCRIPT_TAG_RE.search(text):
        found.add(SCRIPT_TAG)
    if is_script_address(text) and (is_address or text.partition(":")[2][:1].strip()):
        found.add(SCRIPT_ADDRESS)
    if "<" in text:
        for ending in ENDINGS:
            reader = _AttributeReader()
            reader.feed(text + ending)
            reader.close()
            found |= reader.found
    return [sign for sign in (SCRIPT_TAG, EVENT_HANDLER, SCRIPT_ADDRESS) if sign in found]
