import logging

from botocore.exceptions import BotoCoreError, ClientError
from django.contrib.auth.models import User
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.db import DatabaseError
from django.http import Http404, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify

from portfolio.form_submissions import is_async_submission, json_form_response
from portfolio_cum_blog import settings
from portfolio_cum_blog.email_service import send_transactional_email

from .constants import SUB_CLIENT_LEAD_EMAIL
from .forms import ContactUs
from .models import (
    PortfolioUser,
    PortfolioUserAddress,
    PortfolioUserSocialMediaLink,
    Resume,
    TechnicalProject,
    UserSkill,
)
from .utils import decrypt_legacy_skill_id, validate_turnstile

logger = logging.getLogger(__name__)


class GlobalUser:
    """
    Resolves the configured default portfolio user.
    """

    def __init__(self, user_model):
        self.pk = settings.DEFAULT_USER
        self.user_model = user_model
        self.user_obj = None

    def get_user_obj(self):
        self.user_obj = self.user_model.objects.get(pk=self.pk)
        return self.user_obj


def get_global_user(request=None):
    """
    Return the fallback user object configured by DEFAULT_USER.
    """
    global_user_obj = GlobalUser(User)
    obj_user = global_user_obj.get_user_obj()
    return obj_user


def get_user_skills(user_id):
    """
    Build the categorized skill payload for a given user.
    """
    test_flag = False
    obj_user_skills = (
        UserSkill.objects.filter(user__id=user_id)
        .select_related("skill__skill_category")
        .order_by("-rating_out_of_five")
    )
    skills = {}
    for each_item in obj_user_skills:
        rating = int(each_item.get_rating_out_of_five_display())
        if rating == 5:
            progress_bar_color = 1
        elif rating == 4:
            progress_bar_color = 7
        elif rating == 3:
            progress_bar_color = 4
        elif rating == 2:
            progress_bar_color = 3
        else:
            progress_bar_color = 2
        skill_category = each_item.skill.skill_category.category_name
        if skill_category in skills:
            skills[skill_category].append(
                {
                    each_item.skill.category_item_name: {
                        "skill_id": each_item.skill.id,
                        "skill_slug": slugify(each_item.skill.category_item_name),
                        "summary": each_item.summary,
                        "description": each_item.description,
                        "logo": each_item.skill.category_item_image.url,
                        "total_experience_in_year": (
                            each_item.get_total_experience_in_year_display()
                        ),
                        "rating_out_of_five": rating * 20,
                        "progress_bar_color": progress_bar_color,
                    }
                }
            )
        else:
            skills[skill_category] = [
                {
                    each_item.skill.category_item_name: {
                        "skill_id": each_item.skill.id,
                        "skill_slug": slugify(each_item.skill.category_item_name),
                        "summary": each_item.summary,
                        "description": each_item.description,
                        "logo": each_item.skill.category_item_image.url,
                        "total_experience_in_year": (
                            each_item.get_total_experience_in_year_display()
                        ),
                        "rating_out_of_five": rating * 20,
                        "progress_bar_color": progress_bar_color,
                        "test_flag": test_flag,
                    }
                }
            ]
    return skills


def get_social_media_links(portfolio_user_id):
    """Return social links for a portfolio user, if available."""
    try:
        obj_social_media_links = PortfolioUserSocialMediaLink.objects.get(
            user_id=portfolio_user_id
        )
    except PortfolioUserSocialMediaLink.DoesNotExist:
        logger.info(
            "No social media links found for portfolio user id=%s",
            portfolio_user_id,
        )
        obj_social_media_links = None
    except PortfolioUserSocialMediaLink.MultipleObjectsReturned:
        logger.warning(
            "Multiple social link records found for portfolio user id=%s; using first",
            portfolio_user_id,
        )
        obj_social_media_links = PortfolioUserSocialMediaLink.objects.filter(
            user_id=portfolio_user_id
        ).first()
    return obj_social_media_links


def embed_social_media_links_to_context(context, obj_social_media_links):
    """Attach social links to a template context dictionary."""
    if obj_social_media_links is not None:
        context["github"] = obj_social_media_links.github
        context["linkedin"] = obj_social_media_links.linkedin
        context["tweeter"] = obj_social_media_links.tweeter
        context["instagram"] = obj_social_media_links.instagram
    return context


def get_site_social_media_context():
    if not settings.DEFAULT_USER:
        return {}
    social_media_links = PortfolioUserSocialMediaLink.objects.filter(
        user__user_id=settings.DEFAULT_USER
    ).first()
    return embed_social_media_links_to_context({}, social_media_links)


def index(request):
    """Render the landing page with user profile and skills."""
    template = "portfolio/index.html"
    try:
        obj_user = get_global_user()
        obj_portfolio_user = PortfolioUser.objects.get(pk=obj_user.user_portfolio.id)
        email = obj_user.email
        mobile = obj_portfolio_user.mobile
        skills = get_user_skills(obj_user.id)
        heading = obj_portfolio_user.heading
        headline = obj_portfolio_user.headline
        profile_short_description = obj_portfolio_user.profile_short_description
        role = obj_portfolio_user.role
        about = obj_portfolio_user.about
        profile_photo = (
            obj_portfolio_user.profile_photo.url
            if obj_portfolio_user.profile_photo
            else None
        )
        obj_social_media_links = get_social_media_links(obj_portfolio_user.id)
        obj_resume = Resume.objects.filter(user_id=obj_portfolio_user.id).first()
        resume_url = None
        if obj_resume and obj_resume.resume_file:
            resume_url = obj_resume.resume_file.url
        context = {
            "page_title": "Home",
            "heading": heading,
            "headline": headline,
            "profile_short_description": profile_short_description,
            "role": role,
            "email": email,
            "mobile": mobile,
            "profile_photo": profile_photo,
            "user_first_name": obj_user.first_name,
            "resume_url": resume_url,
            "about": about,
            "skills": skills,
        }
        context = embed_social_media_links_to_context(context, obj_social_media_links)
        logger.info("Rendered index page for user id=%s", obj_user.id)
    except (ObjectDoesNotExist, AttributeError, TypeError, ValueError) as err:
        logger.exception("Failed to render index page")
        context = {"page_title": "Home", "exception": err.__str__()}
    return render(request, template, context)


# def user_signup(request):
#     """
#     Register a new user and associated portfolio profile.
#     """
#     response_data = get_global_response(request)
#     user_email = None
#     try:
#         if request.method == "POST":
#             first_name = request.POST.get("firstName")
#             last_name = request.POST.get("lastName")
#             user_email = request.POST.get("userMail")
#             user_mobile = request.POST.get("userMobile")
#             user_password = request.POST.get("password")
#             if (
#                 first_name
#                 and last_name
#                 and user_email
#                 and user_mobile
#                 and user_password
#             ):
#                 user = User.objects.create_user(
#                     username=user_email, email=user_email, password=user_password
#                 )
#                 user.first_name = first_name
#                 user.last_name = last_name
#                 user.save()
#                 obj_portfolio_user = PortfolioUser(
#                     user=user,
#                     mobile=user_mobile,
#                 )
#                 obj_portfolio_user.save()
#                 user = authenticate(username=user_email, password=user_password)
#                 if user is not None:
#                     login(request, user)
#                 logger.info("User registration successful for email=%s", user_email)
#                 response_data["response"] = "success"
#                 response_data["responseMessage"] = (
#                     "You have been registered successfully"
#                 )
#                 response_data["responseMessageInfo"] = "Redirecting to the dashboard"
#             else:
#                 logger.warning("Registration rejected due to missing required fields")
#                 response_data["response"] = "warning"
#                 response_data["responseMessage"] = "Registration Failed"
#                 response_data["responseMessageInfo"] = (
#                     "Invalid input/please check if each and every mandatory details"
#                     " were provided or not!"
#                 )
#         else:
#             logger.warning(
#                 "Registration endpoint called with invalid HTTP method=%s",
#                 request.method,
#             )
#             response_data["response"] = "error"
#             response_data["responseMessage"] = "Registration Failed"
#             response_data["responseMessageInfo"] = (
#                 f"Invalid HTTP method {request.method}"
#             )
#     except (IntegrityError, ValidationError, TypeError, ValueError) as err:
#         logger.exception("Registration failed for email=%s", user_email)
#         response_data["response"] = "error"
#         response_data["responseMessage"] = "Registration Failed"
#         response_data["responseMessageInfo"] = str(err)
#     return JsonResponse(response_data)


# def user_login(request):
#     """
#     Authenticate and sign in a user.
#     """
#     response_data = get_global_response(request)
#     user_email = None
#     try:
#         if request.method == "POST":
#             user_email = request.POST.get("userMailSignIn")
#             user_password = request.POST.get("passwordSignIn")
#             if user_email and user_password:
#                 user = authenticate(username=user_email, password=user_password)
#                 if user is not None:
#                     login(request, user)
#                     logger.info("User login successful for email=%s", user_email)
#                     response_data["response"] = "success"
#                     response_data["responseMessage"] = "Login successful"
#                     response_data["responseMessageInfo"] = (
#                         "Redirecting to the dashboard"
#                     )
#                 else:
#                     logger.warning("User login failed due to invalid credentials")
#                     response_data["response"] = "error"
#                     response_data["responseMessage"] = "Login failed"
#                     response_data["responseMessageInfo"] = "Invalid user"
#         else:
#             logger.warning(
#                 "Login endpoint called with invalid HTTP method=%s",
#                 request.method,
#             )
#             response_data["response"] = "error"
#             response_data["responseMessage"] = "Login failed"
#             response_data["responseMessageInfo"] = (
#                 f"Invalid HTTP method {request.method}"
#             )
#     except (ValidationError, TypeError, ValueError) as err:
#         logger.exception("Login failed for email=%s", user_email)
#         response_data["response"] = "error"
#         response_data["responseMessage"] = "Login failed"
#         response_data["responseMessageInfo"] = str(err)
#     return JsonResponse(response_data)


# def user_logout(request):
#     """
#     Sign out the current user.
#     """
#     user_id = request.user.id if request.user.is_authenticated else None
#     logger.info("User logout requested for user id=%s", user_id)
#     logout(request)
#     return redirect(reverse("index"))


def tech_details(request, skill_slug, skill_id):
    """
    Render details for one technology entry for the active/default user.
    """
    template = "portfolio/tech_details.html"
    context = {
        "page_title": "Skill details",
        "page_details": {},
    }
    if request.method != "GET":
        logger.warning(
            "Tech details endpoint called with invalid HTTP method=%s",
            request.method,
        )
        return HttpResponseNotAllowed(["GET"])

    try:
        obj_user = get_global_user()
        obj_tech_details = get_object_or_404(
            UserSkill.objects.select_related(
                "skill__skill_category", "skill_category", "user"
            ),
            user__id=obj_user.id,
            skill__id=skill_id,
        )
        canonical_skill_slug = slugify(obj_tech_details.skill.category_item_name)
        if skill_slug != canonical_skill_slug:
            return redirect(
                "tech_details",
                skill_slug=canonical_skill_slug,
                skill_id=skill_id,
                permanent=True,
            )

        obj_social_media_links = get_social_media_links(
            obj_tech_details.user.user_portfolio.id
        )
        obj_resume = Resume.objects.filter(
            user_id=obj_tech_details.user.user_portfolio.id
        ).first()
        context["resume_url"] = (
            obj_resume.resume_file.url
            if obj_resume and obj_resume.resume_file
            else None
        )
        context = embed_social_media_links_to_context(context, obj_social_media_links)
        context["page_details"]["heading"] = obj_tech_details.skill.category_item_name
        context["page_details"][
            "category_name"
        ] = obj_tech_details.skill.skill_category.category_name
        context["page_details"][
            "breadcrumb_mid_item"
        ] = obj_tech_details.skill.category_item_name
        context["page_details"]["summary"] = obj_tech_details.summary
        context["page_details"]["description"] = obj_tech_details.description
        context["page_details"]["rating"] = [
            i for i in range(int(obj_tech_details.rating_out_of_five))
        ]
        context["page_details"][
            "total_experience"
        ] = obj_tech_details.get_total_experience_in_year_display()
        context["page_details"]["last_used"] = obj_tech_details.last_used
        context["page_details"][
            "image"
        ] = obj_tech_details.skill.category_item_image.url
        context["page_title"] = (
            f"{obj_tech_details.skill.category_item_name} | "
            f"{obj_tech_details.skill.skill_category.category_name}"
        )
        context["canonical_url"] = request.build_absolute_uri(request.path)
    except Http404:
        logger.info("Technology details not found for skill_id=%s", skill_id)
        context["page_details"] = None
        context["page_title"] = "Technology not found"
        return render(request, template, context, status=404)
    except (
        ObjectDoesNotExist,
        ValidationError,
        DatabaseError,
        AttributeError,
        TypeError,
        ValueError,
    ) as err:
        logger.exception("Failed to render tech details for skill_id=%s", skill_id)
        context["page_details"] = None
        context["exception"] = err.__str__()
    return render(request, template, context)


def legacy_tech_details(request, skill_slug, tech_reference):
    """Redirect previously indexed encrypted skill URLs to their canonical URLs."""
    if request.method != "GET":
        return HttpResponseNotAllowed(["GET"])
    try:
        skill_id = decrypt_legacy_skill_id(tech_reference)
    except ValueError as err:
        raise Http404("Technology not found") from err

    obj_user = get_global_user()
    obj_tech_details = get_object_or_404(
        UserSkill.objects.select_related("skill"),
        user__id=obj_user.id,
        skill__id=skill_id,
    )
    return redirect(
        "tech_details",
        skill_slug=slugify(obj_tech_details.skill.category_item_name),
        skill_id=obj_tech_details.skill_id,
        permanent=True,
    )


def send_new_client_lead_mail(email_data):
    """Send acknowledgement email for a submitted client lead."""
    return send_transactional_email(
        recipients=email_data["client_email"],
        subject=SUB_CLIENT_LEAD_EMAIL,
        text_template="portfolio/email_templates/new_client_lead.txt",
        html_template="portfolio/email_templates/new_client_lead.html",
        context=email_data,
    )


def send_client_lead_notification(email_data):
    """Notify the configured contact inbox about a new client lead."""
    return send_transactional_email(
        recipients=settings.AWS_SES_REPLY_TO,
        subject=f"New contact inquiry: {email_data['subject']}",
        text_template="portfolio/email_templates/client_lead_notification.txt",
        html_template="portfolio/email_templates/client_lead_notification.html",
        context=email_data,
        reply_to=email_data["client_email"],
    )


def contact_us(request):
    """
    Render and process the contact-us form.
    """

    turnstile_site_key = settings.TURNSTILE_SITE_KEY
    turnstile_secret_key = settings.TURNSTILE_SECRET_KEY
    template = "portfolio/contact_us.html"
    context = {"page_title": "Contact us", "turnstile_site_key": turnstile_site_key}
    async_request = is_async_submission(request)
    form = (
        ContactUs(request.POST, request.FILES)
        if request.method == "POST"
        else ContactUs()
    )
    try:
        if request.method == "POST":
            token = request.POST.get("cf-turnstile-response")

            x_forwarded_for = request.headers.get("X-Forwarded-For")
            if x_forwarded_for:
                remoteip = x_forwarded_for.split(",")[0].strip()
            else:
                remoteip = request.headers.get("CF-Connecting-IP") or request.META.get(
                    "REMOTE_ADDR"
                )

            validation = validate_turnstile(token, turnstile_secret_key, remoteip)
            verified = (
                isinstance(validation, dict) and validation.get("success") is True
            )
            if verified and form.is_valid():
                email_data = {
                    "client_name": form.cleaned_data["client_name"],
                    "client_email": form.cleaned_data["client_email"],
                    "subject": form.cleaned_data["subject"],
                    "message": form.cleaned_data["message"],
                }
                form.save()
                try:
                    send_new_client_lead_mail(email_data)
                except (BotoCoreError, ClientError):
                    logger.exception(
                        "Contact inquiry saved but acknowledgement email failed"
                    )
                    response_message = (
                        "Your inquiry has been saved, but its confirmation email "
                        "could not be sent. Please don't submit it again."
                    )
                else:
                    response_message = (
                        "Thanks for getting in touch. Your message has been received."
                    )
                try:
                    send_client_lead_notification(email_data)
                except (BotoCoreError, ClientError):
                    logger.exception(
                        "Contact inquiry saved but internal notification failed"
                    )
                logger.info(
                    "Contact form submitted successfully for email=%s",
                    email_data["client_email"],
                )
                context["response"] = "success"
                context["responseMessage"] = response_message
                if async_request:
                    return json_form_response(True, response_message)
                form = ContactUs()
            elif verified:
                logger.warning("Contact form validation failed")
                context["response"] = "error"
                if async_request:
                    return json_form_response(
                        False,
                        "Please correct the highlighted fields and try again.",
                        errors=form.errors.get_json_data(),
                        status=400,
                    )
            else:
                logger.warning("Contact form failed Turnstile verification")
                context["response"] = "error"
                if async_request:
                    return json_form_response(
                        False,
                        "Please complete the security check before submitting.",
                        status=400,
                    )
        obj_user = get_global_user()
        try:
            obj_user_address = PortfolioUserAddress.objects.get(
                user_id=obj_user.user_portfolio.id
            )
        except PortfolioUserAddress.DoesNotExist:
            obj_user_address = None
        obj_social_media_links = get_social_media_links(obj_user.user_portfolio.id)
        context = embed_social_media_links_to_context(context, obj_social_media_links)
        if obj_user_address is not None:
            context["country"] = obj_user_address.country
            context["state"] = obj_user_address.state
            context["city"] = obj_user_address.city
            context["mobile"] = obj_user.user_portfolio.mobile
            context["email"] = obj_user.email
            context["work_days"] = obj_user.user_portfolio.get_work_days_display()
            context["work_shift"] = obj_user.user_portfolio.get_work_shift_display()
        context["form"] = form
    except (
        ObjectDoesNotExist,
        ValidationError,
        DatabaseError,
        AttributeError,
        TypeError,
        ValueError,
    ) as err:
        logger.exception("Failed to process contact-us request")
        if async_request:
            return json_form_response(
                False,
                "We couldn’t submit the form right now. Please try again.",
                status=500,
            )
        context["exception"] = err.__str__()
        context["form"] = form
    return render(request, template, context)


def about_me(request):
    """
    Renders the about page
    """
    template = "portfolio/about-me.html"
    context = {
        "page_title": "About me",
    }
    try:
        obj_user = get_global_user()
        if request.method == "GET":
            context["about"] = obj_user.user_portfolio.about
            context["role"] = obj_user.user_portfolio.role
            context["profile_photo"] = (
                obj_user.user_portfolio.profile_photo.url
                if obj_user.user_portfolio.profile_photo
                else None
            )
            obj_resume = Resume.objects.filter(
                user_id=obj_user.user_portfolio.id
            ).first()
            context["resume_url"] = (
                obj_resume.resume_file.url
                if obj_resume and obj_resume.resume_file
                else None
            )
            context["user_first_name"] = obj_user.first_name
            obj_social_media_links = get_social_media_links(obj_user.user_portfolio.id)
            context = embed_social_media_links_to_context(
                context, obj_social_media_links
            )
        else:
            logger.warning(
                "About page called with invalid HTTP method=%s",
                request.method,
            )
            context["error"] = "Invalid HTTP method detected"
    except (ObjectDoesNotExist, AttributeError, TypeError, ValueError) as err:
        logger.exception("Failed to render about page")
        context["exception"] = err.__str__()
    return render(request, template, context)


def user_portfolio(request):
    """
    Loads the portfolio page
    """
    template = "portfolio/portfolio.html"
    context = {"page_title": "User Portfolio"}
    try:
        obj_user = get_global_user()
        if request.method == "GET":
            obj_social_media_links = get_social_media_links(obj_user.user_portfolio.id)
            skills = get_user_skills(obj_user.id)
            obj_resume = Resume.objects.filter(
                user_id=obj_user.user_portfolio.id
            ).first()
            context["heading"] = obj_user.user_portfolio.heading
            context["headline"] = obj_user.user_portfolio.headline
            context["skills"] = skills
            context["resume_url"] = (
                obj_resume.resume_file.url
                if obj_resume and obj_resume.resume_file
                else None
            )
            context = embed_social_media_links_to_context(
                context, obj_social_media_links
            )
        else:
            logger.warning(
                "Portfolio page called with invalid HTTP method=%s",
                request.method,
            )
            context["error"] = "Invalid HTTP method detected"
    except (ObjectDoesNotExist, AttributeError, TypeError, ValueError) as err:
        logger.exception("Failed to render user portfolio page")
        context["exception"] = err.__str__()
    return render(request, template, context)


def user_profile_details(request, user_id=None):
    """
    Loads user profile details page
    """
    template = "portfolio/profile_details.html"
    context = {"page_title": "Profile details"}
    obj_portfolio_user = None
    try:
        obj_user = get_global_user()
        if request.method == "GET":
            profile_user_id = user_id if user_id is not None else obj_user.id
            obj_portfolio_user = PortfolioUser.objects.get(user_id=profile_user_id)
            obj_resume = Resume.objects.filter(user_id=obj_portfolio_user.id).first()
            obj_social_media_links = get_social_media_links(obj_portfolio_user.id)
            skills = get_user_skills(obj_portfolio_user.id)
            context["technical_project_list"] = list(
                TechnicalProject.objects.order_by(
                    "-project_start_date", "-project_end_date"
                )
            )
            context["role"] = obj_portfolio_user.role
            context["profile_short_description"] = obj_portfolio_user.about
            context["mobile"] = obj_portfolio_user.mobile
            context["email"] = obj_portfolio_user.user.email
            context["about"] = obj_portfolio_user.about
            context["profile_photo"] = (
                obj_portfolio_user.profile_photo.url
                if obj_portfolio_user.profile_photo
                else None
            )
            context["user_first_name"] = obj_portfolio_user.user.first_name
            context["resume_url"] = (
                obj_resume.resume_file.url
                if obj_resume and obj_resume.resume_file
                else None
            )
            context["skills"] = skills
            context = embed_social_media_links_to_context(
                context, obj_social_media_links
            )
        else:
            logger.warning(
                "User profile details called with invalid HTTP method=%s",
                request.method,
            )
            context["error"] = "Invalid HTTP method detected"
    except PortfolioUser.DoesNotExist as err:
        logger.exception("Profile details not found for user_id=%s", request.user.id)
        context["exception"] = err.__str__()
    except (
        ObjectDoesNotExist,
        ValidationError,
        DatabaseError,
        AttributeError,
        TypeError,
        ValueError,
    ) as err:
        logger.exception(
            "Failed to render profile details for user_id=%s",
            getattr(obj_portfolio_user, "id", None),
        )
        context["exception"] = err.__str__()
    return render(request, template, context)


# def check_input_existence(request):
#     """Validate whether an email or mobile value is already present."""
#     if request.method != "GET":
#         logger.warning(
#             "Input existence endpoint called with invalid HTTP method=%s",
#             request.method,
#         )
#         return JsonResponse(
#             {
#                 "response": False,
#                 "responseMessage": "Invalid HTTP method",
#                 "responseMessageInfo": "Only GET requests are allowed",
#             }
#         )
#     try:
#         input_value = request.GET.get("inputValue")
#         input_type = request.GET.get("inputField")
#         if not input_value or not input_type:
#             logger.warning("Input existence check failed: missing parameters")
#             return JsonResponse(
#                 {
#                     "response": False,
#                     "responseMessage": "Missing parameters",
#                     "responseMessageInfo": "inputValue and inputField are required",
#                 }
#             )
#         if input_type == "email":
#             exists = User.objects.filter(email=input_value).exists()
#         elif input_type == "mobile":
#             exists = PortfolioUser.objects.filter(mobile=input_value).exists()
#         else:
#             logger.warning("Input existence check failed: invalid input type")
#             return JsonResponse(
#                 {
#                     "response": False,
#                     "responseMessage": "Invalid input type",
#                     "responseMessageInfo": "inputField must be email or mobile",
#                 }
#             )
#         return JsonResponse(
#             {
#                 "response": exists,
#                 "responseMessage": "Input existence checked successfully",
#             }
#         )
#     except (DatabaseError, TypeError, ValueError) as err:
#         logger.exception("Input existence check failed unexpectedly")
#         return JsonResponse(
#             {
#                 "response": False,
#                 "responseMessage": str(err),
#                 "responseMessageInfo": (
#                     "An error occurred while checking input existence"
#                 ),
#             }
#         )
