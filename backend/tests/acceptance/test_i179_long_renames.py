"""Acceptance tests for issue #179: a rename whose address is too long for the redirects table.

The redirects table holds addresses of at most 200 characters, and a WordPress
slug may be that long by itself: a title of 22 Japanese letters makes one of
198. Each test checks one criterion, I179-AC14 to I179-AC18, on a scratch copy
of the source, as `test_i179_importer.py` does. Every test empties the catalog
first.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
"""

from urllib.parse import quote

import pytest
from test_i179_importer import (
    brand_slugs,
    change,
    counts,
    delete_post,
    flush,
    get,
    imported,
    line_for,
    orm,
    run_import,
    scratch,
    set_slug,
    sql,
    summary,
)

LIMIT = 200
LABELS = {"brand": "brands", "review": "reviews"}
TOTALS = {"brand": 5, "review": 60}


def post_of(kind):
    """Return the WordPress id of one published post of the shipped source: the first brand or the first review.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#acceptance-criteria
    """
    rows = sql(f"SELECT MIN(ID) FROM wp_posts WHERE post_type = '{kind}' AND post_status = 'publish';")
    return int(rows[0][0])


def slug_for(kind, letter, address_length):
    """Return a slug of one repeated letter whose whole address, `/brand/<slug>/`, is `address_length` characters.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    return letter * (address_length - len(f"/{kind}//"))


def renamed_lines(output):
    """Return the lines that name a rename without a redirect.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#what-the-command-prints
    """
    return [line for line in output.splitlines() if line.startswith("renamed ")]


@pytest.mark.parametrize("kind", ["brand", "review"])
def test_i179_ac14_an_address_at_the_limit_keeps_its_redirect(kind):
    """I179-AC14: old and new addresses of exactly 200 characters: the rename is applied, the old one is `301`.

    Planted fault: the limit is taken one character too short.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    post_id, old, new = post_of(kind), slug_for(kind, "a", LIMIT), slug_for(kind, "b", LIMIT)
    flush()
    with scratch(set_slug(post_id, old)) as database:
        imported(database=database)
        change(set_slug(post_id, new))
        output = imported(database=database)
    assert summary(output)[LABELS[kind]] == counts(updated=1, unchanged=TOTALS[kind] - 1), output[-1200:]
    assert renamed_lines(output) == [], output[-1200:]
    status, location, _ = get(f"/{kind}/{old}/")
    assert (status, location) == (301, f"/{kind}/{new}/"), (status, location)
    assert get(f"/{kind}/{new}/")[0] == 200


@pytest.mark.parametrize("kind", ["brand", "review"])
@pytest.mark.parametrize(("old_length", "new_length"), [(LIMIT + 1, 60), (60, LIMIT + 1)], ids=["old", "new"])
def test_i179_ac15_an_address_one_over_the_limit_is_renamed_and_named(kind, old_length, new_length):
    """I179-AC15: one character over, in the old or the new address: the rename is applied, and one line says so.

    The line names the row and the old address, the exit code stays `0`, and a
    second import changes nothing and says nothing.

    Planted fault: the redirect is written whatever its length, so the database refuses the whole row.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    post_id, old, new = post_of(kind), slug_for(kind, "a", old_length), slug_for(kind, "b", new_length)
    flush()
    with scratch(set_slug(post_id, old)) as database:
        imported(database=database)
        change(set_slug(post_id, new), f"UPDATE wp_posts SET post_title = 'A New Title' WHERE ID = {post_id};")
        output = imported(database=database)
        again = imported(database=database)
    assert summary(output)[LABELS[kind]] == counts(updated=1, unchanged=TOTALS[kind] - 1), output[-1200:]
    assert f" /{kind}/{old}/" in line_for(output, f"renamed {kind} wp_post_id={post_id} "), output[-1200:]
    assert len(renamed_lines(output)) == 1, output[-1200:]
    status, _, body = get(f"/{kind}/{new}/")
    assert status == 200 and "A New Title" in body, status
    assert get(f"/{kind}/{old}/")[0] == 404
    assert orm("out(Redirect.objects.count())") == 0
    assert summary(again)[LABELS[kind]] == counts(unchanged=TOTALS[kind]), again[-1200:]
    assert len([line for line in again.splitlines() if line.strip()]) == 4, again[-1200:]


def test_i179_ac16_an_ordinary_japanese_title_can_be_renamed():
    """I179-AC16: a slug of 22 Japanese letters, 198 characters as WordPress stores it, is renamed like any other.

    Planted fault: the one of I179-AC15.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    post_id = post_of("brand")
    old, new = (quote(letter * 22).lower() for letter in "日本")
    flush()
    with scratch(set_slug(post_id, old)) as database:
        imported(database=database)
        change(set_slug(post_id, new))
        output = imported(database=database)
    assert f" /brand/{old}/" in line_for(output, f"renamed brand wp_post_id={post_id} "), output[-1200:]
    assert brand_slugs()[post_id] == new


def test_i179_ac17_the_line_is_printed_only_when_it_is_true():
    """I179-AC17: two brands swap slugs of 201-character addresses: no line, since both old addresses still answer.

    When one of the two does not fit the catalog, neither is renamed, and no line says one was.

    Planted fault: the line is printed without asking whether the old address still answers.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    one, two = slug_for("brand", "a", LIMIT + 1), slug_for("brand", "b", LIMIT + 1)
    flush()
    with scratch(set_slug(8, one), set_slug(9, two)) as database:
        imported(database=database)
        before = brand_slugs()
        bad_title = "UPDATE wp_posts SET post_title = REPEAT('x', 300) WHERE ID = 9;"
        change(set_slug(8, two), set_slug(9, one), bad_title)
        code, output = run_import(database=database)
        assert code == 1 and summary(output)["brands"] == counts(unchanged=3, rejected=2), output[-1200:]
        assert renamed_lines(output) == [] and brand_slugs() == before, output[-1200:]
        change("UPDATE wp_posts SET post_title = 'HomeShield Pro' WHERE ID = 9;")
        output = imported(database=database)
    assert summary(output)["brands"] == counts(updated=2, unchanged=3), output[-1200:]
    assert renamed_lines(output) == [], output[-1200:]
    assert brand_slugs() == {**before, 8: two, 9: one}
    assert get(f"/brand/{one}/")[0] == get(f"/brand/{two}/")[0] == 200


def test_i179_ac18_the_line_is_printed_when_a_pruned_row_held_the_old_address():
    """I179-AC18: with `--prune`, a brand takes the slug of a deleted one: its long old address is gone, and named.

    The deleted brand waits at that address until the same run prunes it.

    Planted fault: the row about to be pruned counts as one that still answers there.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    old, taken = slug_for("brand", "a", LIMIT + 1), slug_for("brand", "b", LIMIT + 1)
    flush()
    with scratch(set_slug(8, old), set_slug(9, taken)) as database:
        imported(database=database)
        change(delete_post(9), set_slug(8, taken))
        output = imported("--prune", database=database)
    assert f" /brand/{old}/" in line_for(output, "renamed brand wp_post_id=8 "), output[-1500:]
    assert brand_slugs()[8] == taken
    assert get(f"/brand/{old}/")[0] == 404
    assert get(f"/brand/{taken}/")[0] == 200
