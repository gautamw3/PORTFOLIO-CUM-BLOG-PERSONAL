from django import forms

from .models import BlogComment


class BlogCommentForm(forms.ModelForm):
    class Meta:
        model = BlogComment
        fields = ("name", "email", "body")
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "autocomplete": "name",
                    "placeholder": "Your name",
                }
            ),
            "email": forms.EmailInput(
                attrs={
                    "autocomplete": "email",
                    "placeholder": "you@example.com",
                }
            ),
            "body": forms.Textarea(
                attrs={
                    "rows": 5,
                    "placeholder": "Share a thoughtful question or insight...",
                }
            ),
        }
