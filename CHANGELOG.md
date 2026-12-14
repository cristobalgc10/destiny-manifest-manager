# Changelog

All notable changes are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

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
