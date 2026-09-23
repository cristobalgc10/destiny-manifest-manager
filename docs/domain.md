# Dominio del Destiny Manifest

Una **versión Bungie** es `Response.version`. Una **captura** (`capture.id`) es una importación publicada: varias capturas pueden compartir versión Bungie si cambian rutas o idiomas. La captura agrupa idiomas. `catalog_pointer` identifica la captura vigente.

| Concepto | Significado y estado |
| --- | --- |
| Manifest | **IMPLEMENTADO:** metadatos de Bungie con versión y rutas por idioma; el gestor conserva capturas de sus definiciones. |
| Idioma / locale | **DECIDIDO e IMPLEMENTADO:** el sondeo procesa todos los idiomas anunciados por Bungie. Cada uno tiene dataset completo e independiente, con original, filas y revisiones propias. |
| Component / tipo | **IMPLEMENTADO:** tabla de definiciones descubierta en SQLite, guardada como `type`; no hay lista fija. |
| Definition | **IMPLEMENTADO:** fila identificada por `locale`, `type` y `key`; `body` conserva JSON oficial y `columns` otras columnas SQLite. Clave como texto; ciertos `id` negativos se convierten a `uint32`. |
| Original | **IMPLEMENTADO:** archivo `.content` de Bungie o importación local, preservado por idioma y SHA-256. `capture_source` registra procedencia, tamaño, recuentos y esquema. |
| Digest de definición | **IMPLEMENTADO:** SHA-256 de representación canónica de `body` y `columns`. Identifica revisión; distinto del SHA-256 del original. |
| Revisión y presencia | **IMPLEMENTADO:** `revision` guarda contenidos distintos; `presence` indica intervalo de capturas durante el que estuvo presente. |
| Cambio | **IMPLEMENTADO:** `added`, `modified`, `removed` o `reappeared` por captura e idioma. `diff` calcula diferencias de campos al consultar. |
| Contenido derivado | **IMPLEMENTADO:** digests, recuentos, intervalos y eventos calculados de originales. No hay índices o cachés de búsqueda dedicados. |
| Snapshot | **IMPLEMENTADO como término CLI:** `snapshots` lista capturas. No existe columna `snapshot_id` ni entidad distinta de `capture`. |
| Versión del procesador | **PROPUESTO en contexto histórico:** no hay campo ni seguimiento implementado. |

## Importación y estados

**IMPLEMENTADO:** `import_run` comienza `running`; acaba `published` o `failed`. Ejecución inconclusa encontrada al tomar bloqueo pasa a `interrupted`. `import_phase` registra fases por idioma y globales: inicio, fin, duración, filas, bytes y error. Una fase abierta tras caída pasa a `interrupted`. Captura y puntero vigente aparecen solo tras publicar el conjunto completo. Importación manual acepta idiomas indicados; sondeo de Bungie exige todos los anunciados.

**DECIDIDO:** conservar datasets completos de todos los idiomas anunciados por Bungie ([ADR-0001](adr/0001-independent-locales.md)); no deduplicar entre idiomas ([ADR-0002](adr/0002-no-cross-locale-deduplication.md)). La necesidad de histórico completo procede del contexto; capturas, originales, revisiones e intervalos ya están implementados. Falta medir crecimiento entre versiones reales y definir respaldo externo.
