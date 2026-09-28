"""Anonymous generic item endpoint."""

from django.http import JsonResponse
from django.views.decorators.http import require_GET

from .public_item import build_public_item, read_raw_item
from .public_item_history import build_item_history, compare_item_captures


def _valid(request, hash):
    locale = request.GET.get("lang", "es")
    return (locale if locale in {"es", "en"} and hash.isascii() and hash.isdecimal()
            and 0 <= int(hash) <= 4294967295 else None)


@require_GET
def public_item_view(request, hash):
    locale = _valid(request, hash)
    if locale is None:
        return JsonResponse({"error": "invalid_input"}, status=400)
    item = build_public_item(hash, locale)
    if item is None:
        return JsonResponse({"error": "not_found"}, status=404)
    response = JsonResponse(item)
    response["Cache-Control"] = "public, max-age=60"
    return response


@require_GET
def public_item_raw_view(request, hash):
    locale = _valid(request, hash)
    raw_capture = request.GET.get("capture")
    if (locale is None or raw_capture is not None and
            (not raw_capture.isascii() or not raw_capture.isdecimal() or not 1 <= int(raw_capture) <= 2147483647)):
        return JsonResponse({"error": "invalid_input"}, status=400)
    selected = int(raw_capture) if raw_capture is not None else None
    result = read_raw_item(hash, locale, selected)
    if result is None:
        return JsonResponse({"error": "not_found"}, status=404)
    body, capture_id = result
    response = JsonResponse(body)
    response["Cache-Control"] = "public, max-age=60"
    response["X-Manifest-Capture"] = str(capture_id)
    response["X-Manifest-Locale"] = locale
    if request.GET.get("download") == "1":
        response["Content-Disposition"] = f'attachment; filename="item-{hash}-{locale}-capture-{capture_id}.json"'
    return response


def _positive_int(value):
    return int(value) if value and value.isascii() and value.isdecimal() and 1 <= int(value) <= 2147483647 else None


@require_GET
def public_item_history_view(request, hash):
    locale = _valid(request, hash)
    page = _positive_int(request.GET.get("page", "1"))
    if locale is None or page is None:
        return JsonResponse({"error": "invalid_input"}, status=400)
    history = build_item_history(hash, locale, page)
    if history is None:
        return JsonResponse({"error": "not_found"}, status=404)
    response = JsonResponse(history)
    response["Cache-Control"] = "public, max-age=60"
    return response


@require_GET
def public_item_compare_view(request, hash):
    locale = _valid(request, hash)
    old = _positive_int(request.GET.get("old"))
    new = _positive_int(request.GET.get("new"))
    technical = request.GET.get("technical", "0")
    if locale is None or old is None or new is None or old >= new or technical not in {"0", "1"}:
        return JsonResponse({"error": "invalid_input"}, status=400)
    comparison = compare_item_captures(hash, locale, old, new, technical == "1")
    if comparison is None:
        return JsonResponse({"error": "not_found"}, status=404)
    response = JsonResponse(comparison)
    response["Cache-Control"] = "public, max-age=60"
    return response
