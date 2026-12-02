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
