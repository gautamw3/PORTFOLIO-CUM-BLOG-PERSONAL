from django.contrib import admin

from .models import BlogCategory, BlogComment, BlogCommentReply, BlogPost, BlogTag


@admin.register(BlogCategory)
class BlogCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "created_at")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("created_at", "updated_at")


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "is_published", "published_at")
    list_filter = ("is_published", "category")
    search_fields = ("title", "excerpt", "content")
    prepopulated_fields = {"slug": ("title",)}
    autocomplete_fields = ("category",)
    filter_horizontal = ("tags",)
    readonly_fields = ("created_at", "updated_at")


@admin.register(BlogTag)
class BlogTagAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    search_fields = ("name", "slug")


class BlogCommentReplyInline(admin.StackedInline):
    model = BlogCommentReply
    fields = ("author_name", "body", "created_at")
    readonly_fields = ("created_at",)
    extra = 1
    verbose_name = "Author reply"
    verbose_name_plural = "Author replies"


@admin.register(BlogComment)
class BlogCommentAdmin(admin.ModelAdmin):
    list_display = ("name", "post", "created_at", "is_approved")
    list_filter = ("is_approved", "created_at")
    search_fields = ("name", "email", "body", "post__title")
    autocomplete_fields = ("post",)
    readonly_fields = ("created_at",)
    inlines = (BlogCommentReplyInline,)
