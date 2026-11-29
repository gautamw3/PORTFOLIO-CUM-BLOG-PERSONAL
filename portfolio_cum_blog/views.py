# views.py
import logging
from django.contrib.admin.forms import AdminAuthenticationForm
from django.shortcuts import render
from .security_telemetry import extract_request_telemetry

logger = logging.getLogger("admin_honeypot")


def admin_honeypot(request):
    telemetry = extract_request_telemetry(request)

    logger.warning(
        "Admin honeypot login attempt",
        extra={
            "event": "admin_honeypot_attempt",
            "telemetry": telemetry,
        },
    )

    if request.method == "POST":
        form = AdminAuthenticationForm(request, data=request.POST)
        form.is_valid()
    else:
        form = AdminAuthenticationForm(request)

    return render(
        request,
        "admin/login.html",
        {
            "form": form,
            "title": "Log in",
            "site_title": "Django site admin",
            "site_header": "Django administration",
            "app_path": request.get_full_path(),
        },
        status=200,
    )
