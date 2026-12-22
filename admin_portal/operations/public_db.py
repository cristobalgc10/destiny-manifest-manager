"""Database access shared by the anonymous /api/public/ builders.

Public connections are read-only and run with a statement timeout so a slow
query cannot pin a database connection. A timeout becomes HTTP 503.
"""

from __future__ import annotations

from contextlib import contextmanager
import logging
import os

from django.db import connection, transaction
from django.http import HttpResponse, JsonResponse
from manifest_manager.store import Store

from .catalog import _database_url

logger = logging.getLogger(__name__)
DEFAULT_TIMEOUT_MS = 3000
PUBLIC_PREFIX = "/api/public/"
CONTROL_CHARS = frozenset(chr(code) for code in (*range(0x20), 0x7F))


class InvalidInput(ValueError):
    """A public parameter contains NUL or another control character."""


def has_control_chars(*values: str) -> bool:
    return any(char in CONTROL_CHARS for value in values for char in value)


def reject_control_chars(*values: str) -> None:
    if has_control_chars(*values):
        raise InvalidInput("control character")


def statement_timeout_ms() -> int:
    try:
        value = int(os.getenv("PUBLIC_STATEMENT_TIMEOUT_MS", str(DEFAULT_TIMEOUT_MS)))
    except ValueError:
        return DEFAULT_TIMEOUT_MS
    return value if value > 0 else DEFAULT_TIMEOUT_MS


@contextmanager
def public_store(timeout_ms: int | None = None):
    with Store(_database_url()) as store:
        store.connection.read_only = True
        store.connection.execute("SELECT set_config('statement_timeout', %s, false)",
                                 (f"{timeout_ms or statement_timeout_ms()}ms",))
        yield store


@contextmanager
def public_orm():
    """Run Django ORM reads under the public statement timeout."""
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SELECT set_config('statement_timeout', %s, true)", [f"{statement_timeout_ms()}ms"])
        yield


def _is_timeout(exc: BaseException) -> bool:
    from psycopg import errors
    # The ORM wraps the driver's error and keeps it as the cause.
    return isinstance(exc, errors.QueryCanceled) or isinstance(exc.__cause__, errors.QueryCanceled)


CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Expose-Headers": "Content-Disposition, X-Manifest-Capture, X-Manifest-Locale",
}
PREFLIGHT_HEADERS = {
    "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS",
    "Access-Control-Allow-Headers": "Accept, Content-Type",
    "Access-Control-Max-Age": "86400",
}


class PublicGuardMiddleware:
    """Public routes: open GET CORS, 400 on control characters in parameters, 503 on DB timeout.

    CORS is anonymous only (`*`, no credentials) and never covers /admin/."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.path.startswith(PUBLIC_PREFIX):
            return self.get_response(request)
        if request.method == "OPTIONS":
            response = HttpResponse(status=204)
            for name, value in PREFLIGHT_HEADERS.items():
                response[name] = value
        elif any(has_control_chars(key, *values) for key, values in request.GET.lists()):
            response = JsonResponse({"error": "invalid_input"}, status=400)
        else:
            response = self.get_response(request)
        for name, value in CORS_HEADERS.items():
            response[name] = value
        return response

    def process_exception(self, request, exception):
        if request.path.startswith(PUBLIC_PREFIX) and _is_timeout(exception):
            logger.warning("public statement timeout on %s", request.path)
            return JsonResponse({"error": "timeout"}, status=503)
        return None
