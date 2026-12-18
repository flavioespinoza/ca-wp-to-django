"""The four catalog models: Industry, Reviewer, Brand, and Review (decision 200.4).

Real keys and constraints in place of the WordPress post and postmeta shape.
A brand's rating is never stored for display: it is computed from its
reviews when the list is read (decision 200.12). `wp_average_rating` keeps
the old stored value for the record only; it is never shown or sorted on.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models
"""

from django.db import models
from django.db.models import Q

from catalog.plain_text import plain_text
from catalog.snippets import short_description_from_text


def _sync_derived_text(instance, kwargs, *, fill_short_description=False):
    """Derive `body_text` from `body_html` whenever `body_html` is written, and fill `short_description` when empty.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#derived-plain-text-and-short-description
    """
    update_fields = kwargs.get("update_fields")
    if update_fields is not None:
        field_list = list(dict.fromkeys(update_fields))
        kwargs["update_fields"] = field_list
        fields = set(field_list)
    else:
        field_list = None
        fields = None

    deferred = instance.get_deferred_fields()
    if "body_html" not in deferred and (fields is None or "body_html" in fields):
        instance.body_text = plain_text(instance.body_html)
        if field_list is not None and "body_text" not in fields:
            field_list.append("body_text")
            fields.add("body_text")

    if (
        fill_short_description
        and "short_description" not in deferred
        and (fields is None or "short_description" in fields)
        and not instance.short_description
        and "body_text" not in deferred
        and instance.body_text
    ):
        instance.short_description = short_description_from_text(instance.body_text)


class Industry(models.Model):
    """One industry, the WordPress `industry` term (spec 000, rows 1.4 to 1.12).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-h
    """

    wp_term_id = models.IntegerField(unique=True, null=True, blank=True)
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

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ah
    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-s
    """

    wp_user_id = models.IntegerField(unique=True, null=True, blank=True)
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

    wp_post_id = models.IntegerField(unique=True, null=True, blank=True)
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=200, unique=True)
    industry = models.ForeignKey(Industry, on_delete=models.PROTECT, related_name="brands")
    body_html = models.TextField()
    body_text = models.TextField(blank=True, default="")
    short_description = models.CharField(max_length=500, blank=True, default="")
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

    def save(self, *args, **kwargs):
        """Derive `body_text` and `short_description` when needed before saving.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models
        """
        _sync_derived_text(self, kwargs, fill_short_description=True)
        super().save(*args, **kwargs)


class Review(models.Model):
    """One review of one brand by one reviewer.

    The database refuses a rating outside 1 to 5 (finding N). There is no
    uniqueness rule on brand and reviewer together: one person reviews the
    same brand twice in the real data (finding B).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
    """

    wp_post_id = models.IntegerField(unique=True, null=True, blank=True)
    brand = models.ForeignKey(Brand, on_delete=models.CASCADE, related_name="reviews")
    reviewer = models.ForeignKey(Reviewer, on_delete=models.PROTECT, related_name="reviews")
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=200, unique=True)
    body_html = models.TextField()
    body_text = models.TextField(blank=True, default="")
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

    def save(self, *args, **kwargs):
        """Derive `body_text` from `body_html` when needed before saving.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models
        """
        _sync_derived_text(self, kwargs, fill_short_description=False)
        super().save(*args, **kwargs)
