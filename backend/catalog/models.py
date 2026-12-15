"""The four catalog models: Industry, Reviewer, Brand, and Review (decision 200.4).

Real keys and constraints in place of the WordPress post and postmeta shape.
A brand's rating is never stored for display: it is computed from its
reviews when the list is read (decision 200.12). `wp_average_rating` keeps
the old stored value for the record only; it is never shown or sorted on.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models
"""

from django.db import models

from catalog.plain_text import plain_text
from catalog.snippets import cut_words
from django.db.models import Q


class Industry(models.Model):
    """One industry, the WordPress `industry` term (spec 000, rows 1.4 to 1.12).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-c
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

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-h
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



    @classmethod
    def from_db(cls, db, field_names, values):
        """Remember `body_html` and `body_text` as loaded so `save()` can detect HTML edits.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models
        """
        instance = super().from_db(db, field_names, values)
        if "body_html" in field_names:
            instance._loaded_body_html = instance.body_html
        if "body_text" in field_names:
            instance._loaded_body_text = instance.body_text
        return instance

    def save(self, *args, **kwargs):
        """Fill `body_text` when empty or when `body_html` changed alone, and fill `short_description` when empty.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models
        """
        update_fields = kwargs.get("update_fields")
        fields = set(update_fields) if update_fields is not None else None
        loaded_html = getattr(self, "_loaded_body_html", None)
        loaded_text = getattr(self, "_loaded_body_text", None)

        can_derive_text = fields is None or "body_text" in fields or "body_html" in fields
        html_changed_alone = (
            loaded_html is not None
            and loaded_text is not None
            and self.body_html != loaded_html
            and self.body_text == loaded_text
        )
        if can_derive_text and ((not self.body_text and self.body_html) or html_changed_alone):
            self.body_text = plain_text(self.body_html)
            if fields is not None and "body_text" not in fields:
                fields.add("body_text")
                kwargs["update_fields"] = list(fields)

        if (fields is None or "short_description" in fields) and not self.short_description and self.body_text:
            self.short_description = cut_words(self.body_text, 22)

        super().save(*args, **kwargs)
        self._loaded_body_html = self.body_html
        self._loaded_body_text = self.body_text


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

    @classmethod
    def from_db(cls, db, field_names, values):
        """Remember `body_html` and `body_text` as loaded so `save()` can detect HTML edits.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models
        """
        instance = super().from_db(db, field_names, values)
        if "body_html" in field_names:
            instance._loaded_body_html = instance.body_html
        if "body_text" in field_names:
            instance._loaded_body_text = instance.body_text
        return instance

    def save(self, *args, **kwargs):
        """Fill `body_text` from `body_html` when empty or when `body_html` changed alone.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models
        """
        update_fields = kwargs.get("update_fields")
        fields = set(update_fields) if update_fields is not None else None
        loaded_html = getattr(self, "_loaded_body_html", None)
        loaded_text = getattr(self, "_loaded_body_text", None)

        can_derive_text = fields is None or "body_text" in fields or "body_html" in fields
        html_changed_alone = (
            loaded_html is not None
            and loaded_text is not None
            and self.body_html != loaded_html
            and self.body_text == loaded_text
        )
        if can_derive_text and ((not self.body_text and self.body_html) or html_changed_alone):
            self.body_text = plain_text(self.body_html)
            if fields is not None and "body_text" not in fields:
                fields.add("body_text")
                kwargs["update_fields"] = list(fields)

        super().save(*args, **kwargs)
        self._loaded_body_html = self.body_html
        self._loaded_body_text = self.body_text
