"""Database-backed login throttling and authentication audit."""

from __future__ import annotations

import hashlib
from datetime import timedelta
from ipaddress import ip_address
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth.views import LoginView, LogoutView
from django.http import HttpResponse, HttpResponseRedirect
from django.db import transaction
from django.utils import timezone

from .models import AuditEvent, LoginAttempt


WINDOW = timedelta(minutes=15)
MAX_FAILURES = 5


def _client_ip(request) -> str:
    client_ip = request.META.get("REMOTE_ADDR", "")
    if getattr(settings, "PORTAL_TRUST_PROXY_CLIENT_IP", False):
        try:
            client_ip = str(ip_address(request.META.get("HTTP_X_REAL_IP", "")))
        except ValueError:
            pass
    return client_ip


def client_ip_hash(request) -> str:
    return hashlib.sha256(_client_ip(request).encode("utf-8")).hexdigest()


def _key(request) -> str:
    identity = f"{_client_ip(request)}\0{request.POST.get('username', '').casefold()}"
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()


def key_blocked(key: str) -> bool:
    attempt = LoginAttempt.objects.filter(pk=key).first()
    return bool(attempt and attempt.blocked_until and attempt.blocked_until > timezone.now())


def register_failure(key: str) -> LoginAttempt:
    """Count one failure for `key`; 5 within 15 minutes block it for 15 minutes."""
    now = timezone.now()
    with transaction.atomic():
        attempt, _ = LoginAttempt.objects.select_for_update().get_or_create(pk=key, defaults={"first_at": now})
        if now - attempt.first_at >= WINDOW:
            attempt.first_at = now
            attempt.failures = 0
            attempt.blocked_until = None
        attempt.failures += 1
        if attempt.failures >= MAX_FAILURES:
            attempt.blocked_until = now + WINDOW
        attempt.save()
    return attempt


def is_blocked(request) -> bool:
    return key_blocked(_key(request))


def record_failure(request) -> None:
    attempt = register_failure(_key(request))
    AuditEvent.objects.create(actor=None, action="auth.login.failed", details={"identity_hash": attempt.key})


class RateLimitedLoginView(LoginView):
    template_name = "operations/login.html"

    def dispatch(self, request, *args, **kwargs):
        if request.method == "POST" and is_blocked(request):
            return HttpResponse("Demasiados intentos. Prueba más tarde.", status=429)
        return super().dispatch(request, *args, **kwargs)

    def form_invalid(self, form):
        record_failure(self.request)
        return super().form_invalid(form)

    def form_valid(self, form):
        LoginAttempt.objects.filter(pk=_key(self.request)).delete()
        from .totp import OTP_URL, clear_verification  # totp imports this module

        super().form_valid(form)
        AuditEvent.objects.create(actor=self.request.user, action="auth.login", details={})
        clear_verification(self.request)
        # Second factor: the password alone never opens the portal.
        target = self.get_redirect_url()
        return HttpResponseRedirect(OTP_URL + ("?" + urlencode({"next": target}) if target else ""))


class AuditedLogoutView(LogoutView):
    def post(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            AuditEvent.objects.create(actor=request.user, action="auth.logout", details={})
        return super().post(request, *args, **kwargs)
