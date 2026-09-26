"""Anonymous public detail and paged directory endpoints."""

from datetime import date

from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_GET

from .public_detail import build_public_detail, build_public_directory
from .public_vendor import build_public_vendor
from .public_vendor_history import build_public_vendor_history


def _locale(request):
    locale = request.GET.get("lang", "es")
    return locale if locale in {"es", "en"} else None


@require_GET
def public_detail_view(request, kind, hash):
    locale = _locale(request)
    valid_hash = (hash.isascii() and hash.isdecimal() and 0 <= int(hash) <= 4294967295
                  if kind == 'vendors' else hash.isdecimal() and len(hash) <= 20)
    if locale is None or not valid_hash:
        return JsonResponse({"error": "invalid_input"}, status=400)
    raw_day = request.GET.get("day")
    day = None
    if raw_day is not None:
        if len(raw_day) != 10:
            return JsonResponse({"error": "invalid_input"}, status=400)
        try:
            day = date.fromisoformat(raw_day)
        except ValueError:
            return JsonResponse({"error": "invalid_input"}, status=400)
        if day.isoformat() != raw_day:
            return JsonResponse({"error": "invalid_input"}, status=400)
    if kind == 'vendors':
        result = build_public_vendor(hash, timezone.now(), locale, day=day)
    else:
        result = build_public_detail(kind, hash, timezone.now(), locale, **({'day': day} if day else {}))
    if result is None:
        return JsonResponse({"error": "not_found"}, status=404)
    response = JsonResponse(result)
    response["Cache-Control"] = "public, max-age=60"
    return response


@require_GET
def public_vendor_history_view(request, hash):
    locale = _locale(request)
    raw_page = request.GET.get('page', '1')
    if (locale is None or not hash.isascii() or not hash.isdecimal() or
            not 0 <= int(hash) <= 4294967295 or not raw_page.isascii() or
            not raw_page.isdecimal() or not 1 <= int(raw_page) <= 10000):
        return JsonResponse({'error': 'invalid_input'}, status=400)
    response = JsonResponse(build_public_vendor_history(hash, int(raw_page), timezone.now(), locale))
    response['Cache-Control'] = 'public, max-age=60'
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
