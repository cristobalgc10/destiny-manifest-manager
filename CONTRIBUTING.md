# Contributing

Thanks for your interest. Issues and pull requests are welcome. Please read [AGENTS.md](AGENTS.md) and [docs/architecture.md](docs/architecture.md) first; several decisions (for example, all Bungie languages stored as independent datasets) are recorded as ADRs in [docs/adr](docs/adr/README.md) and need a new ADR to change.

## Setup

- Python 3.11 or newer and Docker with Docker Compose for the backend.
- Node.js (22 is used in CI) for the website in `public_prototype/`.
- No Bungie key is needed. Run `scripts/dev-setup.sh` (Linux, macOS, WSL or Git Bash): it creates `.env` with throwaway secrets, migrates, provisions the portal role, creates the admin with two-factor authentication, loads offline dev data and starts the portal (<http://127.0.0.1:8097/admin/login/>) and the site (<http://127.0.0.1:3000/>). `scripts/dev-setup.sh login` prints the admin password and a current 2FA code. See the [README](README.md#quick-start-local-development). Never commit `.env`, keys or tokens.
- To change the offline data, edit `admin_portal/operations/dev_fixtures.py` (tests in `tests/test_dev_fixtures.py`).

## Running the tests

```sh
docker compose -f compose.test.yaml run --rm test
docker compose -f compose.test.yaml run --rm test python manage.py test admin_portal.operations
docker compose -f compose.test.yaml down -v
```

```sh
cd public_prototype
npm ci
npm test
npm run check
npm run build
```

The PostgreSQL tests truncate the tables of the database they run against. Use only the throwaway database from `compose.test.yaml`.

## Workflow

1. Fork the repository and create a branch from `main` (for example `fix/vendor-history-paging`).
2. Make focused changes with tests. Behaviour changes to storage, API contracts, publication or security need an ADR.
3. Make sure the tests above pass; CI runs them on every pull request.
4. Open a pull request against `main` describing what changed and why.

## Code style

- Python: standard library `unittest`, `psycopg` for PostgreSQL, Django 5.2 for the portal; keep modules small and follow the style of the surrounding code. There is no formatter configuration in `pyproject.toml`.
- Public API: keep responses limited to allow-listed fields; never expose authenticated originals, tokens or account identifiers.
- Website: SvelteKit with plain JavaScript (`jsconfig.json`); `npm run check` must pass.
- Documentation: ADR and domain docs distinguish IMPLEMENTED, DECIDED, PROPOSED and DISCARDED; do not describe a future idea as implemented.
