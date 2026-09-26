# ADR-0013: histórico diario de datos vivos con cuenta vinculada

**Estado:** Accepted. **Fecha:** 2026-09-25.

## Contexto

Las fuentes públicas de Bungie omiten gran parte de actividades y vendedores. El diagnóstico OAuth de ADR-0012 confirmó cobertura por tres personajes, pero eliminó los tokens al terminar. Se necesita un histórico verificable y una cuenta enlazada para consultas diarias.

## Decisión

Un capturador independiente del Manifest consulta las fuentes públicas y la cuenta vinculada tras cada reset a las 17:01 UTC. Cada fuente y alcance tiene una observación publicada por día, con reintentos registrados en esa misma entrada. Los originales válidos se guardan comprimidos por SHA-256 y las proyecciones relacionales se pueden reconstruir. Las respuestas autenticadas quedan sin cifrar en un volumen privado por decisión del propietario; el client secret y los tokens OAuth sí se cifran con una clave de entorno.

Las fuentes se publican por separado. Una respuesta posterior al reset sin marcador fiable se etiqueta `observed_unconfirmed`; solo evidencia específica de la fuente justifica `confirmed_current`. La respuesta de una cuenta no se presenta como disponibilidad universal. Las versiones del Manifest se asocian a cada observación, porque índices de venta dependen del contenido.

## Consecuencias

ADR-0012 sigue describiendo el diagnóstico de un solo uso; la vinculación permanente es otro flujo con el mismo callback. El portal conserva el acceso al histórico, pero nunca expone originales autenticados al público. Antes de operar de forma continua se necesitan copia externa de PostgreSQL y archivos, ensayo de restauración y validación de un reset diario y semanal. El esquema y los permisos del portal se amplían mediante migraciones y rol restringido.
