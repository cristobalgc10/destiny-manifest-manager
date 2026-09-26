"""Anonymous public detail and paged directory endpoints."""

from datetime import date

from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_GET

from .public_detail import build_public_detail, build_public_directory


def _locale(request):
    locale = request.GET.get("lang", "es")
    return locale if locale in {"es", "en"} else None


@require_GET
def public_detail_view(request, kind, hash):
    locale = _locale(request)
    if locale is None or not hash.isdecimal() or len(hash) > 20:
        return JsonResponse({"error": "invalid_input"}, status=400)
    raw_day = request.GET.get("day")
    day = None
    if raw_day is not None:
        if kind != "activities" or len(raw_day) != 10:
            return JsonResponse({"error": "invalid_input"}, status=400)
        try:
            day = date.fromisoformat(raw_day)
        except ValueError:
            return JsonResponse({"error": "invalid_input"}, status=400)
    result = build_public_detail(kind, hash, timezone.now(), locale, **({"day": day} if day else {}))
    if result is None:
        return JsonResponse({"error": "not_found"}, status=404)
    response = JsonResponse(result)
    response["Cache-Control"] = "public, max-age=60"
    return response


@require_GET
def public_directory_view(request, kind):
    locale = _locale(request)
    raw_page = request.GET.get("page", "1")
    if locale is None or not raw_page.isdecimal() or not 1 <= int(raw_page) <= 10000:
        return JsonResponse({"error": "invalid_input"}, status=400)
    response = JsonResponse(build_public_directory(kind, int(raw_page), timezone.now(), locale))
    response["Cache-Control"] = "public, max-age=60"
    return response
