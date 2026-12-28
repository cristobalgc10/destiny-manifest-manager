# Lectura pública: antes y después · 2026-12-28

Medidas de [ADR-0023](../adr/0023-public-read-path.md). «Antes» es el código de `ef9b1d9`; «después», esta rama.

## Método

Réplica local con PostgreSQL 17: 96 días de observaciones reales (65.580 inventarios de vendedor, 828.053 ventas) y tres capturas reales del Manifest en `es` y `en`. Los dos códigos se midieron en el mismo equipo, uno detrás de otro y con la base en caliente.

Las rutas se midieron en un solo proceso. La columna «después» es la mediana de 7 repeticiones con las definiciones ya recordadas; «primera visita» es la primera lectura de esa página en el proceso.

## Por ruta

| Ruta | Consultas antes → después | Antes | Después | Primera visita |
| --- | ---: | ---: | ---: | ---: |
| Portada | 158 → 9 | 261 ms | 48 ms | 863 ms |
| Actividades | 102 → 5 | 135 ms | 18 ms | 17 ms |
| Agenda | 9 → 9 | 64 ms | 48 ms | 52 ms |
| Calendario de diciembre | 352 → 6 | 312 ms | 20 ms | 34 ms |
| Vendedores, página 9 | 207 → 7 | 295 ms | 34 ms | 57 ms |
| Vendedor con muchas ofertas (Tess Everis) | 12 → 8 | 183 ms | 52 ms | 163 ms |
| Historial de ese vendedor | 10 → 8 | 1.962 ms | 83 ms | 105 ms |
| Xûr | 12 → 8 | 54 ms | 17 ms | 19 ms |
| Historial de Xûr | 10 → 8 | 164 ms | 34 ms | 35 ms |
| Búsqueda «casco» | 33 → 4 | 60 ms | 6 ms | 86 ms |
| Cambios de una actualización | 5 → 4 | 126 ms | 81 ms | 376 ms |
| Catálogo de armas | 4 → 4 | 48 ms | 29 ms | 32 ms |
| Casco con 1.351 definiciones (Corazacráneos Infranqueable) | 47 → 11 | 634 ms | 67 ms | 336 ms |
| Arma (Conejo de Jade) | 45 → 11 | 402 ms | 32 ms | 40 ms |
| Moneda extraña | 12 → 7 | 228 ms | 29 ms | 93 ms |
| Reconfigurar estilo, la peor ficha encontrada | 7.825 → 9 | 18.700 ms | 22 ms | 693 ms |
| Comparar ese casco entre dos capturas | 8 → 8 | 1.258 ms | 117 ms | 229 ms |
| Historia de ese casco | 6 → 6 | 64 ms | 26 ms | 79 ms |
| Sitemap de vendedores | 13 → 2 | 44 ms | 11 ms | 12 ms |

La primera visita de la portada incluye el arranque del proceso. Ninguna página de las pruebas pasa de 14 consultas.

## Con varias peticiones a la vez

Gunicorn con los dos procesos de `compose.yaml`. El portal y PostgreSQL comparten 2 CPU, y el cliente usa otras. Mezcla de fichas de objeto y de vendedor, historiales y directorios, casi siempre distintos.

| Ensayo | Antes | Después |
| --- | --- | --- |
| 30 a la vez, recién arrancado | 4,5 s hasta servirlas todas | 1,2 s |
| 30 a la vez, en marcha | 3,0 s | 0,5–0,9 s |
| 20 por segundo durante 25 s | sin medir: en la ráfaga sirvió 10 por segundo | p95 0,16 s; 0,56 s mientras se llena la memoria |
| 20 a la vez con otros 6 procesos ocupando las mismas 2 CPU | 33 de 40 pasan de 5 s | 0 de 60 pasan de 5 s; la última tarda entre 1,9 y 4,6 s |

En 1.072 peticiones seguidas, el p95 de cada ruta quedó por debajo de 400 ms: 172 ms en objetos, 56 ms en vendedores y 96 ms en historiales. En las 501 primeras tras arrancar, el de objetos fue de 478 ms.

## En producción

### Las mismas páginas, de una en una

El mismo día se guardaron 101 respuestas del portal anterior y, dos minutos después de desplegar el nuevo, se pidieron otra vez las mismas, de una en una. En total tardaron 120 s antes y 10,7 s después.

| Ruta | Mediana antes → después | Máximo antes → después |
| --- | ---: | ---: |
| Fichas de objeto | 871 → 92 ms | 39.430 → 854 ms |
| Historiales de vendedor | 396 → 72 ms | 2.139 → 143 ms |
| Fichas de vendedor | 278 → 46 ms | 621 → 551 ms |
| Directorio de vendedores | 827 → 96 ms | 1.882 → 165 ms |
| Calendario | 542 → 39 ms | 2.406 → 48 ms |
| Portada | 1.938 → 131 ms | 2.709 → 179 ms |
| Búsqueda | 508 → 37 ms | 1.639 → 91 ms |
| Comparación entre capturas | 864 → 86 ms | 1.683 → 392 ms |

El contenido fue el mismo en 97. Las otras cuatro son páginas del directorio de vendedores: muestran las mismas ofertas, pero ahora con todas las clases que las ven. Antes podía faltar alguna, porque el orden no estaba definido.

Solo una ruta salió más lenta: el JSON original de un objeto pasó de 47 a 63 ms, con una única petición.

### Con tráfico real

En los 25 primeros minutos no se cumplieron los dos objetivos de p95:

| Medida | Objetivo | Resultado |
| --- | ---: | ---: |
| p95 de las fichas de objeto | menos de 400 ms | 820 ms |
| p95 de los historiales de vendedor | menos de 400 ms | 430 ms |
| p95 de las fichas de vendedor | menos de 400 ms | 252 ms |
| p95 del primer minuto de la hora | menos de 1 s | 1,4 s |
| Respuestas de más de 5 s | menos del 0,1 % | cumplido |

En ese primer minuto hubo un error 503: la consulta que lee las definiciones de una ficha grande superó su límite de 5 s. Minutos después, la misma consulta tardó 0,2 s.

Influyen dos causas. La memoria del portal estaba a medio llenar, así que muchas fichas se leían por primera vez. Además, la CPU estaba saturada, sobre todo por procesos ajenos a este proyecto: una instrucción trivial llegó a tardar 200 ms.

## Las respuestas no cambian

Se compararon 338 rutas reales con las del código anterior y las 338 dieron el mismo contenido. Para poder comparar se fijó en el código anterior el orden de las listas, que no estaba definido, y las fuentes de cada objeto se compararon sin tener en cuenta su orden. Las ventas reconstruidas desde `LiveInventoryVersion` coinciden con las 828.053 de `LiveSale`.

## Costes

- **Índices:** 1,4 MB, 0,2 MB y 0,9 MB. Crearlos en la réplica tardó unos 4 s.
- **Importación:** los dos índices de `revision` añaden 0,6 s a una importación completa de `es` y `en`. Los demás idiomas no entran en ellos.
- **Memoria:** unos 26 MB por proceso con 14.000 definiciones recordadas y unos 55 MB con el máximo de 30.000.

## Límites

- La réplica solo tiene dos idiomas. En producción las tablas del Manifest son mayores y las lecturas en frío, más lentas.
- El ensayo de CPU escasa imita el primer minuto de cada hora, pero no lo reproduce.
- La medida con tráfico real cubre solo 25 minutos. Hay que repetirla con un día completo mediante `scripts/latency_report.py`, que lee el registro de tiempos del portal. Ese registro no incluye la espera hasta que un proceso queda libre.
- No se midieron las descargas de `/api/public/exports/`, que sirve el mismo portal.
