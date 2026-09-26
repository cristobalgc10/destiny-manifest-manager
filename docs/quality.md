# Calidad y pruebas

## Gates automatizados existentes

| Área | Evidencia | Ejecución |
| --- | --- | --- |
| Metadatos, URL, originales, ZIP/SQLite, JSON, tablas nuevas, diferencias y CLI | [`test_source.py`](../tests/test_source.py), [`test_manifest.py`](../tests/test_manifest.py), [`test_cli.py`](../tests/test_cli.py) | `python -m unittest discover -s tests -v` |
| Idiomas independientes, fallo de idioma y captura con misma versión | [`test_runner.py`](../tests/test_runner.py) con almacén simulado | Mismo comando, sin red ni PostgreSQL |
| Publicación e histórico, recuentos, idioma incompleto, reconstrucción, cambios de idiomas, reutilización, ZIP reempaquetado, rollback y falta de espacio | [`test_store.py`](../tests/test_store.py) | Requiere `TEST_DATABASE_URL` hacia PostgreSQL **exclusivo de pruebas**. Cada prueba ejecuta `TRUNCATE ... RESTART IDENTITY CASCADE`. Nunca usar base con datos que deban conservarse. |

[`compose.test.yaml`](../compose.test.yaml) y [`Dockerfile.test`](../Dockerfile.test) proporcionan base y contenedor de pruebas. El 23 de septiembre de 2026 se ejecutaron 33 pruebas en `docker-minipc` contra el proyecto desechable `manifestperf_test` (0 fallos). No hay CI, lint, comprobación de tipos ni gate de build configurados.

Ese mismo día se repitió la suite completa sobre el código vigente en el proyecto desechable `manifeststagefinal`: **41 pruebas, 0 fallos**, con PostgreSQL exclusivo. La base y los contenedores del ensayo se eliminaron después.

Antes del despliegue se añadió una regresión: `progress` consulta una base antigua sin `import_phase` sin ejecutar DDL. La suite en `manifestcompat` terminó con **42 pruebas, 0 fallos**.

## Gates manuales actuales

- `manifest-manager verify` compara SHA-256 de originales registrados; `inspect` informa tablas, recuentos y esquemas sin PostgreSQL.
- `status`, `snapshots` y `capacity` permiten inspeccionar publicaciones, fallos y espacio. El README registra una importación real de 13 idiomas y prueba de restauración; son medidas históricas, no gates automáticos.
- Revisar `git diff`, pruebas aplicables y capacidad antes de publicar versión nueva.
- Cada importación emite una línea JSON por fase en stderr con `run_id`, idioma, duración, filas, bytes y resultado. Las fases iniciales incluyen conservación/descarga, inspección, `COPY`, validación, inserción de revisiones, comparación, limpieza y commit. No se registran JSON del Manifest ni credenciales.
- `progress [run_id]` consulta `import_phase`, que persiste inicio y fin de fases por una conexión independiente abierta bajo demanda. Las pruebas PostgreSQL comprueban visibilidad durante una transacción abierta, conservación tras reconectar, recuperación de una fase interrumpida, error de fase y publicación correcta si falla la conexión diagnóstica o su escritura después del commit.
- La emisión de métricas es tolerante a errores de escritura en stderr: si falla, la importación conserva su resultado y `import_run` no se marca fallida tras un commit válido. Una prueba PostgreSQL fuerza el fallo justo al emitir la métrica `commit`.
- La limpieza de `stage_row` usa `TRUNCATE` dentro de la transacción de publicación o recuperación y devuelve espacio físico. Los tests PostgreSQL comprueban rollback del puntero y de staging ante fallo posterior a la limpieza.

## Deseados, aún sin automatizar

- Prueba de extremo a extremo contra nueva versión real Bungie, incluida caída durante importación y recuperación.
- Comprobación independiente de consistencia de versión/idiomas y consultas históricas tras fallo parcial.
- Ensayo periódico de backup en otro equipo y restauración; medir crecimiento y duración con dos versiones reales.
- CI, lint y type checking, si se aprueban como gates.

El código valida `quick_check`, esquema, JSON, recuentos, SHA-256 y publicación transaccional. La suite sin PostgreSQL no prueba commit ni consultas reales. La suite PostgreSQL usa datos sintéticos y no demuestra capacidad ni tiempos de producción.

## Portal administrativo

**IMPLEMENTADO:** `python manage.py test admin_portal.operations` en PostgreSQL exclusivo de pruebas cubre acceso, horario y cambios de hora, cola/trabajador, panel, búsqueda histórica, explorador, cifrado y avisos Telegram, limitación de intentos, bootstrap del administrador y rol restringido. `python manage.py makemigrations --check --dry-run` comprueba migraciones. Los tests de integración Django crean `test_manifest` y las tablas del gestor mediante `Store.initialize()`; `TransactionTestCase` y el helper de pruebas limpian las tablas **solo en esa base desechable**. No apuntes `DATABASE_URL` de Compose de pruebas a producción.

El ensayo en un clon de datos reales debe medir tamaño de `definition_search`, backfill y latencia de búsqueda antes del despliegue operativo. `python manage.py check --deploy` debe ejecutarse con secretos fuertes y ajustes de HTTPS de un entorno de prueba. Las advertencias de HSTS para subdominios y preload se evaluarán al definir el dominio y proxy públicos; no se activan por defecto para el acceso local.

**Verificado el 24 de septiembre de 2026 en el VPS:** 52 pruebas Django y 43 del gestor sin fallos en Compose aislado; migraciones sincronizadas; acceso público con inicio de sesión real y `verify` de 15 originales sin fallos. `check --deploy` mostró solo `security.W005` y `security.W021`: HSTS para todos los subdominios y preload siguen desactivados deliberadamente. Dos [ensayos completos de 13 idiomas](performance/2026-09-24-vps-13-locale-benchmark.md) publicaron en clones sin cambiar producción. Telegram real y una actualización posterior de Bungie con revisiones nuevas siguen sin ensayo.

## Portada pública de esta rama

`python manage.py test admin_portal.operations.tests.test_public_home` cubre la proyección permitida sin conectar PostgreSQL: fuente antigua, variantes por clase, agrupación de hitos, nombres ausentes y contrato HTTP. `public_prototype/` usa `npm test`, `npm run check` y `npm run build` para reglas de destacados, resets, lectura de API y compilación. Se revisaron la portada a ancho de escritorio y 390 px y las fichas de actividad y vendedor con un servidor de datos **sintéticos**. Estas verificaciones no prueban el endpoint contra filas reales; antes de desplegar, repetir la suite Django completa y probar la consulta en PostgreSQL **aislado**, además de medir tiempo y tamaño de respuesta con un clon de las capturas.

La ficha e histórico de vendedores añaden `test_public_vendor.py`, `test_public_vendor_history.py` y `test_public_vendor_db.py`; esta última crea y destruye `test_<database>` y exige `DATABASE_URL` de una base desechable. El cliente añade `vendor-detail.test.js` y `vendor-load.test.js`. `npm test`, `npm run check` y `npm run build` cubren carga, grupos, estados temporales y compilación. Antes de publicar, medir con observaciones reales aisladas y revisar diseño a varios anchos.
