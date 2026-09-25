# Contrato para agentes

Universo Destiny usa Destiny Manifest Manager para capturar, conservar y consultar definiciones del Manifest de Destiny 2. Este repositorio contiene un gestor CLI y PostgreSQL; no contiene API pública. Para operación y recuperación, consulta [README.md](README.md).

## Entorno operativo

- **IMPLEMENTADO:** PostgreSQL, trabajador y portal activos en el VPS `<data-vps>`. Para consultas usa `docker --context docker-vps exec db-universo-destiny-manager-1 manifest-manager ...`. Para cambios Compose, entra por SSH al VPS y trabaja desde `/opt/destiny-manifest-manager`. No hay `.env` en la raíz local para impedir Compose accidental; los secretos de recuperación están en `data/backups/2026-09-24/runtime.env`, ignorado por Git.
- **INCIDENTE CONOCIDO:** Compose local 2.40.3 y Compose del VPS 5.5.1 generan huellas distintas para PostgreSQL aun con configuración efectiva equivalente. `docker --context docker-vps compose run` recreó PostgreSQL el 24 de septiembre; no uses Compose local contra producción. Consulta el [informe](docs/operations/2026-09-24-vps-cutover.md).
- **RESPALDO:** el mini PC ya no contiene contenedores, datos ni imágenes etiquetadas de este proyecto. Volcado, originales y secretos del instante del cambio están en `data/backups/2026-09-24/` del portátil, fuera de Git. Aún no hay copias externas periódicas de nuevas capturas.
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

- Ejecuta verificaciones aplicables antes de afirmar que terminaste. Comando existente: `python -m unittest discover -s tests -v`. Cinco pruebas PostgreSQL requieren `TEST_DATABASE_URL` en base exclusiva; **vacían sus tablas**. Consulta [calidad](docs/quality.md). No hay comandos de lint, tipos ni build de aplicación definidos como gates.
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
