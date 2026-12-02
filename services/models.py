from django.db import models
from django.urls import reverse
from django_ckeditor_5.fields import CKEditor5Field


class ServicePage(models.Model):
    title = models.CharField(max_length=160)
    slug = models.SlugField(max_length=180, unique=True)
    tagline = models.CharField(max_length=240)
    summary = models.TextField(max_length=500)
    content = CKEditor5Field(config_name="extends")
    seo_title = models.CharField(max_length=180, blank=True)
    seo_description = models.CharField(max_length=320, blank=True)
    display_order = models.PositiveSmallIntegerField(default=0)
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order", "title"]
        verbose_name = "service page"
        verbose_name_plural = "service pages"

    def get_absolute_url(self):
        return reverse("services:service_detail", kwargs={"slug": self.slug})

    def __str__(self):
        return self.title


class Review(models.Model):
    """Public reviews and clearly identified fictional samples."""

    reviewer_name = models.CharField(max_length=100)
    reviewer_rating = models.CharField(
        max_length=1,
        choices=tuple((str(rating), str(rating)) for rating in range(1, 6)),
    )
    review_description = models.TextField(max_length=2000, null=True, blank=True)
    is_sample = models.BooleanField(default=False)
    edit_token_hash = models.CharField(
        max_length=64, null=True, blank=True, unique=True
    )
    edit_token_expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def rating_stars(self):
        return range(int(self.reviewer_rating))

    def __str__(self):
        sample_label = " (fictional sample)" if self.is_sample else ""
        return f"{self.reviewer_name}{sample_label}"

    class Meta:
        ordering = ("-created_at", "-pk")
        verbose_name = "Review"
        verbose_name_plural = "Reviews"
