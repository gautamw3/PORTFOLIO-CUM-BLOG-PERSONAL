from unittest.mock import patch

from django.contrib import admin
from django.contrib.admin.widgets import (
    FilteredSelectMultiple,
    RelatedFieldWidgetWrapper,
)
from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from .models import BlogCategory, BlogComment, BlogCommentReply, BlogPost, BlogTag


@override_settings(
    TURNSTILE_SITE_KEY="test-site-key",
    TURNSTILE_SECRET_KEY="test-secret-key",
)
class GtmBlogViewTests(TestCase):
    def test_blog_page_lists_published_posts_and_categories(self):
        post = BlogPost.objects.get(slug="mutable-default-arguments")
        post.tags.add(BlogTag.objects.create(name="Python", slug="python"))
        BlogPost.objects.create(
            title="Unpublished Python note",
            slug="unpublished-python-note",
            category=BlogCategory.objects.get(slug="python"),
            excerpt="Draft only.",
            content="<p>Draft content.</p>",
        )
        response = self.client.get(reverse("gtm_blog"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "blog/gtm_blog.html")
        self.assertContains(response, "/static/blog/css/gtm_blog.css")
        self.assertContains(response, "/static/blog/js/gtm_blog.js")
        self.assertNotContains(response, 'href=""')
        self.assertContains(response, "Technical Insights")
        self.assertContains(response, "Mutable default arguments")
        self.assertContains(response, '<span class="post-tag">Python</span>', html=True)
        self.assertNotContains(response, "Unpublished Python note")

    def test_category_filter_only_shows_matching_posts(self):
        response = self.client.get(
            reverse("gtm_blog"),
            {"category": "python"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "<h1>Python Insights</h1>", html=True)
        self.assertContains(response, "Mutable default arguments")
        self.assertContains(response, "Python&#x27;s is vs ==:")
        self.assertNotContains(response, "A practical guide to reliable Django APIs")

    def test_ajax_category_filter_returns_listing_fragment_and_metadata(self):
        response = self.client.get(
            reverse("gtm_blog"),
            {"category": "python"},
            HTTP_ACCEPT="application/json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/json")
        payload = response.json()
        listing = payload["html"]
        self.assertEqual(payload["page_title"], "Python Insights")
        self.assertEqual(
            payload["article_count"],
            BlogPost.objects.filter(is_published=True, category__slug="python").count(),
        )
        self.assertEqual(payload["category_name"], "Python")
        self.assertIn("<h1>Python Insights</h1>", listing)
        self.assertIn('class="category-pill is-active"', listing)
        self.assertIn("Mutable default arguments", listing)
        self.assertNotIn("A practical guide to reliable Django APIs", listing)
        self.assertNotIn("<html", listing)

    def test_article_detail_renders_content_and_turnstile(self):
        post = BlogPost.objects.get(slug="mutable-default-arguments")
        post.tags.add(BlogTag.objects.create(name="Python", slug="python"))
        response = self.client.get(
            reverse("blog_article", kwargs={"slug": "mutable-default-arguments"})
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "blog/article_detail.html")
        self.assertContains(response, "/static/blog/css/article_detail.css")
        self.assertContains(response, "/static/blog/js/article_detail.js")
        self.assertNotContains(response, 'href=""')
        self.assertContains(response, 'data-sitekey="test-site-key"')
        self.assertContains(response, "same list")
        self.assertContains(
            response, '<span class="article-tag">Python</span>', html=True
        )

    def test_approved_comments_show_author_replies_but_unapproved_ones_stay_hidden(
        self,
    ):
        post = BlogPost.objects.get(slug="mutable-default-arguments")
        approved_comment = BlogComment.objects.create(
            post=post,
            name="Ada",
            email="ada@example.com",
            body="Why does the list persist between calls?",
            is_approved=True,
        )
        BlogCommentReply.objects.create(
            comment=approved_comment,
            body="Default values are created once, when the function is defined.",
        )
        unapproved_comment = BlogComment.objects.create(
            post=post,
            name="Grace",
            email="grace@example.com",
            body="This question is still awaiting review.",
            is_approved=False,
        )
        BlogCommentReply.objects.create(
            comment=unapproved_comment,
            body="This reply must remain private until the comment is approved.",
        )

        response = self.client.get(reverse("blog_article", kwargs={"slug": post.slug}))

        self.assertContains(response, "Why does the list persist between calls?")
        self.assertContains(response, "Default values are created once")
        self.assertContains(response, "Author")
        self.assertNotContains(response, "This question is still awaiting review.")
        self.assertNotContains(
            response,
            "This reply must remain private until the comment is approved.",
        )

    def test_article_sidebar_shows_up_to_five_related_published_posts(self):
        current_post = BlogPost.objects.get(slug="mutable-default-arguments")
        shared_tag = BlogTag.objects.create(name="Python", slug="python")
        current_post.tags.add(shared_tag)
        related_posts = []
        for index in range(6):
            related_post = BlogPost.objects.create(
                title=f"Related Python article {index}",
                slug=f"related-python-article-{index}",
                category=current_post.category,
                excerpt=f"A short summary for related article {index}.",
                content="<p>Related content.</p>",
                is_published=True,
            )
            related_post.tags.add(shared_tag)
            related_posts.append(related_post)

        response = self.client.get(
            reverse("blog_article", kwargs={"slug": current_post.slug})
        )

        recommendations = response.context["related_posts"]
        self.assertEqual(len(recommendations), 5)
        self.assertNotIn(current_post, recommendations)
        self.assertContains(response, "Related reads")
        self.assertContains(response, "A short summary for related article")
        self.assertContains(response, "Python")
        self.assertContains(
            response, '<span class="related-tag">Python</span>', html=True
        )
        self.assertContains(
            response,
            reverse("blog_article", kwargs={"slug": recommendations[0].slug}),
        )

    def test_post_admin_uses_multi_select_and_allows_adding_tags(self):
        category = BlogCategory.objects.get(slug="python")
        python_tag = BlogTag.objects.create(name="Python", slug="python")
        django_tag = BlogTag.objects.create(name="Django", slug="django")
        request = RequestFactory().get("/admin/blog/blogpost/add/")
        request.user = get_user_model().objects.create_superuser(
            username="blog-admin",
            email="admin@example.com",
            password="test-password",
        )
        post_admin = admin.site._registry[BlogPost]
        form_class = post_admin.get_form(request)
        tags_widget = form_class.base_fields["tags"].widget
        self.assertIsInstance(tags_widget, RelatedFieldWidgetWrapper)
        self.assertIsInstance(tags_widget.widget, FilteredSelectMultiple)
        self.assertTrue(tags_widget.can_add_related)

        form = form_class(
            data={
                "title": "Tag authoring test",
                "slug": "tag-authoring-test",
                "category": category.pk,
                "excerpt": "A test summary.",
                "content": "<p>Test content.</p>",
                "read_time_minutes": 5,
                "is_published": False,
                "tags": [python_tag.pk, django_tag.pk],
            }
        )

        self.assertTrue(form.is_valid(), form.errors)
        post = form.save()

        self.assertEqual(
            set(post.tags.values_list("name", flat=True)),
            {"Python", "Django"},
        )

    def test_comment_submission_requires_a_turnstile_token(self):
        response = self.client.post(
            reverse("blog_article", kwargs={"slug": "mutable-default-arguments"}),
            {
                "name": "Ada",
                "email": "ada@example.com",
                "body": "How can I identify shared defaults in a codebase?",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(BlogComment.objects.count(), 0)
        self.assertContains(response, "Please complete the security check")

    def test_comment_submission_rejects_failed_turnstile_verification(self):
        with patch(
            "blog.views.validate_turnstile",
            return_value={"success": False},
        ):
            response = self.client.post(
                reverse("blog_article", kwargs={"slug": "mutable-default-arguments"}),
                {
                    "name": "Ada",
                    "email": "ada@example.com",
                    "body": "A verified token is required.",
                    "cf-turnstile-response": "invalid-token",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(BlogComment.objects.count(), 0)
        self.assertContains(response, "Please complete the security check")

    def test_verified_comment_is_saved_for_its_post_and_moderated(self):
        with patch("blog.views.validate_turnstile", return_value={"success": True}):
            response = self.client.post(
                reverse("blog_article", kwargs={"slug": "mutable-default-arguments"}),
                {
                    "name": "Ada",
                    "email": "ada@example.com",
                    "body": "How can I identify shared defaults in a codebase?",
                    "cf-turnstile-response": "valid-token",
                },
            )

        self.assertRedirects(
            response,
            "/tech-insights/mutable-default-arguments/#comments",
            fetch_redirect_response=False,
        )
        comment = BlogComment.objects.get()
        self.assertEqual(comment.post.slug, "mutable-default-arguments")
        self.assertFalse(comment.is_approved)

        page = self.client.get(
            reverse("blog_article", kwargs={"slug": "mutable-default-arguments"})
        )
        self.assertNotContains(page, comment.body)

        comment.is_approved = True
        comment.save(update_fields=["is_approved"])
        self.assertContains(
            self.client.get(
                reverse("blog_article", kwargs={"slug": "mutable-default-arguments"})
            ),
            comment.body,
        )

    def test_async_comment_submission_returns_json_without_redirecting(self):
        with patch("blog.views.validate_turnstile", return_value={"success": True}):
            response = self.client.post(
                reverse("blog_article", kwargs={"slug": "mutable-default-arguments"}),
                {
                    "name": "Ada",
                    "email": "ada@example.com",
                    "body": "Can this be submitted without reloading?",
                    "cf-turnstile-response": "valid-token",
                },
                HTTP_X_REQUESTED_WITH="XMLHttpRequest",
            )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"])
        self.assertEqual(BlogComment.objects.count(), 1)
        self.assertFalse(BlogComment.objects.get().is_approved)

    def test_async_comment_validation_returns_field_errors_as_json(self):
        response = self.client.post(
            reverse("blog_article", kwargs={"slug": "mutable-default-arguments"}),
            {
                "name": "Ada",
                "email": "not-an-email",
                "body": "A comment",
                "cf-turnstile-response": "unused-token",
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("email", response.json()["errors"])
        self.assertEqual(BlogComment.objects.count(), 0)

    def test_async_comment_rejects_executable_markup(self):
        response = self.client.post(
            reverse("blog_article", kwargs={"slug": "mutable-default-arguments"}),
            {
                "name": "Ada",
                "email": "ada@example.com",
                "body": "<script>alert(1)</script>A thoughtful comment",
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("body", response.json()["errors"])
        self.assertEqual(BlogComment.objects.count(), 0)

    def test_async_comment_requires_turnstile_and_returns_json_error(self):
        with patch("blog.views.validate_turnstile", return_value={"success": False}):
            response = self.client.post(
                reverse("blog_article", kwargs={"slug": "mutable-default-arguments"}),
                {
                    "name": "Ada",
                    "email": "ada@example.com",
                    "body": "A verified token is required.",
                    "cf-turnstile-response": "invalid-token",
                },
                HTTP_X_REQUESTED_WITH="XMLHttpRequest",
            )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()["success"])
        self.assertIn("security check", response.json()["message"])
        self.assertEqual(BlogComment.objects.count(), 0)

    @override_settings(TURNSTILE_SITE_KEY=None, TURNSTILE_SECRET_KEY=None)
    def test_comment_form_is_hidden_when_turnstile_is_not_configured(self):
        response = self.client.get(
            reverse("blog_article", kwargs={"slug": "mutable-default-arguments"})
        )

        self.assertContains(response, "Commenting is temporarily unavailable")
        self.assertNotContains(response, "Submit comment")

    def test_invalid_comment_fields_are_not_saved(self):
        response = self.client.post(
            reverse("blog_article", kwargs={"slug": "mutable-default-arguments"}),
            {
                "name": "Ada",
                "email": "not-an-email",
                "body": "A comment",
                "cf-turnstile-response": "unused-token",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(BlogComment.objects.count(), 0)
        self.assertContains(response, "Enter a valid email address.")

    def test_blog_models_are_registered_with_admin(self):
        self.assertIn(BlogCategory, admin.site._registry)
        self.assertIn(BlogPost, admin.site._registry)
        self.assertIn(BlogComment, admin.site._registry)
        comment_admin = admin.site._registry[BlogComment]
        self.assertTrue(
            any(inline.model is BlogCommentReply for inline in comment_admin.inlines)
        )

    def test_comment_admin_page_provides_author_reply_editor(self):
        comment = BlogComment.objects.create(
            post=BlogPost.objects.get(slug="mutable-default-arguments"),
            name="Ada",
            email="ada@example.com",
            body="How does this work?",
        )
        admin_user = get_user_model().objects.create_superuser(
            username="reply-admin",
            email="admin@example.com",
            password="test-password",
        )
        self.client.force_login(admin_user)

        response = self.client.get(
            reverse("admin:blog_blogcomment_change", args=(comment.pk,))
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Author replies")
        self.assertContains(response, "author_name")
