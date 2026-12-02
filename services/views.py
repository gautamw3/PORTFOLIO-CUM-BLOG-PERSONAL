import hashlib
import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.http import HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from portfolio.forms import ContactUs
from portfolio.views import get_site_social_media_context

from .forms import ReviewSubmissionForm
from .models import Review, ServicePage

logger = logging.getLogger(__name__)

REVIEW_EDIT_COOKIE = "pending_testimonial_edit"
REVIEW_EDIT_COOKIE_PATH = "/reviews/"
REVIEW_EDIT_WINDOW = timedelta(hours=12)


def _contact_form():
    return ContactUs(initial={"subject": "Service enquiry"})


def get_featured_reviews():
    return Review.objects.order_by("-created_at", "-pk")


def _get_editable_review(request):
    token = request.COOKIES.get(REVIEW_EDIT_COOKIE)
    if not token:
        return None, False

    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    review = Review.objects.filter(edit_token_hash=token_hash).first()
    if review is None:
        return None, True

    if (
        review.edit_token_expires_at is None
        or review.edit_token_expires_at <= timezone.now()
    ):
        Review.objects.filter(pk=review.pk).update(
            edit_token_hash=None,
            edit_token_expires_at=None,
        )
        return None, True

    return review, False


def service_list(request):
    context = {
        "page_title": "Software Development Services",
        "services": ServicePage.objects.filter(is_published=True),
        "form": _contact_form(),
        "turnstile_site_key": settings.TURNSTILE_SITE_KEY,
        "featured_reviews": get_featured_reviews(),
    }
    context.update(get_site_social_media_context())
    return render(request, "services/service_list.html", context)


def service_detail(request, slug):
    service = get_object_or_404(ServicePage, slug=slug, is_published=True)
    context = {
        "page_title": service.seo_title or service.title,
        "service": service,
        "form": ContactUs(initial={"subject": f"Enquiry: {service.title}"}),
        "turnstile_site_key": settings.TURNSTILE_SITE_KEY,
        "featured_reviews": get_featured_reviews(),
    }
    context.update(get_site_social_media_context())
    return render(request, "services/service_detail.html", context)


def reviews(request):
    open_review_modal = False
    editable_review, clear_edit_cookie = _get_editable_review(request)

    if request.method == "POST":
        if request.POST.get("edit_review") == "1" and editable_review is None:
            messages.info(
                request,
                "This review is no longer editable because its 12-hour edit window expired.",
            )
            response = redirect("reviews")
            response.delete_cookie(
                REVIEW_EDIT_COOKIE,
                path=REVIEW_EDIT_COOKIE_PATH,
                samesite="Lax",
            )
            return response

        review_form = ReviewSubmissionForm(
            request.POST,
            instance=editable_review,
        )
        open_review_modal = True
        if review_form.is_valid():
            review = review_form.save(commit=False)
            review.is_sample = False
            if editable_review is not None:
                review.save()
                messages.success(request, "Your review was updated.")
                return redirect("reviews")

            token = secrets.token_urlsafe(32)
            expires_at = timezone.now() + REVIEW_EDIT_WINDOW
            review.edit_token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
            review.edit_token_expires_at = expires_at
            review.save()
            messages.success(
                request,
                "Your review is published. You can edit it for 12 hours.",
            )
            response = redirect("reviews")
            response.set_cookie(
                REVIEW_EDIT_COOKIE,
                token,
                max_age=int(REVIEW_EDIT_WINDOW.total_seconds()),
                httponly=True,
                secure=request.is_secure(),
                samesite="Lax",
                path=REVIEW_EDIT_COOKIE_PATH,
            )
            return response
        logger.info("Public review submission failed validation")
    elif request.method != "GET":
        response = HttpResponseNotAllowed(["GET", "POST"])
        if clear_edit_cookie:
            response.delete_cookie(
                REVIEW_EDIT_COOKIE,
                path=REVIEW_EDIT_COOKIE_PATH,
                samesite="Lax",
            )
        return response
    else:
        review_form = ReviewSubmissionForm(instance=editable_review)

    page_obj = Paginator(
        Review.objects.order_by("-created_at", "-pk"),
        6,
    ).get_page(request.GET.get("page"))
    context = {
        "page_title": "Reviews",
        "page_obj": page_obj,
        "review_form": review_form,
        "open_review_modal": open_review_modal,
        "editing_review": editable_review is not None,
    }
    response = render(request, "services/reviews.html", context)
    if clear_edit_cookie:
        response.delete_cookie(
            REVIEW_EDIT_COOKIE,
            path=REVIEW_EDIT_COOKIE_PATH,
            samesite="Lax",
        )
    return response
