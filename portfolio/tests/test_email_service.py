import pytest
from django.test import override_settings

from portfolio_cum_blog import email_service


def test_send_transactional_email_renders_templates_and_sends_ses_payload(
    monkeypatch,
):
    sent = {}

    class DummySesClient:
        def send_email(self, **payload):
            sent["payload"] = payload
            return {"MessageId": "ses-message-id"}

    def fake_client(service_name, region_name):
        sent["service_name"] = service_name
        sent["region_name"] = region_name
        return DummySesClient()

    monkeypatch.setattr(email_service.boto3, "client", fake_client)
    with override_settings(
        AWS_SES_REGION="ap-south-2",
        AWS_SES_FROM_EMAIL="noreply@example.com",
        AWS_SES_REPLY_TO="contact@example.com",
    ):
        message_id = email_service.send_transactional_email(
            recipients=["lead@example.com"],
            subject="Thanks, {{ client_name }}",
            text_template="portfolio/email_templates/new_client_lead.txt",
            html_template="portfolio/email_templates/new_client_lead.html",
            context={"client_name": "<Client>", "subject": "A project"},
            cc=["copy@example.com"],
            bcc=["hidden@example.com"],
        )

    assert message_id == "ses-message-id"
    assert sent["service_name"] == "sesv2"
    assert sent["region_name"] == "ap-south-2"
    payload = sent["payload"]
    assert payload["FromEmailAddress"] == "noreply@example.com"
    assert "ReplyToAddresses" not in payload
    assert payload["Destination"] == {
        "ToAddresses": ["lead@example.com"],
        "CcAddresses": ["copy@example.com"],
        "BccAddresses": ["hidden@example.com"],
    }
    assert (
        payload["Content"]["Simple"]["Subject"]["Data"]
        == "Thanks, {{ client_name }}"
    )
    body = payload["Content"]["Simple"]["Body"]
    assert "Hi &lt;Client&gt;," in body["Html"]["Data"]
    assert "Hi <Client>," in body["Text"]["Data"]
    assert "A project" in body["Html"]["Data"]
    assert "<img" not in body["Html"]["Data"]
    assert "https://" not in body["Html"]["Data"]


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({}, "An email body or body template is required."),
        (
            {"text_body": "text", "text_template": "some-template.txt"},
            "Provide either text_body or text_template, not both.",
        ),
    ],
)
def test_send_transactional_email_rejects_invalid_body_arguments(kwargs, message):
    with pytest.raises(ValueError, match=message):
        email_service.send_transactional_email(
            recipients="lead@example.com",
            subject="A subject",
            **kwargs,
        )
