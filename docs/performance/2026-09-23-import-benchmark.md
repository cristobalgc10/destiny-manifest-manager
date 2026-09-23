# Ensayo de importación del Manifest, 23 de septiembre de 2026

**Actualización posterior:** se completó un [ensayo de los 13 ZIP modificados](2026-09-23-full-13-locale-rehearsal.md) en un clon limitado en recursos. Duró 16 min 34 s. Las conclusiones de este informe describen el estado anterior a esa ejecución.

## Entorno y datos

Se utilizó `docker --context docker-minipc` con un proyecto Compose desechable. PostgreSQL 17 recibió un volcado lógico de la captura vigente de producción: 13 idiomas y 2.516.197 presencias actuales. Los originales se montaron en modo solo lectura. El gestor de producción y su base no recibieron escrituras del ensayo. El mini PC dispone de 2 CPU y 8 GiB de RAM.

El objetivo provisional de 15 minutos corresponde a una actualización habitual, no a la primera carga de millones de objetos nuevos. Las cifras siguientes son observaciones de este equipo y corpus; Bungie puede cambiar tamaños, datos y empaquetado.

## Línea base anterior

Antes de estos cambios, una simulación de los 13 ZIP sin cambios lógicos tardó 65 minutos. Otra con un objeto modificado tardó 28 minutos y 45 segundos. La diferencia incluye efectos de caché: `COPY stage_row` sumó 25,6 y 19,7 minutos; la comparación por búsquedas individuales, 27 minutos y 2 minutos 50 segundos. La limpieza fila a fila tardó 2,9 y 1,7 minutos. `stage_row` conservó 4,18 GB físicos después de la segunda simulación. Esas mediciones motivaron la optimización, pero no constituyen una comparación controlada de versiones sobre cachés idénticas.

## Comparación SQL aislada

Con 2.516.197 filas staged idénticas a las actuales, la comparación sin estadísticas actualizadas tardó 134,98 s. `ANALYZE stage_row` y memoria por defecto redujeron la ejecución a 48,75 y 46,03 s. Con `ANALYZE` y `SET LOCAL work_mem='64MB'`, tardó 26,08 y 36,13 s. Los planes, lecturas y límites están en [sql-plan.md](sql-plan.md). Esta prueba no incluyó descarga, descompresión ni `COPY`.

## Paralelismo de staging

El ensayo usa cuatro ZIP reales (`de`, `en`, `es`, `fr`), 774.220 registros en total. Cada pasada trunca staging en la base desechable, procesa exactamente los mismos archivos, y confirma recuentos y SHA-256. Se alternan un proceso y dos procesos, tres pasadas por variante. Dos procesos mantienen conexiones PostgreSQL y lectores SQLite independientes. El resultado decide si el coste de coordinación merece entrar en producción; el umbral aprobado es una mejora repetible de al menos 15 %.

| Pasada | Procesos | Tiempo | Registros | SHA-256 |
| ---: | ---: | ---: | ---: | --- |
| 1 | 1 | 292,43 s | 774.220 | Coinciden |
| 2 | 2 | 288,49 s | 774.220 | Coinciden |
| 3 | 2 | 283,60 s | 774.220 | Coinciden |
| 4 | 1 | 300,80 s | 774.220 | Coinciden |
| 5 | 1 | 298,46 s | 774.220 | Coinciden |
| 6 | 2 | 260,70 s | 774.220 | Coinciden |

La mediana secuencial fue 298,46 s; con dos procesos, 283,60 s. La mejora de la mediana fue 4,98 %. Incluso la mejor pasada paralela (260,70 s) no alcanzó el umbral del 15 % respecto de la mejor secuencial (292,43 s). Todos los recuentos y hashes coincidieron. Staging ocupó aproximadamente 1,11 GB físicos por pasada en ambas variantes. Se descarta el código de workers y se conserva el flujo secuencial. La fase combina lectura, canonización y `COPY`; dos procesos compiten por los 2 CPU y por PostgreSQL.

## Validación integral

El ensayo de 13 ZIP reempaquetados comenzó en el clon, pero el mini PC se reinició abruptamente alrededor de las 16:30 UTC, mientras se procesaba el tercer idioma. También se reiniciaron contenedores ajenos al ensayo. La causa no se pudo determinar: `deploy` no tiene permiso para leer el journal del kernel. Esta ejecución no da un tiempo total ni demuestra que el gestor causase el reinicio. No se repitió la misma carga larga sin conocer la causa.

PostgreSQL de producción recuperó WAL y volvió a aceptar conexiones; su puntero siguió en la captura 2. En el clon, la transacción `COPY` activa se revirtió al reiniciar: quedaron 387.110 filas staged de dos idiomas y una ejecución `running`. `recover_interrupted()` marcó la ejecución interrumpida, vació staging y lo redujo a 16.384 bytes físicos; el puntero siguió en 2. Esta caída involuntaria verificó la recuperación después de una interrupción durante `COPY` sobre datos reales.

La publicación acotada de 13 idiomas con `fr` reempaquetado y los otros 12 originales idénticos tardó **124,24 s**. Pasó de la captura 2 a la 3; el SHA-256 de `fr` cambió y los otros 12 se conservaron. Coincidieron recuentos, esquemas y una muestra histórica de cada idioma. Hubo cero eventos, `stage_row` quedó vacía y ocupó 16.384 bytes físicos. La fase de publicación duró 30,86 s. Este caso no representa 13 ZIP nuevos.

Una segunda captura con rutas nuevas y los 13 bytes idénticos tardó **15,37 s**. Pasó de la captura 3 a la 4 con cero eventos y staging vacío. Esta vía rápida depende de igualdad SHA-256 y presencia vigente por idioma. No sustituye la medición de una versión real nueva.

La meta provisional de 15 minutos se cumple en estos dos casos acotados. No hay tiempo total validado para 13 archivos distintos: su prueba quedó interrumpida por la caída del host. En las pasadas de cuatro idiomas, el staging secuencial tuvo mediana de 298,46 s; la lectura y `COPY` de todos los idiomas seguirían siendo el trabajo dominante si Bungie reempaqueta el corpus entero. No se extrapola una duración total a partir de cuatro idiomas.

## Matriz de aceptación

| Caso | Evidencia | Resultado |
| --- | --- | --- |
| Rutas nuevas, 13 archivos idénticos | Capturas 3 y 4 del clon | 15,37 s; 13 idiomas, cero eventos, staging vacío. |
| ZIP distinto, JSON idéntico | Capturas 2 y 3 del clon; `test_repackaged_archive_is_processed_without_false_changes` | 124,24 s con un idioma procesado; cero eventos. |
| Cambio de objeto, desaparición y reaparición | `test_atomic_snapshots_history_and_reappearance` | Clasificación y consulta histórica correctas en PostgreSQL desechable. |
| Idioma nuevo, retirado y reaparecido | `test_new_language_is_published_and_history_keeps_old_language_set` | Conjunto de idiomas y eventos correctos. |
| ZIP inválido tras otro idioma staged | `test_invalid_archive_after_staging_preserves_pointer` | Puntero anterior, ejecución fallida, staging vacío. |
| Falta de espacio tras staging | `test_low_disk_after_staging_preserves_pointer_and_reclaims_space` | Puntero anterior, ejecución fallida, staging vacío. |
| Fallo antes del commit | `test_stage_cleanup_rolls_back_with_failed_publication` | Puntero anterior; rollback de la limpieza y posterior recuperación. |
| Interrupción real durante `COPY` | Reinicio del mini PC y recuperación del clon | 387.110 filas retiradas; puntero 2 conservado. |
| Error de stderr después de commit | `test_metric_write_failure_after_commit_keeps_run_published` | Captura y ejecución siguen publicadas. |
| 13 ZIP reempaquetados | Ensayo interrumpido por caída del host | Tiempo total y estabilidad sin verificar. |

La suite final ejecutó 33 pruebas con cero fallos en PostgreSQL exclusivo de pruebas. Las pruebas sintéticas no sustituyen una actualización real de Bungie.
