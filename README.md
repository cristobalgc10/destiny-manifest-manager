# Universo Destiny: Destiny 2 Manifest archive and public database

> Documentación en inglés; el proyecto nace de la comunidad hispanohablante de Destiny.

Universo Destiny archives every version of the Destiny 2 Manifest in every language Bungie publishes, records the daily activity and vendor rotations after each reset, and serves them through a read-only public API and a public website: <https://db.universodestiny.com/>.

## Why it matters

Bungie only serves the *current* Manifest and the *current* vendor inventories. Once a version is replaced or a reset passes, the previous state is gone. This project keeps that history so that you can answer questions such as "what did this item look like three versions ago?" or "what did this vendor sell last week?".

## Features

- **Manifest archive.** Detects new Manifest versions, downloads the original `.content` file of every language, verifies SHA-256 and SQLite integrity, and keeps the originals on disk.
- **All languages, independent datasets.** Every capture contains complete datasets for all languages Bungie announces (13 in the first real capture), with no cross-language deduplication.
- **Revision history.** Definitions are stored as revisions with presence intervals per capture, plus change events (added, modified, removed, reappeared) and field-level diffs.
- **Atomic publication.** A capture and the "current" pointer are published in a single PostgreSQL transaction; a failed import never changes what is published.
- **Daily live capture.** A separate worker captures activity and vendor data after the daily reset (17:01 UTC) with per-source retries, keeping the raw responses.
- **Admin portal.** Django portal for status, schedule, job queue, captures, search, field-level comparison and Telegram alerts.
- **Public read-only API.** Allow-listed projections for home, search, activities, vendors (with history), items (with raw JSON, capture history and comparison) and a calendar. Authenticated originals, tokens and account identifiers are never exposed.
- **Public website.** SvelteKit site with search, calendar, item pages (including how an item changed between captures) and vendor pages with their observed offer history.

## Architecture

```mermaid
flowchart LR
  B[Bungie API] --> M[Manifest worker]
  B --> L[Daily live capture]
  A[Administrator] --> P[Django portal]
  V[Visitor] --> S[SvelteKit site]
  S -->|/api/public/| P
  M --> D[(PostgreSQL)]
  L --> D
  P --> D
  M --> F[(Original files by source and language)]
  L --> F
```

| Component | Location | Role |
| --- | --- | --- |
| Manifest manager (CLI and worker) | `manifest_manager/` | Bungie metadata, download, SHA-256 originals, ZIP/SQLite inspection, staging, set-based comparison, revisions, change events and atomic publication. Scheduled and manual jobs share a PostgreSQL lock. |
| Admin portal and public API | `admin_portal/` | Django 5.2 app (server-rendered, session auth, CSRF). Runs as a restricted PostgreSQL role that cannot move the published pointer or run DDL. HTTP requests never run imports; they enqueue jobs for the worker. |
| Live capture | `admin_portal/operations/live_*` and `manage.py capture_live` | Daily activity and vendor capture, raw originals kept private, public views derived with an allow-list. |
| Public website | `public_prototype/` | SvelteKit (adapter-node). Reads only the public API and never calls Bungie during a visit. |
| WordPress adapter | `integrations/wordpress/` | Optional plugin that shows observed home cards on a WordPress site through the public API. |
| Probes and smoke scripts | `scripts/` | Source probes and HTTP smoke checks. |

More detail lives in [docs/architecture.md](docs/architecture.md), [docs/domain.md](docs/domain.md) and the [architecture decision records](docs/adr/README.md). Note that most of `docs/` is currently written in Spanish.

## Quick start (local development)

Requirements: Docker with Docker Compose, and a key from a [Bungie application](https://www.bungie.net/en/Application). A full import of all languages needs a lot of disk; the manager pauses new publications when free space falls below `MIN_FREE_GB` (default 25 GiB, set after the first load of 13 languages).

1. Copy the template and fill it in:

   ```sh
   cp .env.example .env
   ```

   Set `POSTGRES_PASSWORD`, `PORTAL_DB_PASSWORD` (different from the PostgreSQL one), `BUNGIE_API_KEY`, `DJANGO_SECRET_KEY`, and `MANIFEST_DATA_DIR` (an absolute path of an existing directory on the Docker host; PostgreSQL data, originals and temp files live under it). `TELEGRAM_ENCRYPTION_KEY` and `BUNGIE_OAUTH_ENCRYPTION_KEY` must be two different Fernet keys:

   ```sh
   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```

   `.env` is git-ignored. Never commit it.

2. Start the stack (PostgreSQL, manifest worker, portal, live-worker):

   ```sh
   docker compose up -d --build
   docker compose logs -f manager
   docker compose run --rm manager status
   ```

3. The portal listens on `127.0.0.1:8097`. Create the single administrator account with the `bootstrap_admin` management command (the initial password is written to a private file, never to the log; `--password-file` chooses the path, default `/data/admin-initial-password.txt`), then open <http://localhost:8097/admin/>. The portal container mounts `/data` read-only, so run it from a service with a writable `/data`, for example `docker compose run --rm live-worker manage.py bootstrap_admin`.

   <!-- TODO(maintainer): verify this bootstrap invocation on a clean checkout (and whether `provision_portal_role` must run first; see admin_portal/operations/management/commands/). -->

   **Two-factor authentication (TOTP).** Every `/admin/` page except the login, the code step, logout and the brand logo requires a six-digit code from an authenticator app after the password (spaces in the code are ignored). A user without an enrolled device cannot enter the portal. TOTP secrets are stored encrypted with their own `PORTAL_TOTP_ENCRYPTION_KEY` (a third Fernet key, generated like the others, required by `portal` and `live-worker`; there is no fallback to another key, and without it enrollment fails and verification is refused).

   Enroll (or replace) a device from the server. The command prints an `otpauth://` URI once, which you add to the app (paste it, or render it as a QR code locally). Always use `docker compose run --rm`, never `exec` or a container that is kept: the URI would remain in that container's logs.

   ```sh
   docker compose run --rm live-worker manage.py enroll_totp <username>
   ```

   Re-enrolling replaces the old secret and signs out every verified session of that user. Five wrong codes in 15 minutes lock that user's code step and end the session (the password step must be repeated); each consecutive lock doubles (15 min, 30, 60, ... up to 24 h) and only a valid code resets the escalation. Locks are audited (`auth.otp.locked`) and, if Telegram failure alerts are enabled, notified. To clear a lock (for example after someone locked the real user out):

   ```sh
   docker compose run --rm live-worker manage.py clear_otp_lock <username>
   ```

   After upgrading, set `PORTAL_TOTP_ENCRYPTION_KEY` in `.env`, run `provision_portal_role` again so the portal role can read the new table, and enroll the administrator before the next login.

4. For the website, see [public_prototype/README.md](public_prototype/README.md). Set `HOME_API_URL` to `http://127.0.0.1:8097/api/public/home/` (the portal's local port) and run `npm ci && npm run dev` inside `public_prototype/`.

The Manifest worker checks Bungie hourly (minute 17 UTC initially; the schedule is stored in PostgreSQL and editable in the portal) and reads every entry in `mobileWorldContentPaths`. If the version, a path or the set of languages changes, it prepares a complete new capture. Each original is stored under `archives/<locale>/`. An incomplete or invalid language stops publication of all of them; failures are recorded in `import_run` and never alter the published catalog.

## CLI commands

Run them with `docker compose run --rm manager <command>` (or `docker compose exec manager manifest-manager <command>` against a running stack).

| Command | Result |
| --- | --- |
| `status` | Current capture and languages, recent attempts and disk usage |
| `progress` | Persisted phases of the latest attempt, including state during an import |
| `progress <run_id>` | Phases of a specific attempt by language, duration, rows, bytes and error |
| `capacity` | Free space, size of originals and of the database |
| `snapshots` | Published captures, languages and detection dates |
| `get fr DestinyInventoryItemDefinition 123 --capture 2` | Full JSON of an object in one language and one capture |
| `changes 2 --locale fr` | Additions, modifications, removals and reappearances |
| `diff 1 2 fr DestinyInventoryItemDefinition 123` | Differences by field path |
| `verify` | Checks the SHA-256 of every registered original |
| `poll` | Forces a check against Bungie |
| `inspect /data/archives/file.content` | Tables, counts and columns of the SQLite file |
| `import-local --version test --file es=/data/es.content --file en=/data/en.content --file fr=/data/fr.content` | Imports all the given files |

`inspect` also works without PostgreSQL: `python -m manifest_manager inspect <file>`.

`progress` returns the latest attempt and its phases in order. Each phase reports `locale` (null for global publication), `status`, start, end, duration, rows, bytes and error. A long phase shows `running`; after a restart, recovery marks it `interrupted`. These data are diagnostic: only `import_run.status=published` plus the current pointer confirm publication.

Keys are stored as text. For negative SQLite integer `id`s the equivalent `uint32` is exposed, as [Bungie documents](https://github.com/Bungie-net/api/wiki/Obtaining-Destiny-Definitions-%22The-Manifest%22).

### Querying with SQL

The current capture is in `catalog_pointer`. For a specific capture, a presence is valid if `from_capture <= id` and `until_capture` is null or greater than `id`. Example:

```sql
SELECT r.body, r.columns
FROM presence p JOIN revision r ON r.id = p.revision_id
WHERE p.locale = 'es' AND p.type = 'DestinyInventoryItemDefinition'
  AND p.key = '123' AND p.from_capture <= 2
  AND (p.until_capture IS NULL OR p.until_capture > 2);
```

Rows in `change_event` hold the change type and the previous and new revisions. `capture_source` keeps the paths, hashes, counts and schemas of the originals.

### Re-import behaviour

If an original keeps the same SHA-256 and the language is still present, the manager reuses the counts and schemas of the current capture for that language, while keeping the original and `capture_source` independent. A ZIP with different bytes is inspected and loaded even if its definitions did not change. PostgreSQL compares by sets, inserts only new revisions and releases the physical space of `stage_row` with a transactional `TRUNCATE`. See [docs/performance](docs/performance/) for the measurements (in Spanish).

## Public API

Read-only, anonymous, `GET` only, served by the Django portal under `/api/public/`. `lang` accepts `es` (default) or `en`; responses are cached for 60 seconds. Invalid input returns `400`.

| Endpoint | Description |
| --- | --- |
| `/api/public/home/` | Home projection (observed activities and vendors) |
| `/api/public/search/?q=&kind=` | Search definitions; `kind` is empty, `item`, `activity` or `vendor` |
| `/api/public/activities/?page=` | Activity directory |
| `/api/public/activities/<hash>/?day=YYYY-MM-DD` | Activity detail |
| `/api/public/vendors/?page=` | Vendor directory |
| `/api/public/vendors/<hash>/?day=YYYY-MM-DD` | Vendor detail with current inventory |
| `/api/public/vendors/<hash>/history/?page=` | Vendor observed-offer history by day |
| `/api/public/items/<hash>/` | Adaptive item projection |
| `/api/public/items/<hash>/raw/?capture=&download=1` | Raw Manifest JSON of the item for a capture |
| `/api/public/items/<hash>/history/?page=` | Item history across Manifest captures |
| `/api/public/items/<hash>/compare/?old=&new=&technical=0` | Compare an item between two captures |
| `/api/public/calendar/?month=YYYY-MM` | Resets, declared future dates and observed past activities |

The `/admin/` routes are the authenticated administration portal and are not part of the public API. Contracts and the allowed-field lists are recorded in [ADR-0014](docs/adr/0014-public-home-read-contract.md), [ADR-0015](docs/adr/0015-public-discovery-contract.md), [ADR-0016](docs/adr/0016-public-vendor-history.md) and [ADR-0018](docs/adr/0018-public-item-detail.md).

## Public API and open data

- **OpenAPI 3.1:** `GET /api/public/openapi.json` describes every public endpoint (parameters, limits, status codes). A test fails if a route and the document drift apart. The site renders it at `/developers`.
- **CORS:** any origin may `GET`/`HEAD` under `/api/public/` (no credentials).
- **Open data:** the live worker runs `python manage.py export_open_data` once a day after the daily capture succeeds (failures are logged and never stop the capture; retried hourly). It writes to `DATA_DIR/exports/`: `vendor-history-YYYY-MM.json.gz` (observed vendor sales per reset day; the current and previous month are regenerated, older ones only if missing), `manifest-changes-<capture_id>.json.gz` (item changes of each real Manifest update) and `index.json` (name, size, SHA-256, schema version). Names are in English. Files are served by the portal, which mounts `/data` read-only, at `/api/public/exports/` (index) and `/api/public/exports/<name>`.
- **Atom feeds:** `/feeds/changes.xml`, `/feeds/xur.xml` and `/feeds/vendors/<hash>.xml` (last 30 entries, `?lang=en` for English).
- **Etiquette and license:** cache responses, avoid bursts, send a descriptive `User-Agent`. Destiny content is (c) Bungie, Inc.; derived data is offered as-is.

## Running the tests

Manager and portal (needs Docker; starts a throwaway PostgreSQL):

```sh
docker compose -f compose.test.yaml run --rm test
docker compose -f compose.test.yaml run --rm test python manage.py test admin_portal.operations
docker compose -f compose.test.yaml down -v
```

Without PostgreSQL, `python -m unittest discover -s tests -v` runs the network-free tests and skips the PostgreSQL ones. PostgreSQL tests need `TEST_DATABASE_URL` and **truncate the manager tables** of that database: never point it at a database whose data you want to keep.

Website (`public_prototype/`, Node.js):

```sh
npm ci
npm test
npm run check
npm run build
```

GitHub Actions runs both on every push to `main` and on pull requests ([.github/workflows/ci.yml](.github/workflows/ci.yml)).

## Project status and roadmap

The project is live at <https://db.universodestiny.com/>. Version 1.0.0 is described in the [changelog](CHANGELOG.md). Known open items are tracked in [docs/open-questions.md](docs/open-questions.md).

<!-- TODO(maintainer): write the public roadmap / planned features here. -->

## Contributing, security, license

- [CONTRIBUTING.md](CONTRIBUTING.md)
- [SECURITY.md](SECURITY.md)
- [LICENSE](LICENSE) (MIT)
- Coding agents: see [AGENTS.md](AGENTS.md).
