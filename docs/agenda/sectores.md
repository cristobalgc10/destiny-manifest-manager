# Sectores perdidos de mundo · Investigación 4.4.4.0

**Corte del 21 de diciembre de 2026.** El último día de reinicio publicado es el
20 de diciembre. Hay nueve destinos candidatos. Ninguno tiene una observación
diaria confirmada en este archivo. La regla de un sector por destino aparece en
las notas de Bungie. El calendario de Kyber es una hipótesis externa que todavía
necesita contraste en el juego. Mantener el estado público **desconocido**.

El [inventario bilingüe](sectores-inventario.md) reúne áreas, zonas de acceso,
hashes de destino y exploración, interactuables, dificultades,
modificadores y discrepancias de enemigos por variante. La investigación cubre
la muestra y los catálogos accesibles. No certifica la accesibilidad de todos los mapas.

## Qué cambió y hasta dónde se puede acreditar

La [actualización 9.0.0.1 de Bungie](https://www.bungie.net/7/en/News/Article/destiny_update_9_0_0_1)
del 15 de julio de 2025 figura en el [archivo de notas de Destiny.Bungie.Org](https://destiny.bungie.org/patchnotes/311).
En «Lost Sector Changes» indica que cada destino con dificultades superiores tiene
su propia rotación diaria y un sector activo. El original exige JavaScript en esta consulta.
El archivo reproduce la nota y enlaza al original. Cuenta como una única fuente documental.

Se buscaron menciones de «Lost Sector» en las 37 notas posteriores del
[archivo](https://destiny.bungie.org/patchnotes/) del 18 de julio de 2025 al
20 de octubre de 2026, entradas 312–348. Las encontradas tratan la
[aparición en Logística K1](https://destiny.bungie.org/patchnotes/315),
el [límite de Poder del botín](https://destiny.bungie.org/patchnotes/319)
y la [pantalla negra al entrar desde la bandera de Jardín del Éxodo 2A](https://destiny.bungie.org/patchnotes/333).
Ninguna de esas notas revoca la pauta. Este corte deja fuera avisos puntuales,
cambios silenciosos y comunicaciones posteriores no archivadas. No se verificó
que el mapa del 21 de diciembre la siga aplicando en cada destino.

## Qué significa cada identificador

| Nivel | Evidencia y límites |
| --- | --- |
| Zona normal | La lista de exploración 3142056444 de Bungie y las áreas de destino permiten ubicar 42 sectores de nueve destinos. El anexo separa otras 14 áreas históricas. Un hash de área no sirve para enlazar una ficha de actividad. |
| Actividades de dificultad superior | Los Manifest 2 y 3 contienen 101 actividades de tipo 103143560. Hay 27 parejas Experto/Maestro vinculadas a interactuables, 22 parejas Leyenda/Maestro antiguas y tres actividades de campaña. La coexistencia de dos hashes Maestro de un escenario no acredita dos lanzamientos actuales. |
| Campaña | El interactuable 2072343870 enlaza «El mensaje» partes I, II y III, hashes 816659206, 861801002 y 466424646. Exige progreso de La Forma Final. Explica el interactuable número 28. No contarlo como otro sector diario. |
| Portal | Confluencia 3056702872 y Logística K1 1604785891 pertenecen al tipo 3851289711, «Operaciones en solitario». Ambas aparecen los 87 días y están destacadas 12 y 11 días respectivamente. Sus variantes de mundo usan otros hashes. |
| Etiquetas y destinos | Los nombres españoles del Manifest son «Valle de Arcadia» para Nessus y «Débil Corazón» para The Pale Heart. Mantener también los alias para búsqueda. En los dos catálogos no se demostró otra pareja de mundo en Kepler, Territorio sin ley o un décimo destino. |

Las 101 definiciones del tipo tienen nombre en [ambos Manifest](sector_catalogo.csv). La búsqueda por
tipo y relaciones incluye entradas aunque carezcan de nombre. Los tres nodos del
grafo son referencias estáticas, insuficientes para reflejar los 27 pares. Para
buscar altas futuras, comparar por hash, relaciones, nombre original y destino,
incluidas actividades sin nombre, reclasificadas y entradas de campaña.

### Acceso y recompensas

Para las 54 variantes vinculadas a los 27 interactuables de mundo, las etiquetas
de requisitos indican completar primero el sector y el paso 5 de «A Spark of Hope».
La escuadra admite hasta tres participantes, sin emparejamiento automático.
Los requisitos de zona y los bloqueos efectivos de cada personaje son una comprobación
aparte. El campo estático de nivel de Luz vale cero. Kyber indica Poder 200 y
diferenciales de −20/−30 en Experto/Maestro. Mantenerlos como dato externo D,
pendiente de comprobar en el selector. El límite de Poder del botín no es un umbral de acceso.

| Variante | Tabla de recompensas del Manifest 3 | Límite |
| --- | --- | --- |
| Ambas | Núcleos de mejora, poco común, 3632457717 | Cantidad declarada 0. No representa una probabilidad ni un recuento obtenido. |
| Experto | En solitario, engrama excepcional peculiar 2284123716 y arma de leyenda poco común 3339998924 | Las 27 variantes comparten las etiquetas. |
| Maestro | En solitario, engrama excepcional común 4087193961 y arma de leyenda común 585074942 | Las 27 variantes comparten las etiquetas. |

El anexo compara las categorías descritas por los modificadores de Bungie con
las tablas de enemigos de Kyber. Discrepan en campeones 5 de 54 variantes y en
escudos 12 de 54. Son 13 variantes diferentes con alguna discrepancia. En Grieta
coinciden barrera y sobrecarga, pero el catálogo indica solar/vacío frente a arco/solar
en la guía. No publicar recuentos, sobrecargas, oleadas ni escudos como activos
sin revisar el selector de esa dificultad. No se demostró un arma concreta del día.

## Búsqueda en datos vivos

El [registro oficial de Bungie del 16 de julio de 2024](https://github.com/Bungie-net/api/blob/master/README.md)
documentó el soporte de sectores Experto y Maestro mediante interactuables.
Ese antecedente precede al cambio de 2025. En el [índice de la API](https://bungie-net.github.io/multi/index.html)
la vía de comprobación es el componente 204 de
[GetProfile](https://bungie-net.github.io/multi/operation_get_Destiny2-GetProfile.html)
o [GetCharacter](https://bungie-net.github.io/multi/operation_get_Destiny2-GetCharacter.html).

Se examinaron las [522 publicaciones](sector_muestra.csv) del 24 de septiembre
al 20 de diciembre de 2026, con hueco el 25 de octubre. Son 87 perfiles,
87 respuestas de hitos públicos, 87 de vendedores públicos y 261 de vendedores
por personaje. Se buscó cada referencia numérica por versión de Manifest en el
árbol completo de cada respuesta. El [resultado sin filas](sector_referencias.csv)
conserva la cabecera para diferenciar una búsqueda negativa de una que no se ejecutó.

| Fuente | Cruce realizado o prueba pendiente | Clasificación |
| --- | --- | --- |
| Perfil 204 | Cero referencias directas a los 101 hashes de actividad, 28 interactuables, 50 localizaciones y tres nodos por Manifest. La búsqueda incluye claves y valores decimales, no expresiones internas codificadas ni relaciones desconocidas. | F para el sector activo |
| Interactuables | Resolver `activityInteractableHash` más `activityInteractableElementIndex` contra `entries[index].activityHash`. Los [60 pares por versión](interactuables.csv), 30 por Manifest, se resolvieron todos fuera del tipo de sector. Las [87 uniones diarias](interactuables_dia.csv) tienen 27 o 28 pares y solo tres configuraciones. | A para las referencias vistas, F para la rotación |
| Dificultad y calaveras | El perfil contiene 23 colecciones distintas de dificultad y 279 seleccionables en cada versión. Las actividades de tipo sector no declaran hashes de esas colecciones que permitan unirlas. Los modificadores compartidos entre actividades no identifican un sector. | F |
| Hitos y vendedores | Ninguna referencia candidata en las respuestas públicas ni en las ventas por clase. El inventario y los contratos pueden mencionar un lugar sin habilitar su bandera. La ausencia de una venta no demuestra la retirada de un sector. | F |
| Destino, mapa, presentación y triunfos | Áreas, nodos y registros pueden indicar ubicación, descubrimiento, completitud o metas. No se observó un marcador de activación en esas definiciones estáticas. Un triunfo completado conserva un hecho pasado. | A para catálogo, F para el día |
| Hitos privados | No se recoge `CharacterProgressions` 202. Una prueba puntual autorizada podría buscar en `milestones` un hash de sector, tramo temporal y cambio al reiniciar. Contrastar con los nueve mapas y dos días, también en una cuenta con sectores desbloqueados. | E, sin respuesta real |
| Progreso y actividad realizada | Los componentes 700 y 900 son candidatos para estudiar condiciones de desbloqueo. Un historial de partidas que devolviese la variante documentaría una ejecución pasada por un jugador, con sesgo de acceso. No consultar ni publicar historial personal para construir una agenda comunitaria. | F para el resto del día y de destinos |

Reproducción mediante [study_sectors.py](../../scripts/study_sectors.py) en la
sesión de solo lectura indicada en su cabecera. Los originales permanecen en el archivo.
Para reproducir el catálogo, seleccionar por versión y lengua las definiciones de
actividad del tipo 103143560, invertir los enlaces de `DestinyActivityInteractableDefinition`,
resolver las ubicaciones de `activityLocationMappings` y contrastar las áreas de
`DestinyDestinationDefinition` con `DestinyChecklistDefinition` 3142056444.
Resolver nombres de variantes en es/en y los hashes de recompensas y modificadores en
`DestinyInventoryItemDefinition` y `DestinyActivityModifierDefinition`. Revisar aparte
las definiciones sin enlace. No unir por el nombre traducido del sector.

## Hipótesis externa por destino

La [página pública de Kyber](https://kyberscorner.com/destiny2/world-lost-sectors/)
calcula un índice circular a partir del 6 de julio de 2026, día cero, con cambio a
las 17:00 UTC. El primer término de cada fila corresponde a esa fecha. El índice
es el número de días civiles entre las fechas de reinicio, módulo la longitud de
la fila. La [tabla de nombres y hashes](sectores-inventario.md) permite traducir
el orden. El 21 de diciembre después del reinicio se cumplen 168 días, múltiplo
de 12. El 22 a las 17:00 UTC se cumplen 169. La última columna es una predicción
externa para contrastar, sin confirmación en el juego.

| Destino | Días | Orden propuesto desde el anclaje | 22/12 tras el corte |
| --- | ---: | --- | --- |
| Cosmódromo | 2 | Laberinto Veles → Jardín del Éxodo 2A | Jardín del Éxodo 2A |
| Ciudad Onírica | 3 | Cámara de Luz de Estrellas → Descanso de Afelión → Bahía Deseos Ahogados | Descanso de Afelión |
| ZME | 4 | Guarida del Carroñero → Excavación XII → Puerto Estelar IV → Cantera | Excavación XII |
| Europa | 3 | Perdición → Vacío Oculto → Búnker E15 | Vacío Oculto |
| Luna | 4 | Revelación K1 → Cuarteles K1 → Logística K1 → Comunión K1 | Cuarteles K1 |
| Neomuna | 3 | Precepto dorado → Emociódromo → Hidropónicos Delta | Emociódromo |
| Nessus | 1 propuesto | Confluencia. Falta resolver Grieta | Confluencia, baja confianza |
| Débil Corazón | 3 | Profundidades Olvidadas → Profundidades Rotas → Profundidades Florecientes | Profundidades Rotas |
| Mundo trono | 3 | Extracción → Metamorfosis → Sepulcro | Metamorfosis |

**Nessus queda abierto.** Kyber tiene una ficha de enemigos de The Rift, pero su
lista de rotación contiene solo The Conflux. Grieta, área 2670041043, interactuable
160425456, enlaza Experto 4259709416 y Maestro 4259709423. Es una pareja adicional
a los 26 sectores calculados por la página. Las dos explicaciones mínimas son una
actividad definida pero fuera de rotación o una omisión de la guía. Comprobar las
dos banderas incluso cuando aparezca Confluencia. No introducir una alternancia de
dos días sin observaciones.

### Independencia y vigencia de las fuentes

Consultas realizadas el **21 de diciembre de 2026**. Las notas acreditan la regla
general en su fecha. El calendario futuro de Kyber se genera con listas fijas.
Sus repeticiones son matemáticas. No hay fechas observadas independientes suficientes
para estimar acierto, cambios de fase, reinicios por temporada o excepciones por parche.

- [Destiny Director](https://twitter.com/D2_Director/status/1945148884067528780)
  devolvió una pantalla que requiere JavaScript. No se ha usado como confirmación.
- [TodayInDestiny](https://www.todayindestiny.com/ls_calendar) ofrece un calendario,
  pero no se obtuvo una serie de observaciones con procedencia comprobable. No se
  cuentan como independientes las páginas que puedan compartir la misma regla.
- [Blueberries](https://www.blueberries.gg/leveling/lost-sectors/) conserva una
  tabla de Herejía con rotación global anterior. No valida los nueve destinos.
  [Destinypedia](https://www.destinypedia.com/Lost_Sector) sirve como apoyo geográfico.
  [light.gg](https://www.light.gg/db/activities/4259709416/) devolvió 403 en la consulta
  de Grieta. Una ficha de catálogo por sí sola tampoco acreditaría activación.

## Verificación propuesta en el juego

1. Fijar antes de medir las nueve secuencias, la versión, el anclaje y los días
   de contraste. Comprobar acceso de patrulla y finalización normal de cada candidato.
   Si hay un bloqueo, repetir con otra cuenta que lo haya desbloqueado. Registrar
   el tipo de bloqueo sin guardar nombres, identificadores ni capturas personales.
2. Durante **12 días consecutivos** después de las 17:00 UTC, revisar los nueve mapas.
   Son 108 comprobaciones. El mínimo común múltiplo de 1, 2, 3 y 4 es 12. Hay al
   menos tres repeticiones para el ciclo más largo de la hipótesis. Registrar en cada
   destino cero, una o varias banderas y abrir el selector Experto/Maestro. Si el mapa
   no basta, comprobar el tótem físico. En Nessus revisar también Grieta cada día.
3. Anotar fecha UTC de reinicio, hora de observación, versión de juego, destino, zona,
   nombre, dificultades visibles, disponibilidad de inicio, requisito o fallo, campeones,
   escudos, modificadores, texto de recompensa y origen de la comprobación. Separar
   «sin acceso», «no revisado» y «mapa accesible sin bandera». Registrar la observación
   antes de consultar la predicción. Un mismo día no cuenta dos veces.
4. Usar días 0–7 para formular o corregir una hipótesis local y congelarla. Reservar
   días 8–11 para comprobarla, más dos controles en **día 14 y día 28** desde el
   primer día. Total de 14 jornadas y 126 comprobaciones de destino. Con inicio
   22/12/2026, el bloque termina el 02/01/2027 y los controles son 05/01 y 19/01.
   Si faltan fases o cambia una regla, recogerlas antes de aprobarla y reservar otro
   ciclo completo sin utilizar para ajustar el orden. No extrapolar un ciclo de un
   solo elemento a Nessus si faltó acceso a Grieta.
5. Una observación directa del juego (E) o una señal inequívoca y vigente de Bungie
   (A) confirma solo ese destino y día. Una regla que acierte la reserva completa
   y ambos controles puede pasar a **previsto** (C) para días futuros, con fuente
   y fecha de última validación. Hasta entonces conservar D como hipótesis interna
   y **desconocido** en la agenda. Una discrepancia observada gana ese día y suspende
   la previsión de ese destino. No mover automáticamente la fecha base.
6. Después de validar, proponer una comprobación semanal rotando el día de la semana
   para muestrear todas las fases y otra tras un parche, cambio de temporada, alta
   o baja de variantes, cambio de interactuable o aviso de la comunidad. Caducar la
   previsión tras dos controles semanales omitidos. Mantener evidencia por destino.
   Sin señal directa ni revisión del juego, una modificación silenciosa puede pasar
   inadvertida entre controles. No hay comprobaciones programadas por esta investigación.
