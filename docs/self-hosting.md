# Self-hosting and operations

This guide covers a real install with Bungie data, upgrades, two-factor authentication for the admin portal, the manager CLI and direct SQL access. For a local development setup with offline data, see the [README quick start](../README.md#quick-start).

## Install with real Bungie data

Needs a key from a [Bungie application](https://www.bungie.net/en/Application). A full import of all languages needs a lot of disk; the manager pauses new publications when free space falls below `MIN_FREE_GB` (default 25 GiB, set after the first load of 13 languages).

1. `cp .env.example .env` and fill it in: `POSTGRES_PASSWORD`, `PORTAL_DB_PASSWORD` (different, at least 24 characters), `BUNGIE_API_KEY`, `DJANGO_SECRET_KEY`, `MANIFEST_DATA_DIR` (absolute path of an existing directory on the Docker host: PostgreSQL data, originals and temp files), and three different Fernet keys, `TELEGRAM_ENCRYPTION_KEY`, `BUNGIE_OAUTH_ENCRYPTION_KEY` and `PORTAL_TOTP_ENCRYPTION_KEY`:

   ```sh
   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```

   `.env` is git-ignored. Never commit it.

2. Prepare the database, once, before starting the portal (`manager` creates the Manifest tables; one-off commands use `docker compose run --rm`, never `exec`, so secrets stay out of kept containers):

   ```sh
   docker compose up -d db
   docker compose run --rm manager status
   docker compose run --rm --entrypoint python manager manage.py migrate
   docker compose run --rm --entrypoint python manager manage.py provision_portal_role
   docker compose run --rm --entrypoint python live-worker manage.py bootstrap_admin
   docker compose run --rm --entrypoint python live-worker manage.py enroll_totp admin
   ```

   `bootstrap_admin` writes the initial password to `$MANIFEST_DATA_DIR/admin-initial-password.txt` (mode 600, owned by root on Linux hosts). `enroll_totp` prints an `otpauth://` URI once; add it to an authenticator app (paste it, or render it as a QR code locally).

3. Start the stack (PostgreSQL, manifest worker, portal, live-worker) and watch the first import. After the first load, build the search and item indexes if the import did not (`backfill_definition_search`, `backfill_item_catalog`, same `run --rm` form):

   ```sh
   docker compose up -d --build
   docker compose logs -f manager
   docker compose run --rm manager status
   ```

The portal listens on `127.0.0.1:8097`; for the website, see [public_prototype/README.md](../public_prototype/README.md) (`HOME_API_URL=http://127.0.0.1:8097/api/public/home/`, then `npm ci && npm run dev`).

## Two-factor authentication (TOTP)

Every `/admin/` page except the login, the code step, logout and the brand logo requires a six-digit code from an authenticator app after the password (spaces in the code are ignored). A user without an enrolled device cannot enter the portal. TOTP secrets are stored encrypted with their own `PORTAL_TOTP_ENCRYPTION_KEY` (required by `portal` and `live-worker`; there is no fallback to another key, and without it enrollment fails and verification is refused).

Re-enrolling (`enroll_totp <username>`) replaces the old secret and signs out every verified session of that user. Five wrong codes in 15 minutes lock that user's code step and end the session (the password step must be repeated); each consecutive lock doubles (15 min, 30, 60, ... up to 24 h) and only a valid code resets the escalation. Locks are audited (`auth.otp.locked`) and, if Telegram failure alerts are enabled, notified. To clear a lock:

```sh
docker compose run --rm --entrypoint python live-worker manage.py clear_otp_lock <username>
```

## Upgrading an existing install

After pulling a new version, in this order:

1. Make sure `.env` has `PORTAL_TOTP_ENCRYPTION_KEY` (a dedicated Fernet key, see above). `portal` and `live-worker` refuse to start without it.
2. `PROCESSOR_REVISION=$(git rev-parse --short HEAD) docker compose build` (the revision is recorded with each new capture; plain `docker compose build` records only the package version), then apply the schema of the Manifest tables and of the portal: `docker compose run --rm manager status` and `docker compose run --rm --entrypoint python manager manage.py migrate`. Run both before starting the new portal: its pages are slow without the new indexes. Building an index stops new captures from being saved meanwhile, never the public pages.
3. Run `provision_portal_role` again (same form) so the portal role can read new tables, such as the TOTP device table.
4. Enroll the administrator before the next login: `... live-worker manage.py enroll_totp <username>`.
5. `docker compose up -d` to restart the services. If a release adds an index table, run its backfill (`backfill_definition_search`, `backfill_item_catalog`); both are resumable.

The Manifest worker checks Bungie hourly (minute 17 UTC initially; the schedule is stored in PostgreSQL and editable in the portal) and reads every entry in `mobileWorldContentPaths`. If the version, a path or the set of languages changes, it prepares a complete new capture. Each original is stored under `archives/<locale>/`. An incomplete or invalid language stops publication of all of them; failures are recorded in `import_run` and never alter the published catalog.

## Response times

The portal logs the time, method, route, status, size and duration of each answer, and nothing about the visitor: no address, browser or query string. Docker keeps up to 100 MB of that log. To summarize it by route, and to compare the first minute of each hour with the rest:

```sh
docker compose logs --no-log-prefix --since 24h portal | python scripts/latency_report.py
```

The durations do not include the wait for a free worker, so look also at the share of time that the workers are busy.

## After restoring a database backup

Restart the portal (`docker compose restart portal`). Each web process remembers the definitions it has read by revision id, and a restored database can use the same ids for other definitions.

## CLI commands

Run them with `docker compose run --rm manager <command>` (or `docker compose exec manager manifest-manager <command>` against a running stack).

| Command | Result |
| --- | --- |
| `status` | Current capture, its processor version and languages, recent attempts and disk usage |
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

If an original keeps the same SHA-256 and the language is still present, the manager reuses the counts and schemas of the current capture for that language, while keeping the original and `capture_source` independent. A ZIP with different bytes is inspected and loaded even if its definitions did not change. PostgreSQL compares by sets, inserts only new revisions and releases the physical space of `stage_row` with a transactional `TRUNCATE`. See [docs/performance](performance/) for the measurements (in Spanish).
