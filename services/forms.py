from django import forms

from .models import Review


class ReviewSubmissionForm(forms.ModelForm):
    review_description = forms.CharField(
        max_length=2000,
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 5,
                "maxlength": 2000,
            }
        ),
    )

    class Meta:
        model = Review
        fields = ["reviewer_name", "reviewer_rating", "review_description"]
        widgets = {
            "reviewer_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "autocomplete": "name",
                    "maxlength": 100,
                }
            ),
            "reviewer_rating": forms.Select(attrs={"class": "form-control"}),
        }
        labels = {
            "reviewer_name": "Your name",
            "reviewer_rating": "Rating",
            "review_description": "Your review",
        }
