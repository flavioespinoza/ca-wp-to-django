"""The one function that cuts a text to its first words, for the API and every page (decision 210.5).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d27-one-function-cuts-text-to-words
"""

SNIPPET_WORDS = 24
ELLIPSIS = "…"


def cut_words(text, limit=SNIPPET_WORDS):
    """Return the first `limit` words of `text` joined by single spaces, with `…` after them when words were cut.

    When truncated, any trailing ASCII periods (`.`, `...`, `e.g.`) on the last
    kept word are stripped before appending `…` so the snippet never ends in
    four or more dots. A text of `limit` words or fewer comes back whole, its words joined by
    single spaces, with no `…`. The caller passes plain text, `body_text`,
    never the HTML (finding AC).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-d4
    """
    words = (text or "").split()
    if len(words) <= limit:
        return " ".join(words)
    return " ".join(words[:limit]).rstrip(".").rstrip() + ELLIPSIS


def short_description_from_text(text, word_limit=22, max_length=500):
    """Return a short description cut to `word_limit` words and capped to `max_length` characters.

    Long unspaced scripts (such as Chinese) can exceed `max_length` within a
    single word; when that happens, truncate to `max_length - 1` characters
    plus an ellipsis so the value fits `Brand.short_description`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#derived-plain-text-and-short-description
    """
    cut = cut_words(text, word_limit)
    if len(cut) <= max_length:
        return cut
    return cut[: max_length - len(ELLIPSIS)] + ELLIPSIS
