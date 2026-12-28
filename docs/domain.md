# Dominio del Destiny Manifest

Una **versión Bungie** es `Response.version`. Una **captura** (`capture.id`) es una importación publicada: varias capturas pueden compartir versión Bungie si cambian rutas o idiomas. La captura agrupa idiomas. `catalog_pointer` identifica la captura vigente.

| Concepto | Significado y estado |
| --- | --- |
| Manifest | **IMPLEMENTADO:** metadatos de Bungie con versión y rutas por idioma; el gestor conserva capturas de sus definiciones. |
| Idioma / locale | **DECIDIDO e IMPLEMENTADO:** el sondeo procesa todos los idiomas anunciados por Bungie. Cada uno tiene dataset completo e independiente, con original, filas y revisiones propias. |
| Component / tipo | **IMPLEMENTADO:** tabla de definiciones descubierta en SQLite, guardada como `type`; no hay lista fija. |
| Definition | **IMPLEMENTADO:** fila identificada por `locale`, `type` y `key`; `body` conserva JSON oficial y `columns` otras columnas SQLite. Clave como texto; ciertos `id` negativos se convierten a `uint32`. |
| Original | **IMPLEMENTADO:** archivo `.content` de Bungie o importación local, preservado por idioma y SHA-256. `capture_source` registra procedencia, tamaño, recuentos y esquema. |
| Digest de definición | **IMPLEMENTADO:** SHA-256 de representación canónica de `body` y `columns`. Identifica revisión; distinto del SHA-256 del original. |
| Revisión y presencia | **IMPLEMENTADO:** `revision` guarda contenidos distintos; `presence` indica intervalo de capturas durante el que estuvo presente. |
| Cambio | **IMPLEMENTADO:** `added`, `modified`, `removed` o `reappeared` por captura e idioma. `diff` calcula diferencias de campos al consultar. |
| Contenido derivado | **IMPLEMENTADO:** digests, recuentos, intervalos, eventos y `definition_search` por revisión e idioma. El índice de nombres se puede regenerar desde `revision`; no sustituye el JSON original. |
| Snapshot | **IMPLEMENTADO como término CLI:** `snapshots` lista capturas. No existe columna `snapshot_id` ni entidad distinta de `capture`. |
| Versión del procesador | **IMPLEMENTADO:** `processor_version` en `import_run` y `capture`: versión del paquete y, si se construyó con ella, `+<revisión>`. Capturas anteriores: `NULL` (desconocido). [ADR-0021](adr/0021-processor-version.md). |

## Importación y estados

**IMPLEMENTADO:** `import_run` comienza `running`; acaba `published` o `failed`. Ejecución inconclusa encontrada al tomar bloqueo pasa a `interrupted`. `import_phase` registra fases por idioma y globales: inicio, fin, duración, filas, bytes y error. Una fase abierta tras caída pasa a `interrupted`. Captura y puntero vigente aparecen solo tras publicar el conjunto completo. Importación manual acepta idiomas indicados; sondeo de Bungie exige todos los anunciados.

**DECIDIDO:** conservar datasets completos de todos los idiomas anunciados por Bungie ([ADR-0001](adr/0001-independent-locales.md)); no deduplicar entre idiomas ([ADR-0002](adr/0002-no-cross-locale-deduplication.md)). Capturas, originales, revisiones e intervalos ya están implementados. Falta medir crecimiento entre versiones reales y ensayar periódicamente la restauración de copias.

## Operación administrativa

**IMPLEMENTADO:** `ManifestSchedule` conserva la programación editable y su última comprobación. `JobRequest` es la solicitud persistida de sondeo o verificación, con estados `queued`, `running`, `succeeded`, `failed`, `skipped` e `interrupted`; no reemplaza `import_run`, que describe una importación concreta. `AuditEvent` registra cambios de horario, solicitudes y acceso. `TelegramSettings` guarda token cifrado y preferencias; `NotificationDelivery` identifica avisos y reintentos. `LoginAttempt` limita intentos de entrada. El portal consulta las capturas mediante el esquema existente del gestor y no puede crear ni corregir contenidos del juego.

## Datos vivos y portada pública

**IMPLEMENTADO en código:** `LiveCycle` identifica el día de reset UTC. `LiveObservation` conserva una publicación por fuente, alcance y día, su original verificable, hora y clasificación de frescura. En el perfil guarda también `interactables`, los pares de interactuable e índice por clase; `NULL` significa «no extraído». `LiveActivity`, `LiveVendor` y `LiveInventoryVersion` son vistas derivadas. La última guarda una sola vez cada inventario de vendedor distinto y de ella se leen las ofertas; `LiveSale` es una copia pendiente de eliminar ([ADR-0023](adr/0023-public-read-path.md)). La definición del Manifest se resuelve con el `manifest_capture_id` de la observación. Una respuesta después de las 17:00 UTC puede seguir `observed_unconfirmed` si Bungie no aporta señal suficiente para confirmar la rotación.

La **proyección pública de portada** selecciona la última observación publicada por fuente. Expone nombres, iconos, actividades, ventas, fechas y procedencia mediante una lista cerrada de campos. `current_cycle` compara el día de la observación con el ciclo UTC actual; no convierte `observed_unconfirmed` en confirmación. Las ventas observadas con la cuenta vinculada pueden aparecer como ofertas generales con `account_observed` y `class_variants`, sin identificadores personales. Originales y tokens no forman parte del contrato. La portada y sus fichas están desplegadas públicamente en <https://db.universodestiny.com/>.

La **ficha pública de vendedor** consulta una observación vigente o un día de reset UTC exacto. Expone ofertas, costes, categoría visual, clase del objeto y origen de cada oferta mediante campos permitidos. `item_class_type` pertenece al objeto del Manifest; `origins[].class_type` identifica al personaje observador. El histórico público pagina días de captura, incluidos vendedores deshabilitados y sin ofertas. Una fecha sin observación del vendedor no se sustituye por otra. Esta apertura queda registrada en [ADR-0016](adr/0016-public-vendor-history.md); originales e identificadores personales siguen privados.

La **ficha pública de objeto** identifica una definición por hash, captura e idioma. Sus bloques de stats, ventajas, sockets y contexto aparecen según los datos disponibles; los modificadores de actividad pertenecen a sus fichas de actividad. «Dónde conseguirlo» separa ventas observadas, catálogos y recompensas posibles del Manifest y pistas de coleccionable. Una definición retirada puede abrirse desde su última presencia, marcada como histórica y sin afirmar disponibilidad actual. El JSON público se limita al `body` de `DestinyInventoryItemDefinition`. «Evolución» muestra `change_event` y cambios de referencias relacionadas por captura, sin atribuir la fecha observada a un parche. Consulta [ADR-0018](adr/0018-public-item-detail.md).
