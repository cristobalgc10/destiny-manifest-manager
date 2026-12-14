# ADR-0021: Versión del procesador en cada captura

**Estado:** Accepted; implementado. **Fecha:** 2026-12-14. Resuelve la parte de `processor_version` de [ADR-0004](0004-version-model-open.md); el resto del vocabulario de versiones sigue abierto allí.

## Contexto

Cuando cambia la lógica de importación, las capturas antiguas y las nuevas no se distinguen: `capture.version` guarda la versión de Bungie y `capture.id` la publicación local, pero nada registra qué código las procesó ([#6](https://github.com/cristobalgc10/destiny-manifest-manager/issues/6)).

## Decisión

- **Valor:** la versión instalada del paquete `destiny-manifest-manager` (`pyproject.toml`), más `+<revisión>` si la imagen se construyó con `PROCESSOR_REVISION` (por ejemplo, el SHA corto de git). Sin paquete instalado se registra `unknown`. Implementado en `manifest_manager/version.py`.
- **Almacenamiento:** columna `processor_version text` nullable en `import_run` y en `capture`. La ejecución la guarda al empezar (también los fallos de `record_failure`); la captura la copia de su ejecución en la misma transacción de publicación, así que ambas coinciden siempre.
- **Histórico:** las filas anteriores quedan en `NULL`, que significa «desconocido». No se rellenan con un valor supuesto.
- **Esquema:** `initialize()` añade las columnas solo si faltan, comprobando `pg_attribute` antes del `ALTER TABLE`. Un `ADD COLUMN IF NOT EXISTS` toma un bloqueo exclusivo aunque la columna exista, y `status` o el bucle horario quedarían en cola detrás de una publicación abierta, bloqueando las lecturas del portal.
- **Exposición:** CLI `status` (`current_processor_version` y `processor_version` de cada ejecución reciente) y `snapshots`. No se añade a la API pública ni a sus listas de campos permitidos.

## Alternativas consideradas

- **Solo SHA de git:** no existe dentro de la imagen sin `.git`; se admite como sufijo opcional.
- **Solo en `import_run`:** obligaría a unir con la ejecución para cada captura y no existe un enlace `capture → import_run` en el esquema.
- **Migraciones versionadas primero ([#5](https://github.com/cristobalgc10/destiny-manifest-manager/issues/5)):** el cambio es aditivo y nullable; cabe en el esquema idempotente actual sin bloquear #5.

## Consecuencias

- Las capturas nuevas indican qué código las produjo; las anteriores a este cambio, no.
- Entre dos versiones publicadas del paquete, solo `PROCESSOR_REVISION` distingue el código. La guía de despliegue indica cómo pasarlo al construir.
- El portal no necesita permisos nuevos: las columnas pertenecen a tablas que ya lee.

## Evidencias

[`version.py`](../../manifest_manager/version.py), [`store.py`](../../manifest_manager/store.py), [`cli.py`](../../manifest_manager/cli.py), [`test_processor_version.py`](../../tests/test_processor_version.py).
