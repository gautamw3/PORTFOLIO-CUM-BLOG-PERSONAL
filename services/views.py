from django.conf import settings
from django.shortcuts import get_object_or_404, render

from portfolio.forms import ContactUs
from portfolio.views import get_site_social_media_context

from .models import ServicePage


def _contact_form():
    return ContactUs(initial={"subject": "Service enquiry"})


def service_list(request):
    context = {
        "page_title": "Software Development Services",
        "services": ServicePage.objects.filter(is_published=True),
        "form": _contact_form(),
        "turnstile_site_key": settings.TURNSTILE_SITE_KEY,
    }
    context.update(get_site_social_media_context())
    return render(request, "services/service_list.html", context)


def service_detail(request, slug):
    service = get_object_or_404(ServicePage, slug=slug, is_published=True)
    context = {
        "page_title": service.seo_title or service.title,
        "service": service,
        "form": ContactUs(initial={"subject": f"Enquiry: {service.title}"}),
        "turnstile_site_key": settings.TURNSTILE_SITE_KEY,
    }
    context.update(get_site_social_media_context())
    return render(request, "services/service_detail.html", context)
