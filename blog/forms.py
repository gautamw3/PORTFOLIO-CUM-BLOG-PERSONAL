from django import forms

from portfolio_cum_blog.form_validation import (
    validate_submission_content,
    visible_text_length,
    visible_word_count,
)

from .models import BlogComment


class BlogCommentForm(forms.ModelForm):
    name = forms.CharField(
        max_length=50,
        min_length=2,
        strip=True,
        widget=forms.TextInput(
            attrs={
                "autocomplete": "name",
                "placeholder": "Your name",
                "maxlength": "50",
            }
        ),
    )
    email = forms.EmailField(
        max_length=50,
        widget=forms.EmailInput(
            attrs={
                "autocomplete": "email",
                "placeholder": "you@example.com",
                "maxlength": "50",
            }
        ),
    )
    body = forms.CharField(
        max_length=4000,
        widget=forms.Textarea(
            attrs={
                "rows": 5,
                "placeholder": "Share a thoughtful question or insight...",
                "maxlength": "4000",
                "data-submission-content": "true",
                "data-min-visible-length": "10",
                "data-max-visible-words": "250",
            }
        ),
    )

    class Meta:
        model = BlogComment
        fields = ("name", "email", "body")

    def clean_name(self):
        value = self.cleaned_data["name"]
        validate_submission_content(value, allow_line_breaks=False)
        return value

    def clean_body(self):
        value = self.cleaned_data["body"].strip()
        validate_submission_content(value)
        if visible_text_length(value) < 10:
            raise forms.ValidationError(
                "Please provide at least 10 characters in your comment."
            )
        if visible_word_count(value) > 250:
            raise forms.ValidationError(
                "Please limit your comment to 250 words."
            )
        return value
