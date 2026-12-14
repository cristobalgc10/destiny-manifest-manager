# ADR-0004: Modelo de versiones pendiente

**Status:** Proposed (sin decisión nueva aceptada).
**Date:** Origen del debate no determinado; registrado 2026-09-23.

**Actualización 2026-12-14:** [ADR-0021](0021-processor-version.md) decide e implementa `processor_version` en `import_run` y `capture`. Lo que sigue describe el modelo anterior a ese cambio; el resto del vocabulario (`snapshot_id`, entidad de versión Bungie) sigue abierto.

**Context:** Se han usado o propuesto `version`, `version_id`, `bungie_version`, `snapshot_id` y `processor_version`. No hay especificación versionada que resuelva nombres y semántica.

**Decision:** Pendiente. Documentar sin renombrar ni migrar modelo actual: `capture.version` guarda versión Bungie, `capture.id` identifica publicación local, `import_run.version` guarda versión del intento. `catalog_pointer.capture_id` señala la vigente. Misma versión Bungie puede tener varias capturas si cambian rutas o idiomas. No existen columnas `version_id`, `bungie_version`, `snapshot_id` ni `processor_version`.

**Alternatives considered:** Separar entidad de versión Bungie y capturas; añadir versión de procesador; mantener modelo actual. Propuestas sin resolución consolidada.

**Consequences:** Antes de cambiar semántica, nombres o esquema, decidir identidad, migración e histórico mediante ADR aceptado. Modelo implementado permite consultas por captura, pero no reconstruir qué versión de código procesó cada una.

**Evidence / references:** [`store.py`](../../manifest_manager/store.py), [`runner.py`](../../manifest_manager/runner.py), [`test_store.py`](../../tests/test_store.py); vocabulario histórico aportado en contexto.
