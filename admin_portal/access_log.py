"""Access log of the portal: how long each answer took and nothing about the visitor (ADR-0023)."""

from urllib.parse import quote

from gunicorn.glogging import Logger


class AccessLogger(Logger):
    def atoms(self, resp, req, environ, request_time):
        # Gunicorn decodes the path, so without this a %0A in it would write a false line.
        return super().atoms(resp, req, environ, request_time) | {"U": quote(environ["PATH_INFO"], encoding="latin-1")}
