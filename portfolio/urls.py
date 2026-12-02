from django.urls import include, path

from . import views as portfolio_view

urlpatterns = [
    path("", portfolio_view.index, name="index"),
    path(
        "technology/<slug:skill_slug>/<int:skill_id>/",
        portfolio_view.tech_details,
        name="tech_details",
    ),
    path(
        "technology/<slug:skill_slug>/<str:tech_reference>/",
        portfolio_view.legacy_tech_details,
        name="legacy_tech_details",
    ),
    path("contact-us/", portfolio_view.contact_us, name="contact_us"),
    path("about/", portfolio_view.about_me, name="about_me"),
    path("portfolio/", portfolio_view.user_portfolio, name="user_portfolio"),
    path(
        "profile/",
        portfolio_view.user_profile_details,
        name="user_profile_details",
    ),
    path("froala-editor/", include("froala_editor.urls")),
]
