"""Serves the OpenAPI 3.1 document shipped in the package."""

from pathlib import Path

from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_GET

SPEC = Path(__file__).resolve().parent / 'assets' / 'openapi.json'


@require_GET
def public_openapi_view(request):
    try:
        body = SPEC.read_bytes()
    except OSError:
        return JsonResponse({'error': 'not_found'}, status=404)
    response = HttpResponse(body, content_type='application/json')
    response['Cache-Control'] = 'public, max-age=3600'
    return response
