# Vendedores de Destiny 2 en el histórico de la agenda

Investigación 4.4.4.0. Corte del 21 de diciembre de 2026 antes del reinicio.
Las cifras describen una cuenta y los datos archivados. No definen reglas de
producción. La señal más útil es la aparición de Xûr en las listas de personaje.
El catálogo público permite contrastar sus armaduras, pero también aparece los
días en que falta en los tres personajes.

## Muestra y procedimiento

Se leyeron los originales con verificación de SHA-256, las proyecciones y las
definiciones en español del Manifest asociado a cada publicación. No se hicieron
peticiones nuevas a la API de juego. Se agruparon por día de reinicio a las
17:00 UTC, fuente, clase, captura del Manifest y hash del vendedor. Para comparar
ofertas se ordenaron los hashes de objeto sin eliminar duplicados. Este criterio
no detecta cambios de precio, estadísticas, ventajas, orden ni requisitos.
Para reconstruir una venta concreta hay que conservar además el índice de venta
en su versión, la categoría y la clase.

Entre el 24 de septiembre y el 20 de diciembre hay 88 ciclos. El 25 de octubre
quedó pendiente en las cuatro fuentes. No se interpoló. Las 348 observaciones
publicadas entran en su ciclo y las cuatro fuentes cubren las mismas 87 jornadas.
Todas figuran como `observed_unconfirmed` y declaran cobertura de vendedores,
categorías y ventas. Esto certifica recepción y estructura, sin demostrar que
Bungie ya hubiera renovado el inventario.

| Captura del Manifest | Intervalo de ciclos | Fuente | Días | Filas de vendedor | Ventas | Versiones de inventario usadas |
|---|---|---|---:|---:|---:|---:|
| 2 | 24 sep–20 oct | Pública | 27 | 27 | 513 | 5 |
| 2 | 24 sep–20 oct | Titán | 27 | 6.184 | 78.116 | 922 |
| 2 | 24 sep–20 oct | Cazador | 27 | 6.184 | 78.197 | 922 |
| 2 | 24 sep–20 oct | Hechicero | 27 | 6.238 | 78.926 | 950 |
| 3 | 21 oct–20 dic | Pública | 60 | 60 | 1.140 | 10 |
| 3 | 21 oct–20 dic | Titán | 60 | 13.750 | 173.174 | 1.791 |
| 3 | 21 oct–20 dic | Cazador | 60 | 13.750 | 173.354 | 1.791 |
| 3 | 21 oct–20 dic | Hechicero | 60 | 13.870 | 174.974 | 1.852 |

Las 60.063 filas de vendedor tienen `enabled=true` y al menos una venta.
Hay 758.394 ventas, 7.611 versiones de inventario y 5.602 objetos distintos.
Se resolvieron los 233 vendedores en ambas capturas y todos los objetos usados
en cada una (4.615 y 5.242 respectivamente). Entre las definiciones de vendedor
comparadas solo cambió `2168194999`, en categorías y lista de objetos. La versión
de inventario del gestor distingue fuente, ámbito, vendedor, datos de las ventas
y versión del procesador. Puede reutilizarse en varias capturas del Manifest.
Las filas de la tabla suman 8.243 usos distintos dentro de cada grupo, con 632
versiones compartidas entre ambos periodos. No se puede contar cada versión
como una rotación.

También se compararon las nueve publicaciones sustituidas del 24 de septiembre
con las conservadas para ese ciclo. Las tres públicas y las seis de personaje
mantienen vendedores y pares de índice y hash de objeto. En las de personaje
cambió la fecha de renovación de Saladino y de la Fragua del Solsticio.
Estas revisiones no suman días independientes.

## Cobertura y dependencia del personaje

De los 233 vendedores, 228 aparecen todos los días en las tres clases. Otros dos
solo aparecen en el hechicero durante los 87 días, la Desconocida de Europa
(`4254652401`) y Sabotaje (`3705882217`). Los tres intermitentes son Xûr de la
Torre, Saladino y la tarjeta de evento. La diferencia entre personajes es real,
pero el histórico no separa el efecto de clase, progreso, desbloqueos y licencias.
No se puede diagnosticar qué expansión posee la cuenta.

En las 19.934 combinaciones de día y vendedor presentes en las tres clases,
13.908 tienen ofertas idénticas por hash, 522 tienen dos variantes y 5.504
tienen tres. Al comparar cada personaje consigo mismo a lo largo del tiempo,
203 vendedores conservan los mismos hashes en cada ámbito observado, 29 cambian
en las tres clases y uno cambia solo en el hechicero (Atril de los Encantamientos,
`3411552308`). Una lista agregada sin ámbito puede mezclar ofertas incompatibles.

Las 59.976 filas de personajes llevan `vendorLocationIndex=0`. Las 87 públicas
carecen de índice. El índice apunta a `locations` de la definición del vendedor
en el Manifest correspondiente. No se observó desplazamiento. Un índice ausente,
negativo o fuera de rango debe dejar la ubicación sin resolver. El destino y la
imagen de la definición no identifican una posición precisa ni prueban presencia.

## Xûr

| Hash | Identificador del Manifest | Resultado |
|---|---|---|
| 2190858386 | TOWER_NINE | La Última Ciudad, destino 1737926756. Aparece 87 días en público y 50 en cada clase. |
| 3442679730 | 30TH_ANNIVERSARY_XUR | Eternidad, destino 1449984089. Aparece 87 días por clase, con 87 composiciones distintas por clase. |
| 3751514131 | TOWER_NINE_GEAR | Ofertas de equipamiento extraño. 87 días por clase, 26 composiciones y 13 armas por lista. |
| 537912098 | TOWER_NINE_OFFERS | Más ofertas extrañas. 87 días por clase y cinco composiciones por clase. |

El nombre localizado no distingue a los dos Xûr. Los catálogos auxiliares siguen
visibles sin el vendedor semanal. Sus identificadores y destino sugieren la
relación, pero no garantizan acceso a una venta. El inventario principal no
contiene armas de tipo 3 en ninguna fuente. Cualquier futuro bloque de armas
requiere validar el catálogo auxiliar por separado.

Las tres clases coinciden en los 13 viernes, 13 sábados, 12 domingos y 12 lunes
observados con Xûr y en los 12 martes, 12 miércoles y 13 jueves sin él. Hay
16 días con presencia en la captura 2 y 34 en la 3. La última visita está
censurada al terminar la muestra el domingo. La ventana de viernes a martes a
las 17:00 UTC es compatible con los datos diarios. No se midió el instante de
entrada o salida. Las 237 filas de Xûr de la Torre apuntan al viernes a las
09:00 UTC en `nextRefreshDate`. Usar esa hora como llegada daría ocho horas
de adelanto respecto al reinicio.

En cada visita se observan 19 ofertas por lista, seis armaduras excepcionales
(`itemType=2`, `inventory.tierType=6`), dos por clase. Las seis coinciden con la
fuente pública en las 150 comparaciones de personaje. Los inventarios completos
sí difieren. Hay 14 composiciones públicas y 13 por clase. En las 13 visitas
se contaron 58 armaduras excepcionales distintas y ninguna apareció siempre.
La regla editorial de exclusión debe usar solo visitas anteriores y la actual,
sin consultar fechas futuras. Para los empates se necesita el orden de categorías
del original, que la lista ordenada de hashes no conserva. Véase la
[simulación de selección](../agenda-4441.md#inventario-de-xûr).

La [disponibilidad actual](../../admin_portal/operations/public_vendor_availability.py)
acepta un personaje habilitado como evidencia positiva y exige tres negativos
para la ausencia por cuenta. El histórico no contiene el caso de Xûr presente
sin ventas ni una discrepancia entre clases. Una fuente truncada puede conservar
los componentes y perder el vendedor. El mínimo histórico de 228 entradas por
personaje sirve como alarma de esta muestra, no como garantía de integridad.
Conviene distinguir presencia, cobertura, inventario utilizable y selección
editorial. Sin cuenta o con fuentes insuficientes, la lista pública por sí sola
no resuelve la presencia. No reutilizar armaduras anteriores como actuales.

## Otros vendedores y eventos

| Vendedor | Evidencia y límite |
|---|---|
| Banshee-44, 672118013 | 17, 18 y 16 ventas por día para titán, cazador y hechicero. Incluyen 7, 8 y 6 armas respectivamente. Cada personaje conserva los mismos hashes durante 87 días pese a que la siguiente renovación señala el reinicio diario. No se demuestra una rotación diaria de armas ni estabilidad de sus ventajas. |
| Ada-1, 350061650 | Diez ventas por personaje, seis shaders, tres contratos de síntesis y una entrada sin nombre de tipo. Mismos hashes entre clases, 13 composiciones y 12 cambios observados en martes. La fecha de renovación apunta al martes a las 17:00 UTC. Se puede describir la cadencia, sin predecir la siguiente selección. |
| Valus Saladino, 895295461 | Tres entradas de tipo 0 por personaje, sin cambios de hash. Aparece exactamente los 24 días con la actividad 2870733370 del perfil. Su renovación apunta al viernes a las 07:00 UTC. Corrobora el Estandarte, pero la modalidad requiere comprobar la actividad. |
| Tarjeta de evento, 1939805579 | Definición EVENT_CARD sin nombre en español. Coincide con Saladino los 24 días. Es genérica y puede corresponder a otro evento en el futuro. |
| San-14, 765357505 | Presente 87 días, igual que las armonizaciones de Pruebas (3136842345) y Estandarte (2472648659). No acreditan que se pueda jugar. Para Pruebas hay que comprobar la actividad 2723561970. |
| Fragua del Solsticio, 3033500747 | Presente 87 días con composición constante por clase. No demuestra un Solsticio activo. |
| Tess Everis, 3361454721 | 13 composiciones por clase. Los 12 cambios de la muestra del titán caen en martes. Se observaron 58.479 ventas con fecha de renovación específica. No aplicar el reloj general a todas las ofertas. |
| Petra Venj, 1841717884 | 82 composiciones en 87 días en el titán, iguales entre clases en cada jornada. Cambian contratos y consumibles. No basta para inferir la rotación de una actividad. |
| Eris Morn, Variks, Fynch y Nimbus | Respectivamente 84, 85, 86 y 87 composiciones en el titán. En los cuatro casos hay diferencias entre personajes. Una oferta nueva puede ser un contrato personal. |

Los cuatro tramos observados de Saladino abarcan 24–28 de septiembre, 20–26
de octubre (sin dato el 25), 17–23 de noviembre y 15–20 de diciembre. Los extremos
de la muestra cortan el primer y último tramo. La coincidencia con el perfil
proviene de la misma cuenta. No es una validación independiente sobre otra cuenta
ni prueba un calendario permanente de cuatro semanas.

## Contrato de Bungie y datos que faltan

Desde el [índice oficial](https://bungie-net.github.io/multi/index.html) se
contrastaron [GetPublicVendors](https://bungie-net.github.io/multi/operation_get_Destiny2-GetPublicVendors.html)
y [GetVendors](https://bungie-net.github.io/multi/operation_get_Destiny2-GetVendors.html).
El primero figura como preliminar y limita las ventas a un subconjunto común.
El segundo consulta un personaje y excluye algunos catálogos estáticos.
El [componente de vendedor](https://bungie-net.github.io/multi/schema_Destiny-Entities-Vendors-DestinyVendorComponent.html)
distingue renovación y visibilidad. El [componente de venta](https://bungie-net.github.io/multi/schema_Destiny-Entities-Vendors-DestinyVendorSaleItemComponent.html)
incluye restricciones de compra dependientes del personaje.

El [capturador](../../admin_portal/operations/live_capture.py) solicita
[400, 401 y 402](https://bungie-net.github.io/multi/schema_Destiny-DestinyComponentType.html)
para vendedor, categorías y ventas. Bastan para investigar presencia y seleccionar
las armaduras por hash junto al Manifest. La [proyección](../../admin_portal/operations/live_projection.py)
conserva vendedor, ubicación, renovación general y por oferta, índice, objeto,
costes y datos de venta. Para la disposición por categorías se necesitan los
originales. No publicar información personal de compra,
progresión ni desbloqueos.

No se justifican nuevas capturas ni permisos para el bloque básico. Si se piden
estadísticas reales o ventajas concretas de armas, habrá que comprobar primero
la cobertura de instancias (300), ventajas (302), estadísticas (304) y sockets
(305) en las ventas pertinentes. Las definiciones estáticas no acreditan una
configuración concreta. Esta investigación no probó esos componentes ni amplió
los permisos de la cuenta.
