import pytest
from django.contrib.auth.models import User

from portfolio.admin import UserSkillAdmin
from portfolio.models import (
    ClientLead,
    PortfolioUser,
    PortfolioUserAddress,
    PortfolioUserSocialMediaLink,
    Skill,
    SkillCategory,
    TechnicalProject,
    UserSkill,
)


@pytest.mark.django_db
def test_create_portfolio_user():
    user = User.objects.create(
        username="testuser",
        first_name="Test",
        last_name="User",
        email="someone@abc.com",
    )
    portfolio_user = PortfolioUser.objects.create(
        user=user,
        role="Developer",
        profile_short_description="Short description",
        mobile="1234567890",
        heading="Test Heading",
        headline="Test Headline",
        about="This is a test about section.",
        profile_photo="path/to/photo.jpg",
        work_days="1",
        work_shift="1",
        is_blogger=True,
    )
    assert portfolio_user.user == user


@pytest.mark.django_db
def test_create_portfolio_user_address():
    user = User.objects.create(
        username="testuser",
        first_name="Test",
        last_name="User",
        email="someone@abc.com",
    )
    portfolio_user = PortfolioUser.objects.create(
        user=user,
        role="Developer",
        profile_short_description="Short description",
        mobile="1234567890",
        heading="Test Heading",
        headline="Test Headline",
        about="This is a test about section.",
        profile_photo="path/to/photo.jpg",
        work_days="1",
        work_shift="1",
    )
    address = PortfolioUserAddress.objects.create(
        user_id=portfolio_user.user.id,
        country="India",
        state="Karnataka",
        city="Bangalore",
    )
    assert address.country == "India"
    assert address.state == "Karnataka"
    assert address.city == "Bangalore"


@pytest.mark.django_db
def test_portfolio_user_social_links():
    user = User.objects.create(
        username="testuser",
        first_name="Test",
        last_name="User",
        email="someone@example.com",
    )
    portfolio_user = PortfolioUser.objects.create(
        user=user,
        role="Developer",
        profile_short_description="Short description",
        mobile="1234567890",
        heading="Test Heading",
        headline="Test Headline",
        about="This is a test about section.",
        profile_photo="path/to/photo.jpg",
        work_days="1",
        work_shift="1",
    )
    social_links = PortfolioUserSocialMediaLink.objects.create(
        user=portfolio_user,
        github="abc@github.com",
        linkedin="abc.linkedin.com",
        tweeter="abc.tweeter.com",
        instagram="abc.instagram.com",
    )
    assert social_links.user == portfolio_user
    assert social_links.github == "abc@github.com"
    assert social_links.linkedin == "abc.linkedin.com"
    assert social_links.tweeter == "abc.tweeter.com"


@pytest.mark.django_db
def test_portfolio_user_skill_category():
    skill_category = SkillCategory.objects.create(
        category_name="Cloud & Platform Engineering",
    )
    assert skill_category.category_name == "Cloud & Platform Engineering"
    assert str(skill_category) == "Cloud & Platform Engineering"


@pytest.mark.django_db
def test_portfolio_skill():
    skill_category = SkillCategory.objects.create(
        category_name="Programming Languages",
    )
    skill = Skill.objects.create(
        skill_category=skill_category,
        category_item_name="Python",
    )
    assert skill.category_item_name == "Python"
    assert skill.skill_category == skill_category


@pytest.mark.django_db
def test_portfolio_user_skill():
    user = User.objects.create(
        username="testuser",
        first_name="Test",
        last_name="User",
        email="someone@example.com",
    )
    portfolio_user_skill = UserSkill.objects.create(
        user=user,
        skill_category=SkillCategory.objects.create(
            category_name="Programming Languages"
        ),
        skill=Skill.objects.create(
            skill_category=SkillCategory.objects.create(
                category_name="Programming Languages"
            ),
            category_item_name="Python",
        ),
        summary="Experienced in Python programming",
        rating_out_of_five=4.5,
        total_experience_in_year=5,
        last_used="2023-10-01",
    )
    assert portfolio_user_skill.user == user
    assert portfolio_user_skill.skill.category_item_name == "Python"


@pytest.mark.django_db
def test_user_skill_admin_uses_selected_skills_category():
    user = User.objects.create_user(username="admin-test-user")
    category = SkillCategory.objects.create(category_name="Cloud")
    other_category = SkillCategory.objects.create(category_name="Databases")
    skill = Skill.objects.create(
        skill_category=category,
        category_item_name="Cloud service",
        category_item_image="portfolio/skill_images/cloud.png",
    )
    user_skill = UserSkill.objects.create(
        user=user,
        skill_category=other_category,
        skill=skill,
        summary="Cloud experience",
        description="",
        rating_out_of_five="4",
        total_experience_in_year="2",
        last_used="2025-01-01",
    )

    UserSkillAdmin(UserSkill, None).save_model(None, user_skill, None, change=True)

    user_skill.refresh_from_db()
    assert user_skill.skill_category == category


@pytest.mark.django_db
def test_client_lead():
    client_lead = ClientLead.objects.create(
        client_name="Jane Doe",
        client_email="someone@abc.com",
        subject="Inquiry about services",
        message="I would like to know more about your services.",
        file_supporting_the_message=None,  # Assuming no file is uploaded
    )
    assert client_lead.client_name == "Jane Doe"
    assert client_lead.client_email == "someone@abc.com"
    assert client_lead.subject == "Inquiry about services"


@pytest.mark.django_db
def test_technical_project():
    project = TechnicalProject.objects.create(
        project_name="Portfolio",
        domain="BFSI",
        short_description="A personal portfolio website",
        description="A site to showcase projects and skills.",
        tools_and_technologies_used="Django, Python, PostgreSQL",
        project_start_date="2025-01-01",
        project_end_date="2025-02-01",
    )

    assert str(project) == "Portfolio"
    assert project.get_domain_display() == "BFSI"
    assert project.created_at is not None
    assert project.updated_at is not None
