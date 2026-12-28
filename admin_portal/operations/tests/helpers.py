def reset_manifest_store(store):
    """Clear only the exclusive Django test database's unmanaged Manifest tables."""
    store.connection.execute(
        """TRUNCATE stage_row, change_event, presence, revision, capture_source,
                  catalog_pointer, capture, import_phase, import_run RESTART IDENTITY CASCADE"""
    )
    store.connection.commit()


def inventory(sales):
    """Store the offers of a vendor the way the daily capture does."""
    import uuid

    from admin_portal.operations.models import LiveInventoryVersion

    return LiveInventoryVersion.objects.create(digest=uuid.uuid4().hex, processor_version=1,
                                               entries=[sale._asdict() for sale in sales])


def login_verified(client, user):
    """Log in like the real flow: password step done and the TOTP step verified.

    Creates a TOTP device for the user when missing and stores the same session keys
    that `otp_page` stores after a valid code.
    """
    import base64
    import secrets

    from admin_portal.operations.models import TOTPDevice
    from admin_portal.operations.totp import SESSION_DEVICE, SESSION_USER, encrypt_secret

    device = TOTPDevice.objects.filter(user=user).first()
    if device is None:
        secret = base64.b32encode(secrets.token_bytes(20)).decode("ascii")
        device = TOTPDevice.objects.create(user=user, secret_encrypted=encrypt_secret(secret))
    client.force_login(user)
    session = client.session
    session[SESSION_USER] = user.pk
    session[SESSION_DEVICE] = device.pk
    session.save()
    return device
