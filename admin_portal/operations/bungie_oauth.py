"""Admin-only, one-use OAuth diagnostic. Never persists Bungie tokens."""

from __future__ import annotations

import base64
import json
import secrets
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .bungie_diagnostic import BungieDiagnosticError, run_diagnostic
from .explorer import capture_context
from .forms import BungieDiagnosticConnectForm
from .models import BungieDiagnosticRun


CALLBACK_URL = "https://db.universodestiny.com/admin/bungie/callback/"
AUTHORIZE_URL = "https://www.bungie.net/en/oauth/authorize"
TOKEN_URL = "https://www.bungie.net/platform/app/oauth/token/"
STATE_KEY = "bungie_probe_state"
SECRET_KEY = "bungie_probe_secret"


def _administrator(request):
    if not request.user.is_authenticated:
        return HttpResponseBadRequest("Se requiere una sesión administrativa.")
    if not request.user.is_superuser:
        raise PermissionDenied
    return None


def _fernet() -> Fernet:
    return Fernet(settings.BUNGIE_OAUTH_ENCRYPTION_KEY.encode("ascii"))


def exchange_code(code: str, client_secret: str) -> dict:
    credentials = base64.b64encode(
        f"{settings.BUNGIE_OAUTH_CLIENT_ID}:{client_secret}".encode("utf-8")
    ).decode("ascii")
    body = urlencode({"grant_type": "authorization_code", "code": code,
                      "redirect_uri": CALLBACK_URL}).encode("ascii")
    request = Request(
        TOKEN_URL,
        data=body,
        headers={"Authorization": "Basic " + credentials,
                 "Content-Type": "application/x-www-form-urlencoded",
                 "User-Agent": "UniversoDestiny-Diagnostic/1"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=8) as response:
            raw = response.read(65537)
    except (HTTPError, URLError, TimeoutError) as exc:
        raise BungieDiagnosticError("token_exchange_failed") from exc
    if len(raw) > 65536:
        raise BungieDiagnosticError("token_response_too_large")
    try:
        token = json.loads(raw)
    except (ValueError, UnicodeError) as exc:
        raise BungieDiagnosticError("token_response_invalid") from exc
    if not isinstance(token, dict) or not isinstance(token.get("access_token"), str):
        raise BungieDiagnosticError("token_unavailable")
    return token


@never_cache
@require_http_methods(["GET", "POST"])
def connect_page(request):
    denied = _administrator(request)
    if denied is not None:
        return denied
    form = BungieDiagnosticConnectForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if not settings.BUNGIE_API_KEY or not settings.BUNGIE_OAUTH_CLIENT_ID:
            return render(request, "operations/bungie_connect.html",
                          {"form": form, "error": "La conexión Bungie no está configurada."}, status=503)
        try:
            encrypted = _fernet().encrypt(form.cleaned_data["client_secret"].encode("utf-8"))
        except (ValueError, TypeError) as exc:
            raise BungieDiagnosticError("encryption_unavailable") from exc
        state = secrets.token_urlsafe(32)
        request.session[STATE_KEY] = state
        request.session[SECRET_KEY] = encrypted.decode("ascii")
        request.session.set_expiry(600)
        return redirect(AUTHORIZE_URL + "?" + urlencode({
            "response_type": "code", "client_id": settings.BUNGIE_OAUTH_CLIENT_ID,
            "state": state,
        }))
    return render(request, "operations/bungie_connect.html", {"form": form})


@never_cache
@require_http_methods(["GET"])
def callback_page(request):
    denied = _administrator(request)
    if denied is not None:
        return denied
    expected = request.session.pop(STATE_KEY, None)
    encrypted = request.session.pop(SECRET_KEY, None)
    supplied = request.GET.get("state", "")
    if not expected or not encrypted or not supplied or not secrets.compare_digest(expected, supplied):
        return HttpResponseBadRequest("La autorización ha caducado o no coincide con esta sesión.")
    if request.GET.get("error"):
        return HttpResponseBadRequest("Autorización cancelada en Bungie.")
    code = request.GET.get("code", "")
    if not code or len(code) > 4096:
        return HttpResponseBadRequest("Falta el código de autorización.")
    try:
        client_secret = _fernet().decrypt(encrypted.encode("ascii")).decode("utf-8")
        token = exchange_code(code, client_secret)
        report = run_diagnostic(settings.BUNGIE_API_KEY, token["access_token"])
        current = capture_context()
        capture = current.get("capture") if current else None
        report["manifest_capture"] = {
            "id": capture["id"], "version": capture["version"],
        } if capture else None
        saved = BungieDiagnosticRun.objects.create(actor=request.user, report=report)
    except (BungieDiagnosticError, InvalidToken, ValueError, TypeError, KeyError):
        return HttpResponseBadRequest("No se pudo completar el diagnóstico. Revisa permisos y vuelve a intentarlo.")
    finally:
        client_secret = None
        token = None
    return redirect(reverse("portal_bungie_report", args=[saved.pk]))


@never_cache
@require_http_methods(["GET"])
def report_page(request, run_id):
    denied = _administrator(request)
    if denied is not None:
        return denied
    saved = get_object_or_404(BungieDiagnosticRun, pk=run_id)
    return render(request, "operations/bungie_report.html", {"diagnostic": saved, "report": saved.report})
