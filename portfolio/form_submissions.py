from django.http import HttpRequest, JsonResponse


def is_async_submission(request: HttpRequest) -> bool:
    return (
        request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or "application/json" in request.headers.get("Accept", "")
    )


def json_form_response(
    success: bool,
    message: str,
    *,
    errors: dict | None = None,
    status: int = 200,
) -> JsonResponse:
    payload = {"success": success, "message": message}
    if errors is not None:
        payload["errors"] = errors
    return JsonResponse(payload, status=status)
