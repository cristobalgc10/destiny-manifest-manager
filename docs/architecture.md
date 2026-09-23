# Arquitectura actual

**IMPLEMENTADO.** Python 3.11+, CLI síncrona, biblioteca estándar, `psycopg` 3 y PostgreSQL 17 en Compose. Los módulos se separan por responsabilidad, pero no existe estructura Clean/DDD con capas `domain/application/infrastructure`, Pydantic, SQLAlchemy async ni Alembic. El esquema está en `SCHEMA_SQL` de [`store.py`](../manifest_manager/store.py), aplicado al arrancar mediante `CREATE ... IF NOT EXISTS`. No hay migraciones versionadas.

| Componente | Límite real |
| --- | --- |
| [`cli.py`](../manifest_manager/cli.py) | Argumentos, sondeo al iniciar y cada hora en minuto 17 UTC, bloqueo, consultas y salida JSON o stderr. |
| [`source.py`](../manifest_manager/source.py) | API de Bungie, validación de metadatos/URL, descarga y originales por SHA-256 e idioma. |
| [`archive.py`](../manifest_manager/archive.py) | Descomprime ZIP con SQLite, `quick_check`, descubre tablas y calcula digest canónico con una apertura SQLite por idioma procesado. |
| [`runner.py`](../manifest_manager/runner.py) | Coordina sondeo/importación local, reserva de disco, reutilización por SHA dentro del idioma, staging y publicación. |
| [`store.py`](../manifest_manager/store.py) | Esquema, staging, comparación por conjuntos, revisiones, presencias, eventos, puntero vigente y consultas PostgreSQL. |
| [`diff.py`](../manifest_manager/diff.py) | Diferencias recursivas de campos para CLI. |

```mermaid
flowchart LR
  B[Bungie Manifest API] --> C[CLI y runner]
  C --> S[source: originales por idioma]
  S --> A[archive: ZIP y SQLite]
  A --> P[store: staging y publicación]
  S --> F[(archives/ por idioma)]
  P --> D[(PostgreSQL)]
  D --> Q[CLI: status, get, changes, diff]
```

## Flujo efectivo

1. `run` inicia un sondeo y lo repite cada hora en minuto 17 UTC; `poll` lo ejecuta una vez. `fetch_metadata` llama `GET /Platform/Destiny2/Manifest/` con `X-API-Key` y lee `Response.version` y **todas** las rutas de `mobileWorldContentPaths`. No se presupone una hora oficial de Bungie.
2. Si coinciden versión y mapa de rutas de la última captura publicada, no importa. Cambiar versión, ruta o conjunto de idiomas desencadena **captura completa de todos los idiomas anunciados**, incluso con la misma versión Bungie. Esta cobertura total es decisión vigente. CLI toma bloqueo asesor de PostgreSQL y marca ejecuciones `running` anteriores como `interrupted`.
3. Comprueba espacio libre y conserva cada `.content` en `archives/<locale>/<sha256>.content`. Si SHA-256 y presencia vigente coinciden con la captura anterior **del mismo idioma**, reutiliza recuentos y esquema validados; sigue creando `capture_source` nuevo. Si no, abre SQLite una vez, verifica `quick_check`, tabla/clave/JSON y carga filas a `stage_row` mediante `COPY`. `import-local` usa la misma ruta para los archivos indicados.
4. Procesa staging secuencialmente. Se ensayaron dos procesos independientes, pero la mediana mejoró solo un 5 % en el mini PC; no se incorporó ese código. Consulta [medidas](performance/2026-09-23-import-benchmark.md).
5. `publish` exige todos los idiomas esperados, valida recuentos staged de los procesados y vuelve a comprobar SHA-256 de todos. Una transacción calcula diferencias por conjuntos, inserta solo revisiones necesarias, actualiza intervalos y eventos, escribe `capture_source` de todos los idiomas, mueve `catalog_pointer` y limpia `stage_row` con `TRUNCATE`. Antes de comparar ejecuta `ANALYZE stage_row` y fija `work_mem=64MB` **solo en esa transacción**. El fallo antes del commit no cambia el catálogo visible.
6. Un error marca `import_run` como `failed` y la siguiente ejecución puede reintentar. No hay comando de rollback del puntero ni reversión automática. El README explica restauración mediante volcado y originales.

`import_run.status` usa `running`, `published`, `failed`, `interrupted`; no usa estados históricos `PENDING`, `DOWNLOADING`, `PROCESSING`, `COMPLETE`. `import_phase` conserva el avance por idioma y fase mediante una segunda conexión: permanece visible mientras la transacción del catálogo sigue abierta. `progress [run_id]` consulta el último intento o el indicado. Los logs son `print` de JSON y errores a stderr; no hay framework de logging ni alertas Telegram/Discord. Los consumidores implementados son comandos CLI; API/web quedan fuera del repositorio. Consulta [ADR-0007](adr/0007-persisted-import-progress.md).

## Persistencia y despliegue

El esquema contiene `capture` (secuencia local y versión Bungie), `capture_source` (idioma, ruta, SHA-256, tamaño, recuentos y esquema), `revision` (JSON y digest, único por idioma/tipo/clave/digest), `presence` (intervalos), `change_event`, `catalog_pointer`, `import_run`, `import_phase` y `stage_row`. Revisiones iguales pueden reutilizarse **dentro de un idioma**; no se comparten entre idiomas. La versión del procesador no se persiste. Consulta [dominio](domain.md) y [ADR-0004](adr/0004-version-model-open.md).

[`compose.yaml`](../compose.yaml) monta el mismo directorio del host en gestor y PostgreSQL; [`Dockerfile`](../Dockerfile) instala el paquete. [`compose.test.yaml`](../compose.test.yaml) crea PostgreSQL de prueba. No existe workflow CI/CD. El README documenta mini PC, medidas de capacidad, backup y restauración; son observaciones de una instalación, no garantía de capacidad futura.
