# Ensayo final de 13 idiomas en VPS · 2026-09-24

## Método

Se probó el código del gestor vigente en `main` (`9c5ade1`; sin cambios posteriores de código) en Contabo Cloud VPS 4: 4 vCPU, 8 GiB RAM, 100 GB SSD. Se ejecutaron dos proyectos Docker aislados, cada uno con PostgreSQL 17 y un gestor propios. Ambos se restauraron desde el volcado verificado de producción (captura 2, 13 idiomas, 2.516.197 revisiones) y recibieron una copia de los 13 originales. Se cambió solo el comentario ZIP de cada archivo de entrada: SHA-256 distinto, SQLite y definiciones iguales. Esto obliga a leer, validar, canonizar y enviar las 2.516.197 filas a PostgreSQL, sin crear revisiones nuevas. No se descargó una nueva versión de Bungie.

El primer proyecto limitó PostgreSQL y gestor a **1,5 CPU y 2 GiB cada uno**, como el [ensayo anterior del mini PC](2026-09-23-full-13-locale-rehearsal.md). El segundo partió de otra restauración de captura 2 y no fijó límites de contenedor. Cada cronómetro comenzó al ejecutar `import-local` y terminó al salir; excluye preparación, empaquetado ZIP y restauración. Docker Stats tomó muestras cada 10 segundos. Producción siguió operativa y separada; su puntero permaneció en captura 2.

## Tiempos

| Ensayo | Total | `copy` de 2.516.197 filas | `inspect` | `publish` | `compare` dentro de `publish` |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mini PC anterior, 1,5 CPU y 2 GiB por contenedor | **994,05 s** (16 min 34 s) | 786,14 s | 51,37 s | 93,44 s | 73,21 s |
| VPS, mismos límites | **420,47 s** (7 min 00 s) | 340,91 s | 27,88 s | 47,96 s | 44,04 s |
| VPS, sin límites explícitos | **402,16 s** (6 min 42 s) | 333,66 s | 27,88 s | 36,55 s | 33,30 s |

Con los mismos límites, el ensayo del VPS tardó **57,7 % menos** que el del mini PC (2,36 veces más rápido). Sin límites explícitos tardó **59,5 % menos** (2,47 veces más rápido). Quitar los límites en el VPS recortó solo 18,31 s (4,4 % del tiempo limitado). `copy` sigue dominando. Las fases `compare`, validación, inserción y commit están incluidas en `publish`; no se suman de nuevo al total.

## Datos y recursos

- En ambos clones se publicó captura 3 con 13 idiomas, 13 originales verificados sin fallos, cero `change_event`, cero revisiones nuevas, 2.516.197 presencias vigentes y `stage_row` vacía. El puntero de producción siguió en 2. PostgreSQL y gestor de ambos clones registraron cero reinicios y cero `OOMKilled`.
- Con límites: 35 muestras sin error; máximo observado de PostgreSQL 1,72 GiB y del gestor 173 MiB; mínimo observado de espacio libre 73.900.003.328 bytes.
- Sin límites: 34 muestras sin error; máximo observado de PostgreSQL 3,59 GiB y del gestor 542 MiB; mínimo observado de espacio libre 66.078.965.760 bytes. El primer clon aún ocupaba unos 7,4 GB durante esta prueba; el mínimo es conservador respecto a un VPS sin clones. Después de retirar ambos proyectos y sus datos, el VPS volvió a unos 81 GB libres.
- En el VPS, 52 pruebas Django y 43 del gestor pasaron en un proyecto PostgreSQL exclusivo. `makemigrations --check --dry-run` no halló cambios. `check --deploy` solo advirtió que HSTS no incluye todos los subdominios ni preload, opciones mantenidas desactivadas deliberadamente. El inicio de sesión público terminó en `/admin/` con HTTP 200 y `verify` operativo comprobó 15 originales sin fallos.
- Después de retirar los clones y limpiar el mini PC, el sondeo horario de las 13:00 UTC terminó `succeeded` a las 13:00:06 UTC. El puntero operativo siguió en la captura 2; PostgreSQL, trabajador y portal continuaron activos.

## Alcance de la comparación

Los ensayos reproducen la **ruta completa de lectura y publicación sin cambios lógicos**. No miden una versión de Bungie con definiciones nuevas, coste de inserción e indexación de revisiones nuevas, descarga ni más de 13 idiomas. El código actual añade el índice de nombres y portal respecto al commit del ensayo del mini PC; las condiciones de caché y demás cargas del host también difieren. Por eso los cocientes describen estos ensayos, no una ganancia atribuible solo al hardware ni un tiempo garantizado para futuras actualizaciones.

Los dos proyectos de benchmark se retiraron tras comprobar resultados. La base y los originales operativos no se modificaron. El mini PC dejó de alojar contenedores, datos e imágenes etiquetadas de este proyecto; el respaldo externo verificado del instante del cambio queda en el portátil. Falta automatizar copias externas de capturas futuras y observar una actualización real de Bungie.
