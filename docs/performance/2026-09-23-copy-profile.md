# Perfil exploratorio de `COPY`, 23 de septiembre de 2026

## Objetivo y aislamiento

Separar el coste de leer y canonizar SQLite, serializar JSON para PostgreSQL y escribir en `stage_row`. Se utilizó el ZIP real `es` de la captura vigente, con SHA-256 `355c51b8144dc81b3550b855ee0294285ced9008db0d42c80edb5f58c4f6fc3f` y 193.555 registros. El archivo se montó solo lectura desde `/srv/destiny-manifest/archives`. El proyecto Compose desechable `manifestcopyprofile` tenía PostgreSQL y volumen temporal exclusivos, sin puertos publicados. Gestor y PostgreSQL tuvieron límites de 2 GiB y 1,5 CPU cada uno, como el [ensayo completo](2026-09-23-full-13-locale-rehearsal.md).

Cada pasada abrió y verificó el ZIP, pero los tiempos de la tabla siguiente empiezan después de esa inspección. Se comprobó el recuento almacenado antes de vaciar la tabla de ensayo. Los contenedores y volúmenes aislados se eliminaron tras medir. No se escribió en la base ni en los originales de producción.

## Medidas

| Pasada | Trabajo medido | Tiempo |
| --- | --- | ---: |
| Productor sin PostgreSQL | Iterar `ArchiveReader.rows()` | 13,15 s |
| Ruta vigente | `Store.stage_rows()` hacia `stage_row`, con clave primaria | 63,74 s |
| Ruta vigente instrumentada | Misma secuencia de operaciones, con temporizadores por fila | 74,48 s |
| Tabla normal sin clave primaria | `COPY` y serialización iguales | 49,54 s |
| Tabla `UNLOGGED` con clave primaria | `COPY` y serialización iguales | 55,48 s |
| Tabla normal sin clave primaria, segunda pasada | `COPY` y después índice único equivalente | 40,57 + 0,85 = 41,42 s |

En la pasada instrumentada, obtener la siguiente fila consumió 24,08 s, serializar `body` y `columns` 8,78 s y llamar a `copy.write_row()` 34,75 s. Los 6,87 s restantes abarcan control del bucle, apertura/cierre de `COPY`, transacción y temporización. `ArchiveReader` atribuyó 21,35 s de los 24,08 s a análisis JSON, construcción de columnas y digest. En la pasada sin PostgreSQL, atribuyó 11,62 s de 13,15 s a ese trabajo. Por tanto, los tiempos de producción dependen también de la contención de CPU y no son una constante independiente.

`write_row()` incluye adaptación de psycopg, transferencia y posibles esperas de PostgreSQL; este instrumento no separa esos costes. La instrumentación añadió alrededor de 11 s frente a la ruta vigente, con condiciones de caché y carga no idénticas. Los tiempos de las variantes tampoco son pares controlados: se ejecutaron en orden y la segunda carga sin clave primaria tardó 9 s menos que la primera. No se deben extrapolar porcentajes a 13 idiomas ni prometer un tiempo final a partir de estas pasadas.

## Lectura y siguiente prueba

Mantener el índice único durante cada inserción tiene coste apreciable. Cargar sin índice y construirlo después parece prometedor; el índice posterior tardó 0,85 s para este idioma. `UNLOGGED` también redujo el tiempo de una pasada, pero requiere comprobar recuperación tras caída. En ambos casos debe conservarse la detección de claves duplicadas y la publicación atómica. Quitar la clave primaria sin sustituir su validación no cumple el contrato actual.

Siguiente experimento: implementar la estrategia de índice posterior en un clon aislado y comparar, con orden alternado y varias repeticiones, contra la ruta vigente sobre los mismos ZIP y límites. La prueba decisiva debe cubrir los 13 idiomas, el tiempo total de importación, recuentos, duplicados, errores interrumpidos, reconstrucción histórica y ausencia de falsos cambios. Si la mejora se confirma sin perder garantías, registrar la decisión de esquema y recuperación en un ADR antes de adoptarla.

**Seguimiento:** la [comparación de los 13 idiomas](2026-09-23-stage-index-ab.md) no confirmó la mejora: cargar sin índice y construirlo después tardó 36,12 s más. Se descartó el cambio de esquema sin ejecutar una publicación con esa alternativa.
