from datetime import date
from types import SimpleNamespace

import pytest
from cryptography.fernet import Fernet
from django.contrib.auth.models import AnonymousUser, User
from django.test import Client, RequestFactory
from django.urls import reverse

from portfolio import views
from portfolio.models import (
    PortfolioUser,
    PortfolioUserAddress,
    PortfolioUserSocialMediaLink,
    Resume,
    Skill,
    SkillCategory,
    TechnicalProject,
    UserSkill,
)
from portfolio.utils import _legacy_skill_reference_key, decrypt_legacy_skill_id


@pytest.fixture
def rf():
    return RequestFactory()


@pytest.fixture
def rendered(monkeypatch):
    def _render(request, template, context, status=200):
        return {"template": template, "context": context, "status": status}

    monkeypatch.setattr(views, "render", _render)


@pytest.fixture
def data_setup(db, monkeypatch):
    user = User.objects.create_user(
        username="base-user",
        email="base@example.com",
        password="base-pass",
        first_name="Base",
        last_name="User",
    )
    portfolio_user = PortfolioUser.objects.create(
        user=user,
        role="Developer",
        profile_short_description="Short profile",
        mobile="1234567890",
        heading="Hello",
        headline="Building web products",
        about="About content",
        profile_photo="portfolio/profile_photo/base.jpg",
        work_days="1",
        work_shift="1",
        is_blogger=True,
    )
    PortfolioUserAddress.objects.create(
        user=portfolio_user,
        country="India",
        state="Karnataka",
        city="Bengaluru",
    )
    PortfolioUserSocialMediaLink.objects.create(
        user=portfolio_user,
        github="https://github.com/base",
        linkedin="https://linkedin.com/in/base",
        tweeter="https://twitter.com/base",
        instagram="https://instagram.com/base",
    )
    skill_category = SkillCategory.objects.create(category_name="Programming languages")
    skill = Skill.objects.create(
        skill_category=skill_category,
        category_item_name="Python",
        category_item_image="portfolio/skill_images/python.png",
    )
    user_skill = UserSkill.objects.create(
        user=user,
        skill_category=skill_category,
        skill=skill,
        summary="Experienced in Python",
        description="Python description",
        rating_out_of_five="4",
        total_experience_in_year="5",
        last_used=date(2025, 1, 1),
    )
    Resume.objects.create(
        user=portfolio_user,
        resume_file="portfolio/resume/base_resume.pdf",
    )
    monkeypatch.setattr(views.settings, "DEFAULT_USER", user.id)

    return SimpleNamespace(
        user=user,
        portfolio_user=portfolio_user,
        skill=skill,
        user_skill=user_skill,
    )


@pytest.mark.django_db
def test_helper_functions(data_setup):
    user = views.get_global_user(None)
    assert user.id == data_setup.user.id

    skills = views.get_user_skills(data_setup.user.id)
    assert isinstance(skills, dict)
    assert "Programming languages" in skills
    python_skill = skills["Programming languages"][0]["Python"]
    assert python_skill["skill_id"] == data_setup.skill.id
    assert "tech_reference" not in python_skill


@pytest.mark.django_db
def test_get_user_skills_sorts_by_rating_without_changing_progress_colors(data_setup):
    skill_category = data_setup.user_skill.skill_category
    for skill_name, rating in (("Go", "5"), ("Rust", "2")):
        skill = Skill.objects.create(
            skill_category=skill_category,
            category_item_name=skill_name,
            category_item_image=f"portfolio/skill_images/{skill_name.lower()}.png",
        )
        UserSkill.objects.create(
            user=data_setup.user,
            skill_category=skill_category,
            skill=skill,
            summary=f"Experienced in {skill_name}",
            description=f"{skill_name} description",
            rating_out_of_five=rating,
            total_experience_in_year="5",
            last_used=date(2025, 1, 1),
        )

    skills = views.get_user_skills(data_setup.user.id)["Programming languages"]
    ratings_and_colors = [
        (
            skill_data["rating_out_of_five"],
            skill_data["progress_bar_color"],
        )
        for skill in skills
        for skill_data in skill.values()
    ]

    assert ratings_and_colors == [(100, 1), (80, 7), (40, 3)]


@pytest.mark.django_db
def test_get_social_media_links_branches(data_setup):
    existing = views.get_social_media_links(data_setup.portfolio_user.id)
    assert existing is not None

    missing = views.get_social_media_links(999999)
    assert missing is None

    PortfolioUserSocialMediaLink.objects.create(
        user=data_setup.portfolio_user,
        github="https://github.com/base2",
        linkedin="https://linkedin.com/in/base2",
        tweeter="https://twitter.com/base2",
        instagram="https://instagram.com/base2",
    )
    multiple = views.get_social_media_links(data_setup.portfolio_user.id)
    assert multiple is not None


@pytest.mark.django_db
def test_index_authenticated_success(rf, rendered, data_setup):
    request = rf.get("/")
    request.user = data_setup.user

    result = views.index(request)
    assert result["template"] == "portfolio/index.html"
    assert result["context"]["page_title"] == "Home"
    assert result["context"]["email"] == data_setup.user.email


@pytest.mark.django_db
def test_index_exception_branch(rf, rendered, monkeypatch, data_setup):
    request = rf.get("/")
    request.user = data_setup.user

    monkeypatch.setattr(
        views.User.objects,
        "get",
        lambda **kwargs: (_ for _ in ()).throw(TypeError("boom")),
    )

    result = views.index(request)
    assert result["context"]["page_title"] == "Home"
    assert "exception" in result["context"]


@pytest.mark.django_db
def test_tech_details_success_and_invalid_method(rf, rendered, data_setup):
    request = rf.get(f"/technology/python/{data_setup.skill.id}/")
    request.user = data_setup.user

    success = views.tech_details(request, "python", data_setup.skill.id)
    assert success["template"] == "portfolio/tech_details.html"
    assert success["context"]["page_details"]["breadcrumb_mid_item"] == "Python"
    assert success["context"]["page_details"]["heading"] == "Python"
    assert (
        success["context"]["page_details"]["category_name"] == "Programming languages"
    )
    resume = Resume.objects.get(user=data_setup.portfolio_user)
    assert success["context"]["resume_url"] == resume.resume_file.url
    assert success["context"]["canonical_url"].endswith(
        f"/technology/python/{data_setup.skill.id}/"
    )

    invalid_request = rf.post(f"/tech_details/{data_setup.skill.id}")
    invalid_request.user = data_setup.user
    invalid = views.tech_details(invalid_request, "python", data_setup.skill.id)
    assert invalid.status_code == 405


@pytest.mark.django_db
def test_tech_details_not_found(rf, rendered, data_setup):
    request = rf.get("/technology/unknown/999999/")
    request.user = data_setup.user

    result = views.tech_details(request, "unknown", 999999)
    assert result["context"]["page_details"] is None
    assert result["status"] == 404


@pytest.mark.django_db
def test_tech_details_redirects_stale_slug_to_canonical_url(rf, rendered, data_setup):
    request = rf.get(f"/technology/python-language/{data_setup.skill.id}/")
    request.user = data_setup.user

    response = views.tech_details(request, "python-language", data_setup.skill.id)

    assert response.status_code == 301
    assert response["Location"] == f"/technology/python/{data_setup.skill.id}/"


@pytest.mark.django_db
def test_legacy_encrypted_skill_url_redirects_to_canonical_url(
    rf, monkeypatch, data_setup
):
    monkeypatch.setattr(
        views, "decrypt_legacy_skill_id", lambda reference: data_setup.skill.id
    )
    request = rf.get("/technology/python/legacy-encrypted-reference/")
    request.user = data_setup.user

    response = views.legacy_tech_details(
        request, "python", "legacy-encrypted-reference"
    )

    assert response.status_code == 301
    assert response["Location"] == f"/technology/python/{data_setup.skill.id}/"


@pytest.mark.django_db
def test_rendered_skill_links_and_canonical_metadata_use_stable_urls(data_setup):
    client = Client()
    canonical_path = f"/technology/python/{data_setup.skill.id}/"

    home_response = client.get("/")
    portfolio_response = client.get("/portfolio/")
    details_response = client.get(canonical_path)
    contact_response = client.get(reverse("contact_us"))
    about_response = client.get(reverse("about_me"))

    assert home_response.status_code == 200
    assert portfolio_response.status_code == 200
    assert contact_response.status_code == 200
    assert about_response.status_code == 200
    assert b"/static/portfolio/css/home.css" in home_response.content
    assert (
        b"/static/portfolio/js/profile_details.js"
        in Client().get(reverse("user_profile_details")).content
    )
    assert f'href="{canonical_path}"' in home_response.content.decode()
    assert f'href="{canonical_path}"' in portfolio_response.content.decode()
    assert details_response.status_code == 200
    assert b"Programming languages" in details_response.content
    assert b"<h2>Python</h2>" in details_response.content
    assert b"data-review-carousel" not in home_response.content
    assert b"data-review-carousel" not in portfolio_response.content
    assert b"data-review-carousel" not in details_response.content
    assert b"data-review-carousel" not in about_response.content
    assert b"data-review-carousel" not in contact_response.content
    profile_response = Client().get(reverse("user_profile_details"))
    assert b"data-review-carousel" not in profile_response.content
    assert (
        f'<link rel="canonical" href="http://testserver{canonical_path}">'
        in details_response.content.decode()
    )


@pytest.mark.django_db
def test_missing_resume_and_profile_photo_have_usable_fallbacks(data_setup):
    Resume.objects.filter(user=data_setup.portfolio_user).delete()
    data_setup.portfolio_user.profile_photo = ""
    data_setup.portfolio_user.save(update_fields=["profile_photo"])
    client = Client()

    for route_name in ("index", "about_me", "user_profile_details"):
        response = client.get(reverse(route_name))

        assert response.status_code == 200
        assert b"Request a resume" in response.content
        if route_name == "index":
            assert b"home-resume-callout" in response.content
            assert response.content.index(b"Read More") < response.content.index(
                b"Request a resume"
            )
        assert b"Download Resume" not in response.content
        assert b'src="#"' not in response.content
        assert (
            b"profile-photo-placeholder" in response.content
            or b"about-home-photo-placeholder" in response.content
        )
        assert reverse("contact_us").encode() in response.content

    Resume.objects.create(user=data_setup.portfolio_user, resume_file="")
    response = client.get(reverse("index"))
    assert response.status_code == 200
    assert b"Request a resume" in response.content


@pytest.mark.django_db
def test_home_about_section_and_resume_card_render_in_order(data_setup):
    response = Client().get(reverse("index"))
    content = response.content.decode()

    assert response.status_code == 200
    assert "Need a premium build?" not in content
    assert 'class="glass p-4 h-100">' in content
    assert 'class="glass home-resume-callout"' in content
    assert (
        'class="btn resume-download-button home-resume-button">Download Resume</a>'
        in content
    )
    assert (
        content.index("About Me")
        < content.index("Read More")
        < content.index("home-resume-callout")
        < content.index("Download Resume")
    )


def test_previous_encrypted_skill_references_are_still_decodable():
    legacy_reference = (
        Fernet(_legacy_skill_reference_key()).encrypt(b"42").decode("ascii")
    )

    assert decrypt_legacy_skill_id(legacy_reference) == 42


@pytest.mark.django_db
def test_send_new_client_lead_mail(monkeypatch):
    sent = {}

    def fake_send_transactional_email(**kwargs):
        sent.update(kwargs)
        return "ses-message-id"

    monkeypatch.setattr(
        views,
        "send_transactional_email",
        fake_send_transactional_email,
    )

    message_id = views.send_new_client_lead_mail(
        {
            "client_name": "Lead",
            "client_email": "lead@example.com",
            "subject": "A question",
            "message": "Please contact me",
        }
    )
    assert message_id == "ses-message-id"
    assert sent["recipients"] == "lead@example.com"
    assert sent["text_template"].endswith("new_client_lead.txt")
    assert sent["html_template"].endswith("new_client_lead.html")
    assert "reply_to" not in sent


def test_send_client_lead_notification_uses_contact_inbox_and_reply_address(
    monkeypatch,
):
    sent = {}

    def fake_send_transactional_email(**kwargs):
        sent.update(kwargs)
        return "ses-message-id"

    monkeypatch.setattr(
        views,
        "send_transactional_email",
        fake_send_transactional_email,
    )
    monkeypatch.setattr(views.settings, "AWS_SES_REPLY_TO", "contact@example.com")
    email_data = {
        "client_name": "Lead",
        "client_email": "lead@example.com",
        "subject": "A question",
        "message": "Please contact me",
    }

    message_id = views.send_client_lead_notification(email_data)

    assert message_id == "ses-message-id"
    assert sent["recipients"] == "contact@example.com"
    assert sent["reply_to"] == "lead@example.com"
    assert sent["subject"] == "New contact inquiry: A question"
    assert sent["html_template"].endswith("client_lead_notification.html")


@pytest.mark.django_db
def test_contact_us_get_and_post(rf, rendered, monkeypatch, data_setup):
    monkeypatch.setattr(views, "send_new_client_lead_mail", lambda email_data: None)
    monkeypatch.setattr(views, "validate_turnstile", lambda *args: {"success": False})

    get_request = rf.get("/contact_us/")
    get_request.user = data_setup.user
    get_result = views.contact_us(get_request)
    assert get_result["template"] == "portfolio/contact_us.html"
    assert get_result["context"]["page_title"] == "Contact us"

    post_request = rf.post(
        "/contact_us/",
        {
            "client_name": "Client",
            "client_email": "client@example.com",
            "subject": "Need help",
            "message": "Please contact me",
        },
    )
    post_request.user = data_setup.user
    post_result = views.contact_us(post_request)
    assert post_result["context"]["response"] == "error"


@pytest.mark.django_db
def test_about_me_and_user_portfolio(rf, rendered, data_setup):
    about_request = rf.get("/about_me/")
    about_request.user = data_setup.user
    about_result = views.about_me(about_request)
    assert about_result["template"] == "portfolio/about-me.html"

    about_invalid_request = rf.post("/about_me/")
    about_invalid_request.user = data_setup.user
    about_invalid_result = views.about_me(about_invalid_request)
    assert "error" in about_invalid_result["context"]

    portfolio_request = rf.get("/user_portfolio/")
    portfolio_request.user = data_setup.user
    portfolio_result = views.user_portfolio(portfolio_request)
    assert portfolio_result["template"] == "portfolio/portfolio.html"
    resume = Resume.objects.get(user=data_setup.portfolio_user)
    assert portfolio_result["context"]["resume_url"] == resume.resume_file.url


@pytest.mark.django_db
def test_portfolio_pages_render_resume_button_and_menu_in_requested_order(data_setup):
    client = Client()
    urls = (
        reverse("user_portfolio"),
        reverse(
            "tech_details",
            kwargs={
                "skill_slug": "python",
                "skill_id": data_setup.skill.id,
            },
        ),
    )

    for url in urls:
        response = client.get(url)
        content = response.content.decode()

        assert response.status_code == 200
        assert "Download Resume" in content
        assert 'href="/media/portfolio/resume/base_resume.pdf"' in content
        if url == urls[1]:
            skill_card = content.split('<article class="skill-detail-card">', 1)[
                1
            ].split("</article>", 1)[0]
            assert 'class="resume-download-cta"' in skill_card
            assert skill_card.index("About this skill") < skill_card.index(
                "resume-download-cta"
            )
        else:
            assert 'class="resume-download-cta"' in content

        navigation = content.split(
            '<ul class="navbar-nav ml-auto align-items-lg-center">', 1
        )[1].split("</ul>", 1)[0]
        menu_order = (
            navigation.index(">Home</a>"),
            navigation.index(">About</a>"),
            navigation.index('id="portfolioDropdown"'),
            navigation.index(">Services</a>"),
            navigation.index(">Blog</a>"),
            navigation.index(">Contact</a>"),
        )
        assert menu_order == tuple(sorted(menu_order))


@pytest.mark.django_db
def test_user_profile_details_branches(rf, rendered, data_setup):
    technical_project = TechnicalProject.objects.create(
        project_name="Portfolio",
        domain="BFSI",
        short_description="A portfolio project",
        description="Project details",
        tools_and_technologies_used="Django, Python",
        project_start_date=date(2025, 1, 1),
        project_end_date=date(2025, 3, 1),
    )
    later_ending_technical_project = TechnicalProject.objects.create(
        project_name="Later Ending Portfolio",
        domain="BFSI",
        short_description="A later-ending portfolio project",
        description="Later-ending project details",
        tools_and_technologies_used="Django, Python",
        project_start_date=date(2025, 1, 1),
        project_end_date=date(2025, 6, 1),
    )
    newer_technical_project = TechnicalProject.objects.create(
        project_name="Newer Portfolio",
        domain="BFSI",
        short_description="A newer portfolio project",
        description="Newer project details",
        tools_and_technologies_used="Django, Python",
        project_start_date=date(2026, 1, 1),
    )
    success_request = rf.get(f"/user_profile_details/{data_setup.user.id}")
    success_request.user = data_setup.user
    success = views.user_profile_details(success_request, data_setup.user.id)
    assert success["template"] == "portfolio/profile_details.html"
    assert success["context"]["user_first_name"] == data_setup.user.first_name
    assert success["context"]["technical_project_list"] == [
        newer_technical_project,
        later_ending_technical_project,
        technical_project,
    ]

    invalid_request = rf.post(f"/user_profile_details/{data_setup.user.id}")
    invalid_request.user = data_setup.user
    invalid = views.user_profile_details(invalid_request, data_setup.user.id)
    assert "error" in invalid["context"]

    missing_request = rf.get("/user_profile_details/999999")
    missing_request.user = data_setup.user
    missing = views.user_profile_details(missing_request, 999999)
    assert "exception" in missing["context"]


@pytest.mark.django_db
def test_get_global_user_with_anonymous_request(rf, rendered, data_setup):
    request = rf.get("/")
    request.user = AnonymousUser()

    result = views.index(request)
    assert result["template"] == "portfolio/index.html"
