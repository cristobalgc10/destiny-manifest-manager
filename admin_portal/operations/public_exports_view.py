"""Anonymous download of the daily open data exports (read-only mount of DATA_DIR)."""

import json

from django.http import FileResponse, JsonResponse
from django.views.decorators.http import require_GET

from .open_data import INDEX_NAME, NAME_RE, exports_dir

CACHE = 'public, max-age=3600'


@require_GET
def public_export_index_view(request):
    try:
        with (exports_dir() / INDEX_NAME).open('rb') as handle:
            body = json.load(handle)
    except (OSError, ValueError):
        return JsonResponse({'error': 'not_found'}, status=404)
    response = JsonResponse(body)
    response['Cache-Control'] = CACHE
    return response


@require_GET
def public_export_file_view(request, name):
    if not NAME_RE.fullmatch(name):
        return JsonResponse({'error': 'invalid_input'}, status=400)
    directory = exports_dir().resolve()
    path = (directory / name).resolve()
    if path.parent != directory or not path.is_file():
        return JsonResponse({'error': 'not_found'}, status=404)
    try:
        handle = path.open('rb')
    except OSError:
        return JsonResponse({'error': 'not_found'}, status=404)
    response = FileResponse(handle, as_attachment=True, filename=name)
    response['Content-Type'] = 'application/gzip'
    response['Cache-Control'] = CACHE
    return response
