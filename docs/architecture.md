# Arquitectura actual

**Despliegue:** PostgreSQL, trabajador del Manifest, capturador diario y portal Django se ejecutan con Docker Compose. PostgreSQL no publica puerto; el portal escucha solo en `127.0.0.1:8097`. La web SvelteKit se sirve aparte y consume `/api/public/` del portal. Consulta [ADR-0011](adr/0011-separate-vps-for-manifest.md).

**IMPLEMENTADO:** Python 3.11, PostgreSQL 17 y Docker Compose. El Manifest Manager conserva originales, revisiones e historial; el portal Django 5.2 consulta y administra el gestor y ofrece una API pública de solo lectura; trabajadores separados procesan el Manifest y capturan datos vivos tras cada reset. La web pública SvelteKit consume esa API. Las fichas de vendedores muestran inventario e historial de ofertas observadas.

```mermaid
flowchart LR
  B[Bungie] --> M[Trabajador del Manifest]
  B --> L[Capturador diario]
  A[Administrador] --> P[Portal Django]
  V[Visitante] --> S[Web SvelteKit]
  S --> P
  M --> D[(PostgreSQL)]
  L --> D
  P --> D
  M --> F[(Originales por fuente e idioma)]
  L --> F
```

| Componente | Responsabilidad implementada |
| --- | --- |
| `manifest_manager/source.py`, `archive.py` | Metadatos Bungie, descarga, originales SHA-256, ZIP/SQLite, descubrimiento de tablas y JSON completo. |
| `manifest_manager/runner.py`, `store.py` | Espacio, staging, comparación por conjuntos, revisiones, intervalos, cambios y publicación atómica. |
| `manifest_manager/cli.py` | Comandos de consulta, importación manual y sondeo; `run` horario heredado permanece para compatibilidad. |
| `manifest_manager/worker.py` | Cola persistida, horario editable, bloqueo único, reintentos y avisos posteriores al resultado. Compose ejecuta `work`. |
| `admin_portal/operations/` | Sesión, horario, estado, acciones, explorador, auditoría, Telegram y búsqueda histórica. Las peticiones HTTP no importan Manifest. |
| `admin_portal/operations/live_*`, `public_home.py`, `agenda.py`, `public_agenda.py`, `agenda_admin.py`, `public_vendor.py`, `public_vendor_history.py` | Capturas diarias y respuestas públicas con campos permitidos. La ficha de vendedor conserva categorías, procedencia y fecha exacta; el histórico pagina días. Los originales autenticados siguen privados. |
| `admin_portal/operations/public_item*.py` | Proyección pública v2 de objetos de inventario, fuentes de obtención graduadas, JSON por captura y comparación histórica paginada. |
| `admin_portal/operations/public_changes.py`, `public_item_catalog*.py` | Catálogo filtrable de armas y armaduras, páginas de cambios por actualización del Manifest y datos de sitemap. |
| `admin_portal/operations/public_db.py` | Conexión pública de solo lectura con `statement_timeout`, que cada proceso web reutiliza, y middleware que rechaza caracteres de control (`400`), responde `503` ante consultas demasiado largas y añade CORS a `/api/public/`. |
| `admin_portal/operations/public_definitions.py` | Definiciones del Manifest que muestra una página: las lee en bloque, solo con los campos necesarios, y las recuerda por revisión. Consulta [ADR-0023](adr/0023-public-read-path.md). |
| `admin_portal/operations/open_data.py`, `public_openapi_view.py`, `public_exports_view.py` | Documento OpenAPI 3.1 de la API pública y datos abiertos: exportación diaria a `DATA_DIR/exports/` servida en `/api/public/exports/`. Consulta [ADR-0020](adr/0020-open-data-and-api-docs.md). |
| `admin_portal/operations/totp.py` | Segundo factor TOTP obligatorio del portal. Consulta [ADR-0019](adr/0019-admin-totp.md). |
| `public_prototype/` | Web SvelteKit con portada, directorios, búsqueda, Calendario, catálogo `/items`, cambios `/changes`, `/developers`, feeds Atom y sitemaps, y fichas de actividades, objetos y vendedores. La ficha de objeto es adaptable y consulta el Manifest; Evolución compara capturas al abrirla. Envía CSP con nonce y cabeceras de seguridad. |
| PostgreSQL | Catálogo actual e histórico del gestor y tablas versionadas del portal. |

## Capturas y publicación

`fetch_metadata` lee versión y todas las rutas de `mobileWorldContentPaths`. Un cambio de versión, ruta o conjunto de idiomas exige una captura completa con **todos** los idiomas anunciados. Cada idioma conserva su archivo original y dataset independiente. El gestor valida SHA-256, SQLite, tablas, claves, JSON y recuentos. Reutiliza datos de un idioma solo si su original y presencia siguen vigentes; no deduplica contenidos entre idiomas.

`Store.publish` crea captura, orígenes, revisiones, intervalos, eventos e índice derivado de nombres dentro de una transacción antes de mover `catalog_pointer`. Un fallo deja el puntero anterior. `import_run` y `import_phase` muestran el progreso por fase; `published` y `catalog_pointer` confirman la publicación. `stage_row` se limpia transaccionalmente. El esquema del gestor sigue en `SCHEMA_SQL` y usa `CREATE IF NOT EXISTS`; las tablas del portal y `definition_search` usan migraciones Django versionadas. Esta distinción es una deuda de evolución del esquema del gestor, no una migración ya resuelta.

El índice `definition_search` guarda nombre, idioma, tipo y clave por `revision_id`. PostgreSQL `pg_trgm` acelera búsquedas parciales. Cada consulta cruza `presence` para seleccionar la revisión válida en la captura solicitada. El backfill por lotes incorpora revisiones previas; nuevas revisiones se indexan en la transacción de publicación si la tabla existe. Consulta [ADR-0009](adr/0009-revision-name-index.md).

Dos índices parciales de `revision`, solo en `es` y `en`, responden qué vendedores listan un objeto y qué actividades lo recompensan. Los crea `SCHEMA_SQL` y la consulta pública usa sus mismas expresiones (`VENDOR_ITEMS` y `REWARD_ITEMS` en `store.py`).

## Lectura pública

Una página usa 15 consultas como máximo, sea cual sea el número de ventas, opciones o días. Las ofertas se leen de `LiveInventoryVersion`, que guarda cada inventario distinto una sola vez; `LiveSale` es una copia que se sigue escribiendo solo para poder volver a la versión anterior. Cada proceso recuerda hasta 30.000 definiciones reducidas (unos 55 MB), porque una revisión publicada no cambia. Tras restaurar una copia de la base hay que reiniciar el portal. Consulta [ADR-0023](adr/0023-public-read-path.md) y las [medidas](performance/2026-12-28-public-read-path.md).

El portal anota la hora, el método, la ruta, el estado, el tamaño y la duración de cada respuesta, sin IP, navegador ni parámetros. `scripts/latency_report.py` resume ese registro.

## Portal y trabajador

La programación guarda zona horaria, modo, intervalos u horas locales. El valor inicial es cada hora en minuto 17 UTC. Además, desde las 16:55 UTC el trabajador pregunta cada minuto si hay una versión nueva, hasta que están las actividades del día y una consulta posterior no encuentra otro Manifest. Al publicar un Manifest y al leer o releer las actividades del día se avisa a la web (`web_notice.py`), sin datos y sin que un fallo afecte a la tarea. Tras una interrupción se programa una sola comprobación de recuperación. Las peticiones manuales crean `JobRequest`; el trabajador toma una tarea exclusiva y conserva el bloqueo de importación anterior. Reintenta errores transitorios hasta tres veces, registra un solapamiento como `skipped` y detiene errores de validación o espacio. La verificación de SHA se realiza en el trabajador, fuera del HTTP.

El portal usa plantillas renderizadas en servidor, sesión Django y CSRF. Su rol PostgreSQL solo lee tablas del catálogo y escribe las tablas administrativas necesarias; no puede mover `catalog_pointer` ni ejecutar DDL. El token Telegram se cifra con una clave de entorno ajena a la base. Los avisos se entregan después del resultado de la tarea, con clave de evento y reintentos independientes. El portal escucha en loopback y se publica por HTTPS mediante proxy; todo `/admin/` exige contraseña y código TOTP ([ADR-0019](adr/0019-admin-totp.md)). Consulta [ADR-0008](adr/0008-admin-portal-boundary.md) y [ADR-0010](adr/0010-admin-alerts-and-access.md).

## Infraestructura y límites

Compose monta el mismo directorio de datos para PostgreSQL y originales; el portal solo lee los originales del Manifest. Una avería de ese disco puede afectar a ambos, por lo que conviene mantener copias externas. El acceso administrativo usa HTTPS, proxy con cabeceras sobrescritas, host y origen CSRF explícitos. PostgreSQL no está expuesto públicamente. `/api/public/` y SvelteKit están desplegados; las listas de campos públicos se rigen por [ADR-0014](adr/0014-public-home-read-contract.md), [ADR-0015](adr/0015-public-discovery-contract.md) y [ADR-0016](adr/0016-public-vendor-history.md). El segundo factor TOTP es obligatorio desde diciembre de 2026 ([ADR-0019](adr/0019-admin-totp.md)).
