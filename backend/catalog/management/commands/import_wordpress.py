"""`manage.py import_wordpress`: fill the catalog from the WordPress database, safe to run again (module 220).

It reads the whole source first, inside one read-only snapshot, makes every
check that can refuse the run, and only then writes: industries, reviewers,
brands, reviews, each type in its own transaction and each row in its own
savepoint (decision 220.5).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
"""

import hashlib
import json
import re
import sys
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from django.conf import settings
from django.contrib.redirects.models import Redirect
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, IntegrityError, InterfaceError, OperationalError, connection, transaction
from django.db.models import ProtectedError

from catalog.models import Brand, Industry, Review, Reviewer
from catalog.plain_text import plain_text
from catalog.script_signs import script_signs
from catalog.snippets import short_description_from_text
from catalog.wp_source import BRAND_KEYS, REVIEW_KEYS, SourceError, open_source

COUNTS = ("created", "updated", "unchanged", "rejected", "skipped", "missing", "pruned")
# The PostgreSQL advisory lock one import holds (decision 220.20). Any fixed number does; nothing else takes one.
IMPORT_LOCK = 220_020
# What WordPress's own field takes as a founded year (`wp-content/mu-plugins/acf-fields.php`).
FOUNDED_YEARS = range(1800, 2101)
# Where WordPress keeps each text the import stores, so a note can name the table and the field (decision 220.24).
# A field left out here is not searched: a new text field gets its line here too. A slug cannot hold a script.
WP_PLACES = {
    Industry: {"name": "terms.name"},
    Reviewer: {"display_name": "users.display_name"},
    Brand: {
        "name": "posts.post_title",
        "body_html": "posts.post_content",
        "website_url": "postmeta.website_url",
        "headquarters": "postmeta.headquarters",
        "seo_title": "postmeta._yoast_wpseo_title",
        "seo_description": "postmeta._yoast_wpseo_metadesc",
    },
    Review: {
        "title": "posts.post_title",
        "body_html": "posts.post_content",
        "reviewer_name": "postmeta.reviewer_name",
        "reviewer_location": "postmeta.reviewer_location",
    },
}
# The longest address the framework's redirects table holds, old or new (decision 220.25).
REDIRECT_LIMIT = min(Redirect._meta.get_field(name).max_length for name in ("old_path", "new_path"))
# A slug as WordPress writes it; a non-Latin letter is its UTF-8 bytes, each `%` and two lower case hex digits.
SLUG_RE = re.compile(r"(?:[a-z0-9_-]|%[0-9a-f]{2})+")


class Rejected(Exception):
    """One source row is wrong: it is named with its reason and not written (decision 220.11).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
    """


def source_hash(values):
    """Return the SHA-256 of a row's source values, in a fixed order (decision 220.6).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-j
    """
    text = json.dumps(values, sort_keys=True, default=str, ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def whole_number(value, what):
    """Return `value` as an int, or raise `Rejected` naming `what`; only the digits `0` to `9` are read.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    try:
        text = str(value).strip()
        if not re.fullmatch(r"-?[0-9]+", text):
            raise ValueError
        return int(text)
    except (TypeError, ValueError):
        raise Rejected(f"{what} {value!r} is not a whole number") from None


def usable_slug(value, so="no page could answer at it"):
    """Return a stored slug unchanged, or raise `Rejected` when it is not usable; `so` says why (decision 220.11).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-e
    """
    if not SLUG_RE.fullmatch(value):
        raise Rejected(f"slug {value!r} is not one WordPress writes, so {so}")
    return value


def founded_year(value):
    """Return a stored founded year, `None` when it is empty, or raise `Rejected` (decision 220.11).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
    """
    if not value.strip():
        return None
    year = whole_number(value, "founded_year")
    if year not in FOUNDED_YEARS:
        raise Rejected(f"founded_year {value!r} is not a year from {FOUNDED_YEARS[0]} to {FOUNDED_YEARS[-1]}")
    return year


def utc_time(value):
    """Return a stored `post_date_gmt` as an aware time in UTC, or raise `Rejected` (decision 220.10).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-f
    """
    if not isinstance(value, datetime):
        raise Rejected(f"publish date {value!r} is not a date")
    return value.replace(tzinfo=UTC)


def why_not_public(post):
    """Return why WordPress does not show a post to every visitor, or `None` when it does (decision 220.23).

    A password-protected post has the status `publish`, so its password is
    looked at too; the password itself is never printed.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-o
    """
    if post["post_status"] != "publish":
        return f"not published ({post['post_status']})"
    if post["post_password"]:
        return "not published (protected by a password)"
    return None


@contextmanager
def one_import_at_a_time():
    """Hold the import's lock in the catalog's database while the block runs; refuse when another run holds it.

    The lock belongs to the connection, so closing the connection gives it
    back, and a run that dies cannot leave it behind (decision 220.20).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_try_advisory_lock(%s)", [IMPORT_LOCK])
            if not cursor.fetchone()[0]:
                raise CommandError("another import is running; nothing was written", returncode=2)
        yield
    finally:
        connection.close()


@dataclass
class Plan:
    """What one source row becomes: its WordPress id, the values the import owns, and their hash.

    Foreign keys hold WordPress ids here, so the hash never depends on a
    catalog primary key; they are resolved when the row is written.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """

    wp_id: int
    values: dict
    create_only: dict = field(default_factory=dict)
    source_hash: str = ""

    def __post_init__(self):
        """Hash the source values.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-j
        """
        self.source_hash = source_hash(self.values)


def write_order(plans, existing):
    """Return the plans in groups, so that a row gives up its slug before another takes it (D45).

    A group is one plan, or a ring: rows that pass their slugs round, such as
    two that swap. In a ring the first plan wants the slug of the last, and
    every other plan wants the slug of the one before it.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    holders = {row.slug: wp_id for wp_id, row in existing.items() if hasattr(row, "slug")}
    by_id = {plan.wp_id: plan for plan in plans}
    placed, groups = set(), []
    for plan in plans:
        chain = []
        while plan is not None and plan.wp_id not in placed:
            placed.add(plan.wp_id)
            chain.append(plan)
            row = existing.get(plan.wp_id)
            unchanged = row is not None and row.source_hash == plan.source_hash
            plan = None if unchanged else by_id.get(holders.get(plan.values.get("slug")))
        ring = next((place for place, link in enumerate(chain) if link is plan), len(chain))
        if ring < len(chain):
            groups.append(chain[ring:][::-1])
        groups.extend([link] for link in reversed(chain[:ring]))
    return groups


class Command(BaseCommand):
    """Import industries, reviewers, brands, and reviews from WordPress; `--prune` deletes rows gone from it.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """

    help = "Import the published WordPress brands and reviews into the catalog. Needs WP_IMPORT_ENABLED=1."

    def add_arguments(self, parser):
        """Take one option, `--prune` (decision 220.1).

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-l
        """
        parser.add_argument("--prune", action="store_true", help="delete catalog rows gone from the source")

    def handle(self, *args, **options):
        """Refuse, or read the source, write it, print one line per named row and four summary lines.

        Exit code `0`: no row rejected. `1`: at least one rejected. `2`: refused,
        or a database could not be used; the line says which (decision 220.13).

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#what-the-command-prints
        """
        if not settings.WP_IMPORT_ENABLED:
            raise CommandError("WP_IMPORT_ENABLED is not 1; the import is switched off", returncode=2)
        self.writing = False
        try:
            with one_import_at_a_time():
                self.import_all(options)
        except (OperationalError, InterfaceError):
            # The driver's own message names the host and the account, so it is not printed.
            if self.writing:
                reason = "lost the catalog database while writing; what was saved stays, run the import again"
            else:
                reason = "cannot use the catalog database; nothing was written"
            raise CommandError(reason, returncode=2) from None

    def import_all(self, options):
        """Read the source, write it, and print what happened, with the import's lock held.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
        """
        try:
            with open_source(settings.WP_SOURCE) as source:
                data = self.read(source)
        except SourceError as exc:
            raise CommandError(str(exc), returncode=2) from None
        if options["prune"]:
            self.refuse_empty_prune(data)

        self.writing = True
        self.tallies = {name: dict.fromkeys(COUNTS, 0) for name in ("industries", "reviewers", "brands", "reviews")}
        self.prune = options["prune"]
        self.published = published = {}
        self.replaced = []

        industry_plans = []
        published["industries"] = {row["term_id"] for row in data["industries"]}
        for row in data["industries"]:
            try:
                values = {"name": row["name"], "slug": usable_slug(row["slug"], "the filter could not use it")}
                industry_plans.append(Plan(row["term_id"], values))
            except Rejected as exc:
                self.name_row("rejected", "industry", "wp_term_id", row["term_id"], str(exc))
        industries = self.write("industries", Industry, "wp_term_id", industry_plans, {})

        reviewer_plans = [Plan(uid, {"display_name": name}) for uid, name in sorted(data["users"].items())]
        published["reviewers"] = {plan.wp_id for plan in reviewer_plans}
        reviewers = self.write("reviewers", Reviewer, "wp_user_id", reviewer_plans, {})

        brand_plans = []
        published["brands"] = set()
        for post in data["brands"]:
            if reason := why_not_public(post):
                self.name_row("skipped", "brand", "wp_post_id", post["ID"], reason)
                continue
            published["brands"].add(post["ID"])
            try:
                brand_plans.append(self.brand_plan(post, data["brand_meta"].get(post["ID"], {}), data["terms"]))
            except Rejected as exc:
                self.name_row("rejected", "brand", "wp_post_id", post["ID"], str(exc))
        brands = self.write("brands", Brand, "wp_post_id", brand_plans, {"industry": industries}, "brand")

        review_plans = []
        published["reviews"] = set()
        for post in data["reviews"]:
            if reason := why_not_public(post):
                self.name_row("skipped", "review", "wp_post_id", post["ID"], reason)
                continue
            published["reviews"].add(post["ID"])
            try:
                plan = self.review_plan(post, data["review_meta"].get(post["ID"], {}), data["users"])
            except Rejected as exc:
                self.name_row("rejected", "review", "wp_post_id", post["ID"], str(exc))
                continue
            if plan.values["brand"] not in brands:
                if plan.values["brand"] not in published["brands"]:
                    # A review goes with its brand: what the catalog holds of it is missing too (decision 220.14).
                    published["reviews"].discard(post["ID"])
                self.name_row(
                    "skipped",
                    "review",
                    "wp_post_id",
                    post["ID"],
                    f"its brand wp_post_id={plan.values['brand']} was not imported",
                )
                continue
            review_plans.append(plan)
        self.write("reviews", Review, "wp_post_id", review_plans, {"brand": brands, "reviewer": reviewers}, "review")
        self.name_kept_reviews()

        for label, model, key in (
            ("reviews", Review, "wp_post_id"),
            ("brands", Brand, "wp_post_id"),
            ("reviewers", Reviewer, "wp_user_id"),
            ("industries", Industry, "wp_term_id"),
        ):
            self.missing_and_prune(label, model, key, published[label], self.prune)

        for label, tally in self.tallies.items():
            self.stdout.write(f"{label}: " + ", ".join(f"{name} {tally[name]}" for name in COUNTS))
        if any(tally["rejected"] for tally in self.tallies.values()):
            self.stdout.flush()
            sys.exit(1)

    def read(self, source):
        """Read everything the import needs, inside the one snapshot, before anything is written.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ba
        """
        reviews = source.posts("review")
        authors = sorted({post["post_author"] for post in reviews if not why_not_public(post)})
        return {
            "industries": source.industries(),
            "brands": source.posts("brand"),
            "brand_meta": source.meta("brand", BRAND_KEYS),
            "terms": source.industry_terms(),
            "reviews": reviews,
            "review_meta": source.meta("review", REVIEW_KEYS),
            "users": source.users(authors),
        }

    def refuse_empty_prune(self, data):
        """Refuse `--prune` when the source returns no row of a type the catalog holds (decision 220.14).

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-l
        """
        published = {
            "industries": (len(data["industries"]), Industry, "wp_term_id"),
            "reviewers": (len(data["users"]), Reviewer, "wp_user_id"),
            "brands": (sum(1 for post in data["brands"] if not why_not_public(post)), Brand, "wp_post_id"),
            "reviews": (sum(1 for post in data["reviews"] if not why_not_public(post)), Review, "wp_post_id"),
        }
        for label, (found, model, key) in published.items():
            if found == 0 and model.objects.filter(**{f"{key}__isnull": False}).exists():
                raise CommandError(
                    f"--prune refused: the source returned no {label} and the catalog holds some; nothing was deleted",
                    returncode=2,
                )

    def brand_plan(self, post, meta, terms):
        """Return the plan of one published brand, or raise `Rejected`.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-h
        """
        term_ids = terms.get(post["ID"], [])
        if len(term_ids) != 1:
            raise Rejected(f"has {len(term_ids)} industry terms; it needs exactly one")
        body_text = plain_text(post["post_content"])
        rating = meta.get("average_rating") or ""
        try:
            if not rating.isascii() or "_" in rating:
                raise InvalidOperation
            stored_rating = Decimal(rating) if rating.strip() else None
            # Decimal reads NaN and Infinity, which no column takes. Comparing a NaN raises InvalidOperation too.
            if stored_rating is not None and not 0 <= stored_rating <= 5:
                raise InvalidOperation
        except InvalidOperation:
            raise Rejected(f"average_rating {rating!r} is not a number from 0 to 5") from None
        values = {
            "name": post["post_title"],
            "slug": usable_slug(post["post_name"]),
            "industry": term_ids[0],
            "body_html": post["post_content"],
            "body_text": body_text,
            "website_url": meta.get("website_url") or "",
            "founded_year": founded_year(meta.get("founded_year") or ""),
            "headquarters": meta.get("headquarters") or "",
            "wp_average_rating": stored_rating,
            "seo_title": meta.get("_yoast_wpseo_title") or "",
            "seo_description": meta.get("_yoast_wpseo_metadesc") or "",
            "published_at": utc_time(post["post_date_gmt"]),
        }
        return Plan(post["ID"], values, {"short_description": short_description_from_text(body_text)})

    def review_plan(self, post, meta, users):
        """Return the plan of one published review, or raise `Rejected`.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
        """
        if not (meta.get("brand") or "").strip():
            raise Rejected("has no brand")
        brand = whole_number(meta["brand"], "brand")
        if post["post_author"] not in users:
            raise Rejected(f"its author, user {post['post_author']}, does not exist")
        raw_rating = meta.get("rating")
        if raw_rating is None or not str(raw_rating).strip():
            raise Rejected("has no rating")
        try:
            rating = whole_number(raw_rating, "rating")
        except Rejected:
            raise Rejected(f"rating {raw_rating!r} is not a whole number from 1 to 5") from None
        if not 1 <= rating <= 5:
            raise Rejected(f"rating {raw_rating!r} is not a whole number from 1 to 5")
        values = {
            "brand": brand,
            "reviewer": post["post_author"],
            "title": post["post_title"],
            "slug": usable_slug(post["post_name"]),
            "body_html": post["post_content"],
            "body_text": plain_text(post["post_content"]),
            "rating": rating,
            "reviewer_name": meta.get("reviewer_name") or "",
            "reviewer_location": meta.get("reviewer_location") or "",
            "published_at": utc_time(post["post_date_gmt"]),
        }
        return Plan(post["ID"], values)

    def write(self, label, model, key, plans, refs, path_prefix=None):
        """Write one type's plans in one transaction, each row in its own savepoint; return `{wp id: row}`.

        Rows that pass their slugs round share one savepoint: all of them are written or none (D45).

        A row whose hash is unchanged is not saved. An update names the fields
        it writes, never `short_description`. A row that fails rolls back alone.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#rules-of-the-import
        """
        tally = self.tallies[label]
        singular = label[:-3] + "y" if label.endswith("ies") else label[:-1]
        existing = {getattr(row, key): row for row in model.objects.all()}
        # The rows WordPress no longer publishes, by the slug each still holds (D45).
        gone = {wp_id: row for wp_id, row in existing.items() if wp_id and wp_id not in self.published[label]}
        stale = {row.slug: row for row in gone.values() if hasattr(row, "slug")}
        written = {}
        self.unkept = {}
        with transaction.atomic():
            for group in write_order(plans, existing):
                done = []
                try:
                    with transaction.atomic():
                        if len(group) > 1:
                            # The last row of a ring lets go of its slug first; this name is never committed.
                            last = existing[group[-1].wp_id]
                            model.objects.filter(pk=last.pk).update(slug=uuid4().hex)
                        for plan in group:
                            values = self.resolve(plan.values, refs)
                            done.append(self.write_row(model, key, plan, values, existing, stale, path_prefix))
                        if len(group) > 1 and path_prefix:
                            for plan in group:
                                self.clear_redirect(path_prefix, plan.values["slug"])
                except OperationalError:
                    # The database's trouble, never the row's: the run ends (decision 220.13).
                    raise
                except (Rejected, DatabaseError) as exc:
                    failed = group[min(len(done), len(group) - 1)]
                    self.name_row("rejected", singular, key, failed.wp_id, self.why_rejected(model, key, failed, exc))
                    for plan in group:
                        if plan is not failed:
                            self.name_row("rejected", singular, key, plan.wp_id, self.slug_holder(model, key, plan))
                else:
                    for plan, (row, outcome) in zip(group, done, strict=True):
                        written[plan.wp_id] = row
                        tally[outcome] += 1
        for plan in plans:
            if plan.wp_id in written:
                self.name_scripts(model, key, plan)
        self.name_unkept(label, model, singular, key, path_prefix)
        return written

    def name_scripts(self, model, key, plan):
        """Print one line for each stored text that could run as a script; change nothing (decision 220.24, D46).

        The line names the table, the row, and the field, and never holds the script.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#scripts-in-the-data
        """
        for name, place in WP_PLACES[model].items():
            if signs := script_signs(plan.values[name], is_address=name == "website_url"):
                self.stdout.write(
                    f"noted {model._meta.model_name} {key}={plan.wp_id}: {settings.WP_SOURCE['TABLE_PREFIX']}{place} "
                    f"holds {' and '.join(signs)}; imported unchanged"
                )

    def why_rejected(self, model, key, plan, exc):
        """Return the reason one row was rejected, in plain words where the cause is a slug another row holds.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
        """
        if isinstance(exc, Rejected):
            return str(exc)
        if isinstance(exc, IntegrityError) and (reason := self.slug_holder(model, key, plan)):
            return reason
        detail = str(exc).strip().splitlines()[0] if str(exc).strip() else exc.__class__.__name__
        return f"does not fit the catalog: {detail}"

    def write_row(self, model, key, plan, values, existing, stale, path_prefix):
        """Create, update, or leave one row; return it and the count it belongs to.

        A new row whose slug a stale row still holds takes that row over, so
        nothing is deleted and what Django owns on it stays (D45).

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
        """
        row = existing.get(plan.wp_id)
        if row is not None and row.source_hash == plan.source_hash:
            return row, "unchanged"
        in_the_way = stale.get(plan.values.get("slug"))
        if row is None and in_the_way is None:
            row = model(**{key: plan.wp_id}, **values, **plan.create_only, source_hash=plan.source_hash)
            row.save()
            if path_prefix:
                self.clear_redirect(path_prefix, row.slug)
            return row, "created"

        fields = [*values, "source_hash"]
        taken_over = row is None
        if taken_over:
            row = model.objects.get(pk=in_the_way.pk)
            old_id = getattr(row, key)
            setattr(row, key, plan.wp_id)
            fields.append(key)
            if model is Brand and row.short_description == short_description_from_text(row.body_text):
                # Nobody edited it in Django: the new brand gets its own.
                row.short_description = plan.create_only["short_description"]
                fields.append("short_description")
        elif in_the_way is not None:
            self.refuse_to_free(model, key, in_the_way)
            model.objects.filter(pk=in_the_way.pk).update(slug=uuid4().hex)

        old_slug = getattr(row, "slug", None)
        for name, value in values.items():
            setattr(row, name, value)
        row.source_hash = plan.source_hash
        if hasattr(row, "updated_at"):
            fields.append("updated_at")
        row.save(update_fields=fields)
        if path_prefix and old_slug != row.slug:
            if not self.record_redirect(path_prefix, old_slug, row.slug):
                self.unkept[plan.wp_id] = old_slug

        if in_the_way is not None:
            del stale[row.slug]
        if taken_over:
            self.replaced.append((model, old_id, row))
            self.stdout.write(
                f"replaced {model._meta.model_name} {key}={old_id} with {key}={plan.wp_id}: WordPress no longer "
                f"publishes {old_id}, and its slug `{row.slug}` is {plan.wp_id}'s now"
            )
        elif in_the_way is not None:
            # Until this run's prune deletes it, the stale row waits at the address just given up.
            model.objects.filter(pk=in_the_way.pk).update(slug=old_slug)
            in_the_way.slug = old_slug
            stale[old_slug] = in_the_way
        return row, "updated"

    def refuse_to_free(self, model, key, row):
        """Raise `Rejected` unless this run's `--prune` will delete the stale row that holds a wanted slug (D45).

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
        """
        held = f"the slug `{row.slug}` is held by {model._meta.model_name} {key}={getattr(row, key)}, which "
        if model is Brand and row.reviews.filter(wp_post_id__isnull=True).exists():
            raise Rejected(f"{held}WordPress no longer publishes but which holds reviews made in this app")
        if not self.prune:
            raise Rejected(f"{held}WordPress no longer publishes; --prune deletes that row and frees the slug")

    def slug_holder(self, model, key, plan):
        """Return, in plain words, which other row holds the slug a plan wants, or `None` when none does.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#acceptance-criteria
        """
        slug, kind = plan.values.get("slug"), model._meta.model_name
        row = model.objects.filter(slug=slug).exclude(**{key: plan.wp_id}).first() if slug else None
        if row is None:
            return None
        if getattr(row, key) is None:
            return f"the slug `{slug}` belongs to {'an' if kind[0] in 'aeiou' else 'a'} {kind} made in this app"
        return f"the slug `{slug}` is held by {kind} {key}={getattr(row, key)}, which did not give it up in this run"

    def name_kept_reviews(self):
        """Say which brands that took over a stale row still hold reviews that are not theirs in WordPress (D45).

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
        """
        if self.prune:
            return
        for model, old_id, row in self.replaced:
            if model is not Brand:
                continue
            kept = row.reviews.filter(wp_post_id__isnull=False).exclude(wp_post_id__in=self.published["reviews"])
            if number := kept.count():
                noun = "review" if number == 1 else "reviews"
                self.stdout.write(
                    f"kept on brand wp_post_id={row.wp_post_id}: {number} {noun} of wp_post_id={old_id} that "
                    "WordPress no longer publishes for it; --prune deletes them"
                )

    def resolve(self, values, refs):
        """Replace the WordPress ids of foreign keys with catalog rows; raise `Rejected` when one was not imported.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
        """
        resolved = dict(values)
        for name, rows in refs.items():
            if values[name] not in rows:
                raise Rejected(f"its {name} wp id {values[name]} was not imported")
            resolved[name] = rows[values[name]]
        return resolved

    def record_redirect(self, path_prefix, old_slug, new_slug):
        """Record a permanent redirect from the old address to the new one; return whether it fits (decision 220.15).

        A redirect from the new address, left by an earlier rename back, is
        removed so the two never loop. An address too long for the redirects
        table gets no redirect, so that the rename itself is still applied
        (decision 220.25).

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-m
        """
        old_path, new_path = f"/{path_prefix}/{old_slug}/", f"/{path_prefix}/{new_slug}/"
        self.clear_redirect(path_prefix, new_slug)
        if max(len(old_path), len(new_path)) > REDIRECT_LIMIT:
            return False
        Redirect.objects.update_or_create(site_id=settings.SITE_ID, old_path=old_path, defaults={"new_path": new_path})
        return True

    def name_unkept(self, label, model, singular, key, path_prefix):
        """Print one line for each renamed row whose old address got no redirect, unless it still answers.

        It answers when a published row holds it: another one, as after a swap, or the same one, when its
        rename was rolled back. So this runs once the rows are saved (decision 220.25).

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#what-the-command-prints
        """
        for wp_id, old_slug in self.unkept.items():
            if not model.objects.filter(slug=old_slug, **{f"{key}__in": self.published[label]}).exists():
                self.stdout.write(
                    f"renamed {singular} {key}={wp_id} without a redirect from /{path_prefix}/{old_slug}/: "
                    f"its old or its new address is over {REDIRECT_LIMIT} characters"
                )

    def clear_redirect(self, path_prefix, slug):
        """Remove the redirect from an address a row now holds, so it can never send a reader away from that row.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-m
        """
        Redirect.objects.filter(site_id=settings.SITE_ID, old_path=f"/{path_prefix}/{slug}/").delete()

    def missing_and_prune(self, label, model, key, published_ids, prune):
        """Count catalog rows gone from the source as missing; with `--prune`, delete them (decision 220.14).

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-l
        """
        tally = self.tallies[label]
        for row in model.objects.filter(**{f"{key}__isnull": False}).exclude(**{f"{key}__in": published_ids}):
            tally["missing"] += 1
            if not prune:
                continue
            if model is Brand and row.reviews.filter(wp_post_id__isnull=True).exists():
                self.stdout.write(f"kept brand {key}={getattr(row, key)}: holds reviews made in this app")
                continue
            lost = []
            try:
                with transaction.atomic():
                    if model is Brand:
                        lost = list(row.reviews.order_by("wp_post_id").values_list("wp_post_id", flat=True))
                    row.delete()
                tally["pruned"] += 1
            except OperationalError:
                raise
            except (ProtectedError, DatabaseError):
                continue
            # Django deletes a brand's reviews with it: each is counted and named here.
            for review_id in lost:
                self.tallies["reviews"]["missing"] += 1
                self.tallies["reviews"]["pruned"] += 1
                self.stdout.write(
                    f"pruned review wp_post_id={review_id}: its brand wp_post_id={getattr(row, key)} was deleted"
                )

    def name_row(self, word, kind, key, wp_id, reason):
        """Print one line for a rejected or skipped row: the word, the type, the WordPress id, and the reason.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#what-the-command-prints
        """
        self.tallies[{"industry": "industries", "reviewer": "reviewers", "brand": "brands", "review": "reviews"}[kind]][
            word
        ] += 1
        self.stdout.write(f"{word} {kind} {key}={wp_id}: {reason}")
