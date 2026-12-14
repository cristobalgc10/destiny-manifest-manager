from django.http import JsonResponse
from django.views.decorators.http import require_GET

from .public_sitemap import build_sitemap


@require_GET
def public_sitemap_view(request, section):
    try:
        result = build_sitemap(section, request.GET)
    except ValueError:
        return JsonResponse({'error': 'invalid_input'}, status=400)
    response = JsonResponse(result)
    response['Cache-Control'] = 'public, max-age=3600'
    return response
