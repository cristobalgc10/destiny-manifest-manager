# Calidad y pruebas

La [investigación de la agenda](agenda/README.md) reúne el inventario, las fuentes,
el contraste de rotaciones y sus límites. La [auditoría inicial](agenda-4441.md) documenta la muestra histórica,
las pruebas sin red y el contraste de solo lectura del reinicio del 22 de diciembre de 2026.

## Gates automatizados existentes

| Área | Evidencia | Ejecución |
| --- | --- | --- |
| Metadatos, URL, originales, ZIP/SQLite, JSON, tablas nuevas, diferencias y CLI | [`test_source.py`](../tests/test_source.py), [`test_manifest.py`](../tests/test_manifest.py), [`test_cli.py`](../tests/test_cli.py) | `python -m unittest discover -s tests -v` |
| Idiomas independientes, fallo de idioma y captura con misma versión | [`test_runner.py`](../tests/test_runner.py) con almacén simulado | Mismo comando, sin red ni PostgreSQL |
| Registro de tiempos del portal sin datos del visitante e informe de latencia | [`test_latency_report.py`](../tests/test_latency_report.py) | Mismo comando; en Windows se omite la comprobación que usa Gunicorn |
| Publicación e histórico, recuentos, idioma incompleto, reconstrucción, cambios de idiomas, reutilización, ZIP reempaquetado, rollback y falta de espacio | [`test_store.py`](../tests/test_store.py) | Requiere `TEST_DATABASE_URL` hacia PostgreSQL **exclusivo de pruebas**. Cada prueba ejecuta `TRUNCATE ... RESTART IDENTITY CASCADE`. Nunca usar base con datos que deban conservarse. |

[`compose.test.yaml`](../compose.test.yaml) y [`Dockerfile.test`](../Dockerfile.test) proporcionan base y contenedor de pruebas. El 23 de septiembre de 2026 se ejecutaron 33 pruebas contra el proyecto desechable `manifestperf_test` (0 fallos). La CI de GitHub Actions (`.github/workflows/ci.yml`) ejecuta estas suites. La web pública sí define `npm test`, `npm run check` y `npm run build` como verificaciones locales.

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
- Ensayo periódico de restauración de copias nuevas; conviene medir crecimiento y duración con dos versiones reales.
- Ampliar las comprobaciones automáticas del gestor; la CI ya ejecuta la web (pruebas, comprobación Svelte y build).

El código valida `quick_check`, esquema, JSON, recuentos, SHA-256 y publicación transaccional. La suite sin PostgreSQL no prueba commit ni consultas reales. La suite PostgreSQL usa datos sintéticos y no demuestra capacidad ni tiempos de producción.

## Portal administrativo

**IMPLEMENTADO:** `python manage.py test admin_portal.operations` en PostgreSQL exclusivo de pruebas cubre acceso, horario y cambios de hora, cola/trabajador, panel, búsqueda histórica, explorador, cifrado y avisos Telegram, limitación de intentos, bootstrap del administrador y rol restringido. `python manage.py makemigrations --check --dry-run` comprueba migraciones. Los tests de integración Django crean `test_manifest` y las tablas del gestor mediante `Store.initialize()`; `TransactionTestCase` y el helper de pruebas limpian las tablas **solo en esa base desechable**. No apuntes `DATABASE_URL` de Compose de pruebas a producción.

El ensayo inicial en un clon midió `definition_search`, backfill y latencia antes del despliegue. `python manage.py check --deploy` requiere secretos fuertes y ajustes HTTPS de un entorno de prueba. HSTS para subdominios y preload siguen desactivados deliberadamente; consulta el resultado de la comprobación del 24 de septiembre más abajo.

**Verificado el 24 de septiembre de 2026 en un entorno Docker Compose:** 52 pruebas Django y 43 del gestor sin fallos en Compose aislado; migraciones sincronizadas; acceso público con inicio de sesión real y `verify` de 15 originales sin fallos. `check --deploy` mostró solo `security.W005` y `security.W021`: HSTS para todos los subdominios y preload siguen desactivados deliberadamente. Dos [ensayos completos de 13 idiomas](performance/2026-09-24-vps-13-locale-benchmark.md) publicaron en clones sin cambiar producción. Telegram real y una actualización posterior de Bungie con revisiones nuevas siguen sin ensayo.

## Web pública

Las pruebas de `admin_portal.operations.tests.test_public_*` cubren proyecciones permitidas, búsqueda, fichas, historial y contratos HTTP. `test_public_vendor_db.py` crea y destruye `test_<database>` y exige `DATABASE_URL` de una base desechable; nunca apuntarla a producción. En `public_prototype/`, ejecuta `npm test`, `npm run check` y `npm run build` para reglas de presentación, carga de API y compilación.

`test_public_read_path.py` protege la lectura pública ([ADR-0023](adr/0023-public-read-path.md)). Compara todas las rutas con las respuestas guardadas en `public_archive.json`, comprueba que ninguna pasa de 15 consultas ni necesita más cuando crecen las ventas, las opciones, los vendedores y los días, y repite la lectura con el rol restringido, con la memoria de definiciones llena y tras perder la conexión. Las respuestas guardadas solo se regeneran ante un cambio deliberado del contrato, con `WRITE_PUBLIC_ARCHIVE=1`.

La ficha adaptable añade `test_public_item.py`, `test_public_item_sources.py` y `test_public_item_history.py` para proyección, origen graduado, captura retirada, comparación directa/indirecta y rutas HTTP. `item-detail.test.js`, `item-evolution.test.js` y `raw-items.test.js` cubren carga v2, enlaces y JSON bajo demanda. Las pruebas aisladas no sustituyen una prueba PostgreSQL con capturas sintéticas ni la inspección visual de la ficha en móvil y escritorio.

La [medición inicial de lectura](performance/2026-09-28-item-detail-read-budget.md) registra el presupuesto provisional de las búsquedas inversas públicas y la limitación de no disponer de una base PostgreSQL aislada para integrar esta rama. La inspección visual se realizó con datos sintéticos identificados a 1440, 700, 390 y 320 píxeles.

Antes del release público, se midieron endpoints con observaciones reales en una base aislada y se probaron Xûr, Zavala y Tess en escritorio y móvil. La validación de vendedores registró 36 pruebas unitarias públicas, tres de integración con PostgreSQL aislado, 43 del cliente, comprobación Svelte y build. El despliegue comprobó las rutas reales y las cabeceras a 1440, 700, 390 y 320 px. Esas medidas corresponden a ese release; repetir las verificaciones aplicables ante cambios nuevos.
