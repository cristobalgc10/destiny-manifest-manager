"""Anonymous, allowlisted read endpoint for the public SvelteKit home."""

from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_GET

from .public_home import build_public_home


@require_GET
def public_home_view(request):
    locale = request.GET.get("lang", "es")
    if locale not in {"es", "en"}:
        return JsonResponse({"error": "unsupported_language"}, status=400)
    response = JsonResponse(build_public_home(timezone.now(), locale=locale))
    response["Cache-Control"] = "public, max-age=60"
    return response
