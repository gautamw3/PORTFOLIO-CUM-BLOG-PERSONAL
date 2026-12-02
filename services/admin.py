from django.contrib import admin

from .models import ServicePage


@admin.register(ServicePage)
class ServicePageAdmin(admin.ModelAdmin):
    list_display = ("title", "is_published", "display_order", "updated_at")
    list_filter = ("is_published",)
    search_fields = ("title", "tagline", "summary", "content")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        (
            None,
            {
                "fields": (
                    "title",
                    "slug",
                    "tagline",
                    "summary",
                    "content",
                    "display_order",
                    "is_published",
                )
            },
        ),
        ("Search appearance", {"fields": ("seo_title", "seo_description")}),
        ("Timestamps", {"fields": ("created_at", "updated_at")}),
    )
