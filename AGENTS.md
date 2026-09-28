# Contrato para agentes

Universo Destiny conserva el Manifest de Destiny 2 y captura datos vivos de actividades y vendedores. Este repositorio contiene el gestor CLI, el portal Django con API pública de solo lectura, el capturador diario y la web pública SvelteKit. Para operación y recuperación, consulta [README.md](README.md), [arquitectura](docs/architecture.md) y el [release público](docs/operations/2026-09-26-public-site-release.md).

## Entorno operativo

- **IMPLEMENTADO:** PostgreSQL, trabajadores y portal activos en el VPS `<data-vps>`. Para consultas usa `docker --context docker-vps exec db-universo-destiny-manager-1 manifest-manager ...`. Para cambios Compose, entra por SSH al VPS y trabaja desde `/opt/destiny-manifest-manager` con `-p db-universo-destiny`. No hay `.env` en la raíz local para impedir Compose accidental; la copia local más reciente del entorno con la clave de la cuenta vinculada está en `data/backups/2026-09-25/runtime.env`, ignorada por Git.
- **INCIDENTE CONOCIDO:** Compose local 2.40.3 y Compose del VPS 5.5.1 generan huellas distintas para PostgreSQL aun con configuración efectiva equivalente. `docker --context docker-vps compose run` recreó PostgreSQL el 24 de septiembre; no uses Compose local contra producción. Consulta el [informe](docs/operations/2026-09-24-vps-cutover.md).
- **RESPALDO:** el mini PC ya no contiene contenedores, datos ni imágenes etiquetadas de este proyecto. El respaldo del corte está en `data/backups/2026-09-24/` y la copia posterior de secretos en `data/backups/2026-09-25/runtime.env`, fuera de Git. Copias diarias de PostgreSQL y originales se envían al VPS web y se verifican allí; consulta el [despliegue del capturador](docs/operations/2026-09-25-live-capture-rollout.md). El respaldo remoto no incluye secretos.
- **WEB PÚBLICA:** SvelteKit sirve `https://db.universodestiny.com/` en el VPS web `<web-vps>`. El proxy dirige `/api/public/` y `/admin/` al portal del VPS de datos mediante túnel SSH. El [release](docs/operations/2026-09-26-public-site-release.md) documenta versión y reversión.
- Consulta el [informe del cambio](docs/operations/2026-09-24-vps-cutover.md) antes de restaurar o limpiar respaldos. No ejecutes pruebas PostgreSQL contra la base operativa.

## Antes de cambiar el proyecto

1. Lee [arquitectura](docs/architecture.md), [dominio](docs/domain.md), los [ADR](docs/adr/README.md) relevantes y [calidad](docs/quality.md).
2. Inspecciona componente y pruebas; identifica impacto y prepara un plan para cambios no triviales.
3. Distingue **IMPLEMENTADO** (código), **DECIDIDO** (ADR aceptado), **PROPUESTO** y **DESCARTADO**. Una especificación futura no demuestra implementación.

El código es fuente de verdad del estado implementado. Los ADR registran decisiones; el dominio define conceptos. Si código y ADR discrepan, informa diferencia antes de cambiar comportamiento.

## Referencia oficial de Bungie

- Usa el [índice de la Bungie.Net API](https://bungie-net.github.io/multi/index.html) como punto de partida para consultar endpoints, componentes, esquemas y permisos antes de diseñar capturas o afirmar qué datos ofrece la API.
- Contrasta cada posibilidad documentada con respuestas reales: el índice describe el contrato, pero no demuestra que un dato esté disponible para todas las cuentas o en el reset observado.

## Reglas arquitectónicas

- **DECIDIDO:** cada captura del sondeo incluye datasets completos e independientes de **todos los idiomas anunciados por Bungie**, no solo `es` y `en`. No limites idiomas ni introduzcas deduplicación entre ellos sin nuevo ADR ([ADR-0001](docs/adr/0001-independent-locales.md), [ADR-0002](docs/adr/0002-no-cross-locale-deduplication.md)).
- **IMPLEMENTADO:** conserva originales por idioma, valida conjunto completo anunciado y publica captura y puntero vigente en una transacción.
- Revisa ADR antes de cambiar almacenamiento, esquema, versiones, lifecycle, idiomas, componentes, contratos API, persistencia, publicación, infraestructura, despliegue o seguridad. Registra cada decisión arquitectónica significativa en un ADR; nunca la introduzcas silenciosamente.

## Verificación y Git

- Ejecuta verificaciones aplicables antes de afirmar que terminaste: `python -m unittest discover -s tests -v`, pruebas Django según el componente y `npm test`, `npm run check`, `npm run build` en `public_prototype/`. Las pruebas PostgreSQL requieren una base exclusiva (`TEST_DATABASE_URL` para el gestor); **vacían sus tablas**. Consulta [calidad](docs/quality.md). No hay CI general configurada.
- Mantén cambios relacionados en tarea aislada. No reescribas historia sin petición explícita. El historial no muestra convención uniforme de commits.

## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

When the user types `/graphify`, use the installed graphify skill or instructions before doing anything else.

Rules:
- For codebase questions, first run `graphify query "<question>"` when graphify-out/graph.json exists. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- Dirty graphify-out/ files are expected after hooks or incremental updates; dirty graph files are not a reason to skip graphify. Only skip graphify if the task is about stale or incorrect graph output, or the user explicitly says not to use it.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
