import logging
from collections.abc import Mapping, Sequence

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from django.conf import settings
from django.template import Context
from django.template.loader import get_template, render_to_string

logger = logging.getLogger(__name__)


def _as_addresses(addresses: str | Sequence[str]) -> list[str]:
    result = [addresses] if isinstance(addresses, str) else list(addresses)

    if not result or any(not address for address in result):
        raise ValueError("At least one non-empty email address is required.")

    return result


def send_transactional_email(
    recipients: str | Sequence[str],
    subject: str,
    *,
    text_body: str | None = None,
    html_body: str | None = None,
    text_template: str | None = None,
    html_template: str | None = None,
    context: Mapping[str, object] | None = None,
    from_email: str | None = None,
    reply_to: str | Sequence[str] | None = None,
    cc: Sequence[str] | None = None,
    bcc: Sequence[str] | None = None,
) -> str:
    """Render and send a simple transactional email through Amazon SES v2."""
    if text_body is not None and text_template is not None:
        raise ValueError("Provide either text_body or text_template, not both.")
    if html_body is not None and html_template is not None:
        raise ValueError("Provide either html_body or html_template, not both.")
    if all(
        body is None
        for body in (text_body, html_body, text_template, html_template)
    ):
        raise ValueError("An email body or body template is required.")

    template_context = dict(context or {})
    if text_template is not None:
        text_body = get_template(text_template).template.render(
            Context(template_context, autoescape=False)
        )
    if html_template is not None:
        html_body = render_to_string(html_template, template_context)

    body: dict[str, dict[str, str]] = {}
    if text_body is not None:
        body["Text"] = {"Data": text_body, "Charset": "UTF-8"}
    if html_body is not None:
        body["Html"] = {"Data": html_body, "Charset": "UTF-8"}

    content: dict[str, object] = {
        "Subject": {"Data": subject, "Charset": "UTF-8"},
        "Body": body,
    }
    destination: dict[str, list[str]] = {
        "ToAddresses": _as_addresses(recipients),
    }
    payload: dict[str, object] = {
        "FromEmailAddress": from_email or settings.AWS_SES_FROM_EMAIL,
        "Destination": destination,
        "Content": {"Simple": content},
    }

    if reply_to:
        payload["ReplyToAddresses"] = _as_addresses(reply_to)
    if cc:
        destination["CcAddresses"] = _as_addresses(cc)
    if bcc:
        destination["BccAddresses"] = _as_addresses(bcc)

    try:
        client = boto3.client("sesv2", region_name=settings.AWS_SES_REGION)
        response = client.send_email(**payload)
        message_id = response["MessageId"]
    except (ClientError, BotoCoreError):
        logger.exception("SES email sending failed.")
        raise

    logger.info("SES accepted email. MessageId=%s", message_id)
    return message_id
