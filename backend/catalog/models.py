"""The four catalog models: Industry, Reviewer, Brand, and Review (decision 200.4).

Real keys and constraints in place of the WordPress post and postmeta shape.
A brand's rating is never stored for display: it is computed from its
reviews when the list is read (decision 200.12). `wp_average_rating` keeps
the old stored value for the record only; it is never shown or sorted on.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models
"""

from django.db import models
from django.db.models import Q


class Industry(models.Model):
    """One industry, the WordPress `industry` term (spec 000, rows 1.4 to 1.12).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-c
    """

    wp_term_id = models.IntegerField(unique=True)
    # SHA-256 of the source values; empty on a row that did not come from the import (decision 220.6).
    source_hash = models.CharField(max_length=64, blank=True, default="")
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)

    def __str__(self):
        """Return the industry's name.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models
        """
        return self.name


class Reviewer(models.Model):
    """One person who wrote reviews, the WordPress user, with no account data (decision 200.3).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-h
    """

    wp_user_id = models.IntegerField(unique=True)
    # SHA-256 of the source values; empty on a row that did not come from the import (decision 220.6).
    source_hash = models.CharField(max_length=64, blank=True, default="")
    display_name = models.CharField(max_length=200)

    def __str__(self):
        """Return the reviewer's display name.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models
        """
        return self.display_name


class Brand(models.Model):
    """One brand. Slugs are stored as WordPress gave them, never built from the name (finding E).

    The slug allows 200 characters, as WordPress does; the framework's default
    of 50 cannot hold a real 51-character slug (finding D).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-d
    """

    wp_post_id = models.IntegerField(unique=True)
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=200, unique=True)
    industry = models.ForeignKey(Industry, on_delete=models.PROTECT, related_name="brands")
    body_html = models.TextField()
    body_text = models.TextField()
    short_description = models.CharField(max_length=500)
    website_url = models.URLField(max_length=500, blank=True, default="")
    founded_year = models.SmallIntegerField(null=True, blank=True)
    headquarters = models.CharField(max_length=200, blank=True, default="")
    wp_average_rating = models.DecimalField(max_digits=2, decimal_places=1, null=True, blank=True)
    seo_title = models.CharField(max_length=255, blank=True, default="")
    seo_description = models.TextField(blank=True, default="")
    # SHA-256 of the source values; empty on a row that did not come from the import (decision 220.6).
    source_hash = models.CharField(max_length=64, blank=True, default="")
    published_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        """Return the brand's name.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models
        """
        return self.name


class Review(models.Model):
    """One review of one brand by one reviewer.

    The database refuses a rating outside 1 to 5 (finding N). There is no
    uniqueness rule on brand and reviewer together: one person reviews the
    same brand twice in the real data (finding B).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
    """

    wp_post_id = models.IntegerField(unique=True)
    brand = models.ForeignKey(Brand, on_delete=models.CASCADE, related_name="reviews")
    reviewer = models.ForeignKey(Reviewer, on_delete=models.PROTECT, related_name="reviews")
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=200, unique=True)
    body_html = models.TextField()
    body_text = models.TextField()
    rating = models.SmallIntegerField()
    reviewer_name = models.CharField(max_length=200)
    reviewer_location = models.CharField(max_length=200, blank=True, default="")
    # SHA-256 of the source values; empty on a row that did not come from the import (decision 220.6).
    source_hash = models.CharField(max_length=64, blank=True, default="")
    published_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        """The rating check, held by the database (finding N).

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
        """

        constraints = [
            models.CheckConstraint(
                condition=Q(rating__gte=1) & Q(rating__lte=5),
                name="catalog_review_rating_1_to_5",
            ),
        ]

    def __str__(self):
        """Return the review's title.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models
        """
        return self.title
