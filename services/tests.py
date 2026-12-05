import hashlib
from datetime import timedelta
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError
from django.contrib import admin
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from portfolio.models import ClientLead

from . import views
from .admin import ReviewAdmin
from .models import Review, ServicePage


@override_settings(
    TURNSTILE_SITE_KEY="test-site-key",
    TURNSTILE_SECRET_KEY="test-secret-key",
)
class ServicePageTests(TestCase):
    def test_service_index_lists_published_pages_and_shared_contact_form(self):
        response = self.client.get(reverse("services:service_list"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["services"].count(), 4)
        self.assertContains(response, "/static/services/css/service_list.css")
        self.assertNotContains(response, 'href=""')
        self.assertContains(response, "Custom Software Development")
        self.assertContains(response, "Software Support &amp; Maintenance")
        self.assertContains(response, 'id="contact_form"')
        self.assertContains(response, "data-async-form")
        self.assertContains(response, "data-review-carousel")
        self.assertContains(response, "Reviews")
        self.assertContains(response, "section-head reviews-section-heading")
        self.assertContains(response, "reviews-card reviews-slide glass h-100")
        self.assertContains(response, "data-review-previous")
        self.assertContains(response, "data-review-next")
        self.assertContains(response, "reviews-section-footer")
        self.assertContains(response, "reviewer-name")
        self.assertNotContains(response, "testimonial")
        self.assertContains(response, reverse("contact_us"))

    def test_service_detail_renders_editable_content_seo_and_prefilled_form(self):
        service = ServicePage.objects.get(slug="custom-software-development")

        response = self.client.get(service.get_absolute_url())

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "/static/services/css/service_detail.css")
        self.assertContains(response, "NIST Secure Software Development Framework")
        self.assertContains(response, service.seo_description)
        self.assertContains(response, "Enquiry: Custom Software Development")
        self.assertContains(response, 'data-sitekey="test-site-key"')
        self.assertContains(response, "data-review-carousel")
        self.assertContains(response, "Reviews")
        self.assertContains(response, "section-head reviews-section-heading")
        self.assertContains(response, "reviews-card reviews-slide glass h-100")
        self.assertContains(response, "data-review-previous")
        self.assertContains(response, "data-review-next")
        self.assertContains(response, "reviews-section-footer")
        self.assertContains(response, "reviewer-name")
        self.assertNotContains(response, "testimonial")

    def test_unpublished_service_is_not_publicly_accessible(self):
        service = ServicePage.objects.get(slug="custom-software-development")
        service.is_published = False
        service.save(update_fields=["is_published"])

        self.assertNotContains(
            self.client.get(reverse("services:service_list")),
            service.title,
        )
        self.assertEqual(self.client.get(service.get_absolute_url()).status_code, 404)

    def test_service_pages_are_editable_in_admin(self):
        self.assertIn(ServicePage, admin.site._registry)
        model_admin = admin.site._registry[ServicePage]
        self.assertIn("content", model_admin.get_fields(None))
        self.assertIn("seo_description", model_admin.get_fields(None))

    def test_reviews_admin_has_no_sample_or_approval_controls(self):
        self.assertIn(Review, admin.site._registry)
        review_admin = admin.site._registry[Review]
        self.assertIsInstance(review_admin, ReviewAdmin)
        self.assertNotIn("is_sample", [field.name for field in Review._meta.fields])
        self.assertNotIn("is_sample", review_admin.list_display)
        self.assertNotIn("is_sample", review_admin.list_filter)
        self.assertNotIn("is_approved", [field.name for field in Review._meta.fields])
        self.assertNotIn("approve_testimonials", ReviewAdmin.actions or ())

    @patch("portfolio.views.send_new_client_lead_mail")
    @patch("portfolio.views.send_client_lead_notification")
    @patch("portfolio.views.validate_turnstile", return_value={"success": True})
    def test_async_contact_submission_saves_lead_and_returns_json(
        self, _validate_turnstile, _send_notification, send_acknowledgement
    ):
        response = self.client.post(
            reverse("contact_us"),
            {
                "client_name": "Ada Lovelace",
                "client_email": "ada@example.com",
                "subject": "Django application support",
                "message": "I need help maintaining an existing application.",
                "cf-turnstile-response": "valid-token",
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["success"], True)
        self.assertIn("message has been received", response.json()["message"])
        self.assertEqual(ClientLead.objects.count(), 1)
        send_acknowledgement.assert_called_once()

    @patch(
        "portfolio.views.send_new_client_lead_mail",
        side_effect=ClientError(
            {"Error": {"Code": "InvalidClientTokenId", "Message": "Invalid token"}},
            "SendEmail",
        ),
    )
    @patch("portfolio.views.send_client_lead_notification")
    @patch("portfolio.views.validate_turnstile", return_value={"success": True})
    def test_internal_notification_is_attempted_if_acknowledgement_fails(
        self, _validate_turnstile, send_notification, _send_acknowledgement
    ):
        response = self.client.post(
            reverse("contact_us"),
            {
                "client_name": "Ada Lovelace",
                "client_email": "ada@example.com",
                "subject": "Django application support",
                "message": "I need help maintaining an existing application.",
                "cf-turnstile-response": "valid-token",
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["success"], True)
        self.assertIn(
            "confirmation email could not be sent",
            response.json()["message"],
        )
        self.assertEqual(ClientLead.objects.count(), 1)
        send_notification.assert_called_once()

    @patch("portfolio.views.validate_turnstile", return_value={"success": True})
    def test_async_contact_validation_errors_are_json_and_do_not_save(self, _validate):
        response = self.client.post(
            reverse("contact_us"),
            {
                "client_name": "Ada Lovelace",
                "client_email": "not-an-email",
                "subject": "Django application support",
                "message": "Please contact me.",
                "cf-turnstile-response": "valid-token",
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("client_email", response.json()["errors"])
        self.assertEqual(ClientLead.objects.count(), 0)

    @patch("portfolio.views.validate_turnstile", return_value={"success": True})
    def test_async_contact_rejects_executable_markup(self, _validate):
        response = self.client.post(
            reverse("contact_us"),
            {
                "client_name": "Ada Lovelace",
                "client_email": "ada@example.com",
                "subject": "Django application support",
                "message": '<p onclick="alert(1)">Please contact me about support.</p>',
                "cf-turnstile-response": "valid-token",
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("message", response.json()["errors"])
        self.assertEqual(ClientLead.objects.count(), 0)

    @patch("portfolio.views.validate_turnstile", return_value={"success": False})
    def test_async_contact_requires_turnstile_before_saving(self, _validate):
        response = self.client.post(
            reverse("contact_us"),
            {
                "client_name": "Ada Lovelace",
                "client_email": "ada@example.com",
                "subject": "Django application support",
                "message": "Please contact me.",
                "cf-turnstile-response": "invalid-token",
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()["success"])
        self.assertIn("security check", response.json()["message"])
        self.assertEqual(ClientLead.objects.count(), 0)


@pytest.mark.django_db
def test_reviews_are_published_immediately_and_editable_for_twelve_hours():
    client = Client()
    response = client.post(
        reverse("reviews"),
        {
            "reviewer_name": "A service visitor",
            "reviewer_rating": "4",
            "review_description": "Clear communication and dependable delivery.",
        },
    )

    assert response.status_code == 302
    cookie = response.cookies[views.REVIEW_EDIT_COOKIE]
    token = cookie.value
    assert cookie["httponly"]
    assert cookie["samesite"] == "Lax"
    assert int(cookie["max-age"]) == int(views.REVIEW_EDIT_WINDOW.total_seconds())
    assert cookie["path"] == views.REVIEW_EDIT_COOKIE_PATH

    review = Review.objects.get(reviewer_name="A service visitor")
    original_expiry = review.edit_token_expires_at
    assert review.edit_token_hash == hashlib.sha256(token.encode("utf-8")).hexdigest()

    page = client.get(reverse("reviews"))
    assert page.status_code == 200
    assert any(template.name == "services/reviews.html" for template in page.templates)
    assert b"A service visitor" in page.content
    assert b"Your review is published." in page.content
    assert b'data-has-editable-review="true"' in page.content
    assert b'data-open-initially="false"' in page.content

    for description in ("Updated review one.", "Updated review two."):
        update_response = client.post(
            reverse("reviews"),
            {
                "edit_review": "1",
                "reviewer_name": "A service visitor",
                "reviewer_rating": "5",
                "review_description": description,
            },
        )
        assert update_response.status_code == 302
        review.refresh_from_db()
        assert review.review_description == description
        assert review.edit_token_expires_at == original_expiry

    assert client.cookies[views.REVIEW_EDIT_COOKIE].value == token


@pytest.mark.django_db
def test_expired_review_edit_cookie_is_cleared_and_cannot_update_review():
    client = Client()
    client.post(
        reverse("reviews"),
        {
            "reviewer_name": "Expired review",
            "reviewer_rating": "4",
            "review_description": "Original public review.",
        },
    )
    token = client.cookies[views.REVIEW_EDIT_COOKIE].value
    review = Review.objects.get(reviewer_name="Expired review")
    review.edit_token_expires_at = timezone.now() - timedelta(seconds=1)
    review.save(update_fields=["edit_token_expires_at"])

    expired_response = client.get(reverse("reviews"))
    assert int(expired_response.cookies[views.REVIEW_EDIT_COOKIE]["max-age"]) == 0
    assert expired_response.context["editing_review"] is False
    review.refresh_from_db()
    assert review.edit_token_hash is None
    assert review.edit_token_expires_at is None

    client.cookies[views.REVIEW_EDIT_COOKIE] = token
    stale_response = client.post(
        reverse("reviews"),
        {
            "edit_review": "1",
            "reviewer_name": "Changed after expiry",
            "reviewer_rating": "1",
            "review_description": "This update should be rejected.",
        },
        follow=True,
    )
    review.refresh_from_db()
    assert review.reviewer_name == "Expired review"
    assert review.review_description == "Original public review."
    assert b"12-hour edit window expired" in stale_response.content


@pytest.mark.django_db
def test_review_listing_paginates_all_public_reviews():
    Review.objects.all().delete()
    for index in range(7):
        Review.objects.create(
            reviewer_name=f"Reviewer {index}",
            reviewer_rating="5",
            review_description=f"Public review {index}",
        )

    client = Client()
    first_page = client.get(reverse("reviews"))
    second_page = client.get(reverse("reviews"), {"page": 2})

    assert first_page.status_code == 200
    assert first_page.context["page_obj"].paginator.count == 7
    assert first_page.context["page_obj"].paginator.num_pages == 2
    assert second_page.context["page_obj"].number == 2
    assert len(second_page.context["page_obj"].object_list) == 1
