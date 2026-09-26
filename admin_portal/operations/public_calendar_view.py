"""Anonymous one-month calendar endpoint."""

from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_GET

from .public_calendar import build_public_calendar, validate_month


@require_GET
def public_calendar_view(request):
    now = timezone.now()
    month = request.GET.get("month", now.strftime("%Y-%m"))
    locale = request.GET.get("lang", "es")
    if locale not in {"es", "en"}:
        return JsonResponse({"error": "invalid_input"}, status=400)
    try:
        validate_month(month, now, "1900-01")
        result = build_public_calendar(month, locale, now)
    except ValueError:
        return JsonResponse({"error": "invalid_input"}, status=400)
    response = JsonResponse(result)
    response["Cache-Control"] = "public, max-age=60"
    return response
