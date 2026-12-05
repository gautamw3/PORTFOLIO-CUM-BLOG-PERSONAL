import pytest

from blog.forms import BlogCommentForm
from portfolio.forms import ContactUs


def _contact_data(**overrides):
    return {
        "client_name": "Ada Lovelace",
        "client_email": "ada@example.com",
        "subject": "Project support",
        "message": "<p>I need help planning a booking platform.</p>",
        **overrides,
    }


def _comment_data(**overrides):
    return {
        "name": "Ada Lovelace",
        "email": "ada@example.com",
        "body": "Could you explain how this approach works?",
        **overrides,
    }


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("client_email", "not-an-email"),
        ("subject", "Hi"),
        ("client_name", "N" * 51),
        ("client_email", f'{"a" * 40}@example.com'),
        ("subject", "S" * 51),
        ("subject", "New\nBcc: attacker@example.com"),
        ("message", "<script>alert(1)</script>Need help with a platform"),
        ("message", '<p onclick="alert(1)">Need help with a platform</p>'),
        ("message", "<p>Short</p>"),
        ("message", f"<p>{' '.join(['details'] * 251)}</p>"),
    ],
)
def test_contact_form_rejects_invalid_email_or_content(field, value):
    form = ContactUs(_contact_data(**{field: value}))

    assert not form.is_valid()
    assert field in form.errors


def test_contact_form_accepts_safe_business_enquiry():
    form = ContactUs(_contact_data())

    assert form.is_valid(), form.errors
    assert form.fields["client_email"].widget.input_type == "email"
    assert form.fields["client_name"].max_length == 50
    assert form.fields["client_name"].widget.attrs["maxlength"] == "50"
    assert form.fields["client_email"].max_length == 50
    assert form.fields["client_email"].widget.attrs["maxlength"] == "50"
    assert form.fields["subject"].max_length == 50
    assert form.fields["subject"].widget.attrs["maxlength"] == "50"


def test_contact_form_accepts_name_email_and_subject_at_50_characters():
    form = ContactUs(
        _contact_data(
            client_name="N" * 50,
            client_email=f'{"a" * 38}@example.com',
            subject="S" * 50,
        )
    )

    assert form.is_valid(), form.errors


def test_contact_form_accepts_a_description_at_the_250_word_limit():
    form = ContactUs(
        _contact_data(
            message=(
                f"<p>{' '.join(['details'] * 125)}</p>"
                f"<p>{' '.join(['details'] * 125)}</p>"
            )
        )
    )

    assert form.is_valid(), form.errors
    assert form.fields["message"].widget.attrs["data-max-visible-words"] == "250"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("email", "not-an-email"),
        ("name", "N" * 51),
        ("email", f'{"a" * 40}@example.com'),
        ("body", "<script>alert(1)</script>How does this work?"),
        ("body", '<a href="javascript:alert(1)">Useful link</a>'),
        ("body", "Short"),
        ("body", " ".join(["insight"] * 251)),
    ],
)
def test_blog_comment_form_rejects_invalid_email_or_content(field, value):
    form = BlogCommentForm(_comment_data(**{field: value}))

    assert not form.is_valid()
    assert field in form.errors


def test_blog_comment_form_allows_technical_discussion_and_safe_code_markup():
    form = BlogCommentForm(
        _comment_data(body="Could you explain <code>dict.get()</code> in this example?")
    )

    assert form.is_valid(), form.errors
    assert form.fields["email"].widget.input_type == "email"
    assert form.fields["name"].max_length == 50
    assert form.fields["name"].widget.attrs["maxlength"] == "50"
    assert form.fields["email"].max_length == 50
    assert form.fields["email"].widget.attrs["maxlength"] == "50"


def test_blog_comment_form_accepts_name_and_email_at_50_characters():
    form = BlogCommentForm(
        _comment_data(
            name="N" * 50,
            email=f'{"a" * 38}@example.com',
        )
    )

    assert form.is_valid(), form.errors


def test_blog_comment_form_accepts_a_comment_at_the_250_word_limit():
    form = BlogCommentForm(_comment_data(body=" ".join(["insight"] * 250)))

    assert form.is_valid(), form.errors
    assert form.fields["body"].widget.attrs["data-max-visible-words"] == "250"
