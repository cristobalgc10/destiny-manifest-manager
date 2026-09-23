# Ensayo completo de 13 idiomas, 23 de septiembre de 2026

## Objetivo y aislamiento

Medir una actualización que obliga a procesar los 13 idiomas de Bungie, comprobar `progress` durante la carga y verificar publicación e histórico. Se usó `docker --context docker-minipc` y el commit `ae0fd7c` en un proyecto Compose desechable (`manifestfullrehearsal`). PostgreSQL y datos del gestor tenían volúmenes exclusivos, sin puertos publicados. Los originales de producción se montaron **solo lectura**. Un volcado lógico de producción se verificó por SHA-256 (`ee430f0a9f76d0e5080ee07f840d160b4e037937d4aab60b4e41bdd72b9d901c`) antes de restaurarlo. El clon partió de captura 2, 13 idiomas y 2.516.197 presencias. Producción conservó captura 2 durante y después del ensayo.

Los 13 ZIP de entrada se copiaron y recibieron un comentario ZIP distinto. Cada SHA-256 resultante difirió del original, mientras los bytes SQLite y las definiciones se mantuvieron. Esto fuerza lectura, validación, canonización y `COPY` de todos los idiomas, sin simular cambios lógicos de una nueva versión Bungie ni un cambio en la compresión de los archivos. No se descargaron datos de Bungie.

El clon limitó PostgreSQL y gestor a 2 GiB de RAM y 1,5 CPU **cada uno**. La causa del reinicio previo del mini PC sigue sin determinarse; PostgreSQL de producción había recuperado WAL y no mostró `OOMKilled`. Estos límites reducen impacto en otros servicios, pero el tiempo no representa una ejecución sin límites. Preparación, volcado, transferencia y restauración no se incluyen en el tiempo de importación.

## Resultado

La importación comenzó a las 17:40:22 UTC y terminó a las 17:56:56 UTC: **994,05 s (16 min 34 s)**. Se publicó la captura 3 del clon. `progress` mostró la fase `copy` en curso desde otra sesión, mientras el puntero seguía en la captura 2. Al terminar, las 13 fases `copy` sumaron 2.516.197 filas y ninguna quedó `running`, `failed` ni `interrupted`.

| Fase | Tiempo acumulado |
| --- | ---: |
| Conservación de los 13 originales (`keep_original`) | 21,68 s |
| Inspección de los 13 ZIP/SQLite (`inspect`) | 51,37 s |
| Lectura, canonización y `COPY` de 2.516.197 filas | **786,14 s (13 min 6 s)** |
| Publicación global (`publish`) | 93,44 s |
| Dentro de publicación: validación | 18,20 s |
| Dentro de publicación: comparación | **73,21 s** |
| Dentro de publicación: inserción de revisiones | 0,00 s; cero revisiones nuevas |
| Dentro de publicación: commit | 0,23 s |

Los tiempos de validación, comparación, inserción y commit están **dentro** de los 93,44 s de publicación; no deben sumarse otra vez. La fase `copy` incluye lectura y canonización, además del envío a PostgreSQL. Por idioma, `copy` tardó entre 52,48 s (`ja`) y 78,77 s (`de`). El límite provisional de 15 minutos se excedió por 94,05 s en estas condiciones. La prueba anterior de 13 ZIP distintos terminó por reinicio del host y no aportó tiempo comparable; la línea base de 65 minutos usó una implementación y condiciones de caché distintas.

## Comprobaciones y recursos

- El clon terminó con captura 3, 13 `capture_source`, **cero** `change_event`, 2.516.197 presencias vigentes y `stage_row` vacía (16.384 bytes físicos). Recuentos por idioma: 193.555 excepto `zh-chs` y `zh-cht`, con 193.546 cada uno.
- `manifest-manager verify --capture 3` comprobó los 13 originales y devolvió cero fallos. Sus bytes sumaron 499.921.782. PostgreSQL del clon ocupó 4.798.699.187 bytes después de publicar; el volcado lógico eliminó bloat previo, por lo que este tamaño no debe compararse directamente con el de producción.
- Muestras de `docker stats` durante la carga: máximo observado de aproximadamente 430 MiB en PostgreSQL y 314 MiB en el gestor, ambos bajo 2 GiB. El mínimo de espacio libre **observado** fue 88,1 GiB; al final había 97.752.129.536 bytes libres. No son máximos/mínimos continuos, solo muestras. Ningún contenedor del clon registró OOM ni reinicio.
- Producción mantuvo puntero en captura 2 y dos capturas totales. El ensayo no modificó su catálogo ni sus originales.

## Conclusión y límites

La ruta optimizada completó los 13 idiomas y publicó atómicamente sin falsos cambios. `COPY` domina el tiempo; más paralelismo no está justificado por el ensayo anterior de dos workers (mejora mediana de 4,98 % con cuatro idiomas). La estabilidad de una actualización real con contenido nuevo y la causa del reinicio anterior aún requieren observación. Este ensayo cumple la comprobación funcional completa; no demuestra que toda actualización real tarde menos de 15 minutos.
