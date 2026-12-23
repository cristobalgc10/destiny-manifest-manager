"""Tell the website that Destiny data changed. It carries no data and never affects the caller."""

from __future__ import annotations

import logging
import os
import urllib.request
from urllib.error import HTTPError

logger = logging.getLogger(__name__)


def notify_web() -> None:
    url, key = os.getenv("WEB_NOTICE_URL", ""), os.getenv("WEB_NOTICE_KEY", "")
    if not url or not key:
        return
    try:
        request = urllib.request.Request(url, data=b"", method="POST", headers={
            "X-UD-Clave": key, "Content-Type": "application/json",
            "User-Agent": "universodestiny-manifest-manager/0.1",
        })
        with urllib.request.urlopen(request, timeout=5):
            pass
    except Exception as exc:
        # Only the type and status: the message could include the request.
        logger.warning("website notice failed: %s %s", type(exc).__name__, exc.code if isinstance(exc, HTTPError) else "")
