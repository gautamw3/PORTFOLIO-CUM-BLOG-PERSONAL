from django.conf import settings
from django.contrib import messages
from django.db.models import Case, Count, IntegerField, Q, Value, When
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse

from portfolio.form_submissions import is_async_submission, json_form_response
from portfolio.views import get_site_social_media_context
from portfolio.utils import validate_turnstile

from .forms import BlogCommentForm
from .models import BlogCategory, BlogPost


def gtm_blog(request):
    categories = (
        BlogCategory.objects.annotate(
            published_count=Count(
                "posts",
                filter=Q(posts__is_published=True),
            )
        )
        .filter(published_count__gt=0)
        .order_by("name")
    )
    selected_category = None
    category_slug = request.GET.get("category")
    if category_slug:
        selected_category = categories.filter(slug=category_slug).first()

    posts = (
        BlogPost.objects.filter(is_published=True)
        .select_related("category")
        .prefetch_related("tags")
    )
    if selected_category is not None:
        posts = posts.filter(category=selected_category)

    context = {
        "page_title": (
            f"{selected_category.name} Insights"
            if selected_category is not None
            else "Technical Insights"
        ),
        "categories": categories,
        "posts": posts,
        "selected_category": selected_category,
    }
    if is_async_submission(request):
        context["posts"] = list(posts)
        return JsonResponse(
            {
                "html": render_to_string(
                    "blog/partials/blog_listing.html",
                    context,
                    request=request,
                ),
                "page_title": context["page_title"],
                "article_count": len(context["posts"]),
                "category_name": (
                    selected_category.name if selected_category is not None else ""
                ),
            }
        )

    context.update(get_site_social_media_context())
    return render(request, "blog/gtm_blog.html", context)


def blog_article(request, slug):
    post = get_object_or_404(
        BlogPost.objects.select_related("category").prefetch_related("tags"),
        slug=slug,
        is_published=True,
    )
    site_key = settings.TURNSTILE_SITE_KEY
    secret_key = settings.TURNSTILE_SECRET_KEY
    commenting_enabled = bool(site_key and secret_key)

    if request.method == "POST":
        async_request = is_async_submission(request)
        comment_form = BlogCommentForm(request.POST)
        if not comment_form.is_valid():
            if async_request:
                return json_form_response(
                    False,
                    "Please correct the highlighted fields and try again.",
                    errors=comment_form.errors.get_json_data(),
                    status=400,
                )
        else:
            token = request.POST.get("cf-turnstile-response")
            verified = False
            if token and commenting_enabled:
                remote_ip = request.headers.get("CF-Connecting-IP") or request.META.get(
                    "REMOTE_ADDR"
                )
                verification = validate_turnstile(token, secret_key, remote_ip)
                verified = (
                    isinstance(verification, dict)
                    and verification.get("success") is True
                )

            if verified:
                comment = comment_form.save(commit=False)
                comment.post = post
                comment.save()
                success_message = "Thanks for joining the discussion. Your comment is awaiting review."
                if async_request:
                    return json_form_response(True, success_message)
                messages.success(
                    request,
                    success_message,
                )
                return redirect(
                    f"{reverse('blog_article', kwargs={'slug': post.slug})}#comments"
                )

            captcha_error = (
                "Please complete the security check before submitting your comment."
            )
            if async_request:
                return json_form_response(False, captcha_error, status=400)
            messages.error(request, captcha_error)
    else:
        comment_form = BlogCommentForm()

    context = {
        "page_title": post.title,
        "post": post,
        "comments": post.comments.filter(is_approved=True).prefetch_related("replies"),
        "related_posts": (
            BlogPost.objects.filter(is_published=True)
            .exclude(pk=post.pk)
            .filter(Q(category=post.category) | Q(tags__in=post.tags.all()))
            .annotate(
                shared_tag_count=Count(
                    "tags",
                    filter=Q(tags__in=post.tags.all()),
                    distinct=True,
                ),
                same_category=Case(
                    When(category=post.category, then=Value(1)),
                    default=Value(0),
                    output_field=IntegerField(),
                ),
            )
            .select_related("category")
            .prefetch_related("tags")
            .order_by(
                "-shared_tag_count",
                "-same_category",
                "-published_at",
                "-created_at",
            )
            .distinct()[:5]
        ),
        "comment_form": comment_form,
        "turnstile_site_key": site_key,
        "commenting_enabled": commenting_enabled,
    }
    context.update(get_site_social_media_context())
    return render(request, "blog/article_detail.html", context)
