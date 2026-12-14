from django.http import JsonResponse
from django.views.decorators.http import require_GET

from .public_item_catalog import build_item_catalog


@require_GET
def public_item_catalog_view(request):
    try:
        result = build_item_catalog(request.GET.get('lang', 'es'), request.GET)
    except ValueError:
        return JsonResponse({'error': 'invalid_input'}, status=400)
    response = JsonResponse(result)
    response['Cache-Control'] = 'public, max-age=60'
    return response
