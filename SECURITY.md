# Security policy

## Reporting a vulnerability

Please report vulnerabilities privately through GitHub Security Advisories: open the **Security** tab of this repository and choose **Report a vulnerability**. Do not open a public issue or pull request for a security problem.

Include what you found, how to reproduce it and the impact you expect. Reports are handled on a best-effort basis by the maintainer.

## Scope notes

- The public API under `/api/public/` is read-only (`GET`/`HEAD`, CORS without credentials) and returns allow-listed fields. It reads through read-only database connections with a statement timeout. Authenticated Bungie originals, OAuth tokens and account identifiers are not part of it.
- The `/admin/` portal is reachable over HTTPS. It requires a password plus a TOTP code ([ADR-0019](docs/adr/0019-admin-totp.md)), and it uses session authentication, CSRF protection, login rate limiting, escalating lockouts on wrong codes, an audit trail and HSTS.
- The website sends a nonce-based Content Security Policy and standard hardening headers.
- Secrets (`.env`, API keys, Fernet keys, database passwords) are never committed to this repository. If you find one in the history, please report it as described above.
