"""Anonymous bounded Manifest search."""

from django.http import JsonResponse
from django.views.decorators.http import require_GET

from .public_search import search_public_definitions, validate_search


@require_GET
def public_search_view(request):
    locale = request.GET.get("lang", "es")
    query = request.GET.get("q", "")
    kind = request.GET.get("kind", "")
    try:
        validate_search(locale, query, kind)
    except ValueError:
        return JsonResponse({"error": "invalid_search"}, status=400)
    response = JsonResponse(search_public_definitions(locale, query, kind))
    response["Cache-Control"] = "public, max-age=60"
    return response
