# Open questions / Technical debt / Documentation gaps

| Estado | Cuestión | Evidencia / decisión requerida |
| --- | --- | --- |
| **PROPUESTO** | Modelo futuro: `version`, `capture.id` y posible `snapshot_id`. | Código usa `capture.version` y `capture.id`. [ADR-0004](adr/0004-version-model-open.md). |
| **IMPLEMENTADO** | Versión del procesador por ejecución y captura. | `processor_version`; capturas anteriores sin valor. [ADR-0021](adr/0021-processor-version.md). |
| **IMPLEMENTADO, seguimiento de capacidad** | PostgreSQL, portal y trabajadores comparten host; SvelteKit se sirve aparte. | [ADR-0011](adr/0011-separate-vps-for-manifest.md). Medir coste y capacidad al crecer el histórico. |
| **IMPLEMENTADO, ensayo periódico pendiente** | Base y originales comparten disco. Falta repetir restauraciones de copias nuevas. | `manifest-manager verify` comprueba los SHA-256 de los originales. |
| **IMPLEMENTADO, brecha de medida** | Solo se documentó una versión real Bungie. | Primera captura `es`/`en` y ampliación a 13 idiomas de la misma versión (ver [docs/performance](performance/)). Falta crecimiento entre versiones. |
| **IMPLEMENTADO, brecha de control** | El esquema del gestor se crea con `IF NOT EXISTS`; el portal sí usa migraciones Django versionadas. | `store.py`, `admin_portal/operations/migrations/`, [arquitectura](architecture.md). |
| **IMPLEMENTADO, brecha de pruebas** | Las pruebas PostgreSQL del gestor se omiten sin `TEST_DATABASE_URL`; la CI de GitHub Actions las ejecuta con PostgreSQL desechable. | `tests/test_store.py`, [calidad](quality.md). |
| **IMPLEMENTADO** | Comparación dinámica de un objeto entre capturas del Manifest. | `api/public/items/<hash>/history/` y `api/public/items/<hash>/compare/` exponen el historial y la comparación por campos; la ficha pública muestra la evolución del objeto entre capturas. |
| **IMPLEMENTADO, brecha de rendimiento** | La exportación diaria de datos abiertos ocupa el bucle del capturador. | Primera ejecución en producción: 9 min 46 s para cuatro meses. Con las definiciones por lotes, unos 75 s al día; 43 s al congelar el mes anterior (18 días de diciembre). Solo se recalculan los días que cambian; falta medirlo en producción. [#20](https://github.com/cristobalgc10/destiny-manifest-manager/issues/20). |
| **DECIDIDO, pendiente** | Eliminar `operations_livesale`. | Nada la lee desde [ADR-0023](adr/0023-public-read-path.md), pero la captura la sigue escribiendo para poder volver a la versión anterior. Borrarla en una segunda entrega, tras varios días sin fallos y con copia de seguridad. |
| **IMPLEMENTADO, objetivo sin cumplir** | El p95 de las fichas de objeto y el del primer minuto de cada hora superan en producción el objetivo de [ADR-0023](adr/0023-public-read-path.md). | [Medida](performance/2026-12-28-public-read-path.md) de 25 minutos, con la memoria del portal a medio llenar y la CPU saturada. Repetirla con un día completo. |
| **IMPLEMENTADO, brecha de rendimiento** | Las descargas de `/api/public/exports/` ocupan un proceso del portal mientras duran. | Solo hay dos procesos síncronos y algunos archivos pesan varios MB. No se ha probado con clientes lentos. |
| **IMPLEMENTADO, brecha de control** | Las consultas públicas del ORM no tienen límite de tiempo propio, salvo en la agenda. | `statement_timeout` solo se fija en la conexión de `public_store()`. |
| **IMPLEMENTADO, brecha de control** | `Store.initialize()` puede esperar a una publicación en curso. | `CREATE INDEX IF NOT EXISTS` pide su bloqueo aunque el índice exista, y varios son de `presence` y `change_event`. Reproducido en una réplica. Los índices de `revision` lo evitan porque antes comprueban si existen. |
| **PENDIENTE EDITORIAL** | Criterio para destacar eventos temporales como Estandarte de Hierro. | Revisar evidencia en el reset semanal; no mostrar un evento como vigente solo por aparecer en una referencia visual. |
| **Implementación histórica, no actual** | Clean/Hexagonal/DDD, Pydantic, SQLAlchemy async, Alembic, SQLite in-memory como persistencia de pruebas, Telegram/Discord. | El repositorio usa módulos síncronos, `psycopg` y PostgreSQL de prueba. SQLite es formato Bungie y base de fixtures. |
| **DESCARTADO** | Recuperar versiones del Manifest anteriores a la primera captura propia. | Bungie solo sirve la versión vigente y las copias de Wayback cubren casi solo `en`. [Investigación](research/2026-12-14-manifest-backfill-feasibility.md). |
| **DESCARTADO** | Deduplicación de contenido entre idiomas. | Experimento histórico comunicado: ahorro aproximado 7,36 %; no consta artefacto reproducible. [ADR-0002](adr/0002-no-cross-locale-deduplication.md). |

La primera captura `es`/`en` es histórica. La decisión vigente, ya implementada, incluye todos los idiomas anunciados por Bungie; no queda decisión abierta sobre limitar idiomas.

No hay documentos `STATUS*`, `MANIFEST_MANAGER*` ni `CONTEXT*`. [README.md](../README.md) conserva instrucciones; [CONTRIBUTING.md](../CONTRIBUTING.md) describe el flujo de contribución.
