"""Database access shared by the anonymous /api/public/ builders.

Public connections are read-only and run with a statement timeout so a slow
query cannot pin a database connection. A timeout becomes HTTP 503.
"""

from __future__ import annotations

from contextlib import contextmanager
import logging
import os
import threading

import psycopg
from django.db import connection, transaction
from django.http import HttpResponse, JsonResponse
from manifest_manager.store import Store as ManifestStore

from .catalog import _database_url

logger = logging.getLogger(__name__)
DEFAULT_TIMEOUT_MS = 3000
PUBLIC_PREFIX = "/api/public/"
CONTROL_CHARS = frozenset(chr(code) for code in (*range(0x20), 0x7F))
_kept = None  # the store of each thread, only where keep_connection() was called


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


class Store(ManifestStore):
    """Read-only store that remembers the definitions it reads for as long as its connection lives."""

    def __enter__(self):
        super().__enter__()
        # Autocommit: a connection kept between requests must never stay inside a transaction.
        self.connection.autocommit = True
        # No prepared statements: a generic plan ignores how many definitions each page asks for.
        self.connection.prepare_threshold = None
        self.revisions = {}  # revision id -> reduced body, see public_definitions
        return self


def keep_connection() -> None:
    """Keep one public connection per thread from now on. Only the web process does (wsgi.py)."""
    global _kept
    _kept = threading.local()


def _limited(store, timeout_ms):
    store.connection.execute("SELECT set_config('default_transaction_read_only', 'on', false),"
                             " set_config('statement_timeout', %s, false)",
                             (f"{timeout_ms or statement_timeout_ms()}ms",))
    return store


def _kept_store(timeout_ms):
    store = getattr(_kept, "store", None)
    if store is not None:
        try:
            return _limited(store, timeout_ms)  # this statement also proves that the connection is alive
        except psycopg.Error:
            _kept.store = None
            store.__exit__(None, None, None)
    _kept.store = _limited(Store(_database_url()).__enter__(), timeout_ms)
    return _kept.store


@contextmanager
def public_store(timeout_ms: int | None = None):
    if _kept is not None:
        yield _kept_store(timeout_ms)
        return
    with Store(_database_url()) as store:
        yield _limited(store, timeout_ms)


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
