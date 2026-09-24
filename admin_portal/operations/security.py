"""Database-backed login throttling and authentication audit."""

from __future__ import annotations

import hashlib
from datetime import timedelta
from ipaddress import ip_address

from django.conf import settings
from django.contrib.auth.views import LoginView, LogoutView
from django.http import HttpResponse
from django.db import transaction
from django.utils import timezone

from .models import AuditEvent, LoginAttempt


WINDOW = timedelta(minutes=15)
MAX_FAILURES = 5


def _key(request) -> str:
    client_ip = request.META.get("REMOTE_ADDR", "")
    if getattr(settings, "PORTAL_TRUST_PROXY_CLIENT_IP", False):
        try:
            client_ip = str(ip_address(request.META.get("HTTP_X_REAL_IP", "")))
        except ValueError:
            pass
    identity = f"{client_ip}\0{request.POST.get('username', '').casefold()}"
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()


def is_blocked(request) -> bool:
    attempt = LoginAttempt.objects.filter(pk=_key(request)).first()
    return bool(attempt and attempt.blocked_until and attempt.blocked_until > timezone.now())


def record_failure(request) -> None:
    now = timezone.now()
    with transaction.atomic():
        attempt, _ = LoginAttempt.objects.select_for_update().get_or_create(
            pk=_key(request), defaults={"first_at": now},
        )
        if now - attempt.first_at >= WINDOW:
            attempt.first_at = now
            attempt.failures = 0
            attempt.blocked_until = None
        attempt.failures += 1
        if attempt.failures >= MAX_FAILURES:
            attempt.blocked_until = now + WINDOW
        attempt.save()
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
        response = super().form_valid(form)
        AuditEvent.objects.create(actor=self.request.user, action="auth.login", details={})
        return response


class AuditedLogoutView(LogoutView):
    def post(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            AuditEvent.objects.create(actor=request.user, action="auth.logout", details={})
        return super().post(request, *args, **kwargs)
