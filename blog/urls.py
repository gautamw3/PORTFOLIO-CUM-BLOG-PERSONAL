from django.urls import path

from . import views


urlpatterns = [
    path("", views.gtm_blog, name="gtm_blog"),
    path("<slug:slug>/", views.blog_article, name="blog_article"),
]
