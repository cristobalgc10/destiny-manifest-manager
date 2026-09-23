"""Exercise a private portal over HTTP with a real CSRF cookie and session."""

import http.cookiejar
import os
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path


class CsrfParser(HTMLParser):
    token = None

    def handle_starttag(self, tag, attrs):
        if tag == "input":
            values = dict(attrs)
            if values.get("name") == "csrfmiddlewaretoken":
                self.token = values.get("value")


def main():
    base = os.environ["ADMIN_SMOKE_BASE_URL"].rstrip("/")
    username = os.environ["ADMIN_SMOKE_USERNAME"]
    password = os.getenv("ADMIN_SMOKE_PASSWORD") or Path(os.environ["ADMIN_SMOKE_PASSWORD_FILE"]).read_text(encoding="utf-8").strip()
    capture = os.getenv("ADMIN_SMOKE_CAPTURE", "2")
    query = os.getenv("ADMIN_SMOKE_QUERY", "Corazón")
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    login = opener.open(base + "/admin/login/", timeout=10).read().decode("utf-8")
    parser = CsrfParser()
    parser.feed(login)
    if not parser.token:
        raise RuntimeError("Login form has no CSRF token")
    payload = urllib.parse.urlencode({
        "username": username, "password": password, "csrfmiddlewaretoken": parser.token,
    }).encode("utf-8")
    dashboard = opener.open(base + "/admin/login/", data=payload, timeout=10).read().decode("utf-8")
    if "Publicada: captura" not in dashboard:
        raise RuntimeError("Authenticated dashboard did not show published capture")
    search = opener.open(
        base + "/admin/explore/?" + urllib.parse.urlencode({"capture": capture, "locale": "es", "q": query}),
        timeout=10,
    ).read().decode("utf-8")
    if query not in search or "Sin resultados." in search:
        raise RuntimeError("Historical name search did not return a result")
    if os.getenv("ADMIN_SMOKE_VERIFY") == "1":
        action_parser = CsrfParser()
        action_parser.feed(dashboard)
        action_payload = urllib.parse.urlencode({"csrfmiddlewaretoken": action_parser.token}).encode("utf-8")
        action = opener.open(base + "/admin/actions/verify/", data=action_payload, timeout=10)
        if action.status != 200:
            raise RuntimeError("Verify action did not return to the dashboard")
    print("HTTP login, CSRF, session, dashboard and search: OK")


if __name__ == "__main__":
    main()
