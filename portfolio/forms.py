from django import forms
from django_ckeditor_5.widgets import CKEditor5Widget

from portfolio_cum_blog.form_validation import (
    validate_submission_content,
    visible_text_length,
    visible_word_count,
)

from .models import ClientLead


class ContactUs(forms.ModelForm):
    client_name = forms.CharField(
        max_length=50,
        min_length=2,
        strip=True,
        widget=forms.TextInput(
            attrs={
                "placeholder": "Your name",
                "autocomplete": "name",
                "maxlength": "50",
            }
        ),
    )
    client_email = forms.EmailField(
        max_length=50,
        widget=forms.EmailInput(
            attrs={
                "placeholder": "Your email",
                "autocomplete": "email",
                "maxlength": "50",
            }
        ),
    )
    subject = forms.CharField(
        max_length=50,
        min_length=5,
        strip=True,
        widget=forms.TextInput(
            attrs={
                "placeholder": "Subject line",
                "data-submission-content": "true",
                "data-min-visible-length": "5",
                "maxlength": "50",
            }
        ),
    )
    message = forms.CharField(
        max_length=5000,
        widget=CKEditor5Widget(
            config_name="default",
            attrs={
                "data-submission-content": "true",
                "data-min-visible-length": "10",
                "data-max-visible-words": "250",
                "maxlength": "5000",
            },
        ),
    )

    class Meta:
        model = ClientLead
        fields = [  # noqa: RUF012
            "client_name",
            "client_email",
            "subject",
            "message",
            "file_supporting_the_message",
        ]
        labels = {  # noqa: RUF012
            "client_name": "Name",
            "client_email": "Email",
            "subject": "Subject",
            "message": "Message",
            "file_supporting_the_message": "Supporting File",
        }
        help_texts = {  # noqa: RUF012
            "message": "",
        }

    def clean_client_name(self):
        value = self.cleaned_data["client_name"]
        validate_submission_content(value, allow_line_breaks=False)
        return value

    def clean_subject(self):
        value = self.cleaned_data["subject"]
        validate_submission_content(value, allow_line_breaks=False)
        return value

    def clean_message(self):
        value = self.cleaned_data["message"].strip()
        validate_submission_content(value)
        if visible_text_length(value) < 10:
            raise forms.ValidationError(
                "Please provide at least 10 characters describing your request."
            )
        if visible_word_count(value) > 250:
            raise forms.ValidationError(
                "Please limit your request description to 250 words."
            )
        return value
