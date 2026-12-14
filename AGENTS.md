# Contrato para agentes

Universo Destiny conserva el Manifest de Destiny 2 y captura datos vivos de actividades y vendedores. Este repositorio contiene el gestor CLI, el portal Django con API pública de solo lectura, el capturador diario y la web pública SvelteKit. Consulta [README.md](README.md) y la [arquitectura](docs/architecture.md).

## Antes de cambiar el proyecto

1. Lee [arquitectura](docs/architecture.md), [dominio](docs/domain.md), los [ADR](docs/adr/README.md) relevantes y [calidad](docs/quality.md).
2. Inspecciona componente y pruebas; identifica impacto y prepara un plan para cambios no triviales.
3. Distingue **IMPLEMENTADO** (código), **DECIDIDO** (ADR aceptado), **PROPUESTO** y **DESCARTADO**. Una especificación futura no demuestra implementación.

El código es fuente de verdad del estado implementado. Los ADR registran decisiones; el dominio define conceptos. Si código y ADR discrepan, informa la diferencia antes de cambiar comportamiento.

## Referencia oficial de Bungie

- Usa el [índice de la Bungie.Net API](https://bungie-net.github.io/multi/index.html) como punto de partida para consultar endpoints, componentes, esquemas y permisos antes de diseñar capturas o afirmar qué datos ofrece la API.
- Contrasta cada posibilidad documentada con respuestas reales: el índice describe el contrato, pero no demuestra que un dato esté disponible para todas las cuentas o en el reset observado.

## Reglas arquitectónicas

- **DECIDIDO:** cada captura del sondeo incluye datasets completos e independientes de **todos los idiomas anunciados por Bungie**, no solo `es` y `en`. No limites idiomas ni introduzcas deduplicación entre ellos sin nuevo ADR ([ADR-0001](docs/adr/0001-independent-locales.md), [ADR-0002](docs/adr/0002-no-cross-locale-deduplication.md)).
- **IMPLEMENTADO:** conserva originales por idioma, valida el conjunto completo anunciado y publica captura y puntero vigente en una transacción.
- Revisa los ADR antes de cambiar almacenamiento, esquema, versiones, lifecycle, idiomas, componentes, contratos API, persistencia, publicación, infraestructura, despliegue o seguridad. Registra cada decisión arquitectónica significativa en un ADR; nunca la introduzcas silenciosamente.
- Nunca confirmes secretos (`.env`, claves, tokens) ni identificadores de cuentas de usuarios. La API pública es de solo lectura y expone únicamente campos de una lista permitida.

## Verificación y Git

- Entorno local sin clave de Bungie: `scripts/dev-setup.sh` (ver [README](README.md#quick-start)). Operación y producción: [docs/self-hosting.md](docs/self-hosting.md).
- Suite del gestor (sin red): `python -m unittest discover -s tests -v`.
- Suite completa con PostgreSQL desechable: `docker compose -f compose.test.yaml run --rm test` y después `docker compose -f compose.test.yaml down -v`. Pruebas Django: `python manage.py test admin_portal.operations`.
- Web pública, en `public_prototype/`: `npm test`, `npm run check`, `npm run build`.
- Las pruebas PostgreSQL requieren una base exclusiva (`TEST_DATABASE_URL` para el gestor, `DATABASE_URL` para Django) y **vacían sus tablas**. Nunca las apuntes a una base con datos que deban conservarse. Consulta [calidad](docs/quality.md).
- CI en GitHub Actions: [.github/workflows/ci.yml](.github/workflows/ci.yml).
- Mantén cambios relacionados en una rama aislada. No reescribas historia sin petición explícita. El historial no muestra convención uniforme de commits.
