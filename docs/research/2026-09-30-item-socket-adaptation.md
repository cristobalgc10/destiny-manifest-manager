# Adaptación de sockets por tipo de objeto — 30 de septiembre de 2026

## Contrato de Bungie

- [`DestinyItemSocketBlockDefinition`](https://bungie-net.github.io/multi/schema_Destiny-Definitions-DestinyItemSocketBlockDefinition.html) entrega `socketCategories` con índices agrupados y orden de presentación. `socketEntries` aporta la entrada inicial, conjuntos posibles y `defaultVisible`.
- [`DestinySocketCategoryDefinition`](https://bungie-net.github.io/multi/schema_Destiny-Definitions-Sockets-DestinySocketCategoryDefinition.html) aporta nombre y `categoryStyle`. El estilo por sí solo no distingue modificadores de cosméticos: ambos usan `Consumable` en objetos observados.
- [`DestinySocketTypeDefinition`](https://bungie-net.github.io/multi/schema_Destiny-Definitions-Sockets-DestinySocketTypeDefinition.html) aporta `plugWhitelist.categoryIdentifier`. Es una pista de tipo para etiquetas conocidas como `barrels`, `magazines`, `origins` y `masterwork`; las categorías y opciones del propio objeto siguen siendo la autoridad para mostrarlo.
- [`DestinyInventoryItemDefinition`](https://bungie-net.github.io/multi/schema_Destiny-Definitions-DestinyInventoryItemDefinition.html) advierte que `investmentStats` son valores crudos y no describen todas las formas en que puede aparecer una instancia. [`DestinyItemStatBlockDefinition`](https://bungie-net.github.io/multi/schema_Destiny-Definitions-DestinyItemStatBlockDefinition.html) distingue esos valores de los visibles ya calculados. La simulación conserva los visibles como referencia y solo estima cambios cuando hay interpolación.

## Muestra de la captura vigente

Consulta de las definiciones originales y sus categorías en `es`, sin consultar copias privadas:

| Objeto | Hash | Categorías observadas | Presentación |
| --- | --- | --- | --- |
| Gamusino Mk. 47 | `193009988` | Intrínsecos, ventajas, cosméticos y modificadores de arma | Ventajas e intrínseco juntos; demás grupos desplegables. Rastreador y maestría genérica quedan fuera del grupo principal. |
| Gjallarhorn | `1363886209` | Intrínsecos, ventajas, cosméticos y modificadores de arma | El catalizador figura como `masterwork` y entra en grupo principal. |
| Paradoja Perfecta | `1298672084` | Intrínsecos, ventajas, cosméticos, modificadores y otra categoría sin nombre | Los grupos desconocidos conservan su índice y quedan accesibles. |
| Máscara de Bakris | `508515818` | Modificadores, cosméticos y ventajas de armadura | Modificadores como grupo principal; cifras sin simulación si falta escala. |
| Carcasa «Araneus» de papel | `1317763552` | Cosméticos, modificadores y nivel de Espectro | Modificadores como grupo principal; nivel y cosméticos separados. |
| Nave aerodinámica | `3897808807` | Modificadores de vehículo | Grupo único; sin barras si no hay estadísticas. |
| Oleada de armas solares | `2283894334` | Sin sockets | Mostrar efecto intrínseco, sin árbol artificial. |
| Engrama Corriente Invernal | `1378336344` | Sin sockets | Mostrar identidad y contexto. |
| Moneda extraña | `610143481` | Sin sockets | Mostrar identidad y contexto. |

## Reglas de interfaz

El cliente agrupa por `socket_categories`, nunca por hash de objeto. Cada socket visible con opciones resueltas permite una selección. Para armas, intrínsecos y ventajas comparten grupo principal; el catalizador exótico entra también. Los rastreadores y maestrías genéricas quedan en grupos secundarios: la maestría de Gamusino enumera 167 opciones posibles y saturaría el árbol principal. Para otros objetos se abre inicialmente la categoría con más sockets utilizables y se conservan las demás en secciones desplegables. Un socket sin datos suficientes permanece en la vista genérica. Las opciones del Manifest no validan costes, compatibilidad ni la configuración de una copia equipada; la interfaz lo indica junto al selector. No se inventan barras para objetos sin estadísticas ni cambios visibles cuando falta escala.
