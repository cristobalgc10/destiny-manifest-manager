# Security policy

## Reporting a vulnerability

Please report vulnerabilities privately through GitHub Security Advisories: open the **Security** tab of this repository and choose **Report a vulnerability**. Do not open a public issue or pull request for a security problem.

Include what you found, how to reproduce it and the impact you expect. Reports are handled on a best-effort basis by the maintainer.

## Scope notes

- The public API under `/api/public/` is read-only (`GET` only) and returns allow-listed fields. Authenticated Bungie originals, OAuth tokens and account identifiers are not part of it.
- The `/admin/` portal uses session authentication, CSRF protection and login rate limiting. It is meant to be reached only through a trusted network path.
- Secrets (`.env`, API keys, Fernet keys, database passwords) are never committed to this repository. If you find one in the history, please report it as described above.
