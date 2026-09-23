# Comparación de índice de staging con 13 idiomas, 23 de septiembre de 2026

## Pregunta y entorno

¿Conviene cargar `stage_row` sin clave primaria y construir el índice único al terminar? El [perfil de un idioma](2026-09-23-copy-profile.md) parecía favorable, pero sus pasadas variaron mucho. Se compararon ambas estrategias con los **13 ZIP vigentes** de Bungie, montados solo lectura desde `/srv/destiny-manifest/archives` en `docker-minipc`. Cada archivo se verificó contra el SHA-256 registrado en la captura 2. El ensayo utilizó un proyecto Compose y una base PostgreSQL 17 desechables, sin puertos publicados; gestor y base tuvieron límites de 2 GiB y 1,5 CPU cada uno.

Primero se ejecutó el código vigente, que conserva la clave primaria durante los 13 `COPY`. Después se vació staging con `TRUNCATE`, se retiró la clave, se cargaron de nuevo los mismos archivos mediante `Store.stage_rows()` y se recreó la misma clave primaria. Cada pasada comprobó recuentos por archivo, total almacenado y ausencia de duplicados. La base empezó sin catálogo: **se midió staging, no publicación ni cambios históricos**. No se modificó producción. Se eliminaron contenedores y volúmenes del ensayo al finalizar.

## Resultado

| Medida | Índice durante `COPY` | Índice posterior |
| --- | ---: | ---: |
| Registros cargados | 2.516.197 | 2.516.197 |
| Idiomas | 13 | 13 |
| Lectura e inspección de ZIP | 54,48 s | 46,03 s |
| Suma de `COPY` | **832,06 s** | 838,77 s |
| Construcción de índice tras carga | 0 s | 29,42 s |
| Carga más índice | **832,06 s** | **868,19 s** |
| Pasada completa, incluidas inspección y comprobaciones | 905,28 s | 916,85 s |
| Filas duplicadas | 0 | 0 |
| Tamaño de `stage_row` antes de limpiar | 3.606.355.968 bytes | 3.507.625.984 bytes |

La estrategia propuesta tardó **36,12 s más** en carga e índice, un 4,34 % más que la vigente. La diferencia entre tiempos completos fue 11,57 s porque la segunda inspección de archivos resultó más rápida. Los tiempos por idioma variaron en ambas direcciones; esta es una única secuencia A/B, no una estimación estadística de un entorno sin carga. La mejora sugerida por el perfil de un idioma no apareció en el corpus completo. La muestra de recursos durante la segunda pasada fue 637 MiB en el gestor, 503 MiB en PostgreSQL y 96 GiB libres; no representa máximos continuos.

## Decisión

**Descartado por ahora:** retirar la clave primaria de staging durante `COPY`. En esta prueba completa fue más lento y añade estados de esquema que habría que recuperar tras caída. Se conserva el código actual. No hacen falta migración, ADR nuevo ni despliegue. El [ensayo de publicación de 13 idiomas](2026-09-23-full-13-locale-rehearsal.md) sigue siendo la evidencia de publicación atómica e histórico para la implementación vigente. Este A/B no mide nuevas versiones reales de Bungie ni demuestra un límite universal de duración.
