from django.http import JsonResponse
from django.views.decorators.http import require_GET

from .public_changes import build_changes_detail, build_changes_list, validate_capture_id


def _json(result):
    response = JsonResponse(result)
    response['Cache-Control'] = 'public, max-age=60'
    return response


@require_GET
def public_changes_view(request):
    try:
        return _json(build_changes_list(request.GET.get('lang', 'es'), request.GET))
    except ValueError:
        return JsonResponse({'error': 'invalid_input'}, status=400)


@require_GET
def public_changes_detail_view(request, capture_id):
    try:
        result = build_changes_detail(validate_capture_id(capture_id), request.GET.get('lang', 'es'), request.GET)
    except ValueError:
        return JsonResponse({'error': 'invalid_input'}, status=400)
    if result is None:
        return JsonResponse({'error': 'not_found'}, status=404)
    return _json(result)
