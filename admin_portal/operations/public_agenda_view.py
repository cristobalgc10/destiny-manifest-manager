"""Anonymous, allowlisted read endpoint for the observed agenda."""

from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_GET

from .public_agenda import build_public_agenda


@require_GET
def public_agenda_view(request):
    locale = request.GET.get("lang", "es")
    if locale not in {"es", "en"}:
        return JsonResponse({"error": "unsupported_language"}, status=400)
    body, valid_until = build_public_agenda(timezone.now(), locale)
    response = JsonResponse(body)
    # Read the clock again: a slow build must not stretch the cache past the reset.
    left = int((valid_until - timezone.now()).total_seconds())
    response["Cache-Control"] = f"public, max-age={max(0, min(60, left))}"
    return response
