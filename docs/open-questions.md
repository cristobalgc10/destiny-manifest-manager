# Open questions / Technical debt / Documentation gaps

| Estado | Cuestión | Evidencia / decisión requerida |
| --- | --- | --- |
| **PROPUESTO** | Modelo futuro: `version`, `capture.id`, posible `snapshot_id` y `processor_version`. | Código usa `capture.version` y `capture.id`; no persiste versión de procesador. [ADR-0004](adr/0004-version-model-open.md). |
| **IMPLEMENTADO, seguimiento de capacidad** | PostgreSQL, portal y trabajadores comparten el VPS de datos; SvelteKit corre en el VPS web. | [ADR-0011](adr/0011-separate-vps-for-manifest.md) y [release público](operations/2026-09-26-public-site-release.md). Medir coste y capacidad al crecer el histórico. |
| **IMPLEMENTADO, ensayo periódico pendiente** | Base y originales comparten disco en el VPS de datos. Hay copia diaria externa y comprobación SHA-256 en el VPS web; falta repetir restauraciones de copias nuevas. | [Despliegue y primer ensayo de restauración](operations/2026-09-25-live-capture-rollout.md). |
| **IMPLEMENTADO, brecha de medida** | Solo se documentó una versión real Bungie. | README: primera captura `es`/`en` y ampliación a 13 idiomas de la misma versión. Falta crecimiento entre versiones. |
| **IMPLEMENTADO, brecha de control** | El esquema del gestor se crea con `IF NOT EXISTS`; el portal sí usa migraciones Django versionadas. | `store.py`, `admin_portal/operations/migrations/`, [arquitectura](architecture.md). |
| **IMPLEMENTADO, brecha de pruebas** | Las pruebas PostgreSQL del gestor se omiten sin `TEST_DATABASE_URL`; no hay CI general. La web sí tiene pruebas, comprobación Svelte y build locales. | `tests/test_store.py`, [calidad](quality.md). |
| **PENDIENTE** | Comparación dinámica de un objeto entre capturas del Manifest. | [Especificación aprobada](superpowers/specs/2026-09-25-item-manifest-history-design.md); la ficha actual contiene ejemplos estáticos, no consulta esa evolución histórica. |
| **PENDIENTE EDITORIAL** | Criterio para destacar eventos temporales como Estandarte de Hierro. | Revisar evidencia en el reset semanal; no mostrar un evento como vigente solo por aparecer en la [referencia visual](superpowers/specs/2026-09-26-public-live-experience-design.md). |
| **Implementación histórica, no actual** | Clean/Hexagonal/DDD, Pydantic, SQLAlchemy async, Alembic, SQLite in-memory como persistencia de pruebas, Telegram/Discord. | El repositorio usa módulos síncronos, `psycopg` y PostgreSQL de prueba. SQLite es formato Bungie y base de fixtures. |
| **DESCARTADO** | Deduplicación de contenido entre idiomas. | Experimento histórico comunicado: ahorro aproximado 7,36 %; no consta artefacto reproducible. [ADR-0002](adr/0002-no-cross-locale-deduplication.md). |

La primera captura `es`/`en` del README es histórica. La decisión vigente, ya implementada, incluye todos los idiomas anunciados por Bungie; no queda decisión abierta sobre limitar idiomas.

No hay documentos `STATUS*`, `MANIFEST_MANAGER*`, `CONTEXT*`, `CONTRIBUTING*` ni especificación adicional versionada. [README.md](../README.md) conserva instrucciones y medidas; esta estructura las referencia.
