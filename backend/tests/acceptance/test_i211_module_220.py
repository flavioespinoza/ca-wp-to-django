"""Acceptance tests for module 220, the slug of an industry (issue #211).

The import checked the slug of a brand and of a review, and stored an
industry's as it came, so an industry no filter could name was written. It is
hole 50, found by a blind tester on the fixed build, and the same kind of hole
as 43, which was fixed for brands and reviews only.

Each test checks one criterion, I211-AC1 and I211-AC2. The helpers, the
scratch source among them, are those of `test_i179_importer.py`.

Every test empties the catalog first: never run this suite against a database
whose rows matter.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
"""

from test_i179_importer import counts, flush, imported, line_for, orm, run_import, scratch, summary

# Each shipped industry holds one brand, and each brand twelve reviews: `{industry: brand}`.
BRAND_OF = {2: 7, 3: 10, 4: 9, 5: 8, 6: 11}


def set_industry_slug(term_id, slug):
    """Return the SQL that sets one industry's slug in the scratch source.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d28-import-tests-use-a-scratch-database-never-the-shipped-one
    """
    return f"UPDATE wp_terms SET slug = '{slug}' WHERE term_id = {term_id};"


def industry_slugs():
    """Return `{WordPress id: slug}` for every industry in the catalog.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models
    """
    return dict(orm("out(list(Industry.objects.values_list('wp_term_id', 'slug')))"))


def test_i211_ac1_an_industry_with_an_unusable_slug_is_rejected_with_its_brand():
    """I211-AC1 (hole 50): an empty slug, and one with a slash, a space, or a script, reject their industries by name.

    The brand of each is rejected and named too, because a brand needs its
    industry, nothing of either is stored, and the fifth industry comes over
    whole. A script is refused for the shape of the slug, as in a brand's.

    Planted fault: the slug of an industry is stored without a look.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
    """
    flush()
    bad = {2: "", 3: "one/two", 4: "two words", 5: "<script>i211()</script>"}
    with scratch(*(set_industry_slug(term_id, slug) for term_id, slug in bad.items())) as database:
        code, output = run_import(database=database)
    assert code == 1, f"exit code {code}: {output[-1200:]}"
    for term_id, slug in bad.items():
        line = line_for(output, f"rejected industry wp_term_id={term_id}:")
        assert "slug" in line and repr(slug) in line, line
        line = line_for(output, f"rejected brand wp_post_id={BRAND_OF[term_id]}:")
        assert f"its industry wp id {term_id} was not imported" in line, line
    out = summary(output)
    assert out["industries"] == counts(created=1, rejected=4), out["industries"]
    assert out["brands"] == counts(created=1, rejected=4), out["brands"]
    assert out["reviews"] == counts(created=12, skipped=48), out["reviews"]
    assert industry_slugs() == {6: "retail"}
    assert orm("out(list(Brand.objects.values_list('wp_post_id', flat=True)))") == [BRAND_OF[6]]


def test_i211_ac2_a_known_industry_whose_slug_goes_bad_keeps_its_row():
    """I211-AC2: the shipped data comes over with nothing rejected; an industry whose slug is emptied later stays.

    It is rejected and named, its row keeps the slug it had, and it is not
    `missing`, so `--prune` does not count it or delete it.

    Planted fault: a rejected industry is taken for one that WordPress no longer holds.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-l
    """
    flush()
    first = summary(imported())
    assert first["industries"] == counts(created=5) and first["brands"] == counts(created=5), first
    before = industry_slugs()
    with scratch(set_industry_slug(5, "")) as database:
        code, output = run_import("--prune", database=database)
    assert code == 1, f"exit code {code}: {output[-1200:]}"
    line_for(output, "rejected industry wp_term_id=5:")
    out = summary(output)
    assert out["industries"] == counts(unchanged=4, rejected=1), out["industries"]
    assert out["brands"] == counts(unchanged=4, rejected=1), out["brands"]
    assert industry_slugs() == before
