# ADR-0018: ficha pública adaptable de objetos

**Estado:** Accepted. **Fecha:** 2026-09-28.

## Contexto

ADR-0015 permite una ficha genérica básica. Dos armas mantienen además páginas con datos fijados a mano. La ficha común necesita leer definiciones relacionadas, fuentes de obtención y cambios históricos sin entregar originales autenticados ni confundir posibilidades del Manifest con disponibilidad observada.

## Decisión

`GET /api/public/items/<hash>/` pasa a `schema_version: 2`. Django resuelve campos permitidos de `DestinyInventoryItemDefinition` y de sus definiciones relacionadas en el mismo idioma y `capture.id`. Expone identidad, medios Bungie validados, atributos aplicables, estadísticas base, ventajas, sockets, coleccionable, lore y procedencia. La página pública usa una plantilla adaptable para todos los hashes.

«Dónde conseguirlo» distingue ofertas publicadas observadas, catálogos estáticos de vendedores, recompensas visibles observadas, recompensas posibles del Manifest y pistas de coleccionable. Cada relación conserva su evidencia y grado de certeza. `displaySource` es contexto descriptivo: puede ser una advertencia sobre colecciones, no una fuente de adquisición. Los costes y las variantes por clase de una oferta conservan su observación y captura. Una coincidencia estática nunca se etiqueta como venta actual ni como botín garantizado.

`GET /api/public/items/<hash>/raw/` permite consultar y descargar solo el `body` conservado de `DestinyInventoryItemDefinition` de una captura e idioma válidos. Las rutas públicas de historia y comparación consultan revisiones y presencia por hash e idioma, identifican cada captura aunque la versión Bungie se repita y distinguen cambios directos e indirectos. JSON y diferencias técnicas se cargan bajo demanda.

Los originales autenticados, tokens, identificadores de cuenta/personaje, JSON administrativo y otras definiciones completas no se exponen. La web no llama a Bungie por visita. Se reutilizan las tablas actuales; cualquier índice derivado adicional exige medición y decisión posterior.

## Consecuencias

Las opciones de socket y el objeto exponen `investment_stats` como hash y valor, con indicador condicional. El objeto expone además una selección permitida de la interpolación de su `stat_group`. La ficha calcula los cambios de inversión respecto a las entradas iniciales, transforma los valores afectados con esa interpolación y conserva como referencia los valores visibles precalculados por Bungie. El resultado es una estimación de configuración, no una copia equipada ni el valor final de efectos dinámicos del juego. Las estadísticas sin datos suficientes permanecen sin cálculo. Esta ampliación aditiva conserva `schema_version: 2`.

La ficha expone categorías de sockets y pistas de tipo permitidas desde la misma captura e idioma. La web agrupa opciones por esas categorías para armas, armaduras, Espectros y demás objetos con sockets, sin listas de hashes especiales. Los objetos sin sockets mantienen una ficha informativa. La agrupación y las limitaciones de la simulación se documentan en [la investigación de sockets](../research/2026-09-30-item-socket-adaptation.md).

La cronología pagina 20 capturas y conserva las que no contienen cambios. `change_event` marca los cambios directos y las definiciones referenciadas permiten señalar cambios indirectos. La comparación sigue stats, ventajas, sockets y sus plug sets, coleccionable, lore y daño referenciados por el objeto. Una referencia sin definición en un extremo queda «sin resolver». Un objeto retirado abre su última definición conservada con estado histórico y sin ofertas actuales. La comparación técnica entrega rutas JSON solo con `technical=1`; no se crean tablas adicionales.

La ficha puede servir armas, armaduras, mods y materiales con bloques opcionales. Un objeto sin arte o referencia relacionada sigue siendo legible. La ausencia de una fuente comprobada no significa que el objeto sea imposible de conseguir. El contenido histórico comienza en la primera captura conservada y no reconstruye parches previos.
