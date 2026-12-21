# Inventario operativo de actividades y rotaciones

**21 de diciembre de 2026.** [Método, niveles A–F y límites](README.md).
La tabla de [actividades](actividades.csv) contiene una fila por cada hash observado
y [variantes](variantes.csv) conserva las diferencias de dificultad y destino por versión.
Se leen junto a las reglas de familia de este documento. La clave es el hash, nunca
una traducción. Varios tipos comparten nombre y las versiones de una misma misión pueden
ocupar puestos distintos. [Referencias](referencias.csv) resuelve 26 objetivos, 184
modificadores y 198 objetos en cada versión. [Tipos](tipos.csv) contiene el recuento
de conjuntos, frecuencias, cambios y coexistencia con recompensas por cada tipo.

## Director, Operaciones y la antigua pantalla del Portal

La [actualización 9.7.0 de Bungie](https://www.bungie.net/7/en/News/Article/destiny_update_9_7_0)
([copia consultada](https://destiny.bungie.org/patchnotes/343)) retiró la pantalla del
Portal. Las Operaciones pasaron a la parte inferior del Director. Incursiones y mazmorras
tienen su propio nodo. Gambito se incorporó a Operaciones. La API sigue llamando Portal
al carrusel. Para la web propongo «Operaciones destacadas» y conservar Portal como
término de búsqueda. La correspondencia exacta de orden y visibilidad necesita cotejo visual.

Se siguió `DestinyGlobalConstantsDefinition.portalActivityGraphRootNodesWithIcons`
hasta **DestinyFireteamFinderActivityGraphDefinition**, no hasta los mapas de destinos.
[Árbol completo](portal.csv) con 139 nodos por versión, incluidos duplicados de nombre,
padres, hijos y hashes directamente relacionados. Los cinco grupos históricos del Manifest 3
no agotan los accesos del Director.

| Nombre español y raíz | Nodos | Hashes directos / observados / con foco en M3 | Contenido |
| --- | ---: | ---: | --- |
| Operaciones en solitario 1204273545 | 12 | 9 / 8 / 8 | Partida rápida normal y maestro, seis escenarios personalizables |
| Operaciones de la escuadra 4038998327 | 44 | 82 / 45 / 39 | Partida rápida, misiones, Alerta de la Vanguardia gran maestro |
| Operaciones de la arena 2699534027 | 14 | 20 / 9 / 9 | Partida rápida, Choque de queches, Contención de pesadillas, Alineación Astral y cuatro Anulaciones |
| Operaciones hito 2042336100 | 26 | 31 / 15 / 14 | Misiones excepcionales, Infiltración y Acometida. También nodos de Ofrenda y guaridas antiguas |
| Operaciones del Crisol 1246572235 | 43 | 58 / 25 / 18 | Modos, eventos, privados y carreras. [Detalle](crisol.md) |

Entre ambos Manifest se enlazan 105 hashes observados y 92 de los 93 con foco.
El restante es Gambito con matchmaking 472346104. La otra entrada 135431604
aparece siempre, sin foco. La existencia de un nodo con cero observaciones no acredita
que esté retirado. Ejemplo contrario documentado por Bungie, las guaridas de mazmorra
salieron de Operaciones hito aunque sobrevivan nodos como Pesadilla de Gahlran.

### Selección y recompensas

| Señal A para esta cuenta | Observación | Interpretación para la agenda |
| --- | --- | --- |
| Lista de actividades | 225–230 hashes por jornada, todos visibles en alguna clase | Una entrada puede ser auxiliar, heredada o inaccesible |
| Foco | 14–16 diarios, conjuntos iguales en las tres clases, 93 hashes | Selección observada, no exclusividad ni orden |
| Siete fijas | Gambito y seis partidas rápidas normales o maestro | Separar accesos estables de novedades. Conservar en catálogo |
| Desafíos | 1.365 pares actividad/día | Comparar tipo de objetivo y variantes, no confundir con foco |
| Objetos visibles | 1.361/1.361 pares destacados y 6.207 pares sin foco | Un premio visible no identifica por sí solo el carrusel |
| Grupo de presentación | 4.083 filas con foco llevan PickFirst y 522 sin foco también | El modo de presentación no prueba bonificación |
| Botín adicional disponible 506612838 | Tres Panteones los 87 días y ninguno destacado | Es una etiqueta específica, no una alarma global de doble botín |

[Comparación dentro de cada actividad](bonus.csv). En los 84 hashes que tuvieron
periodos con y sin foco aparecen objetos adicionales en la unión de días con foco.
Ninguno tiene objetos exclusivos de la unión sin foco. Es una asociación fuerte
y coherente con [Bonus Focus de Bungie](https://github.com/Bungie-net/api/blob/master/README.md).
No permite asignar cada objeto a una bonificación. Cambian también el día y la clase.
Para afirmarlo haría falta comparar en juego el mismo hash y dificultad antes y después,
separar la recompensa normal y contrastar el texto del premio. No anunciar un drop garantizado.

[Grupos de presentación](displays.csv) conserva el patrón de agrupación de cada fila.
El contrato distingue Aggregate 0, PickFirst 1 y Count 2. Al aplanar estos grupos se
podrían anunciar como simultáneas alternativas visibles. Los operandos de condiciones de
desbloqueo, progreso y datos del jugador deben seguir siendo privados.

### Qué rota dentro de Operaciones

- **Misión 556925641.** De 43 hashes, 34 en lista y tres en foco cada día. 37 llegaron
  a mostrarse en el carrusel, con 82 tríos y 86 cambios. Los otros seis son variantes
  de Alerta gran maestro. Por ejemplo, El contrabandista de armas 867864705 y 122763493
  comparten escenario pero no puesto ni objetivo. El foco es A y la previsión F.
- **Misión excepcional 1227821118.** Once entradas disponibles las 87 jornadas.
  Vox obscura, El susurro, ÁVALON, Presagio, Despersonalización, Hora cero, Estrellas
  errantes, La caída del kell, Escudo de serafín, Bis y Heliostato. Hubo una destacada
  en 67 días y ninguna en 20. Cambió 85/86 veces. Las once devolvieron permiso de unión
  en alguna clase y ninguna permitió liderar. No equivale a contenido retirado.
  Las notas de junio trasladaron las excepcionales de El susurro y Hora cero a la
  finalización de la actividad. No se verificó un segundo rotatorio semanal ni su catalizador.
- **Solitario 3851289711.** Dos accesos rápidos constantes y cero o un extra.
  Logística K1 11 días, Observatorio 15, Emperador Tifón 18, Confluencia 12, Creación 12
  y Las Minas de Sal 8. Quedan 11 días sin extra. Son escenarios reutilizados.
- **Arena 904017341.** Cuatro entradas en lista, una en foco. Las tres estables conviven
  con una variante semanal de Anulación. El foco cambia a diario y no sigue el ciclo de la lista.
- **Infiltración 2442898492.** Ambas permanentes en lista. Alterna el foco entre Competición
  de los Ancianos y La Espiral desde el 24 de septiembre. La discontinuidad explica un
  salto sin cambio. C con periodo de dos días y 34/34 en reserva.
- **Acometida 2897687202.** Una entrada disponible y destacada. La Corte de las Viudas
  y Centro Urbano alternan los martes. 12 cambios, periodo de 14 días, 34/34.
- **Alerta de la Vanguardia gran maestro.** Nodos 660525954 y 2449058537. Exactamente
  una de seis variantes con objetivo 3511848321 al día, ninguna en foco. Primera semana
  del 22 de septiembre y orden posterior en la tabla. B para la relación, C para el ciclo.
  Primera vuelta de seis semanas y 48/48 jornadas posteriores. Kyber confirma la actividad
  del 15 al 22 de diciembre. Los premios que muestra no se deducen del perfil.

| Orden | Alerta | Hash de actividad | Jornadas |
| ---: | --- | ---: | ---: |
| 1 | La Celda sin Sol | 3890808539 | 18 |
| 2 | Siniestro del Éxodo | 461602663 | 14 |
| 3 | El contrabandista de armas | 122763493 | 14 |
| 4 | Celador de nada | 2557918592 | 14 |
| 5 | Cuna de los viles | 3546656893 | 13 |
| 6 | Campo de Batalla de la Resistencia, ZME | 1928490084 | 14 |

**Ocaso clásico.** El tipo 575572995 devuelve 71 hashes en total y ocho cada día.
Cinco entradas fijas de otros contenidos y tres variantes, Avanzado, Experto y Maestro,
de uno de 22 grupos. La descripción permite identificar el escenario. Las listas clásicas
de Ocaso y Asaltos de la Vanguardia fueron sustituidas según 9.7.0. No anunciar el trío
diario como Ocaso jugable o Gran Maestro. Los 18 asaltos de tipo 4110605575, La deshonra
174131855 y la lista 743628305 se mantuvieron en los datos. Hay que resolver los nodos
de Operaciones actuales y conservar los demás como historia. La presencia de 105
definiciones con «Gran maestro» en el nombre no identifica la Alerta vigente.

### Dificultad, calaveras y modificadores

Los 472 hashes observados dieron `difficultyTier=2` incluso en variantes Maestro.
No sirve para rotular. Cruzar la variante de lanzamiento, sus requisitos y
`difficultyTierCollectionHash`. Las 261 listas contienen 6.003 colecciones de dificultad
y 24.012 posiciones, 12.528 habilitadas. **Todos los índices declarados valen cero**.
En [dificultades](dificultades.csv) el nombre se asocia por posición como hipótesis E,
nunca como nivel confirmado. Ejemplo, colección 1983475410 del gran maestro con dos
posiciones, Gran maestro y Definitivo en el catálogo, ambas con índice cero en vivo.
La colección 668256998 tiene 12 posiciones, incluidas seis de entrenamiento.

Hay 55.593 entradas de calaveras fijas y 327.555 seleccionables, 258.300 habilitadas,
en 72.819 colecciones seleccionables. Habilitada no significa elegida ni aplicada.
Separar las de actividad observadas en modifierHashes de los ajustes opcionales,
las restricciones de equipamiento y las exclusiones entre selecciones. Los grupos
de definición son necesarios para una ficha de configuración, no para calcular la fecha.
Antes de publicar una dificultad, comparar orden, identificadores y restricciones con
el selector del juego. No unir por el índice cero ni inferir campeones de una dificultad ajena.

## Destinos y actividades fuera del carrusel

Las series C son candidatas históricas. Las cortas acertaron 34/34 días reservados
salvo donde se indique otra prueba. Las fases **diarias** empiezan el 24 de septiembre
y las **semanales** en el reinicio del 22 de septiembre. La primera observación fue el día 24.
[Resultados reproducibles](periodos.csv). A corresponde a la presencia en la cuenta,
no a la disponibilidad global de contenido antiguo.

| Destino o familia | Variantes y condiciones observadas | Método y limitación |
| --- | --- | --- |
| Neomuna, Sobrecarga del terminal | Puerto Límíng 2375923691, Explanada del Céfiro 681459255, Parque de Ahimsa 508116160. 30/28/29 días | A y C cada tres días. Cambia la capacidad de liderar entre clases. No inferir el arma |
| Neomuna, Partición | Interactuable 2913103485. Reinicio 708242452, Puerta trasera 1026439577, Artillería 227379247. Índices 0, 2, 1. 32/27/28 días | A para el par, B para la misión, C cada tres semanas. Se perdería al leer solo availableActivities |
| Mundo trono, El Manantial | Defensa Zeerik 3333680772, Ataque Golmag 201280774, Defensa Vezuul 2948928434, Ataque Bor'gong 54269080. 22/22/22/21 días | A y C cada cuatro días. El nombre Ataque/Defensa pierde el jefe. Estándar observado, no anunciar Maestro por catálogo |
| Altares de Reflexión | Perspicacia + Elección, Catalizador + Perspicacia, Catalizador + Pacto, Elección + Pacto | A y C en cuatro semanas. Los cuatro interactuables permanecen, la pareja sale de actividades |
| Europa, Simulación | Protección 1262994080, Supervivencia 2361093350, Agilidad 3784931086 | A y C cada tres semanas |
| Europa, Cacería imperial | El Tecnócrata, La Sacerdotisa Oscura, La Guerrera. Cada una con Avanzado, Experto y Maestro | A y C tres semanas. Solo una clase aporta el grupo, comprobar desbloqueos |
| Luna, historia | En las profundidades 3172067552, El Más Allá 2294600711, Una perturbación misteriosa 845208861 | A y C cada tres semanas |
| Luna, Caza de Pesadillas | Tres de ocho por semana en tres dificultades. 24 hashes y nueve diarios | B y C. Ocho conjuntos semanales, 34/34 posteriores. Solo una clase |
| Anulación | Costa Enredada, Europa, Última Ciudad, La Luna | C cuatro semanas para la variante en lista. No para la selección del carrusel |
| Territorio sin ley | 90 variantes en Afueras de Liberación y Fortaleza de Hellas en Marte, Ciénaga de Selina y Artesia Mons en Venus, Matriz de Forja y Adamanto en Europa. Privada y con matchmaking | A. Tres a seis hashes por jornada. Contrabando, Sabotaje y Caza de recompensas repiten cada tres días (C). La zona exacta no ajusta 1–35 días. Requisitos de Los Desertores |
| Historia y campañas | Tipo 1686739444, 92 hashes, 59 diarios y 13 conjuntos semanales. Variantes Normal, Leyenda, Avanzado, Experto y Maestro | A, periodicidad global F. Separar campañas de La Reina Bruja, Eclipse, Luna, Europa y otras. La llegada y Primer contacto en Leyenda difieren en modificadores por clase los 87 días |
| Ciudad Onírica | El Pozo ciego 1893059148 siempre en lista. El trono 2032534090 siempre en lista, aunque el interactuable 229191714 aparece 32 días, cada tercera semana | C solo para la aparición del interactuable. Hipótesis B para fase de maldición, pendiente E del mapa y Petra. No identifica el desafío ascendente ni la intensidad de Pozo |
| Kepler | La invitación Normal 3583259793 y Leyenda 3124375945, El desierto perpetuo y épico | A para las entradas. F para misión diaria, zona o recompensa exclusiva de patrulla. No extrapolar un calendario de otro destino |
| Débil Corazón | Transmigración y campañas. Tres misiones El mensaje relacionadas con actividades de tipo sector | B para identidad. F para Derrocamiento, quistes, jefe diario o recompensa adicional |
| Retos de la Eternidad | Acceso 102866517 como tipo y Experto 1030714181 como actividad, ambos estables | A para presencia. F para orden de rondas y botín con estas señales |
| Ofrenda y conquistas | Ofrenda y tres variantes en interactuables. Otras selecciones de dificultad en fuentes comunitarias | D/E. No derivar el calendario de la mera existencia del selector |
| Distorsiones y eventos públicos | En junio Bungie describió una zona activa cada hora, eventos con nivel de equipo superior y premios específicos posibles | D/E para la zona. Un muestreo diario a la misma hora no valida ni detecta todos los saltos horarios |
| ZME, Nessus, Cosmódromo y otros destinos | Sectores, patrullas, misiones y escenarios reutilizados. Zona de Invasión Vex 231808097 existe en el catálogo de Neomuna | [Sectores y acceso](sectores.md). F para el evento instantáneo o su frecuencia sin indicador actual |
| Cinemáticas, espacios sociales, accesos sin nombre | Cuatro cinematográficas estables, El Enclave, Tesoros de Xûr y otros nodos auxiliares | Excluir del resumen diario. Conservar en catálogo. No confundir el espacio de Xûr con su visita |

**Campañas.** El conjunto completo de Historia no se repite en las 13 semanas,
pero al separar los tríos Avanzado, Experto y Maestro por destino aparecen dos ciclos.
En Eclipse (Neomuna y Órbita de Neptuno), La caída → Rompecuellos → No hay tiempo →
Medidas desesperadas → Primer contacto. Cinco semanas iniciales y 55/55 jornadas
posteriores. En La Reina Bruja (Mundo trono, Marte y Pirámide de Europa),
El ritual → La llegada → Los Espectros → La comunión → El engaño → La última
oportunidad. Seis semanas y 48/48 jornadas posteriores. El catálogo conserva otras
versiones Normal y Leyenda que no se someten a esta regla. C solo para la presencia
de esas variantes, E para verificar que el selector de cada campaña sigue ofreciéndolas.
En la prueba corta de Eclipse faltó una fase en el entrenamiento por el 25 de octubre.
Se evaluaron 33 de 34 días. La prueba semanal no requiere rellenar el hueco.

La secuencia semanal de Cazas de Pesadillas fue Ira/Servidumbre/Aislamiento,
Angustia/Locura/Orgullo, Ira/Desesperación/Miedo, Servidumbre/Orgullo/Aislamiento,
Angustia/Desesperación/Locura, Ira/Miedo/Aislamiento, Servidumbre/Angustia/Orgullo y
Desesperación/Locura/Miedo. Validar en una cuenta con otro progreso.
La [tabla de interactuables](interactuables.csv) y su [serie diaria](interactuables_dia.csv)
explican la coexistencia de Partición y el indicador de Trono. Coinciden en fase, no en causa.

## Incursiones, mazmorras y recompensas

**Hecho documentado en 9.7.0.** Dos incursiones y dos mazmorras semanales con equipo
de alta calidad repetible y excepciones semanales. **Señal B** en el gestor,
objetivos de desafío semanal por familia en 204. No usar cualquier desafío.
Los identificadores específicos permanecen en [actividades](actividades.csv) y sus
etiquetas en [referencias](referencias.csv). El calendario completo por día figura
en la [muestra de parejas](../../tests/fixtures/agenda_2026.csv).

| Semana inicial | Incursiones | Mazmorras |
| --- | --- | --- |
| 22 sep | Jardín de la Salvación y Raíz de las pesadillas | Doctrina desgarrada y Espira de la vigía |
| 29 sep | Cripta de la Piedra Profunda y El fin de Crota | El trono despedazado y Espectros de las Profundidades |
| 6 oct | Cámara de Cristal y El filo de la salvación | Foso de la Herejía y Ruina de la guerrera |
| 13 oct | Juramento del discípulo y Último deseo | Profecía y Huésped vespertino |
| 20 oct | Caída del Rey y Jardín de la Salvación | Garras de la avaricia y Doctrina desgarrada |
| 27 oct | Raíz de las pesadillas y Cripta de la Piedra Profunda | El trono despedazado y Dualidad |
| 3 nov | El fin de Crota y Cámara de Cristal | Foso de la Herejía y Espira de la vigía |
| 10 nov | El filo de la salvación y Juramento del discípulo | Profecía y Espectros de las Profundidades |
| 17 nov | Caída del Rey y Último deseo | Garras de la avaricia y Ruina de la guerrera |
| 24 nov | Vuelta a la primera pareja | Huésped vespertino y Dualidad |

C para nueve y diez semanas respectivamente. La repetición de la décima pareja
de mazmorras queda fuera del corte. El desierto perpetuo, su variante épica y Equilibrio
mantienen objetivos de todos los encuentros (2620817143, el mismo más 372927999 en
épico, y 897179824 en Equilibrio). Separarlos hasta que cambie la señal. Maestro no determina la rotación.
En Cámara, Crota y Caída del Rey aparece solo 21, 21 y 13 días, frente a los 87 de
Raíz, Juramento y El filo. En mazmorras, Espectros Maestro solo 21 días, Huésped y
Doctrina Maestro los 87. Una dificultad listada puede estar bloqueada.

**Contradicción comprobada.** Los [hitos](hitos.csv) incluyen diez incursiones,
Purificación y Engramas de clan semanales. No identifican las dos mazmorras. Al separar
los objetivos permanentes, las parejas públicas concuerdan 82/87 días. Los martes
29/09, 27/10, 17/11, 01/12 y 15/12, aun con fecha nueva y frescura global confirmada,
los objetivos públicos repitieron los del lunes y cambiaron el miércoles. Sucedió en
cinco de doce martes. Compatible con actualización parcial. No conocemos la hora real
de corrección. [Comparación diaria](contrastes.csv), columna mismos_semanales.
El campo hito_mismos_desafios compara además los permanentes y siempre difiere porque
falta el épico en hitos. Un respaldo sin OAuth puede detectar una pareja de incursiones
con cautela. No sustituir automáticamente al perfil durante una contradicción.

**Encuentros.** Los hitos contienen identificadores de cuatro o cinco fases por incursión.
No nombran inequívocamente un desafío de encuentro activo. No convertir la lista de fases
ni un objetivo de finalización en un calendario de retos. Las dos entradas de repetición
y bis de Panteón 153253948 y 4147455553 permanecen los 87 días con nombres de Calus y
Sacerdote de Guerra. Kyber indica Argos e Insurrección Primaria para el 15–22 de diciembre.
Las notas anuncian dos jefes desde el 16 de junio, pero las entradas estáticas no resuelven
esa pareja. Mantener D/E y contrastar en el selector de Incursiones y mazmorras.

**Botín.** Según la misma actualización, las incursiones destacadas ofrecen armas de
Visión profunda o armadura de nivel 5 en encuentros y desafíos, y armas adepto en
desafíos Maestro. En las mazmorras destacadas se documentan armas y armaduras de nivel 5.
El desafío del Director y cofres ocultos conservan límites semanales. Una compra semanal
de Visión profunda no es una concesión por cada partida. En mazmorras no destacadas
se distingue Estándar de nivel 3 y Maestro de nivel 5. No extender la repetibilidad al
exótico, al catalizador ni a la elegibilidad de un personaje sin evidencia específica.

Las [13 asociaciones explícitas de coleccionables](../agenda-4441.md#armas-excepcionales)
son pistas de origen, distintas de la elegibilidad actual. No se deduce el progreso de catalizador de un objeto visible. Las definiciones
de registros y coleccionables ayudan a documentar cómo se obtiene, pero no prueban una
rotación ni un intento elegible. No se verificó una lista universal de licencias.

### Corrección y ampliación del catálogo de excepcionales

Buscar solo «Incursión» o «Mazmorra» en la fuente del coleccionable omitía fuentes
que solo nombran la actividad. Nueva consulta en el Manifest 3 por fuente, nombre,
texto de pasos y registros. Los siete hashes de armas de esta tabla tienen tipo 3 y
nivel 6. Las referencias comunitarias se consultaron el 21 de diciembre de 2026.

| Actividad | Relación | Evidencia y uso |
| --- | --- | --- |
| Huésped vespertino | Rompehielos 1111334348 | A, el coleccionable nombra la mazmorra |
| Doctrina desgarrada | Barrena de Finalidad 331231237 | A, fuente explícita por nombre |
| Equilibrio | Reliquia Familiar 1685137410 | A, fuente explícita. 585035624 es armonización con el catalizador, no el arma |
| Garras de la avaricia | Gjallarhorn 1363886209 | B, aventura Y los lobos alzan el vuelo, paso 2729195975 exige la mazmorra |
| El trono despedazado | Terminadeseos 814876684 | B, paso 2411744491 del talismán. El registro 3918836030 exige equiparla y no acredita su obtención |
| Jardín de la Salvación | Divinidad 4103414242 | D, [Fragmentación divina](https://www.destinypedia.com/Divinity). El coleccionable solo indica aventura o desafío |
| Foso de la Herejía | Xenófago 1395261499 | D, [arma](https://www.destinypedia.com/Xenophage) y [pasos de El viaje](https://www.destinypedia.com/The_Journey), incluido jefe oculto |
| Profecía | Sin arma asociada acreditada | [Referencia comunitaria](https://www.destinypedia.com/Prophecy) indica que no tiene exclusiva. No crear pieza ficticia |

Conservar la diferencia entre origen, requisito de aventura y recompensa de encuentro.
El testimonio comunitario sobre un catalizador aleatorio en Panteón no identifica
el premio de esta semana. Para fichas completas contrastar el identificador de registro,
las entradas de objetos y el texto actual de la aventura. No extrapolar por nombre.
