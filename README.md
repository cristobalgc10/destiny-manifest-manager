<p align="center">
  <a href="https://db.universodestiny.com/"><img src="docs/images/banner.png" alt="Universo Destiny" width="560"></a>
</p>

<h3 align="center">An open archive of Destiny 2 game data: every Manifest version, every vendor reset, one public API.</h3>

<p align="center">
  <a href="https://github.com/cristobalgc10/destiny-manifest-manager/actions/workflows/ci.yml"><img src="https://github.com/cristobalgc10/destiny-manifest-manager/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
  <a href="https://github.com/cristobalgc10/destiny-manifest-manager/releases"><img src="https://img.shields.io/github/v/release/cristobalgc10/destiny-manifest-manager" alt="Release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/cristobalgc10/destiny-manifest-manager" alt="MIT license"></a>
  <a href="https://db.universodestiny.com/developers"><img src="https://img.shields.io/badge/OpenAPI-3.1-6BA539" alt="OpenAPI 3.1"></a>
  <a href="https://db.universodestiny.com/"><img src="https://img.shields.io/website?url=https%3A%2F%2Fdb.universodestiny.com%2F&label=db.universodestiny.com" alt="Live site"></a>
</p>

<p align="center">
  <a href="https://db.universodestiny.com/"><b>Live site</b></a> ·
  <a href="https://db.universodestiny.com/developers"><b>API docs</b></a> ·
  <a href="#quick-start"><b>Run it locally</b></a> ·
  <a href="docs/self-hosting.md"><b>Self-host</b></a> ·
  <a href="CONTRIBUTING.md"><b>Contribute</b></a>
</p>

<p align="center">
  <a href="https://db.universodestiny.com/"><img src="docs/images/home.jpg" alt="Home page of db.universodestiny.com showing this week's milestones, the current activity and Xûr's observed offers" width="860"></a>
</p>

Bungie's API serves only the **current** Destiny 2 Manifest and the **current** vendor inventories. When a new version ships or the daily reset passes, the previous state is gone.

Universo Destiny keeps that history. It archives every Manifest version in all 13 languages Bungie publishes and records what every vendor sold and which activities were featured after each reset. It also serves all of this through a documented, read-only public API, a website, Atom feeds and downloadable open data. It is self-hostable, MIT-licensed and Spanish-first, with English throughout.

> *"What did this weapon look like three versions ago?"* · *"What did Xûr sell last month?"* · *"Which items changed in the last update?"*
> These are the questions this project answers.

## Highlights

<table>
  <tr>
    <td width="50%" valign="top">
      <a href="https://db.universodestiny.com/items"><img src="docs/images/items.jpg" alt="Weapon and armor catalog with filters"></a>
      <h4>📚 The whole arsenal</h4>
      Every weapon and armor piece, with filters by type, rarity, damage and slot, in Spanish or English.
    </td>
    <td width="50%" valign="top">
      <a href="https://db.universodestiny.com/items/3260753130"><img src="docs/images/item.jpg" alt="Item page with stats, perks, lore and version history"></a>
      <h4>🔍 Item pages with history</h4>
      Stats, perks and sockets, lore and how to obtain each item. A field-by-field comparison shows how it changed between Manifest versions.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="https://db.universodestiny.com/vendors/2190858386"><img src="docs/images/vendor.jpg" alt="Xûr vendor page with observed inventory and history"></a>
      <h4>🛒 Vendor history, day by day</h4>
      Each vendor's observed inventory after every daily reset, kept as a browsable history (Xûr included).
    </td>
    <td width="50%" valign="top">
      <h4>🗄️ A complete Manifest archive</h4>
      <ul>
        <li>Every version, every language, as independent datasets</li>
        <li>Original <code>.content</code> files verified with SHA-256</li>
        <li>Revisions, change events and field-level diffs</li>
        <li>Atomic publication: a failed import never changes what is live</li>
      </ul>
      <h4>🔌 Built to be reused</h4>
      <ul>
        <li>Public read-only API with an <a href="https://db.universodestiny.com/api/public/openapi.json">OpenAPI 3.1</a> document and CORS</li>
        <li><a href="https://db.universodestiny.com/api/public/exports/">Open data</a>: monthly vendor history and per-update changes as gzip JSON</li>
        <li>Atom feeds for updates, Xûr and any vendor</li>
        <li>Optional WordPress plugin for live home cards</li>
      </ul>
    </td>
  </tr>
</table>

## Use the data

No key and no sign-up are needed. Everything is `GET`, cached and CORS-enabled.

```sh
# What is featured right now
curl "https://db.universodestiny.com/api/public/home/?lang=en"

# Search the archive
curl "https://db.universodestiny.com/api/public/search/?q=gjallarhorn&kind=item&lang=en"

# What Xûr sold on previous resets
curl "https://db.universodestiny.com/api/public/vendors/2190858386/history/?lang=en"

# The open data index (file names, sizes, SHA-256)
curl "https://db.universodestiny.com/api/public/exports/"
```

<details>
<summary><b>All public endpoints</b></summary>

`lang` accepts `es` (default) or `en`. Invalid input returns `400`; a query that runs too long returns `503`. The [OpenAPI document](https://db.universodestiny.com/api/public/openapi.json) lists every parameter and limit, and a test keeps it in sync with the routes.

| Endpoint | Description |
| --- | --- |
| `/api/public/home/` | Featured activities and vendors of the current cycle |
| `/api/public/search/?q=&kind=` | Search definitions; `kind` is empty, `item`, `activity` or `vendor` |
| `/api/public/items/` | Weapon and armor catalog with filters and sorting |
| `/api/public/items/<hash>/` | Item detail |
| `/api/public/items/<hash>/raw/?capture=` | Raw Manifest JSON of the item in a capture |
| `/api/public/items/<hash>/history/` | Item history across Manifest captures |
| `/api/public/items/<hash>/compare/?old=&new=` | Field-level comparison between two captures |
| `/api/public/activities/`, `/api/public/activities/<hash>/` | Activity directory and detail |
| `/api/public/vendors/`, `/api/public/vendors/<hash>/` | Vendor directory and detail with current inventory |
| `/api/public/vendors/<hash>/history/` | Vendor offers observed per reset day |
| `/api/public/agenda/` | Raids, dungeons, rotations and events observed since the last daily reset |
| `/api/public/calendar/?month=YYYY-MM` | Resets, declared future dates and past observed activities |
| `/api/public/changes/`, `/api/public/changes/<id>/` | Manifest updates and the items each one changed |
| `/api/public/sitemap/<section>/` | Sitemap data for the website |
| `/api/public/openapi.json` | OpenAPI 3.1 document |
| `/api/public/exports/`, `/api/public/exports/<name>` | Open data index and files |

**Feeds:** `/feeds/changes.xml`, `/feeds/xur.xml` and `/feeds/vendors/<hash>.xml` on the website (`?lang=en` for English).

**Open data:** `vendor-history-YYYY-MM.json.gz` holds the observed vendor sales for each reset day of a month, and `manifest-changes-<id>.json.gz` holds the item changes of one Manifest update. The files are updated once a day after the daily capture. The current month is rewritten every day, and the previous month only while its content can still change (its last reset day is not over and exported, or a listed vendor refresh has since passed). Days that cannot have changed are copied from the existing file. `index.json` lists every file with its size and SHA-256.

**Please:** cache responses, avoid bursts and send a descriptive `User-Agent`.

</details>

## How it works

```mermaid
flowchart LR
  B[Bungie API] --> M[Manifest worker]
  B --> L[Daily live capture]
  M --> D[(PostgreSQL)]
  L --> D
  M --> F[(Original files)]
  L --> F
  D --> P[Django portal + public API]
  P --> S[SvelteKit website]
  P --> X[Open data + feeds]
  A[Administrator, 2FA] --> P
  V[Visitors and apps] --> S
  V --> P
```

| Component | Path | What it does |
| --- | --- | --- |
| Manifest manager | `manifest_manager/` | Detects new versions and downloads and verifies every language. Stores revisions and change events, then publishes the new capture atomically. Hourly worker plus CLI. |
| Daily live capture | `admin_portal/operations/live_*` | Captures activities and vendors after the 17:00 UTC reset, with retries for each source. Raw responses stay private, and public views come from an allow-list of fields. |
| Admin portal and public API | `admin_portal/` | Django 5.2. Admin access needs a password plus TOTP. The portal connects with a restricted database role that cannot publish or run DDL. HTTP requests never run imports. |
| Website | `public_prototype/` | SvelteKit. Reads only the public API and never calls Bungie during a visit. |
| WordPress plugin | `integrations/wordpress/` | Optional live home cards for a WordPress site. |

**Stack:** Python 3.11, Django 5.2, PostgreSQL 17, psycopg, SvelteKit, and Docker Compose with GitHub Actions CI.

Design decisions are recorded as [ADRs](docs/adr/README.md). See also the [architecture](docs/architecture.md) and [domain](docs/domain.md) docs (in Spanish, translation tracked in [#3](https://github.com/cristobalgc10/destiny-manifest-manager/issues/3)).

## Quick start

You don't need a Bungie API key. The dev setup loads a small synthetic Manifest and a recorded live sample, so every page works offline.

You need **Docker** with Compose v2.24 or newer and a POSIX shell: Linux, macOS, WSL or Git Bash. From PowerShell, run `& "C:\Program Files\Git\bin\bash.exe" scripts/dev-setup.sh`.

```sh
git clone https://github.com/cristobalgc10/destiny-manifest-manager.git
cd destiny-manifest-manager
scripts/dev-setup.sh
```

| What | Where |
| --- | --- |
| Website | <http://127.0.0.1:3000/> |
| Public API | <http://127.0.0.1:8097/api/public/home/> |
| Admin portal | <http://127.0.0.1:8097/admin/login/>: run `scripts/dev-setup.sh login` for the password and a current 2FA code |

<details>
<summary>What the setup script does, and its options</summary>

It is safe to run again. In order, it:

1. creates `.env` from `.env.example` with generated throwaway secrets, if there is none (it never overwrites an existing `.env`);
2. starts PostgreSQL, creates the Manifest tables and runs Django `migrate`;
3. runs `provision_portal_role` to create the restricted role the portal connects as;
4. runs `bootstrap_admin` (user `admin`; the password goes to `data/dev/admin-initial-password.txt`, never to a log);
5. runs `load_dev_fixtures` and loads an offline Manifest in `es` and `en` plus recorded milestones and vendors, re-dated to today's reset, then the search and catalog backfills;
6. enrolls two-factor authentication for `admin` and stores the `otpauth://` URI in `data/dev/dev-admin-totp-uri.txt`;
7. starts the portal and the site and prints the URLs.

| Command | Effect |
| --- | --- |
| `scripts/dev-setup.sh login` | Print the admin password and a current 2FA code |
| `scripts/dev-setup.sh down` | Stop, keep data |
| `scripts/dev-setup.sh reset` | Wipe the database and `data/dev`, keep `.env` |
| `--no-site` | Portal and API only (faster; used by CI) |
| `--no-fixtures` | Empty database |
| `--with-workers` | Also start the Bungie workers (needs a real `BUNGIE_API_KEY`) |

The script refuses to load dev data into a database that already holds a real capture. The [compose.dev.yaml](compose.dev.yaml) overlay lowers `MIN_FREE_GB`, keeps PostgreSQL in a named volume and puts the Bungie workers and the site behind profiles. In production, use `compose.yaml` alone.

</details>

For a real install with Bungie data, upgrades, 2FA management, the manager CLI and SQL queries, see **[docs/self-hosting.md](docs/self-hosting.md)**.

## Tests

The backend tests need Docker, and each run starts a throwaway PostgreSQL:

```sh
docker compose -f compose.test.yaml run --rm test
docker compose -f compose.test.yaml run --rm test python manage.py test admin_portal.operations
docker compose -f compose.test.yaml down -v
```

The website tests run in `public_prototype/`:

```sh
npm ci && npm test && npm run check && npm run build
```

CI runs all of these on every pull request, plus a clean-checkout install with `scripts/dev-setup.sh`. Warning: the PostgreSQL tests **truncate** the database they point at, so only use the throwaway one.

## Roadmap

Planned work is tracked in [issues](https://github.com/cristobalgc10/destiny-manifest-manager/issues):

- versioned migrations for the manager schema ([#5](https://github.com/cristobalgc10/destiny-manifest-manager/issues/5));
- recording the processor version with each capture ([#6](https://github.com/cristobalgc10/destiny-manifest-manager/issues/6));
- storage growth tracking ([#7](https://github.com/cristobalgc10/destiny-manifest-manager/issues/7));
- a faster daily open data export ([#20](https://github.com/cristobalgc10/destiny-manifest-manager/issues/20));
- English documentation ([#3](https://github.com/cristobalgc10/destiny-manifest-manager/issues/3)).

Release notes are in the [changelog](CHANGELOG.md), and known gaps in [docs/open-questions.md](docs/open-questions.md).

## Contributing

Issues and pull requests are welcome, in English or Spanish. Start with [CONTRIBUTING.md](CONTRIBUTING.md). Coding agents should read [AGENTS.md](AGENTS.md). To report a vulnerability, follow [SECURITY.md](SECURITY.md) and do not open a public issue.

## License and credits

The code is released under the [MIT license](LICENSE).

Destiny 2 and its content (names, icons and images, including those in the screenshots above) are © Bungie, Inc. Universo Destiny is an independent community project, not affiliated with or endorsed by Bungie. Game data comes from the [Bungie.net API](https://github.com/Bungie-net/api).
