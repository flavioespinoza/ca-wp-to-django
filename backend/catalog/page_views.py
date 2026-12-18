"""Server-rendered page views for `/`, `/brand/<slug>/`, and `/review/<slug>/` (module 410).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#design
"""

from urllib.parse import quote

from django.conf import settings
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db.models import F
from django.http import HttpResponsePermanentRedirect
from django.shortcuts import render

from catalog.models import Industry, Review
from catalog.slugs import slug_forms
from catalog.views import brand_list_queryset

REVIEWS_PER_PAGE = 20


def _base_context():
    """Return shared template context with the configured site name (decision 410.17).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    return {"site_name": settings.SITE_NAME}


def _lowercase_redirect(prefix, slug, request):
    """Return a 301 redirect to `/{prefix}/{slug.lower()}/`, keeping the query string safely.

    The target always starts with `/{prefix}/` and percent-encodes the slug
    segment so crafted input can never redirect off-site (decision 410.3), in
    lower case hex, as WordPress writes it (decision 410.19).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    target = f"/{prefix}/{quote(slug.lower(), safe='').lower()}/"
    query = request.META.get("QUERY_STRING", "")
    if query:
        target = f"{target}?{query}"
    return HttpResponsePermanentRedirect(target)


def home(request):
    """Render the homepage with six Featured Brands and six Recent Reviews (decision 410.5).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#the-homepage
    """
    featured_brands = brand_list_queryset().order_by(F("average_raw").desc(nulls_last=True), "id")[:6]
    recent_reviews = Review.objects.select_related("brand").order_by("-published_at", "-id")[:6]
    ctx = _base_context()
    ctx.update({"featured_brands": featured_brands, "recent_reviews": recent_reviews})
    return render(request, "catalog/home.html", ctx)


def brand_detail(request, slug):
    """Render a brand page at `/brand/<slug>/`, redirecting uppercase slugs `301` (decisions 410.3, 410.6).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#the-brand-page
    """
    if slug != slug.lower():
        return _lowercase_redirect("brand", slug, request)

    brand_obj = brand_list_queryset().filter(slug__in=slug_forms(slug)).first()
    if brand_obj is None:
        return render(request, "catalog/not_found.html", _base_context(), status=404)

    reviews_qs = Review.objects.filter(brand=brand_obj).order_by("-published_at", "-id")
    paginator = Paginator(reviews_qs, REVIEWS_PER_PAGE)
    page_param = request.GET.get("page")
    if page_param is not None:
        try:
            page_obj = paginator.page(page_param)
        except (PageNotAnInteger, EmptyPage):
            return render(request, "catalog/not_found.html", _base_context(), status=404)
    else:
        page_obj = paginator.page(1)

    ctx = _base_context()
    ctx.update({"brand": brand_obj, "page_obj": page_obj})
    return render(request, "catalog/brand.html", ctx)


def review_detail(request, slug):
    """Render a review page at `/review/<slug>/`, redirecting uppercase slugs `301` (decisions 410.3, 410.7).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#the-review-page
    """
    if slug != slug.lower():
        return _lowercase_redirect("review", slug, request)

    review_obj = Review.objects.select_related("brand", "brand__industry").filter(slug__in=slug_forms(slug)).first()
    if review_obj is None:
        return render(request, "catalog/not_found.html", _base_context(), status=404)

    ctx = _base_context()
    ctx.update({"review": review_obj})
    return render(request, "catalog/review.html", ctx)


def page_not_found(request, exception=None):
    """Render the 404 page with the site header (decision 410.2).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    return render(request, "catalog/not_found.html", _base_context(), status=404)


def brand_list(request):
    """Render the `/brand/` mount page with serialized industries for `<BrandList />` (decisions 420.1, 420.9).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
    """
    industries = list(Industry.objects.order_by("name").values("slug", "name"))
    ctx = _base_context()
    ctx.update({"industries": industries})
    return render(request, "catalog/brand_list.html", ctx)
