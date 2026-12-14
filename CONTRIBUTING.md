# Contributing

Thanks for your interest. Issues and pull requests are welcome. Please read [AGENTS.md](AGENTS.md) and [docs/architecture.md](docs/architecture.md) first; several decisions (for example, all Bungie languages stored as independent datasets) are recorded as ADRs in [docs/adr](docs/adr/README.md) and need a new ADR to change.

## Setup

- Python 3.11 or newer and Docker with Docker Compose for the backend.
- Node.js (22 is used in CI) for the website in `public_prototype/`.
- Copy `.env.example` to `.env` for a local stack (see the [README](README.md)). Never commit `.env`, keys or tokens.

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
