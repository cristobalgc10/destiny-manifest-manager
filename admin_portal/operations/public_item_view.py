"""Anonymous generic item endpoint."""

from django.http import JsonResponse
from django.views.decorators.http import require_GET

from .public_item import build_public_item


@require_GET
def public_item_view(request, hash):
    locale = request.GET.get("lang", "es")
    if locale not in {"es", "en"} or not hash.isdecimal() or len(hash) > 20:
        return JsonResponse({"error": "invalid_input"}, status=400)
    item = build_public_item(hash, locale)
    if item is None:
        return JsonResponse({"error": "not_found"}, status=404)
    response = JsonResponse(item)
    response["Cache-Control"] = "public, max-age=60"
    return response
