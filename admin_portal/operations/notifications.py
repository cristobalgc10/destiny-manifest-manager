"""Best-effort Telegram delivery, independent of Manifest publication."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from datetime import date, timedelta

from cryptography.fernet import Fernet
from django.db import transaction
from django.utils import timezone

from .models import LiveObservation, NotificationDelivery, TelegramSettings


TOKEN_PATTERN = re.compile(r"[0-9]+:[A-Za-z0-9_-]+\Z")
CHAT_PATTERN = re.compile(r"(?:-?[0-9]+|@[A-Za-z0-9_]+)\Z")
SWITCHES = {"failure": "alert_failure", "interruption": "alert_interruption",
            "low_space": "alert_low_space", "success": "alert_success"}


def _fernet() -> Fernet:
    return Fernet(os.environ["TELEGRAM_ENCRYPTION_KEY"].encode("ascii"))


def save_telegram_settings(token: str, chat_id: str, **switches) -> TelegramSettings:
    token = token.strip()
    chat_id = chat_id.strip()
    if token and not TOKEN_PATTERN.fullmatch(token):
        raise ValueError("Formato de token no válido")
    if not CHAT_PATTERN.fullmatch(chat_id):
        raise ValueError("Destino de Telegram no válido")
    if set(switches) - set(SWITCHES.values()) - {"enabled"}:
        raise ValueError("Opción de aviso desconocida")
    with transaction.atomic():
        config, _ = TelegramSettings.objects.select_for_update().get_or_create(pk=1)
        if token:
            config.token_ciphertext = _fernet().encrypt(token.encode("utf-8")).decode("ascii")
        elif not config.token_ciphertext:
            raise ValueError("Falta token del bot")
        config.chat_id = chat_id
        config.enabled = switches.get("enabled", True)
        for setting in SWITCHES.values():
            if setting in switches:
                setattr(config, setting, bool(switches[setting]))
        config.save()
    return config


def _send(config: TelegramSettings, message: str) -> bool:
    token = _fernet().decrypt(config.token_ciphertext.encode("ascii")).decode("utf-8")
    request = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=json.dumps({"chat_id": config.chat_id, "text": message[:4096]}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=5) as response:
        return bool(json.load(response).get("ok"))


def send_test_message() -> bool:
    config = TelegramSettings.objects.get(pk=1)
    if not config.chat_id or not config.token_ciphertext:
        return False
    try:
        return _send(config, "Universo Destiny: mensaje de prueba del portal.")
    except Exception:
        return False


def _cancel_obsolete_live_alert(event: NotificationDelivery) -> bool:
    parts = event.event_key.split(":")
    if len(parts) != 4 or parts[0] != "live.pending":
        return False
    try:
        day = date.fromisoformat(parts[1])
    except ValueError:
        return False
    if not LiveObservation.objects.filter(
        cycle__reset_day=day, source=parts[2], scope_key=parts[3], status="published", last_error="",
    ).exists():
        return False
    event.status = "cancelled"
    event.next_attempt_at = None
    event.save(update_fields=["status", "next_attempt_at"])
    return True


def notify(event_key: str, message: str, kind: str) -> bool:
    if kind not in SWITCHES or len(event_key) > 200:
        raise ValueError("Aviso desconocido")
    config = TelegramSettings.objects.filter(pk=1).first()
    if not config or not config.enabled or not getattr(config, SWITCHES[kind]) or not config.token_ciphertext or not config.chat_id:
        return False
    with transaction.atomic():
        event, _ = NotificationDelivery.objects.select_for_update().get_or_create(
            pk=event_key, defaults={"message": message[:4096], "kind": kind},
        )
        if event.status in ("sent", "cancelled") or event.attempts >= 3:
            return False
        if _cancel_obsolete_live_alert(event):
            return False
        if event.kind not in SWITCHES or not getattr(config, SWITCHES[event.kind]):
            return False
        if event.next_attempt_at and event.next_attempt_at > timezone.now():
            return False
        event.attempts += 1
        try:
            sent = _send(config, event.message)
        except Exception as exc:
            # Exception text from urllib can contain the token-bearing URL.
            event.last_error = type(exc).__name__
            sent = False
        if sent:
            event.status = "sent"
            event.sent_at = timezone.now()
            event.next_attempt_at = None
            event.last_error = ""
        else:
            event.status = "failed"
            event.last_error = event.last_error or "Telegram rechazó el mensaje"
            event.next_attempt_at = timezone.now() + timedelta(minutes=(5, 15, 60)[event.attempts - 1])
        event.save()
        return sent


def retry_due_notifications() -> None:
    due = NotificationDelivery.objects.filter(
        status="failed", next_attempt_at__lte=timezone.now(), attempts__lt=3,
    ).order_by("next_attempt_at")[:20]
    for event in due:
        notify(event.event_key, event.message, event.kind)
