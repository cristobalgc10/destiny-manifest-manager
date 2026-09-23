# Open questions / Technical debt / Documentation gaps

| Estado | Cuestión | Evidencia / decisión requerida |
| --- | --- | --- |
| **PROPUESTO** | Modelo futuro: `version`, `capture.id`, posible `snapshot_id` y `processor_version`. | Código usa `capture.version` y `capture.id`; no persiste versión de procesador. [ADR-0004](adr/0004-version-model-open.md). |
| **PROPUESTO** | Alojamiento futuro y coste recurrente del portal y trabajador. | Sigue vigente el despliegue del mini PC. El usuario retiró el límite fijo de 0 € para propuestas futuras; proveedor, coste y cargos variables pendientes. [ADR-0003](adr/0003-storage-constraints.md), [ADR-0008](adr/0008-admin-portal-boundary.md). |
| **IMPLEMENTADO, brecha operativa** | Originales y PostgreSQL comparten disco en mini PC; falta backup externo periódico. | README, secciones Capacidad y Migración. |
| **IMPLEMENTADO, brecha de medida** | Solo se documentó una versión real Bungie. | README: primera captura `es`/`en` y ampliación a 13 idiomas de la misma versión. Falta crecimiento entre versiones. |
| **IMPLEMENTADO, brecha de control** | Esquema se crea con `IF NOT EXISTS`; no hay migraciones versionadas ni procedimiento de cambio. | `store.py` y ausencia de migraciones. |
| **IMPLEMENTADO, brecha de observabilidad** | Subestados de descarga/procesamiento y alertas no se registran; solo `running/published/failed/interrupted` y stderr. | `cli.py`, `store.py`. |
| **IMPLEMENTADO, brecha de pruebas** | Cinco pruebas PostgreSQL se omiten sin `TEST_DATABASE_URL`; no hay CI, lint ni tipos. | `tests/test_store.py`, [calidad](quality.md). |
| **Implementación histórica, no actual** | Clean/Hexagonal/DDD, Pydantic, SQLAlchemy async, Alembic, SQLite in-memory como persistencia de pruebas, Telegram/Discord. | El repositorio usa módulos síncronos, `psycopg` y PostgreSQL de prueba. SQLite es formato Bungie y base de fixtures. |
| **DESCARTADO** | Deduplicación de contenido entre idiomas. | Experimento histórico comunicado: ahorro aproximado 7,36 %; no consta artefacto reproducible. [ADR-0002](adr/0002-no-cross-locale-deduplication.md). |

La primera captura `es`/`en` del README es histórica. La decisión vigente, ya implementada, incluye todos los idiomas anunciados por Bungie; no queda decisión abierta sobre limitar idiomas.

No hay documentos `STATUS*`, `MANIFEST_MANAGER*`, `CONTEXT*`, `CONTRIBUTING*` ni especificación adicional versionada. [README.md](../README.md) conserva instrucciones y medidas; esta estructura las referencia.
