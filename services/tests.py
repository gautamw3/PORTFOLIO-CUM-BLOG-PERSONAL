from unittest.mock import patch

from django.contrib import admin
from django.test import TestCase, override_settings
from django.urls import reverse

from portfolio.models import ClientLead

from .models import ServicePage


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
        self.assertContains(response, 'data-async-form')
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

    @patch("portfolio.views.send_new_client_lead_mail")
    @patch("portfolio.views.validate_turnstile", return_value={"success": True})
    def test_async_contact_submission_saves_lead_and_returns_json(
        self, _validate_turnstile, send_acknowledgement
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
