# Changelog

All notable changes are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- The portal logs the duration of each answer, with nothing about the visitor, and `scripts/latency_report.py` summarizes it by route. See ADR-0023.
- The website is notified when a Manifest is published and when the daily activities are read (`WEB_NOTICE_URL`, `WEB_NOTICE_KEY`).
- `updating` in each agenda block: it waits for the daily capture or for a newer Manifest.
- Each import run and capture records the `processor_version` that produced it: the package version, plus `+<revision>` when the image is built with `PROCESSOR_REVISION`. Shown by `status` and `snapshots`; captures from before the upgrade stay unknown (`null`). See ADR-0021.

### Changed

- Public pages need at most 15 database statements however many offers, options or days they show, and most answer several times faster. Offers are read from the stored inventories instead of a copy per vendor and day, Manifest definitions are read in batches and remembered by each web process, and three small indexes find who sells or rewards an item. When upgrading, run `docker compose run --rm manager status` and `migrate` before starting the new portal. See ADR-0023.
- Offers follow the order of the shop and activities the order of the capture. The order was undefined before.
- From 16:55 UTC the worker asks Bungie for a new Manifest every minute until the day is complete, and pending live sources are retried every minute.
- A new Manifest captures the current day again.
- The daily open data export no longer rewrites the previous month once it is closed and its content can no longer change, and it only recomputes the days of a month that can have changed (#20).
- The open data export has its own statement timeout (60 s) instead of the 3 s limit of public API requests (#20).

## [1.1.0] - 2026-12-14

### Added

- Weapon and armor catalog at `/items` (`/api/public/items/`) with filters by type, rarity, damage and slot, sorting, and a server-side render test suite.
- Vendor availability notices and an item "Evolution" tab that compares an item between Manifest captures.
- Manifest update pages at `/changes` and `/changes/<id>` (`/api/public/changes/`), listing the items each real update added, modified, removed or brought back. The archive baseline and same-version re-imports are labelled and not shown as updates.
- SEO: per-page titles, descriptions, canonical URLs and Open Graph tags, favicons, `/robots.txt`, `/sitemap.xml` with section sitemaps (`/api/public/sitemap/<section>/`).
- One-command local setup: `scripts/dev-setup.sh` creates `.env` with throwaway secrets, migrates, provisions the portal role, creates the admin with 2FA and loads offline dev data (`load_dev_fixtures`), so no Bungie key is needed. CI runs it on a clean checkout.

- OpenAPI 3.1 document for the whole public API at `GET /api/public/openapi.json`, with a test that keeps it in sync with the URL routes.
- CORS for `/api/public/`: `Access-Control-Allow-Origin: *`, GET/HEAD/OPTIONS only, no credentials; preflight answers 204.
- Open data: `export_open_data` management command (run once a day by the live worker after the daily capture) writes gzip JSON files with monthly vendor history and the changes of each Manifest update to `DATA_DIR/exports/`, plus `index.json` with sizes and SHA-256. Served at `/api/public/exports/` and `/api/public/exports/<name>`.
- Developers page at `/developers` (rendered from the OpenAPI document) and Atom feeds: `/feeds/changes.xml`, `/feeds/xur.xml` and `/feeds/vendors/<hash>.xml`, advertised with `<link rel="alternate">` on the changes and vendor pages.
- Mandatory TOTP two-factor authentication (RFC 6238) for the admin portal: new `enroll_totp` management command, `/admin/login/otp/` step, encrypted device secret, one-time codes, dedicated `PORTAL_TOTP_ENCRYPTION_KEY`, escalating locks after five wrong codes (with `clear_otp_lock` recovery and Telegram alert) and audit events (`auth.otp.success`, `auth.otp.failed`, `auth.otp.enrolled`).

### Changed

- Public API hardening: read-only database connections with a statement timeout (`PUBLIC_STATEMENT_TIMEOUT_MS`, `503` on timeout), `400` for control characters in parameters, and new indexes that make item history and change queries several times faster.
- Website security headers: Content Security Policy with nonces, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy` and frame denial; HSTS for the portal defaults to one year.
- The live worker retries database errors with backoff instead of stopping the cycle.
- Users without an enrolled authenticator can no longer use the portal. Set `PORTAL_TOTP_ENCRYPTION_KEY` and run `provision_portal_role` again after upgrading.

## [1.0.0] - 2026-12-14

First public release. The project has been running since September 2026 (see the git history).

### Added

- Manifest manager CLI and worker: detects new Bungie Manifest versions, downloads and stores the original file of every announced language with SHA-256 verification, and publishes complete captures atomically.
- Independent datasets per language, revision and presence intervals, change events (added, modified, removed, reappeared) and field-level diffs.
- Persisted import progress by phase and language, capacity checks, and a free-space guard that pauses new publications.
- Django admin portal: status, editable schedule, persisted job queue, captures, historical name search, comparison, run history and Telegram alerts with an encrypted token, with login rate limiting and an audit trail.
- Daily live capture of activities and vendors after reset, with raw responses kept private and public views derived with an allow-list; optional linked Bungie account via OAuth.
- Read-only public API: home, search, activities, vendors (including observed-offer history), items (adaptive detail, raw Manifest JSON, capture history and comparison) and calendar.
- SvelteKit public website at <https://db.universodestiny.com/> (Spanish and English) with search, calendar, item pages with perk and socket configurator and vendor pages.
- Optional WordPress plugin that renders live home cards from the public API.
- Docker Compose stack for PostgreSQL 17, manager, portal and live worker; Compose test stack and GitHub Actions CI.
