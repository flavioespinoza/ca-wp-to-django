"""The one function that cuts a text to its first words, for the API and every page (decision 210.5).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d27-one-function-cuts-text-to-words
"""

SNIPPET_WORDS = 24
# Ten characters for each word: more than any snippet of the shipped reviews (163 at most), and what a card can print.
SNIPPET_CHARACTERS = 240
ELLIPSIS = "…"


def cut_words(text, limit=SNIPPET_WORDS, max_length=SNIPPET_CHARACTERS):
    """Return the first `limit` words of `text`, at most `max_length` characters, with `…` after them when it was cut.

    The words are joined by single spaces. A script that puts no spaces between
    words (such as Chinese) is one long word, so `max_length`, which counts the
    `…`, cuts it. When the text is cut, any periods, ellipses, and spaces at the
    end of what is kept are stripped before the one `…`, so the snippet never
    ends in four dots or two ellipses. A text that fits both limits comes back
    whole, its punctuation untouched, with no `…`. The caller passes plain text,
    `body_text`, never the HTML (finding AC).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-d4
    """
    words = (text or "").split()
    kept = " ".join(words[:limit])
    if len(words) <= limit and len(kept) <= max_length:
        return kept
    return kept[: max_length - len(ELLIPSIS)].rstrip(f". {ELLIPSIS}") + ELLIPSIS


def short_description_from_text(text, word_limit=22, max_length=500):
    """Return a short description cut by `cut_words` to `word_limit` words and `max_length` characters.

    `max_length` is the size of the `Brand.short_description` column.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#derived-plain-text-and-short-description
    """
    return cut_words(text, word_limit, max_length)
