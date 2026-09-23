# ADR-0009: Índice de nombres por revisión

**Estado:** Accepted. **Fecha:** 2026-09-24.

## Contexto

El Manifest conserva el JSON íntegro de cada revisión. El portal necesita buscar por nombre y clave en la captura vigente y en capturas históricas. Los nombres pueden cambiar y cada idioma es independiente.

## Decisión

`definition_search` es una tabla derivada con una fila por `revision.id`, su idioma, tipo, clave y nombre extraído de `displayProperties.name` o `name`. No guarda otro JSON ni comparte datos entre idiomas. Un índice trigram de PostgreSQL acelera las búsquedas parciales por nombre. La consulta cruza el índice con `presence` para obtener exactamente la revisión presente en la captura solicitada.

La migración del portal crea la tabla y el índice. El gestor añade filas durante la transacción de publicación cuando la tabla existe; una instancia CLI sin portal conserva su comportamiento. Un comando de lotes completa las revisiones anteriores y puede repetirse. La tabla se puede regenerar desde `revision`.

## Consecuencias

El índice ocupa espacio adicional y aumenta el coste de publicaciones con revisiones nuevas. Antes de migrar la base operativa se medirán tamaño, latencia y tiempo de backfill en una copia. Si el índice no existe, el portal de búsqueda no estará listo; el catálogo y el CLI siguen disponibles.
