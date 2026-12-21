# Fuentes, carencias y alcance de cuenta

Consulta del **21 de diciembre de 2026**. [Índice oficial](https://bungie-net.github.io/multi/index.html)
y [OpenAPI de Bungie](https://raw.githubusercontent.com/Bungie-net/api/master/openapi.json),
versión declarada 2.21.9. Comprobados operationId, modelos, enumeraciones y permisos.
[Registro de cambios](https://github.com/Bungie-net/api/blob/master/README.md),
[OAuth](https://github.com/Bungie-net/api/wiki/OAuth-Documentation) y
[componentes](https://bungie-net.github.io/multi/schema_Destiny-DestinyComponentType.html).
El contrato distingue posibilidad técnica y dato realmente servido. No se hicieron
nuevas peticiones autenticadas a Bungie ni se cambiaron permisos.

## Matriz de capturas

Las lecturas de plataforma usan clave de aplicación. «Pública» significa sin token del
jugador. El contrato de OAuth documenta **ReadDestinyInventoryAndVault** para lecturas
privadas de Destiny 2, incluidos vendedores, hitos y progresión. El antiguo
ReadDestinyVendorsAndAdvisors corresponde a Destiny 1. No solicitarlo. La visibilidad
del dueño y la política del componente restringen el acceso aunque exista un token.

| Fuente oficial | Acceso y componentes | Resultado y posible uso |
| --- | --- | --- |
| [GetDestinyManifest](https://bungie-net.github.io/multi/operation_get_Destiny2-GetDestinyManifest.html) | Pública, sin componentes de jugador | Versión y rutas de definiciones. Conservar todos los idiomas. No usar la presencia del hash como agenda |
| [GetPublicMilestones](https://bungie-net.github.io/multi/operation_get_Destiny2-GetPublicMilestones.html) | Pública, sin selección de componentes | 12 hitos por jornada. Fechas, actividades, modificadores, objetivos y fases. El esquema admite misiones y vendedores, su presencia es opcional. Respaldo parcial de incursiones con retrasos comprobados |
| [GetPublicMilestoneContent](https://bungie-net.github.io/multi/operation_get_Destiny2-GetPublicMilestoneContent.html) | Pública, hash e idioma | Texto contextual, consejos y posibles categorías. Diagnóstico de septiembre, 1/12 con contenido ES, engramas de clan 4253138191. No aporta selección diaria probada |
| [GetProfile](https://bungie-net.github.io/multi/operation_get_Destiny2-GetProfile.html) | 100 Profiles, 200 Characters, 204 CharacterActivities. OAuth en el gestor. 204 puede depender de la privacidad de la progresión | 87 perfiles. Una llamada reúne las clases. El propio contrato advierte de fiabilidad irregular de 204. No se ha verificado su uso anónimo en esta cuenta |
| [GetCharacter](https://bungie-net.github.io/multi/operation_get_Destiny2-GetCharacter.html) | Personaje y componentes aplicables, mismas restricciones de privacidad | Contraste diagnóstico de 204 o 202 en una clase. No hay serie individual ni motivo para duplicar tres llamadas diarias |
| [GetVendors](https://bungie-net.github.io/multi/operation_get_Destiny2-GetVendors.html) | OAuth por personaje, 400 Vendors, 401 VendorCategories, 402 VendorSales, filtro opcional | 261 listas de rotatorios. No incluye todo quiosco o vista previa. Presencia y clases separadas |
| [GetVendor](https://bungie-net.github.io/multi/operation_get_Destiny2-GetVendor.html) | Vendedor, cuenta, personaje y componentes, OAuth para datos privados | Investigar solo una tienda si faltan detalles en el agregado. No se ha demostrado una ventaja de cobertura |
| [GetPublicVendors](https://bungie-net.github.io/multi/operation_get_Destiny2-GetPublicVendors.html) | Pública, 400/401/402, marcada Preview | Solo datos comunes. Xûr aparece los 87 días. No demuestra presencia ni ventas completas de clase |
| [GetActivityHistory](https://bungie-net.github.io/multi/operation_get_Destiny2-GetActivityHistory.html) y [GetDestinyAggregateActivityStats](https://bungie-net.github.io/multi/operation_get_Destiny2-GetDestinyAggregateActivityStats.html) | Historial de personaje sujeto a privacidad. Sin selector 204 | Participación pasada, sesgada por el jugador. No aporta la lista vigente ni justifica guardar partidas |
| [GetPostGameCarnageReport](https://bungie-net.github.io/multi/operation_get_Destiny2-GetPostGameCarnageReport.html) | Identificador de instancia ya jugada, sin componentes | Solo evidencia de esa partida. No investigar participantes ni usar como calendario |
| GetGlobalAlerts, Content.GetContentByTagAndType y Trending.GetTrendingCategories | Servicios públicos generales de Bungie, fuera del selector de componentes | Avisos, contenido y tendencias. No son un feed de disponibilidad, mantenimiento por actividad ni eventos futuros garantizados |

Fuentes implementadas en [live_capture.py](../../admin_portal/operations/live_capture.py).
[Diagnóstico anterior](../research/2026-09-24-live-source-coverage.md) y
[prueba de cuenta](../research/2026-09-25-bungie-oauth-diagnostic.md).
El índice no enumera GetPublicActivities ni un endpoint específico para la selección
de sectores. Esto limita el contrato estudiado, no excluye una señal indirecta futura.

## Datos conservados y datos que se pierden al proyectar

- [Perfil](https://bungie-net.github.io/multi/schema_Destiny-Responses-DestinyProfileResponse.html).
  Los originales conservan responseMintedTimestamp, secondaryComponentsMintedTimestamp,
  datos generales, clases, temporada y tarjeta activa. El primer sello es apropiado para
  100/200/204 según el contrato. En las 87 jornadas quedó dentro de la ventana del día,
  78 antes de cinco minutos y ninguna antes de 60 segundos. Indica generación de la fuente,
  no que cada variable del mundo haya cambiado. Los componentes secundarios como registros,
  coleccionables y nodos usan el otro sello. La respuesta de vendedores no declara esos
  dos sellos de perfil. Conservar por separado recepción, generación y fecha de juego.
- [Actividades](https://bungie-net.github.io/multi/schema_Destiny-DestinyActivity.html).
  La [proyección](../../admin_portal/operations/live_projection.py) guarda cada elemento
  de availableActivities, con flags, desafíos, modificadores y visibleRewards.
  [La portada](../../admin_portal/operations/public_home.py) aprovecha una parte al
  enriquecer hitos. Fuera de cada elemento quedan interactuables, colecciones de dificultad,
  calaveras, tarjeta y sellos de fuente. Se pueden recuperar sin nuevas llamadas.
- **Datos que conviene excluir.** Identidad, plataforma, fechas de juego del usuario,
  progreso individual, últimos mapas jugados, actividad actual del jugador, equipo,
  emblema personal, pertenencias, licencias y expresiones internas de desbloqueo.
  No usar el personaje conectado como indicador del mundo.
- **Ventas.** Conservar la relación de categorías e índices para ordenar artículos.
  Una venta con coste, límite o requisito personalizado no es un precio universal.
  [Investigación de vendedores](vendedores.md), con 758.394 ventas revisadas.
- [Hitos](hitos.csv). No se conservan todas las relaciones agregadas en la portada.
  Una coincidencia de fecha global tampoco confirma objetivos individuales.

### Recorrido del Manifest

| Definición, omitiendo Destiny y Definition | Relación útil | Riesgo |
| --- | --- | --- |
| Activity, ActivityType y ActivityMode | activityHash, activityTypeHash, modos directos y heredados, matchmaking, playlistItems, familia y variante | Tipos homónimos, nodos heredados y listas con mapas potenciales |
| ActivityFamily, ActivityGraph, Destination y Place | Rasgos, nodos, ubicación, burbujas, lugares y actividad libre | Una familia no es por sí sola el rotatorio. Hay ubicaciones sin nombre y escenarios compartidos |
| GlobalConstants y FireteamFinderActivityGraph | Raíces de Operaciones, hijos y relatedActivityHashes | Un nodo puede persistir tras retirarse o no tener hash directo |
| ActivityInteractable | entries por índice, actividad y localización | Un mismo tótem puede seguir presente mientras cambia el índice. Hay 5.055 registros de clase |
| ActivityDifficultyTierCollection, ActivityModifier, ActivitySelectableSkullCollection y grupos de exclusión | Posiciones, modificadores forzados o elegibles, categorías | Índice declarado degenerado. No sumar opciones incompatibles |
| Milestone y Objective | Hito, actividades, desafío, texto y fases | Objetivo visible, progreso, cumplimiento y premio son conceptos distintos |
| Vendor, InventoryItem y Collectible | Índice de venta, ubicación, objeto, rareza, clase y origen | Un catálogo no acredita el roll, el coste final o la visita |
| Record, PresentationNode y Checklist | Triunfos, agrupación, áreas de exploración y relaciones | Sirven para identidad y requisitos históricos. El progreso personal no mide el calendario |
| Activity.rewards, visibleRewards y SackRewardItemList | Recompensas potenciales, subconjunto visible y listas de contenido | 6.639 listas de saco en M3. No se verificó un enlace universal a botín por encuentro ni probabilidades |
| Season, SeasonPass y EventCard | Ventanas declaradas, tarjeta y vendedor | Fecha de reserva o propiedad de tarjeta no demuestran activación |

## Cuánto depende de la cuenta

[Tres clases](diferencias.csv) de una sola cuenta. Se observaron 361, 362 y 466 hashes
distintos en titán, cazador y hechicero. De 472, 356 aparecen en los tres en algún
momento, 109 exclusivamente en hechicero, cuatro en titán y cazador, dos solo en cazador
y uno en titán y hechicero. Las listas completas nunca coinciden. En hashes comunes
los indicadores de foco y los objetivos sí coinciden. Hay 174 pares actividad/día
con diferencias de liderazgo, 87 de unión, 174 de modificadores y 395 de recompensas.
Los modificadores distintos corresponden a La llegada y Primer contacto en Leyenda.
Se pudo liderar al menos una vez en 336 hashes y unirse en 365. No deducir posesiones.

El [cruce de índices de requisitos](requisitos.csv) explica más que canLead por sí solo.
Huésped y Doctrina devuelven referencias a la llave de La Forma Final y progreso
de aventura. Espectros señala la llave de Eclipse y la aventura Asciende. El desierto
perpetuo remite a Los Confines del Destino, El filo a La Forma Final y Equilibrio
a Los Desertores. Pruebas señala pase, Poder y Renegades. Algunos textos están vacíos,
contienen variables o siguen en inglés. Cada aviso pertenece a esa combinación de
cuenta y personaje. No diagnosticar una licencia concreta sin más pruebas.

Sin vinculación quedarían Manifest, hitos y vendedores públicos. Se perderían las
nuevas listas privadas y su contraste. Las evidencias vigentes existentes caducarían
por bloque, sin borrar el histórico. Una segunda cuenta con progresión y acceso
distintos permitiría medir falsos negativos y coincidencia de bonificaciones.
Requeriría autorización del titular y separar observaciones, nunca compartir tokens.
No garantiza independencia del servidor ni cobertura universal. Antes, comparar
en el juego una semana de cambio y un fin de semana.

## Carencias y coste de alternativas

| Prioridad | Opción evaluada | Llamadas adicionales | Límite o decisión |
| --- | --- | ---: | --- |
| 1 | Reprocesar 100/200/204 y 400/401/402 existentes | 0 | Recuperar sellos de perfil, requisitos, focos, índices, categorías e inventario |
| 2 | Añadir 202 CharacterProgressions a GetProfile | 0 si se combina | Hitos privados, facciones, listas, objetivos y aventuras. Medir cobertura y filtrar datos personales. No acredita por adelantado sectores |
| 3 | Añadir 300, 302, 304, 305 a una prueba de vendedores | 0 si se combina con las listas, o una por vendedor y clase en consulta específica | Instancias, ventajas, estadísticas y sockets. Solo cuando la tienda proporcione detalle. 308–310 para plugs si hacen falta |
| 4 | 700 PresentationNodes, 800 Collectibles, 900 Records o 1100 Metrics | 0 si se combinan | Aumentan volumen y sensibilidad. No recomendados para vigencia. 1200 StringVariables puede ayudar a interpretar textos |
| 5 | Comparar otra cuenta | 1 perfil y hasta 3 listas por ejecución | Nuevo consentimiento. No se propone cambiar el alcance OAuth de la aplicación |
| 6 | Revalidar una señal sensible | 1 perfil o 3 listas por sondeo, más reintentos | Medir primero cambios dentro del día, caché de origen, cuota, tasa de errores y almacenamiento |
| 7 | Sectores, distorsiones, encuentros de Panteón y eventos sin marcador | Observación manual o fuente fechada | No hay garantía con el archivo diario. Mantener sin datos si falta evidencia |

La línea base observada son seis lecturas por día completo, sin contar reintentos,
renovación OAuth ni el sondeo independiente del Manifest. [Tamaños](muestra.csv)
del cuerpo descomprimido, 243.799.517 bytes en 87 jornadas, unos 2,80 MB/día.
El perfil supone 0,70 MB y las tres tiendas privadas juntas 2,095 MB por ronda.
Un sondeo de perfil cada 15 minutos todo el día supondría 96 lecturas en lugar de
una, unas 66,5 MB diarias adicionales a tamaños medios. Las tres tiendas añadirían
285 lecturas y unos 199 MB diarios. No es una estimación del disco comprimido ni
de la cuota contractual. No conocemos el peso marginal de 202 o sockets. Medir con
muestras consentidas, límites reales de la aplicación y ThrottleSeconds antes de decidir.
No hay justificación para aumentar todos los sondeos.

## Eventos y fuentes externas

**Contraste documental, 21 de diciembre de 2026.** Cada fuente describe su propio
momento. Las copias de una publicación no cuentan como observaciones independientes.

- [Bungie, retorno al Director](https://store.steampowered.com/news/app/1085660/view/1833968530888682),
  [Monumento de Triunfo](https://store.steampowered.com/news/app/1085660/view/1834602721203017)
  y [notas 9.7.0](https://www.bungie.net/7/en/News/Article/destiny_update_9_7_0)
  consultadas vía [archivo](https://destiny.bungie.org/patchnotes/343). Sustitución del Portal,
  rotatorios, Distorsiones, Panteón y condiciones de botín. El HTML de Noticias de Bungie
  exige JavaScript. Se contrastaron además los anuncios del editor en el
  [canal público de Steam](https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/?appid=1085660&count=30&feeds=steam_community_announcements).
- El [TWID del 11 de junio](https://store.steampowered.com/news/app/1085660/view/1835236783561593)
  describe la última actualización de servicio en vivo. El [TWID del 18](https://store.steampowered.com/news/app/1085660/view/1835871199305217)
  anuncia un desafío de comunidad y emblema. La [comunicación de octubre](https://store.steampowered.com/news/app/1085660/view/1847920302235355)
  menciona futuras novedades sin convertirlas en eventos fechados.
  No proyectar automáticamente celebraciones anuales, temporadas ni fechas de lanzamiento.
  Temporada 2758726560, Monumento de Triunfo, en las 87 jornadas. La definición señala
  2 de diciembre de 2025 y fin en 2099. No usar esas fechas como lanzamiento de la
  actualización de junio ni como cuenta atrás. Tarjeta 3319172235, Estandarte,
  24 jornadas y 63 sin ella, concordancia 87/87 con su actividad. Su endTime cero no
  define la salida. No hay otra tarjeta activa confirmada en la muestra.
- [Kyber semanal](https://kyberscorner.com/destiny2/weekly-reset/), 15–22 de diciembre.
  Coinciden Juramento, Último deseo, Ruina, Foso, Erupción y La Celda sin Sol.
  Panteón y recompensas deben comprobarse en el juego. La semana muestra The Slammer
  y Mint Retrograde. Los días 15 y 20 la variante 3890808539 en la primera lista
  examinada devolvió 189854537, Golpe de Furia. No equiparar automáticamente los
  conceptos de recompensa de desafío, bonus de foco y objeto visible.
- [Rotaciones heredadas](https://kyberscorner.com/destiny2/legacy-activities/) se declara
  en construcción y contiene ventanas antiguas. [Distorsiones](https://kyberscorner.com/destiny-2-distortions-tracker/)
  propone Nessus, Cosmódromo, ZME, Ciudad Onírica, Mundo Trono y Luna. Es un calendario
  externo D. Verificar los seis saltos horarios y repetir en otra vuelta y otro día antes
  de sugerir una previsión. No se validó una época de origen en el gestor.
- [TodayInDestiny](https://www.todayindestiny.com/) expone fechas hasta el 22 de diciembre
  y también entradas inactivas. No se ha certificado su algoritmo ni la independencia
  de otras páginas. [Sectores y fuentes específicas](sectores.md).
- [DIM, Milestones.tsx](https://github.com/DestinyItemManager/DIM/blob/6d19cdf86972abba25f12e870bad1aea3c973c03/src/app/progress/Milestones.tsx)
  cruza characterProgressions con definiciones por personaje. Sirve de precedente
  para estudiar 202, no de prueba de que una actividad esté activa. Sin copiar código.
  [Destinypedia](https://www.destinypedia.com/Lost_Sector) sirve como referencia
  geográfica y de aventuras. [light.gg](https://www.light.gg/) devolvió 403,
  [Braytech](https://bray.tech/) requiere ejecución de JavaScript y
  [D2Foundry](https://d2foundry.gg/) no se resolvió en esta consulta. No se
  atribuyen mecanismos internos a servicios inaccesibles. Sin APIs privadas.
