"""Private Bungie account linkage and token rotation."""

import base64
import json
from datetime import timedelta
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from cryptography.fernet import Fernet
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .bungie_diagnostic import BungieDiagnosticError, _choose_profile, _get_json
from .models import BungieAccount


def _fernet():
    return Fernet(settings.BUNGIE_OAUTH_ENCRYPTION_KEY.encode("ascii"))


def encrypt_secret(value: str) -> str:
    return _fernet().encrypt(value.encode("utf-8")).decode("ascii")


def decrypt_secret(value: str) -> str:
    return _fernet().decrypt(value.encode("ascii")).decode("utf-8")


def _refresh_token(refresh: str, client_secret: str) -> dict:
    credentials = base64.b64encode(f"{settings.BUNGIE_OAUTH_CLIENT_ID}:{client_secret}".encode()).decode("ascii")
    request = Request(
        "https://www.bungie.net/platform/app/oauth/token/",
        data=urlencode({"grant_type": "refresh_token", "refresh_token": refresh}).encode("ascii"),
        headers={"Authorization": "Basic " + credentials, "Content-Type": "application/x-www-form-urlencoded",
                 "User-Agent": "UniversoDestiny-Live/1"},
        method="POST",
    )
    with urlopen(request, timeout=8) as response:
        raw = response.read(65537)
    if len(raw) > 65536:
        raise BungieDiagnosticError("token_response_too_large")
    result = json.loads(raw)
    if not isinstance(result, dict):
        raise BungieDiagnosticError("token_response_invalid")
    return result


def _store_tokens(account: BungieAccount, token: dict, now) -> None:
    if not isinstance(token.get("access_token"), str) or not isinstance(token.get("refresh_token"), str):
        raise BungieDiagnosticError("token_pair_missing")
    try:
        access_seconds = int(token["expires_in"])
        refresh_seconds = int(token["refresh_expires_in"])
    except (KeyError, TypeError, ValueError) as exc:
        raise BungieDiagnosticError("token_expiry_missing") from exc
    if access_seconds <= 0 or refresh_seconds <= 0:
        raise BungieDiagnosticError("token_expiry_invalid")
    account.access_ciphertext = encrypt_secret(token["access_token"])
    account.refresh_ciphertext = encrypt_secret(token["refresh_token"])
    account.access_expires_at = now + timedelta(seconds=access_seconds)
    account.refresh_expires_at = now + timedelta(seconds=refresh_seconds)
    account.refreshed_at = now
    account.status = "connected"
    account.last_error = ""


def link_account(api_key: str, client_secret: str, token: dict) -> BungieAccount:
    memberships = _get_json("User/GetMembershipsForCurrentUser/", api_key, token["access_token"])
    status, selected = _choose_profile(memberships)
    if status != "selected" or selected is None:
        raise BungieDiagnosticError(status)
    membership_type, membership_id = selected.get("membershipType"), selected.get("membershipId")
    if not isinstance(membership_type, int) or not str(membership_id).isdigit():
        raise BungieDiagnosticError("invalid_profile")
    profile = _get_json(f"Destiny2/{membership_type}/Profile/{membership_id}/?components=100,200",
                        api_key, token["access_token"])
    characters = profile.get("characters", {}).get("data")
    if not isinstance(characters, dict):
        raise BungieDiagnosticError("characters_unavailable")
    classes = {str(row.get("classType")): str(character_id) for character_id, row in characters.items()
               if isinstance(row, dict) and row.get("classType") in (0, 1, 2) and str(character_id).isdigit()}
    if set(classes) != {"0", "1", "2"}:
        raise BungieDiagnosticError("three_classes_required")
    with transaction.atomic():
        account, _ = BungieAccount.objects.select_for_update().get_or_create(pk=1)
        account.display_name = str(selected.get("displayName") or "")[:120]
        account.membership_type = membership_type
        account.membership_id = str(membership_id)
        account.characters = classes
        account.scopes = str(token.get("scope") or "").split()
        account.client_secret_ciphertext = encrypt_secret(client_secret)
        _store_tokens(account, token, timezone.now())
        account.save()
    return account


def get_access_token(account: BungieAccount, now=None) -> str:
    now = now or timezone.now()
    failure = None
    result = None
    with transaction.atomic():
        account = BungieAccount.objects.select_for_update().get(pk=account.pk)
        if account.status != "connected" or not account.access_ciphertext:
            raise BungieDiagnosticError("account_not_connected")
        if account.access_expires_at and account.access_expires_at > now + timedelta(minutes=2):
            return decrypt_secret(account.access_ciphertext)
        if not account.refresh_expires_at or account.refresh_expires_at <= now:
            account.status = "requires_reconnect"
            account.last_error = "refresh_expired"
            account.save(update_fields=["status", "last_error"])
            failure = "refresh_expired"
        else:
            try:
                token = _refresh_token(decrypt_secret(account.refresh_ciphertext),
                                       decrypt_secret(account.client_secret_ciphertext))
                _store_tokens(account, token, now)
                account.save()
                result = token["access_token"]
            except HTTPError as exc:
                account.status = "requires_reconnect" if exc.code in (400, 401) else "connected"
                account.last_error = "refresh_rejected" if exc.code in (400, 401) else "refresh_failed"
                account.save(update_fields=["status", "last_error"])
                failure = account.last_error
            except Exception:
                account.last_error = "refresh_failed"
                account.save(update_fields=["last_error"])
                failure = "refresh_failed"
    if failure:
        raise BungieDiagnosticError(failure)
    return result
