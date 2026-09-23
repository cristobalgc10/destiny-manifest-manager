# Plan SQL de comparación del Manifest

**Entorno:** clon desechable en `docker-minipc`, PostgreSQL 17, 2 CPU y 8 GiB RAM. Restaurado desde volcado lógico de la captura 2 (13 idiomas, 2.516.197 presencias vigentes). Se insertaron en `stage_row` esas mismas 2.516.197 filas como simulación de ZIP reempaquetado sin cambios lógicos. Ninguna consulta de ensayo modificó producción.

## Observaciones

| Ensayo en el clon | Tiempo | Resultado |
| --- | ---: | --- |
| Leer identidad y digest vigente de `fr` con join `presence`/`revision` | 3,42 s | 193.555 filas. |
| Leer identidad y digest de 13 idiomas con hash join | 14,00 s | 2.516.197 filas. |
| Crear `current_digest` temporal, primer ensayo | 7,12 s | Join por conjuntos. |
| Crear índice temporal, primer ensayo | 21,39 s | Índice `(locale,type,key)`. |
| Comparar staging sin `ANALYZE stage_row`, memoria por defecto | 134,98 s | Estimó 33.664 filas frente a 2.516.197; bitmap scan con páginas imprecisas, 64 lotes de hash; cero cambios. |
| Comparar tras `ANALYZE stage_row`, 4 MB | 48,75 s; repetición 46,03 s | Seq scan de staging, 64 lotes de hash; cero cambios. |
| Comparar tras `ANALYZE stage_row`, `SET LOCAL work_mem='64MB'` | 26,08 s; repetición 36,13 s | 4 lotes de hash, aproximadamente 101 MB de memoria en ese hash; cero cambios. |
| Índice temporal con 64 MB | 11,65 s; repetición 11,68 s | Menos tiempo que los 21–23 s observados con 4 MB. |
| Insertar revisiones desde delta vacío | menos de 1 ms de ejecución SQL | Cero revisiones nuevas. |

`ANALYZE` tardó entre 4,07 y 7,47 s. La variación entre repeticiones refleja caché y competencia por I/O; estos tiempos no equivalen a una importación completa. El primer plan materializó el conjunto de identidades con 64 lotes y usó archivos temporales; el plan de 64 MB usó 4 lotes. El índice temporal es un coste fijo importante incluso cuando no cambia ninguna fila.

## Decisión aplicada al código

Ejecutar `ANALYZE stage_row` antes de comparar idiomas procesados y `SET LOCAL work_mem='64MB'` en la transacción de publicación. El cambio es local a esa transacción; no altera la configuración global de PostgreSQL ni `max_wal_size`. Mantener el límite de dos procesos para el ensayo de staging, pero no activarlos por estos resultados SQL.

## Límites

- El staging se creó mediante `INSERT ... SELECT` desde el clon, no mediante descarga, SQLite y `COPY`. La prueba representa la comparación y la inserción de revisiones, no el tiempo total de importación.
- Se ensayó un estado sin cambios lógicos. Altas masivas y revisiones nuevas necesitan medición aparte.
- El clon se calentó entre ejecuciones. Se alternaron 4 MB y 64 MB para comprobar que la ventaja de 64 MB persistía; no se atribuye toda diferencia a la configuración.
- Durante la consulta, los hashes observaron hasta unos 101 MB cada uno. Si el ensayo integral muestra presión de memoria, volver a memoria por defecto y repetir la comparación.
