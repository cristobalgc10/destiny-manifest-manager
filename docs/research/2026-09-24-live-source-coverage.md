# Cobertura inicial de datos vivos públicos

Investigación ampliada de endpoints oficiales y proyectos activos: [fuentes para actividades, resets y vendedores](2026-09-25-bungie-data-sources.md).

La [prueba OAuth de tres personajes](2026-09-25-bungie-oauth-diagnostic.md) amplía la cobertura, pero mantiene separadas estas observaciones públicas.

**Estado:** capturador permanente desplegado el 25-09-2026; matriz en validación. Las primeras muestras son del 24-09-2026 desde las 18:45 UTC. Falta observar los lados anterior y posterior de resets diarios y semanales; ninguna fila demuestra todavía una rotación histórica.

El primer ciclo persistido, para el reset del **24-09-2026**, combinó fuentes públicas y la cuenta vinculada de tres clases. Tras reprocesar con el Manifest #2, quedaron 14 filas de hitos/actividades públicas; `GetProfile` aportó 556 actividades disponibles (168, 169 y 219 por clase); `GetPublicVendors` aportó un vendedor y 19 ventas; `GetVendors` aportó 230/230/232 vendedores y 2.893/2.896/2.923 ventas por clase. Son **observaciones de esa cuenta y fecha**, no disponibilidad universal ni confirmación de un reset nuevo. Los seis originales privados se conservan comprimidos por SHA-256; el portal administrativo permite consultar la fecha, el origen, variantes y el JSON al superusuario. El respaldo externo del 25-09 incluye esos originales.

## Evidencia conservada

| Fuente | Observación inicial | Bytes | SHA-256 | Resultado |
| --- | --- | ---: | --- | --- |
| `GetPublicMilestones` | 2026-09-24 18:45:25 UTC | 4409 | `5af9a22faa0029d71c6757b8d52fec4bb791127c9520e7b3bdb275b00d4a504b` | HTTP 200, `ErrorCode=1` |
| `GetPublicVendors?components=400,401,402` | 2026-09-24 18:45:38 UTC | 2729 | `4f55123632a975db57a9fcd2d29ad7f7b1591cee64cec9fe9e9ab1870e90c23f` | HTTP 200, `ErrorCode=1` |

Los bytes originales y registros de observación están en `data/live-probe/` (ignorado por Git) y `/srv/destiny-manifest/live-probe/` del VPS. Los SHA-256 locales coinciden con sus nombres. Una segunda consulta a las 18:50 UTC produjo los mismos hashes y observaciones nuevas: confirma que las horas se conservan aun cuando el contenido no cambia.

Las primeras cuatro observaciones de cada fuente no tuvieron fallos. El tiempo entre solicitud y respuesta fue 0,20–0,40 s para hitos y 0,22–0,53 s para vendedores. Son medidas iniciales, insuficientes para dimensionar crecimiento o límites de Bungie.

La sonda temporal acumuló 14 observaciones antes del cambio de horario. Esos originales y registros permanecen intactos. Desde el 24-09-2026, `/etc/systemd/system/destiny-live-probe.timer` sustituye al cron: inicia una captura diaria de ambas fuentes a las **17:01 UTC**. Ante error, el trabajador reintenta la fuente fallida con esperas crecientes de 1 a 15 minutos, respetando `Retry-After`; una fuente correcta no se repite. Guarda una entrada por día en `/srv/destiny-manifest/live-probe/daily/` y reutiliza el original SHA-256 si no cambia. El primer disparo programado es el 25-09-2026 a las 17:01 UTC. El lanzador temporal deja de consultar después del 30-09-2026; habrá que sustituirlo por el capturador definitivo o ampliar expresamente su plazo. No forma parte del capturador definitivo.

El cron y lanzador previos están respaldados en `/opt/destiny-live-probe/destiny-live-probe.cron.pre-daily` y `run-scheduled.sh.pre-daily`; el cron desactivado quedó en `destiny-live-probe.cron.disabled`. Los módulos Python viven en el volumen compartido `live-probe/scripts/`. La sonda temporal continúa hasta contrastar el primer reset real del capturador nuevo. Las cuatro pantallas administrativas ya leen las observaciones persistidas y conservan la muestra congelada solo como alternativa cuando no hay ciclos.

**Retirada el 29-12-2026:** la sonda había caducado el 30 de septiembre y el capturador diario la sustituye. Ya no existen el temporizador, el lanzador ni esas copias. Se conservan los datos que recogió.

La sonda temporal considera disponible una respuesta HTTP 200 con `ErrorCode=1` y `Response` válido. No interpreta todavía fechas de hitos o vendedor para decidir si Bungie ya publicó el ciclo nuevo: la muestra no ofrece una regla uniforme fiable. Por tanto, un contenido anterior servido correctamente a las 17:01 podría quedar como captura del día. Esta limitación se comprobará en el próximo reset y se resolverá en el capturador definitivo tras cerrar la matriz de cobertura.

## Matriz provisional

| Dato deseado | Fuente y campo observado | Relación con Manifest | Cobertura y certeza actual |
| --- | --- | --- | --- |
| Hitos activos | `Response.{milestoneHash}` de `GetPublicMilestones` | `DestinyMilestoneDefinition`, idioma `es`, captura 2 | **Confirmado para 12 hitos de esta observación**; no equivale a todas las actividades del juego. |
| Actividades de esos hitos | `activities[].activityHash` | `DestinyActivityDefinition`, idioma `es`, captura 2 | **Confirmado para 12 entradas** dentro de 10 hitos. Esta muestra contiene principalmente incursiones; faltan otras categorías esperadas. |
| Modificadores y objetivos de estas actividades | `activities[].modifierHashes`, `challengeObjectiveHashes`, `phaseHashes` | Definiciones del Manifest por hash | **Hashes observados**; significado y cobertura de recompensas aún por verificar. |
| Fechas del hito | `startDate`, `endDate` | Datos vivos; no sustituidos por Manifest | **11 de 12 hitos tienen ambos campos** en esta muestra; uno no los trae. Varios declaran `2026-09-22T17:00:00Z` a `2026-09-29T17:00:00Z`. Son fechas declaradas por Bungie, distintas de la hora observada. |
| Vendedor público | `vendors.data.{vendorHash}`, `enabled`, `nextRefreshDate` | `DestinyVendorDefinition`, idioma `es`, captura 2 | **Solo Xûr** (`2190858386`) en esta observación. `nextRefreshDate` no demuestra visibilidad ni ubicación. |
| Inventario público de Xûr | `sales.data.{vendorHash}.saleItems.{index}.itemHash`, `quantity`, `costs` | `DestinyInventoryItemDefinition`, idioma `es`, captura 2 | **19 artículos públicos observados**, incluidos equipamiento excepcional, materiales y ofertas. No hay tiradas/perks de instancia en estos campos; tampoco demuestra inventario completo ni disponibilidad para un personaje. |
| Contenido localizado de hito | `GetPublicMilestoneContent` por hash e idioma | Relacionado con hito | De 12 hashes consultados, solo `4253138191` devolvió `about`, `status`, `tips` en español. Falta conservar originales de esa fuente si entra en el capturador. |
| Recompensa concreta garantizada por actividad | Ningún campo directo en las dos respuestas principales observadas | El Manifest puede describir recompensas posibles | **Desconocido**; no presentar una recompensa estática como entrega garantizada. |
| Inventario de otros vendedores | Ausente en esta respuesta pública | Manifest contiene definiciones estáticas | **No respaldado por la muestra**. Evaluar fuentes públicas alternativas; no inferir inventario vivo del Manifest. |
| Ubicación actual de Xûr | No aparece `vendorLocationIndex` ni destino actual en la respuesta pública | El Manifest describe ubicaciones posibles | **Desconocida** en esta fuente. No elegir una ubicación estática como si fuese la actual. |
| Hora exacta de reset | Fechas de hitos y `nextRefreshDate` de vendedor | No aplicable | **No confirmada como instante real de cambio**. Se necesita intervalo entre última observación antigua y primera nueva. |

`GetPublicVendors` está marcado como *Preview* y su documentación limita la respuesta al inventario común a todos los jugadores. Bungie explicó que muchos hitos fueron retirados al pasar actividades al Portal en 2025. Esto concuerda con la muestra, pero sigue siendo una inferencia sobre la causa de sus huecos, no una prueba de cobertura exhaustiva. Fuentes: [hitos públicos](https://bungie-net.github.io/multi/operation_get_Destiny2-GetPublicMilestones.html), [vendedores públicos](https://bungie-net.github.io/multi/operation_get_Destiny2-GetPublicVendors.html), [cambio al Portal](https://github.com/Bungie-net/api/issues/1981).

La [especificación OpenAPI oficial](https://raw.githubusercontent.com/Bungie-net/api/master/openapi.json) incluye `GetPublicMilestones`, `GetPublicMilestoneContent` y `GetPublicVendors`, pero no contiene una operación llamada `GetPublicActivities`. Al enumerar las rutas `GET /Destiny2/` sin identificadores de cuenta o personaje, las demás corresponden a Manifest, clan concreto, informe posterior a una partida, estadísticas, búsqueda de definiciones o token OAuth; no aparece un feed público del estado del Portal. Esto describe el contrato publicado actualmente, no garantiza que no exista otra fuente oficial fuera de ese contrato.

## Próximas comprobaciones

1. Verificar la primera entrada diaria del capturador y de la sonda temporal el 25-09-2026 a las 17:01 UTC; comparar sus originales y completar el respaldo externo de las 19:00 UTC.
2. Comparar capturas de días consecutivos antes y después del reset semanal; conservar fallos y huecos sin atribuir una hora exacta de cambio.
3. Investigar fuentes oficiales públicas adicionales para actividades del Portal, recompensas e inventarios. Registrar endpoints probados y resultados, incluso si no sirven.
4. Consultar definiciones del Manifest para una muestra representativa de cada tipo, sin confundir datos estáticos con estado vivo.
5. Cerrar la matriz por campo y decidir qué vistas pueden publicarse. Si la cobertura prioritaria sigue insuficiente, revisar el alcance con el usuario antes de diseñar tablas.
