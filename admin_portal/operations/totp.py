"""TOTP (RFC 6238) second factor for the admin portal.

SHA1, 6 digits, 30 s step; the current step and one step either side are accepted.
A code can be used once: the accepted step is stored and must always increase.
The session is marked verified with the user id and the id of the device that
was used, so re-enrolling (a new device row) invalidates every verified session.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import struct
import time
from urllib.parse import urlencode

import logging
from datetime import timedelta

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.contrib.auth import logout
from django.db import transaction
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from django.utils import timezone

from .models import AuditEvent, LoginAttempt, TOTPDevice
from .notifications import notify
from .security import client_ip_hash

logger = logging.getLogger(__name__)

OTP_URL = "/admin/login/otp/"
# Exact paths only. The brand logo is loaded by the login and OTP pages themselves.
EXEMPT_PATHS = frozenset({"/admin/login/", OTP_URL, "/admin/logout/", "/admin/brand/universo-destiny-ivory-gold.png"})
SESSION_USER = "portal_otp_user_id"
SESSION_DEVICE = "portal_otp_device_id"
SESSION_LOCKED = "portal_otp_locked"
WINDOW = timedelta(minutes=15)
MAX_FAILURES = 5
BASE_LOCK = timedelta(minutes=15)
MAX_LOCK = timedelta(hours=24)
STEP_SECONDS = 30
DIGITS = 6


class TOTPKeyError(Exception):
    """PORTAL_TOTP_ENCRYPTION_KEY is missing or invalid."""


def _fernet() -> Fernet:
    key = getattr(settings, "PORTAL_TOTP_ENCRYPTION_KEY", "")
    if not key:
        raise TOTPKeyError("PORTAL_TOTP_ENCRYPTION_KEY is not set")
    try:
        return Fernet(key.encode("ascii"))
    except (ValueError, UnicodeError) as exc:
        raise TOTPKeyError("PORTAL_TOTP_ENCRYPTION_KEY is not a valid Fernet key") from exc


def encrypt_secret(value: str) -> str:
    return _fernet().encrypt(value.encode("ascii")).decode("ascii")


def decrypt_secret(value: str) -> str:
    return _fernet().decrypt(value.encode("ascii")).decode("ascii")


def otp_key(user_pk) -> str:
    return hashlib.sha256(f"otp\0{user_pk}".encode("ascii")).hexdigest()


def totp_code(secret: str, step: int) -> str:
    key = base64.b32decode(secret.upper() + "=" * (-len(secret) % 8))
    digest = hmac.new(key, struct.pack(">Q", step), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    value = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
    return f"{value % 10 ** DIGITS:0{DIGITS}d}"


def normalize_token(token: str) -> str:
    """Authenticator apps often show "123 456": drop ASCII spaces, nothing else."""
    return token.replace(" ", "")


def is_well_formed(token: str) -> bool:
    return len(token) == DIGITS and token.isascii() and token.isdigit()


def verify_and_consume(device_id: int, token: str, now: float | None = None) -> bool:
    """Check `token` against the device and, if valid and unused, burn its step."""
    token = normalize_token(token)
    if not is_well_formed(token):
        return False
    current = int((time.time() if now is None else now) // STEP_SECONDS)
    with transaction.atomic():
        device = TOTPDevice.objects.select_for_update().filter(pk=device_id).first()
        if device is None:
            return False
        try:
            secret = decrypt_secret(device.secret_encrypted)
        except (InvalidToken, ValueError, TOTPKeyError):
            return False
        last = device.last_used_step
        accepted = None
        for step in (current - 1, current, current + 1):
            matches = hmac.compare_digest(totp_code(secret, step).encode("ascii"), token.encode("ascii"))
            if matches and (last is None or step > last):
                accepted = step
        if accepted is None:
            return False
        device.last_used_step = accepted
        device.save(update_fields=["last_used_step"])
        return True


def mark_verified(request, device: TOTPDevice) -> None:
    request.session.cycle_key()
    request.session[SESSION_USER] = request.user.pk
    request.session[SESSION_DEVICE] = device.pk


def clear_verification(request) -> None:
    request.session.pop(SESSION_LOCKED, None)
    request.session.pop(SESSION_USER, None)
    request.session.pop(SESSION_DEVICE, None)


def is_verified(request) -> bool:
    user = request.user
    if not user.is_authenticated:
        return False
    device_id = request.session.get(SESSION_DEVICE)
    if request.session.get(SESSION_USER) != user.pk or not isinstance(device_id, int):
        return False
    return TOTPDevice.objects.filter(pk=device_id, user_id=user.pk).exists()


class OTPRequiredMiddleware:
    """Every authenticated /admin/ request needs a verified second factor."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path_info
        if path.startswith("/admin/") and path not in EXEMPT_PATHS \
                and request.user.is_authenticated and not is_verified(request):
            return HttpResponseRedirect(OTP_URL + "?" + urlencode({"next": request.get_full_path()}))
        return self.get_response(request)


def lock_duration(level: int) -> timedelta:
    """15 min, 30, 60 ... capped at 24 h; `level` is the consecutive lock count (>= 1)."""
    return min(BASE_LOCK * 2 ** min(level - 1, 10), MAX_LOCK)


def attempt_code(user, device_id: int, token: str):
    """Throttle and verify in one transaction holding the row lock of the user's counter.

    Returns (outcome, lock) with outcome in "ok", "bad", "blocked", "locked";
    `lock` is the new lock duration for "locked". The blocked check comes first, so a
    locked user is refused even with a valid code, and parallel requests serialise
    on the counter row and cannot exceed the limit.
    """
    now = timezone.now()
    with transaction.atomic():
        attempt, _ = LoginAttempt.objects.select_for_update().get_or_create(
            pk=otp_key(user.pk), defaults={"first_at": now})
        if attempt.blocked_until and attempt.blocked_until > now:
            return "blocked", None
        if now - attempt.first_at >= WINDOW:
            attempt.first_at, attempt.failures = now, 0
        if verify_and_consume(device_id, token):
            attempt.delete()  # a valid code is the only thing that resets the escalation
            return "ok", None
        attempt.failures += 1
        lock = None
        if attempt.failures >= MAX_FAILURES:
            attempt.lock_level += 1
            lock = lock_duration(attempt.lock_level)
            attempt.blocked_until = now + lock
            attempt.failures, attempt.first_at = 0, now
        attempt.save()
        if lock:
            AuditEvent.objects.create(actor=user, action="auth.otp.locked", details={
                "seconds": int(lock.total_seconds()), "level": attempt.lock_level})
        return ("locked" if lock else "bad"), lock


def _alert_lock(user, lock: timedelta) -> None:
    try:
        stamp = int(timezone.now().timestamp())
        notify(f"otp.locked:{user.pk}:{stamp}",
               f"Portal: segundo factor bloqueado para {user.get_username()} durante {int(lock.total_seconds() // 60)} min "
               "tras 5 códigos incorrectos.", "failure")
    except Exception:  # best effort: an alert must never break the request
        logger.warning("OTP lock alert failed", exc_info=True)


@never_cache
@require_http_methods(["GET", "POST"])
def otp_page(request):
    if not request.user.is_authenticated:
        return HttpResponseRedirect(settings.LOGIN_URL)
    user = request.user
    ip_hash = client_ip_hash(request)
    device = TOTPDevice.objects.filter(user_id=user.pk).first()
    if device is None:
        AuditEvent.objects.create(actor=user, action="auth.otp.no_device", details={"ip_hash": ip_hash})
        return render(request, "operations/otp.html", {"no_device": True, "otp_step": True}, status=403)
    if request.session.get(SESSION_LOCKED):
        # This session hit the lock: while it lasts nothing is accepted; afterwards the
        # password step (and its per-IP throttle) must be redone from a fresh session.
        attempt = LoginAttempt.objects.filter(pk=otp_key(user.pk)).first()
        if attempt and attempt.blocked_until and attempt.blocked_until > timezone.now():
            return HttpResponse("Demasiados intentos. Prueba más tarde.", status=429)
        logout(request)
        return HttpResponseRedirect(settings.LOGIN_URL)
    next_url = request.POST.get("next") or request.GET.get("next") or ""
    if not url_has_allowed_host_and_scheme(next_url, {request.get_host()}, request.is_secure()):
        next_url = ""
    context = {"next": next_url, "otp_step": True}
    if request.method == "GET":
        return render(request, "operations/otp.html", context)
    outcome, lock = attempt_code(user, device.pk, request.POST.get("token", ""))
    if outcome == "blocked":
        return HttpResponse("Demasiados intentos. Prueba más tarde.", status=429)
    if outcome == "ok":
        mark_verified(request, device)
        AuditEvent.objects.create(actor=user, action="auth.otp.success", details={"ip_hash": ip_hash})
        return HttpResponseRedirect(next_url or settings.LOGIN_REDIRECT_URL)
    AuditEvent.objects.create(actor=user, action="auth.otp.failed", details={"ip_hash": ip_hash})
    if outcome == "locked":
        _alert_lock(user, lock)
        clear_verification(request)
        request.session[SESSION_LOCKED] = True
    context["error"] = True
    return render(request, "operations/otp.html", context)
