from __future__ import annotations

import os
from importlib.metadata import PackageNotFoundError, version

PACKAGE = "destiny-manifest-manager"


def processor_version() -> str:
    """Identify the code that processes a capture (ADR-0021).

    The installed package version, plus the build revision from
    ``PROCESSOR_REVISION`` when the image was built with one.
    """
    try:
        base = version(PACKAGE)
    except PackageNotFoundError:
        base = "unknown"
    revision = os.getenv("PROCESSOR_REVISION", "").strip()[:64]
    return f"{base}+{revision}" if revision else base
