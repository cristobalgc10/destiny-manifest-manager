# Crisol, Estandarte, Pruebas y carreras · 4.4.4.0

Investigación del 21 de diciembre de 2026. La última evidencia es del día de reinicio del 20 de diciembre. Las fechas son de 2026 y cambian a las 17:00 UTC. Este informe describe una cuenta. No acredita que todas las cuentas vieran lo mismo ni confirma la actividad de hoy.

**Decisión editorial propuesta.** Separar la lista diaria, la lista semanal, el evento, el destacado del Portal y el desafío. La lista diaria tiene una pauta de 28 días que merece seguimiento, pero su tamaño varía. «Modo diario» cubre las nueve posibilidades observadas. «3c3» excluiría erróneamente opciones o atribuiría una composición sin evidencia.

## Contraste con la actualización 9.7.0

El [texto de Bungie](https://www.bungie.net/7/en/News/Article/destiny_update_9_7_0)
consultado en el [archivo de notas](https://destiny.bungie.org/patchnotes/343) el 21 de diciembre
de 2026 identifica explícitamente **Arena: Colisión como 4c4**. El rótulo del rotatorio
pequeño en esas notas es 3c3 aunque incluya esa excepción. El aforo por sí solo sigue sin
resolver Dominio. Las partidas pequeñas pueden arrancar antes de llenar el grupo.
Bungie enumera los nueve modos grandes y las tres variantes de Estandarte dentro del
rotatorio 6c6. No fija allí la secuencia ni los 28 días. Su enumeración pequeña tampoco
explica por sí sola las nueve alternativas del archivo. La partida privada no da premios
de Operaciones. Los nodos antiguos del Crisol se sustituyeron por Operaciones del Crisol.

Pruebas pasó a realizar tres selecciones de mapas entre tres grupos, con uno a tres
mapas activos por semana y un arma del cofre del Faro extraída de un grupo semanal.
Un catálogo de mapas posibles no identifica la selección. Estandarte conserva su tarjeta,
sin restaurar el recorrido de rango. La recompensa adicional y la de MVP pasan a armas
del evento. El enfoque usa cifrados. En Competitivo hay un grupo de armas y armaduras.
Son reglas de diseño de junio, sujetas a cambios. No atribuir una pieza, mapa o bonus
semanal concreto sin evidencia vigente. «Portal» en este documento designa el campo
histórico de la API. Las Operaciones se acceden desde el Director.

## Qué se ha medido

- **A, observación directa de la cuenta.** 87 originales de perfil publicados entre el 24 de septiembre y el 20 de diciembre, tres clases por fecha. Falta el 25 de octubre. Hay 85 pares de días realmente consecutivos. No interpolar el hueco.
- **B, inferencia.** Para cada clase y fecha, cruzar los hashes de `characterActivities.data.*.availableActivities` con las definiciones españolas de la captura asociada. Manifest 2 hasta el 20 de octubre inclusive, Manifest 3 después. Las 28 definiciones observadas en este estudio son iguales en ambas versiones. Comparar por hash los conjuntos de actividad, foco, desafíos, modificadores, dificultades y recompensas entre clases sin conservar los identificadores de personajes.
- **C, previsión.** Solo las pautas con un tramo posterior comprobado se marcan como candidatas. Las comparaciones retrospectivas no sustituyen un ensayo prospectivo. **D** indica contraste externo, **E** comprobación en el juego y **F** carencia de evidencia. Las letras no certifican vigencia.
- El [CSV de señales diarias](../../tests/fixtures/agenda_2026.csv) permite repetir las pruebas temporales. En la columna semanal aparece el segundo modo de Estandarte o el modo ordinario. La columna diaria guarda la alternativa diaria o Pruebas. Las mediciones de foco y recompensas proceden de los originales privados leídos dentro del gestor.

En los 87 días las tres clases coinciden en los hashes presentes y en los destacados. Hay **siete entradas por día** al incluir la Liga de Carreras de Colibríes, seis sin ella. Los dos tipos españoles llamados «El Crisol» son 4088006058 y 1365291283 (Partida privada). El primero aporta 21 entradas distintas y el segundo una. Se añaden cuatro de Estandarte (2371050408), una de Pruebas (2112637710) y una de carreras (728792238). El criterio ampliado de búsqueda detectó las carreras por `isPvP` o modo antecesor 5. No se cuenta como modalidad ordinaria de combate.

### Inventario de actividades observadas

Nombres de `DestinyActivityDefinition` sin el sufijo «Con matchmaking». **Días** cuenta presencia, **Foco** corresponde a `isFocusedActivity`, **R** indica días con alguna `visibleRewards` y **C** días con `challenges`. **G/T** son máximos de escuadra y de todos los participantes. **MM** resume la descripción del modificador de matchmaking. **Dest.** cuenta hashes de actividad de destino únicos de `playlistItems`, sin afirmar que sean mapas diferentes ni estén todos activos. Los recuentos se hacen por día de una clase de referencia, después de comprobar coincidencia de presencia.

| Grupo | Nombre | Hash | Días | Foco | R | C | G/T | MM | Dest. |
|---|---|---:|---:|---:|---:|---:|---:|---|---:|
| Base | Disputa | 3986076500 | 87 | 15 | 15 | 0 | 6/6 | H | 31 |
| Base | Competitivo | 814159553 | 87 | 17 | 87 | 0 | 3/6 | D | 31 |
| Base | Partida privada | 3959500077 | 87 | 0 | 0 | 0 | 12/12 | — | 0 |
| Ordinaria | Control | 2546271325 | 63 | 11 | 11 | 63 | 6/12 | H | 31 |
| Semanal | Control de impulso | 2679233434 | 7 | 1 | 1 | 0 | 6/12 | H | 31 |
| Semanal | Calcinación por equipos | 1438876571 | 7 | 1 | 1 | 0 | 6/12 | H | 31 |
| Semanal | Supremacía | 3866751775 | 7 | 1 | 1 | 0 | 6/12 | H | 31 |
| Semanal | Enfrentamiento | 2855477577 | 7 | 1 | 1 | 0 | 6/12 | H | 31 |
| Semanal | Control de zonas | 1784390328 | 7 | 3 | 3 | 0 | 6/12 | H | 31 |
| Semanal | Mezcla de Hardware | 357861099 | 7 | 1 | 1 | 0 | 6/12 | H | 31 |
| Semanal | Caos | 2414366406 | 7 | 2 | 2 | 0 | 6/12 | L | 31 |
| Semanal | Grieta | 2731120265 | 7 | 0 | 0 | 0 | 6/12 | H | 31 |
| Semanal | Reliquia | 3861074991 | 7 | 2 | 2 | 0 | 6/12 | H | 31 |
| Diaria | Eliminación | 2459426953 | 7 | 0 | 0 | 0 | 3/6 | H | 31 |
| Diaria | Arena: Colisión | 2773684844 | 7 | 3 | 3 | 0 | 4/8 | L | 31 |
| Diaria | Metal pesado: Supremacía | 4288724222 | 10 | 2 | 2 | 0 | 3/6 | L | 2 |
| Diaria | Duelo | 3078484283 | 6 | 1 | 1 | 0 | 3/6 | H | 31 |
| Diaria | Dominio | 3918309429 | 6 | 0 | 0 | 0 | 4/8 | H | 30 |
| Diaria | Cuenta atrás | 3814447687 | 3 | 2 | 2 | 0 | 3/6 | H | 31 |
| Diaria | Supervivencia | 2585014358 | 6 | 2 | 2 | 0 | 3/6 | H | 31 |
| Diaria | Mezcla de Hardware 3c3 | 2792232159 | 3 | 0 | 0 | 0 | 3/6 | H | 31 |
| Diaria | Enfrentamiento 3c3 | 1548376125 | 3 | 0 | 0 | 0 | 3/6 | H | 31 |
| Estandarte | Control | 2870733370 | 24 | 6 | 24 | 0 | 6/12 | — | 31 |
| Estandarte | Erupción | 2570433546 | 11 | 2 | 11 | 11 | 6/12 | — | 31 |
| Estandarte | Fortaleza | 2684393063 | 6 | 2 | 6 | 6 | 6/12 | — | 31 |
| Estandarte | Tributo | 2454074184 | 7 | 2 | 7 | 7 | 6/12 | — | 22 |
| Fin de semana | Pruebas de Osiris | 2723561970 | 36 | 10 | 10 | 0 | 3/6 | P | 26 |
| Carreras | Liga de Carreras de Colibríes | 342590048 | 87 | 0 | 87 | 0 | 6/6 | — | 5 |

**Matchmaking.** Los 28 registros del catálogo tienen `minParty=1` e `isMatchmade=true`. Partida privada permite personalizar una partida con la escuadra según su descripción. El booleano, por sí mismo, no demuestra emparejamiento público. Las letras identifican los modificadores efectivamente recibidos en todas las jornadas de cada lista.

| Indicador | Hash del modificador | Qué documenta |
|---|---:|---|
| H | 3762799504 | Preferencia por evitar niveles de habilidad muy dispares. |
| D | 3799616428 | Preferencia por niveles de división competitiva similares. |
| P | 4028333781 | Con pase del Faro activo no se pondera habilidad. Con pase de Pruebas o del Faro completado se prioriza rendimiento semanal similar. |
| L | 4229728744 | Declara que no considera habilidad. No equivale por sí solo a confirmar prioridad de conexión. |
| — | | Sin uno de los cuatro textos anteriores. Algoritmo sin resolver. |

**Composición.** `maxParty` limita la escuadra de entrada. `maxPlayers` limita el total. Ninguno especifica por sí solo jugadores por bando. En los 28 hashes aparece `difficultyTier=2` en la muestra, sin que ese valor identifique rango competitivo o equipos. Publicar las siguientes precisiones por separado.

- Disputa es todos contra todos según su texto y modificador 1359116199. La Liga enfrenta al jugador con hasta cinco rivales según 762666189. Partida privada depende de la configuración.
- Enfrentamiento 3c3 y Mezcla de Hardware 3c3 llevan composición explícita en el nombre. Competitivo y Duelo figuran como 3 contra 3 en el resumen externo de esta semana. Control y Erupción de Estandarte figuran allí como 6 contra 6. Para estas cuatro últimas, la composición en ese resumen tiene evidencia D, no una confirmación histórica por partida.
- Los submodos de Competitivo, Mezclas, Control ordinario, los otros ocho semanales, Duelo, Eliminación, Supervivencia, Cuenta atrás, Dominio y Pruebas apuntan a modos con `isTeamBased=true`. En Metal pesado se habla de aliados. Para Arena y Metal pesado el submodo genérico 5 no aporta la composición. Arena y Dominio suman 13/51 jornadas sin Pruebas, con 4 de escuadra y 8 de total. No rotular automáticamente «4c4». En Estandarte, el modo 19 sirve de agregado y no resuelve por sí solo los equipos.
- **E/F.** Para acreditar composición exacta donde falta un rótulo, cotejar el selector del juego con la actividad y la fecha. Una partida observada confirma su instancia pero puede iniciarse incompleta. No se han consultado historiales de jugadores.

### Estructura observada por jornada

| Jornadas | Base diaria | Dos plazas semanales | Plaza de calendario |
|---:|---|---|---|
| 27 | Competitivo, Disputa, Partida privada y carreras | Control ordinario y un semanal | Una alternativa diaria, de martes a jueves |
| 36 | La misma | Control ordinario y un semanal | Pruebas, de viernes a lunes |
| 24 | La misma | Control de Estandarte y otro modo de Estandarte | Una alternativa diaria, incluido el fin de semana |

Estas combinaciones cubren las 87 jornadas. No hubo coexistencia entre Pruebas y Estandarte, ni entre Pruebas y una alternativa diaria. Sí hubo coexistencia de Pruebas y el semanal ordinario en los 36 días de Pruebas. Son observaciones, no restricciones permanentes de Bungie. Si aparecen dos candidatos en una plaza, conservar la nueva evidencia y pedir revisión.

## Pauta diaria y prueba temporal

La hipótesis se puede reconstruir sin dar por supuesto un orden de nueve modos. Tomar las primeras **53 jornadas**, del 24 de septiembre al 16 de noviembre. Comparar la identidad de la plaza diaria, incluyendo Pruebas, para desfases de 1 a 35 días de calendario. Comparar solo fechas existentes. El único desfase sin errores es de **28 días**, con 25/25 comparaciones en ese tramo. Las 28 posiciones están representadas. Congelar el hash por resto de días desde el martes 22 de septiembre módulo 28. No utilizar el día de la fila en el CSV como sustituto de la fecha.

| Semana del ciclo | Martes | Miércoles | Jueves | Viernes | Sábado | Domingo | Lunes |
|---|---|---|---|---|---|---|---|
| 0, Estandarte | Enfrentamiento 3c3 | Supervivencia | Eliminación | Arena | Metal pesado | Duelo | Dominio |
| 1 | Duelo | Cuenta atrás | Dominio | Pruebas | Pruebas | Pruebas | Pruebas |
| 2 | Supervivencia | Metal pesado | Eliminación | Pruebas | Pruebas | Pruebas | Pruebas |
| 3 | Mezcla de Hardware 3c3 | Metal pesado | Arena | Pruebas | Pruebas | Pruebas | Pruebas |

**Validación retrospectiva separada.** Del 17 de noviembre al 20 de diciembre la plantilla predice **34/34 jornadas**, 22 alternativas diarias y 12 de Pruebas. En toda la muestra hay 58/58 coincidencias a 28 días y 31/31 a 56. A 28 días, 34/34 de las parejas sin Pruebas coinciden. En esa misma comparación el foco del Portal coincide únicamente **12/58**. No proyectar el foco usando esta plantilla.

**C, candidata.** La primera comprobación prospectiva del martes 22 de diciembre es **Duelo, 3078484283**. El miércoles 23 se espera Cuenta atrás y el jueves 24 Dominio. No se ha observado aún ninguna de esas tres jornadas. Si el viernes 25 no aparece Pruebas, no existe evidencia de qué alternativa corresponde a ese viernes en ausencia del evento. No rellenar ese hueco con la semana 0. No hay evidencia de independencia entre la cadencia del evento y la lista diaria.

## Semanas, Estandarte y Pruebas

| Martes del ciclo observado | Lista distintiva | Cobertura |
|---|---|---:|
| 22 sep | Estandarte, Erupción | 5/7 |
| 29 sep | Control de impulso | 7/7 |
| 6 oct | Calcinación por equipos | 7/7 |
| 13 oct | Supremacía | 7/7 |
| 20 oct | Estandarte, Fortaleza | 6/7 |
| 27 oct | Enfrentamiento | 7/7 |
| 3 nov | Control de zonas | 7/7 |
| 10 nov | Mezcla de Hardware | 7/7 |
| 17 nov | Estandarte, Tributo | 7/7 |
| 24 nov | Caos | 7/7 |
| 1 dic | Grieta | 7/7 |
| 8 dic | Reliquia | 7/7 |
| 15 dic | Estandarte, Erupción | 6/7 al corte |

- **Semanal ordinario, B para observación y F para la repetición.** Hay nueve modos en nueve semanas ordinarias, cada uno una sola vez. No hay una segunda vuelta en la que demostrar una pausa del índice. Una secuencia más larga con huecos fijos podría producir la misma muestra. La predicción de Control de impulso para el 22 de diciembre prueba por primera vez ese salto tras Estandarte. Continuar con Calcinación por equipos el 29 y Supremacía el 5 de enero de 2027. No presentar esa continuación como hecho.
- **Estandarte, B/C.** Las dos primeras ventanas separadas por cuatro semanas permiten contrastar las siguientes, 17 de noviembre y 15 de diciembre, con acierto en ambas. La secuencia Erupción, Fortaleza, Tributo tiene una sola repetición posterior de Erupción. Hay poca evidencia para pronosticar el segundo modo. Valus Saladino 895295461 aparece exactamente en las 24 jornadas del evento. La armonización 2472648659 figura las 87. No usar la armonización como marcador.
- **Advertencia sobre el modo 88.** Los cuatro registros de Estandarte comparten `directActivityModeType=88` y `directActivityModeHash=2732566144`. La definición de modo 2732566144 se llama **Grieta**. La playlist ordinaria Grieta 2731120265 lleva modo directo genérico 5 y modo 88 en los destinos. Para separar los dos Controles, cotejar el hash de actividad y el tipo 2371050408 además del nombre. Para Estandarte exigir evidencia del segundo modo cuando se afirme cuál es.
- **Pruebas, A para aparición y F para acceso universal.** Nueve fines de semana, 36 días. San-14 765357505, Shaxx 3603221665 y Armonización de las Pruebas 3136842345 aparecen las 87 jornadas. Ninguno prueba apertura. Los 36 días las tres clases tienen `isVisible=true` pero `canLead=false` y `canJoin=false`. Los índices fallidos del perfil apuntan al requisito de Renegades, a un pase y al umbral de Poder. No inferir el inventario de licencias de la cuenta ni publicar requisitos personales. En las otras 573 combinaciones de actividad y día las dos capacidades son verdaderas. Todas las 609 combinaciones de actividad y día están marcadas visibles.
- El Manifest también enumera condiciones potenciales de acceso o suspensión, progreso de introducción, validación de cuenta, suscripción de consola y conversación con Shaxx o Saladino en listas concretas. Una etiqueta de requisito estática no acredita un bloqueo. Resolver solo índices de fallo válidos de la misma versión. El acceso personal puede cambiar sin cambiar la lista.

## Foco, desafíos, botín y reputación

**Tres señales distintas.** Hay exactamente un foco entre las siete entradas y una lista con desafío por jornada. El foco y el desafío coinciden en 17 jornadas (11 Control ordinario, dos Erupción, dos Fortaleza y dos Tributo). La lista de desafío siempre es Control ordinario o la segunda de Estandarte. El Control de Estandarte nunca porta ese desafío en la muestra.

- El objetivo 4246048527 tiene `completionValue=3`. Su texto describe la primera etapa de un desafío por completar actividades, con arma Obra Maestra, rasgo extra, potenciador de Poder y nivel de equipamiento. No convertirlo en progreso personal publicado ni prometer repetibilidad. La retirada de un desafío tras completarlo en otra cuenta sigue sin probarse.
- **87/87** focos muestran al menos una recompensa para la clase de referencia. Se observan 58 con un hash distinto y 29 con dos. Otras **193** combinaciones de lista y fecha sin foco muestran también algún premio. Son los 87 días de carreras, 70 de Competitivo y 36 de Estandarte sin foco en la entrada concreta. Las restantes 329 combinaciones no muestran premios. Una recompensa visible no identifica por sí sola el destacado ni garantiza un multiplicador.
- En **18 fechas** varía `visibleRewards` entre clases y siempre en la lista destacada. La diferencia simétrica entre la unión y la intersección de las ofertas se limita a 15 definiciones de armadura distintas, cinco por clase. Las fechas fueron 27 sep, 1, 8, 9, 21, 22, 28, 29 y 31 oct, 1, 3, 5, 6, 13 y 14 nov y 11, 13 y 20 dic. No hay divergencias de clase en foco, visibilidad, capacidad de iniciar o unirse, dificultad, desafíos ni hashes de modificadores. Publicar una variante solo en su contexto de clase, si se aprueba.
- Buscar objetos en `visibleRewards[].rewardItems[].itemQuantity.itemHash`. En Competitivo se observó Equipamiento del Crisol 2427063084 los 87 días. Entre los objetos visibles de Pruebas figuraron Qua Vinctus IV 337893613 y Viento otoñal 2150012407. No atribuirles la condición de arma adepta del fin de semana. Tampoco dar por agotada la tabla de botín cuando la lista visible está vacía.
- El resumen de Kyber del 15 al 22 de diciembre indica *Unending Tempest* como recompensa semanal de Erupción. La cuenta muestra Engrama del Estandarte de Hierro 2359714535 y, en dos de las once jornadas de Erupción durante la muestra, Timonel 2325078119 para la clase de referencia. El catálogo incluye Tempestad Interminable 2579239009 entre múltiples opciones. Hay 16 entradas de `challenges[].displayRewards` en la definición de Erupción. No son un selector inequívoco de la recompensa semanal. Contrastar el panel del desafío en el juego.
- Puntuación del Crisol activada 3952830384 describe resultado, rendimiento individual, rango, nivel competitivo y pases. El Multiplicador del Estandarte de Hierro 2882208979 usa variables de equipo y rendimiento personales. No demuestran una semana de reputación doble. Comprobar un modificador específico de bonificación vigente, una comunicación oficial fechada o el juego. La ausencia de tal marcador aquí deja el evento de recompensa doble en F.
- Las mezclas ofrecen varias reglas potenciales. La semanal tiene 93 entradas para 31 destinos con Control, Supremacía o Control de zonas. La de 3c3 tiene 93 con Supervivencia, Cuenta atrás o Duelo. Competitivo tiene 124 entradas para 31 destinos, con modos 37, 89 y 12. Los modificadores personales incluyen Serie de posicionamiento 1505377421. No publicar su progreso.
- **Mapa de Pruebas, F/E.** 41 entradas de playlist para 26 hashes distintos, entre ellos Jabalina-4 176316743, Las Cenizas 1229253616 y Valle infinito 1960008274. Existen repeticiones y pesos cero. Los 36 días llega el mismo conjunto de modificadores, incluidas Reglas de Dominio 4263658911. Las actividades de hitos públicos proyectadas no comparten ninguno de estos 28 hashes. No se halló un selector de mapa semanal. Contrastar el rótulo de la lista en el juego o un anuncio explícito. Una partida aislada no demuestra exclusividad del mapa.

### Rotación adicional de la Liga de Carreras de Colibríes

La actividad 342590048 tiene modo 94 y cinco destinos de playlist. El modificador 762666189 describe carreras, triunfos y objetos cosméticos posibles. **La recompensa visible que rota es un arma**, con el mismo hash entre clases y una sola opción observada por jornada. No confundirla con un vehículo ni convertirla en premio garantizado.

| Primera fecha del patrón | Hash | Arma | Tipo |
|---|---:|---|---|
| 24 sep | 393652859 | Terciopelo-4bl | Espada |
| 25 sep | 3210792817 | Vikala SF4 | Subfusil |
| 26 sep | 1361871430 | Veillantif-D | Fusil de pulsos |
| 27 sep | 391069235 | Crux Celeritas IV | Lanzacohetes |
| 28 sep | 193009988 | Gamusino Mk. 47 | Fusil automático |
| 29 sep | 3610531207 | Accelerando-42 | Fusil de fusión |

La plantilla de seis días anclada el 24 de septiembre reproduce 81/81 observaciones siguientes, contando también el día sin captura en el calendario. En comparaciones directas, 80/80 a seis días, 74/74 a doce días y 0/79 a siete días. El periodo se identificó retrospectivamente. Para una prueba con tramo de identificación más largo, las dos primeras vueltas identifican la repetición y las 75 jornadas restantes coinciden. **C, candidata de alta consistencia interna**, pendiente de contraste tras actualización.

## Laboratorios, eventos y catálogo

El [anexo de listas del Manifest](crisol-listas.csv) contiene los 215 registros con `isPlaylist=true` del barrido ampliado, con límites, hashes y días de aparición. Combina la condición `isPvP=true`, la inclusión del modo 5 en `activityModeTypes` o la pertenencia a los tipos 1365291283, 2112637710, 2278747016, 2371050408, 3252144427, 3610972626, 3956381302, 3990775146 y 4088006058. El filtro amplio incluye contenido adyacente y antiguo. En las versiones 2 y 3 se obtienen los mismos 747 hashes candidatos. En la 3 hay 532 elementos que no son listas y 68 sin nombre en el conjunto, cinco de ellos listas. El anexo usa los metadatos de la versión 3 y días de aparición del perfil. Partida privada es la entrada observada que no figura como playlist.

- 27 de las 215 listas aparecen en el perfil. Las demás no pueden calificarse de retiradas solo por faltar en esta cuenta.
- Laboratorios del Crisol (2278747016) conserva 1709912095, 2598372743, 3135101885 y 3617269021. Laboratorios de las Pruebas conserva 1618614855, 2100434883 y 2431109627. Ninguna de esas siete listas aparece en las 87 jornadas. Laboratorio de Eventide es un nombre de mapa, incapaz de acreditar la presencia de Laboratorios.
- Días Escarlata 2444890541, Pruebas de los Nueve 2737374369, Dobles 2063575880, Control: Jaque mate 2465027225 y Por libre: Competitivo 2607135461 son ejemplos del catálogo sin observación en la muestra. **F para su activación actual**. No añadirlos a la agenda por su sola existencia.
- Repetir el barrido por tipo, ascendencia de modo y señal PvP tras cada actualización, además de revisar altas que no coincidan con los filtros. Ante un nuevo hash, un cambio de nombre o reglas, guardar la observación como pendiente de clasificación y suspender solo el pronóstico que contradiga. Comparar por fecha efectiva, nunca desplazar el ciclo por una caída de captura.

## Fuentes y contraste externo

Consulta del **21 de diciembre de 2026** en todos los enlaces.

1. [Índice oficial de Bungie](https://bungie-net.github.io/multi/index.html), [GetProfile](https://bungie-net.github.io/multi/operation_get_Destiny2-GetProfile.html), [DestinyActivity](https://bungie-net.github.io/multi/schema_Destiny-DestinyActivity.html) y [definición de actividad](https://bungie-net.github.io/multi/schema_Destiny-Definitions-DestinyActivityDefinition.html). El perfil observado aporta la selección, el catálogo aporta metadatos. Las capturas son de cuenta con componentes 100, 200 y 204.
2. [Matchmaking](https://bungie-net.github.io/multi/schema_Destiny-Definitions-DestinyActivityMatchmakingBlockDefinition.html) y [modos de actividad](https://bungie-net.github.io/multi/schema_Destiny-Definitions-DestinyActivityModeDefinition.html). Las definiciones distinguen límite de escuadra, límite total y modos agregados. No inferir juego individual de un modo agregado con `isTeamBased=false`.
3. [Kyber's Corner, resumen semanal](https://kyberscorner.com/destiny2/weekly-reset/). La edición visible del 15 al 22 de diciembre coincide en Control de Estandarte y Erupción. Su lista diaria es móvil y la fecha semanal no demuestra el día concreto al que corresponde cada rótulo.
4. [Kyber's Corner, Estandarte](https://kyberscorner.com/destiny2/iron-banner/). La página consultada conserva en el HTML una referencia al 17 de noviembre y estado no disponible junto con modalidades de Control y Erupción. Puede tratarse de una plantilla dependiente de JavaScript. No usar como estado vigente. [Pruebas](https://kyberscorner.com/destiny2/trials/) tampoco aporta en el texto consultado una serie verificable de mapas. Las tres páginas comparten editor.
5. [Destinypedia, Crucible](https://www.destinypedia.com/Crucible). Material histórico con referencias a distintas épocas de Destiny y Destiny 2. No valida por sí mismo la plantilla actual. El portal de ayuda de Bungie no fue accesible en la consulta directa. No se verificó un anuncio oficial que garantice la permanencia futura de estos ciclos.
