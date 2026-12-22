# Sectores de mundo · Inventario por zona y dificultad

Corte del 21 de diciembre de 2026. [Investigación, decisiones y fuentes](sectores.md).
Las definiciones identifican contenido. Ninguna fila acredita el sector activo del día.

## Destinos y ruta normal

La actividad de exploración es la del destino. La entrada física a la zona se identifica por
su área (`DestinyDestinationDefinition.bubbles[].hash`). No se ha encontrado una actividad
de lanzamiento normal distinta por sector. No usar el hash de área como hash de actividad.
La zona de acceso procede del mapa comunitario de [Destinypedia](https://www.destinypedia.com/Lost_Sector),
cruzada con nombres en español e inglés del Manifest 3. Los nombres de las áreas
son los de Bungie, incluidos los nombres propios no traducidos.

| Destino | Destino ID | Exploración libre ID | Áreas | Ciclo externo (días) | Orden externo desde 06/07/2026 |
| --- | --- | --- | --- | --- | --- |
| Cosmódromo | 3990611421 | 1928961926 | 2 | 2 | Laberinto Veles → Jardín del Éxodo 2A |
| La Ciudad Onírica | 1416096592 | 2856932809 | 3 | 3 | Cámara de Luz de Estrellas → Descanso de Afelión → Bahía Deseos Ahogados |
| Zona Muerta Europea | 697502628 | 2707682597 | 16 | 4 | Guarida del Carroñero → Excavación XII → Puerto Estelar IV → Cantera |
| Europa | 1729879943 | 1813752023 | 3 | 3 | Perdición → Vacío Oculto → Búnker E15 |
| La Luna | 677774031 | 506197732 | 4 | 4 | Revelación K1 → Cuarteles K1 → Logística K1 → Comunión K1 |
| Neomuna | 2481646875 | 2992386051 | 3 | 3 | Precepto dorado → Emociódromo → Hidropónicos Delta |
| Valle de Arcadia | 3607432451 | 2999437600 | 5 | 1 | Confluencia |
| Débil Corazón | 3998251206 | 3312889894 | 3 | 3 | Profundidades Olvidadas → Profundidades Rotas → Profundidades Florecientes |
| Mundo trono de Savathûn | 2244580325 | 359399753 | 3 | 3 | Extracción → Metamorfosis → Sepulcro |
| Arcología del Nuevo Pacífico | 2388758973 | 4166562681 | 3 | 0 | — |
| Echo Mesa | 2218917881 | 4159221189 | 3 | 0 | — |
| Mercurio | 1993421442 | 1073289414 | 1 | 0 | — |
| Cuenca de Hellas | 308080871 | 1233767907 | 2 | 0 | — |
| La Costa Enredada | 359854275 | 1928964033 | 5 | 0 | — |

En la lista Bungie 3142056444 están los primeros nueve destinos. Los cinco últimos
corresponden a áreas históricas de Titán, Ío, Mercurio, Marte y la Costa Enredada.
Los hashes de exploración permanecen en el catálogo aunque un destino no se pueda visitar.
El nombre de Nessus en la definición de destino es Valle de Arcadia. Para The Pale Heart
la traducción del Manifest es Débil Corazón. En la Costa Enredada se usa el destino de
exploración 359854275, aunque las variantes antiguas de El Tanque Vacío apunten a 3821439926.
La versión antigua del Emociódromo apunta al destino sin nombre 2840790126.

## 42 sectores de exploración y 14 históricos

- **D1 a D4** indican la posición, empezando en 1, en el cálculo de Kyber. Son hipótesis externas.
- **F** tiene las dos dificultades e interactuable pero su participación sigue sin determinar.
- **P** indica exploración sin pareja Experto/Maestro identificada. **H** es un área histórica fuera de la lista actual.
- **E y M** son hashes de actividad enlazados por el interactuable (índice 0 y 1). El hash del
  interactuable coincide con el de la ubicación de lanzamiento en estos 27 casos.
  **L y M anteriores** son la pareja Leyenda/Maestro sin dicho enlace actual.
- El guion indica que no se ha identificado esa variante. Una ausencia de señal en la cuenta
  no demuestra que Bungie retirase una actividad.

| Destino | Acceso | Sector ES | Sector EN | Área | Interactuable | E | M | L anterior | M anterior | Clase |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Cosmódromo | La División | Jardín del Éxodo 2A | Exodus Garden 2A | 1723549208 | 1149925081 | 2504276275 | 2504276276 | 2936791996 | 2936791995 | D2 |
| Cosmódromo | Costa Olvidada | Laberinto Veles | Veles Labyrinth | 1799766936 | 624426925 | 2310698359 | 2310698352 | 3094493720 | 3094493727 | D1 |
| La Ciudad Onírica | Brumas Divalianas | Bahía Deseos Ahogados | Bay of Drowned Wishes | 735161098 | 3437676242 | 628527324 | 628527323 | 660710127 | 660710120 | D3 |
| La Ciudad Onírica | El Litoral | Descanso de Afelión | Aphelion's Rest | 544256237 | 2610536081 | 2571435841 | 2571435846 | 1898610132 | 1898610131 | D2 |
| La Ciudad Onírica | Rheasilvia | Cámara de Luz de Estrellas | Chamber of Starlight | 3366050756 | 855586974 | 457172842 | 457172845 | 4206916275 | 4206916276 | D1 |
| Zona Muerta Europea | Base de Artillería Hades | Siniestro del Explorador | Pathfinder's Crash | 698761454 | — | — | — | — | — | P |
| Zona Muerta Europea | Base de Artillería Hades | El Foso | The Pit | 698761453 | — | — | — | — | — | P |
| Zona Muerta Europea | Base de Artillería Hades | Excavación XII | Excavation Site XII | 698761455 | 3113821059 | 3350278559 | 3350278552 | 548616650 | 548616653 | D2 |
| Zona Muerta Europea | Afueras | Guarida del Carroñero | Scavenger's Den | 3077328794 | 374147916 | 144485114 | 144485117 | 1905792149 | 1905792146 | D1 |
| Zona Muerta Europea | Afueras | Alcantarilla | The Drain | 3077328795 | — | — | — | — | — | P |
| Zona Muerta Europea | Afueras | Cataratas Susurrantes | Whispered Falls | 3077328792 | — | — | — | — | — | P |
| Zona Muerta Europea | Barranco | Abismo Inundado | Flooded Chasm | 486266603 | — | — | — | — | — | P |
| Zona Muerta Europea | Lodazal | Caverna de las Almas | Cavern of Souls | 656412907 | — | — | — | — | — | P |
| Zona Muerta Europea | Lodazal | Arboleda Sagrada | Hallowed Grove | 656412904 | — | — | — | — | — | P |
| Zona Muerta Europea | Lodazal | Conducto 13 | Shaft 13 | 656412905 | — | — | — | — | — | P |
| Zona Muerta Europea | Islas Sumergidas | Puerto Estelar IV | Skydock IV | 2917555721 | 4289296913 | 55186263 | 55186256 | — | — | D3 |
| Zona Muerta Europea | Islas Sumergidas | Cantera | The Quarry | 2917555722 | 4289296914 | 1344654780 | 1344654779 | 3253890607 | 3253890600 | D4 |
| Zona Muerta Europea | Trostlandia | Atrio | Atrium | 3221637869 | — | — | — | — | — | P |
| Zona Muerta Europea | Trostlandia | Terminal Este | Terminus East | 3221637870 | — | — | — | — | — | P |
| Zona Muerta Europea | Trostlandia | Camino de la Viuda | Widow's Walk | 3221637871 | — | — | — | — | — | P |
| Zona Muerta Europea | Bahía del Viento | El Lamento | The Weep | 1943701544 | — | — | — | — | — | P |
| Europa | Ruinas de Eventide | Búnker E15 | Bunker E15 | 1247760733 | 63350972 | 3981864036 | 3981864035 | 1648125541 | 1648125538 | D3 |
| Europa | Abismo de Asterión | Vacío Oculto | Concealed Void | 4129597795 | 3132214484 | 4044885806 | 4044885801 | 912873277 | 912873274 | D2 |
| Europa | Cresta de Cadmus | Perdición | Perdition | 3723853248 | 145076247 | 1962464165 | 1962464162 | 1070981430 | 1070981425 | D1 |
| La Luna | Línea del Arquero | Logística K1 | K1 Logistics | 3107092550 | 4288007309 | 3229581111 | 3229581104 | 567131512 | 567131519 | D3 |
| La Luna | Ancla de la Luz | Comunión K1 | K1 Communion | 2367480803 | 272987562 | 1956131630 | 1956131625 | 2829206727 | 2829206720 | D4 |
| La Luna | Boca del Infierno | Cuarteles K1 | K1 Crew Quarters | 730551779 | 3207187852 | 1525311382 | 1525311377 | 184186581 | 184186578 | D2 |
| La Luna | Puerto de las Lamentaciones | Revelación K1 | K1 Revelation | 848710979 | 4163097728 | 1174061510 | 1174061505 | 3911969233 | 3911969238 | D1 |
| Neomuna | Parque de Ahimsa | Precepto dorado | Gilded Precept | 2445979888 | 2766829403 | 2983905025 | 2983905030 | — | — | D1 |
| Neomuna | Explanada del Céfiro | Hidropónicos Delta | Hydroponics Delta | 3578268109 | 1730091576 | 1869786712 | 1869786719 | — | — | D3 |
| Neomuna | Puerto Límíng | Emociódromo | Thrilladrome | 1594226865 | 2430881244 | 584726932 | 584726931 | 3416795605 | 3416795602 | D2 |
| Valle de Arcadia | Filo del Artefacto | Planetario | The Orrery | 1266022411 | — | — | — | — | — | P |
| Valle de Arcadia | Éxodo Negro | Grieta | The Rift | 2670041043 | 160425456 | 4259709416 | 4259709423 | 1551471969 | 1551471974 | F |
| Valle de Arcadia | Claro de los Ecos | Pozo de carroña | The Carrion Pit | 3740799821 | — | — | — | — | — | P |
| Valle de Arcadia | Cisterna | Confluencia | The Conflux | 4135982017 | 1993847266 | 4269987990 | 4269987985 | 1163502303 | 1163502296 | D1 |
| Valle de Arcadia | Maraña | Guarida de los Antiguos | Ancient's Haunt | 597444871 | — | — | — | — | — | P |
| Débil Corazón | Impasse | Profundidades Rotas | The Broken Deep | 59266754 | 2849177858 | 2875391872 | 2875391879 | — | — | D2 |
| Débil Corazón | Desembarco | Profundidades Olvidadas | The Forgotten Deep | 2432117166 | 1454369718 | 699527776 | 699527783 | — | — | D1 |
| Débil Corazón | Florecimiento | Profundidades Florecientes | The Blooming Deep | 813744898 | 3244236274 | 3995113176 | 3995113183 | — | — | D3 |
| Mundo trono de Savathûn | Ciénaga | Extracción | Extraction | 2503595015 | 3272405638 | 1509764568 | 1509764575 | 145221019 | 145221020 | D1 |
| Mundo trono de Savathûn | Canal Floreciente | Sepulcro | Sepulcher | 1852691886 | 2626249783 | 212477861 | 212477858 | 480864726 | 480864721 | D3 |
| Mundo trono de Savathûn | Miasma | Metamorfosis | Metamorphosis | 2957496409 | 3259782184 | 283251614 | 283251609 | 3678847129 | 3678847134 | D2 |
| Arcología del Nuevo Pacífico | Mirador de la Sirena | Desagüe de Metano | Methane Flush | 3286847986 | — | — | — | — | — | H |
| Arcología del Nuevo Pacífico | Plataforma | Muelle de Carga 3 | Cargo Bay 3 | 964095579 | — | — | — | — | — | H |
| Arcología del Nuevo Pacífico | Plataforma | Cuarteles DS-2 | DS Quarters-2 | 964095576 | — | — | — | — | — | H |
| Echo Mesa | Oasis Perdido | Arboleda de Ulan-Tan | Grove of Ulan-Tan | 2815380496 | — | — | — | — | — | H |
| Echo Mesa | La Ruptura | Conducto Afix | Aphix Conduit | 4012600681 | — | — | — | — | — | H |
| Echo Mesa | La Ruptura | Santuario de Huesos | Sanctum of Bones | 4012600682 | — | — | — | — | — | H |
| Mercurio | El Faro | Refugio del Paria | Pariah's Refuge | 1018391425 | — | — | — | — | — | H |
| Cuenca de Hellas | BrayTech Futurovisión | Terminal Núcleo | Core Terminus | 158407403 | — | — | — | — | — | H |
| Cuenca de Hellas | Deriva glacial | Subterráneo Ma'adim | Ma'adim Subterrane | 158822960 | — | — | — | — | — | H |
| La Costa Enredada | Desembarco de Ladrones | El Tanque vacío | The Empty Tank | 2403500745 | — | — | — | 2019961998 | 2019961993 | H |
| La Costa Enredada | Desembarco de Ladrones | Muelle Real | Kingship Dock | 2299503584 | — | — | — | — | — | H |
| La Costa Enredada | Tajo de Soriks | Turbina de Nave de los lobos | Wolfship Turbine | 1090543652 | — | — | — | — | — | H |
| La Costa Enredada | Barranco Cuatro Cuernos | Cueva del Trampero | Trapper's Cave | 699959402 | — | — | — | — | — | H |
| La Costa Enredada | Escombro de Saturno | Astillero INSOM-43 | Shipyard AWO-43 | 628920395 | — | — | — | — | — | H |

## Modificadores por variante

Se agregan las categorías de las descripciones de modificadores de Bungie (MB) y se contrastan
con la ficha de enemigos de [Kyber](https://kyberscorner.com/destiny2/world-lost-sectors/) (KC).
No hay una comprobación empírica de recuentos en partida. En campeones, B = barrera,
S = sobrecarga, I = imparable. En escudos, A = arco, S = solar, V = vacío. El guion
significa sin identificación. La última columna contiene hashes únicos por orden de aparición.
Las descripciones pueden referirse a enemigos potenciales, modificadores alternativos o
variantes de un mismo texto. No equivalen a una lista simultánea de efectos activos.

| Sector | Dif. | Hash | Camp. MB | Esc. MB | Camp. KC | Esc. KC | Modificadores MB |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Jardín del Éxodo 2A | E | 2504276275 | BS | V | BS | V | 3538098588, 720259466, 1174869237, 1783825372, 1486810101, 203094476, 1990363418, 197794292, 3652821947, 3320777106, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 703904464 |
| Jardín del Éxodo 2A | M | 2504276276 | BS | V | BS | V | 3538098588, 720259466, 501815068, 1783825372, 203094476, 1990363418, 197794292, 3652821947, 3320777106, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 703904464, 3346897368 |
| Laberinto Veles | E | 2310698359 | BI | AS | BI | AS | 3230561446, 3119632620, 1174869237, 1783825372, 1486810101, 203094476, 438106166, 1806568190, 186409259, 3132780533, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 2139004924 |
| Laberinto Veles | M | 2310698352 | BI | AS | BI | AS | 3230561446, 3119632620, 501815068, 1783825372, 203094476, 438106166, 1806568190, 186409259, 3132780533, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 2139004924, 3101164718 |
| Bahía Deseos Ahogados | E | 628527324 | SI | V | SI | V | 3538098588, 720259466, 1174869237, 1783825372, 1486810101, 203094476, 3307318061, 40182179, 186409259, 1282934989, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 3566681029 |
| Bahía Deseos Ahogados | M | 628527323 | SI | V | SI | V | 3538098588, 720259466, 501815068, 1783825372, 203094476, 3307318061, 40182179, 186409259, 1282934989, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 3566681029, 3101164718 |
| Descanso de Afelión | E | 2571435841 | SI | V | BS | AV | 3538098588, 720259466, 1174869237, 1783825372, 1486810101, 203094476, 3307318061, 40182179, 3517267764, 3132780533, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 998275325 |
| Descanso de Afelión | M | 2571435846 | SI | V | BS | AV | 3538098588, 720259466, 501815068, 1783825372, 203094476, 3307318061, 40182179, 3517267764, 3132780533, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 998275325, 3346897368 |
| Cámara de Luz de Estrellas | E | 457172842 | SI | SV | SI | SV | 3958417570, 1377274412, 1174869237, 1783825372, 1486810101, 203094476, 3307318061, 40182179, 3517267764, 1326581064, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 998275325 |
| Cámara de Luz de Estrellas | M | 457172845 | SI | SV | SI | SV | 3958417570, 1377274412, 501815068, 1783825372, 203094476, 3307318061, 40182179, 3517267764, 1326581064, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 998275325, 3346897368 |
| Excavación XII | E | 3350278559 | BI | A | BI | A | 3139381566, 3171609188, 1174869237, 1783825372, 1486810101, 203094476, 438106166, 1806568190, 3517267764, 1326581064, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 703904464 |
| Excavación XII | M | 3350278552 | BI | A | BI | A | 3139381566, 3171609188, 501815068, 1783825372, 203094476, 438106166, 1806568190, 3517267764, 1326581064, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 703904464, 3346897368 |
| Guarida del Carroñero | E | 144485114 | BS | A | BS | A | 3139381566, 3171609188, 1174869237, 1783825372, 1486810101, 203094476, 1990363418, 197794292, 3517267764, 2626834038, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 703904464 |
| Guarida del Carroñero | M | 144485117 | BS | A | BS | A | 3139381566, 3171609188, 501815068, 1783825372, 203094476, 1990363418, 197794292, 3517267764, 2626834038, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 703904464, 3101164718 |
| Puerto Estelar IV | E | 55186263 | BI | V | BI | V | 3538098588, 720259466, 1174869237, 1783825372, 1486810101, 203094476, 438106166, 1806568190, 3517267764, 3132780533, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 4230548176 |
| Puerto Estelar IV | M | 55186256 | BI | V | BI | V | 3538098588, 720259466, 501815068, 1783825372, 203094476, 438106166, 1806568190, 3517267764, 3132780533, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 4230548176, 3346897368 |
| Cantera | E | 1344654780 | BI | SV | BI | SV | 3958417570, 1377274412, 1174869237, 1783825372, 1486810101, 203094476, 438106166, 1806568190, 3652821947, 3758645512, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 703904464 |
| Cantera | M | 1344654779 | BI | SV | BI | S | 3958417570, 1377274412, 501815068, 1783825372, 203094476, 438106166, 1806568190, 3652821947, 3758645512, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 703904464, 3101164718 |
| Búnker E15 | E | 3981864036 | BS | V | BS | V | 3538098588, 720259466, 1174869237, 1783825372, 1486810101, 203094476, 1990363418, 197794292, 3652821947, 3758645512, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 321244196 |
| Búnker E15 | M | 3981864035 | BS | V | BS | V | 3538098588, 720259466, 501815068, 1783825372, 203094476, 1990363418, 197794292, 3652821947, 3758645512, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 321244196, 3346897368 |
| Vacío Oculto | E | 4044885806 | BS | SV | BS | V | 3958417570, 1377274412, 1174869237, 1783825372, 1486810101, 203094476, 1990363418, 197794292, 3517267764, 2178457119, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 3021161702 |
| Vacío Oculto | M | 4044885801 | BS | SV | BS | SV | 3958417570, 1377274412, 501815068, 1783825372, 203094476, 1990363418, 197794292, 3517267764, 2178457119, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 3021161702, 3101164718 |
| Perdición | E | 1962464165 | BS | AV | BS | AV | 2833087500, 2650740350, 1174869237, 1783825372, 1486810101, 203094476, 1990363418, 197794292, 186409259, 2626834038, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 321244196 |
| Perdición | M | 1962464162 | BS | AV | BS | AV | 2833087500, 2650740350, 501815068, 1783825372, 203094476, 1990363418, 197794292, 186409259, 2626834038, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 321244196, 965929096 |
| Logística K1 | E | 3229581111 | BS | AS | BS | AS | 3230561446, 3119632620, 1174869237, 1783825372, 1486810101, 203094476, 1990363418, 197794292, 3652821947, 1282934989, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 112345143 |
| Logística K1 | M | 3229581104 | BS | AS | BS | AS | 3230561446, 3119632620, 501815068, 1783825372, 203094476, 1990363418, 197794292, 3652821947, 1282934989, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 112345143, 3101164718 |
| Comunión K1 | E | 1956131630 | BS | SV | BS | SV | 3958417570, 1377274412, 1174869237, 1783825372, 1486810101, 203094476, 1990363418, 197794292, 3517267764, 3320777106, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 3021161702 |
| Comunión K1 | M | 1956131625 | BS | SV | BS | V | 3958417570, 1377274412, 501815068, 1783825372, 203094476, 1990363418, 197794292, 3517267764, 3320777106, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 3021161702, 965929096 |
| Cuarteles K1 | E | 1525311382 | BS | S | BS | S | 1553093202, 2965677044, 1174869237, 1783825372, 1486810101, 203094476, 1990363418, 197794292, 186409259, 2743796883, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 112345143 |
| Cuarteles K1 | M | 1525311377 | BS | S | BS | S | 1553093202, 2965677044, 501815068, 1783825372, 203094476, 1990363418, 197794292, 186409259, 2743796883, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 112345143, 3346897368 |
| Revelación K1 | E | 1174061510 | BI | A | BI | A | 3139381566, 3171609188, 1174869237, 1783825372, 1486810101, 203094476, 438106166, 1806568190, 3652821947, 795009574, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 2139004924 |
| Revelación K1 | M | 1174061505 | BI | A | BI | A | 3139381566, 3171609188, 501815068, 1783825372, 203094476, 438106166, 1806568190, 3652821947, 795009574, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 2139004924, 3101164718 |
| Precepto dorado | E | 2983905025 | BI | SV | BI | SV | 3958417570, 1377274412, 1174869237, 1783825372, 1486810101, 203094476, 438106166, 1806568190, 186409259, 2743796883, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 703904464 |
| Precepto dorado | M | 2983905030 | BI | SV | BI | V | 3958417570, 1377274412, 501815068, 1783825372, 203094476, 438106166, 1806568190, 186409259, 2743796883, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 703904464, 3346897368 |
| Hidropónicos Delta | E | 1869786712 | BI | — | SI | — | 1174869237, 1783825372, 1486810101, 203094476, 438106166, 1806568190, 3652821947, 95459596, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 166293531 |
| Hidropónicos Delta | M | 1869786719 | BI | — | BI | — | 501815068, 1783825372, 203094476, 438106166, 1806568190, 3652821947, 95459596, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 166293531, 965929096 |
| Emociódromo | E | 584726932 | BS | AV | BS | AV | 2833087500, 2650740350, 1174869237, 1783825372, 1486810101, 203094476, 1990363418, 197794292, 3652821947, 3758645512, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 321244196 |
| Emociódromo | M | 584726931 | BS | AV | BS | AV | 2833087500, 2650740350, 501815068, 1783825372, 203094476, 1990363418, 197794292, 3652821947, 3758645512, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 321244196, 3101164718 |
| Grieta | E | 4259709416 | BS | SV | BS | AS | 3958417570, 1377274412, 1174869237, 1783825372, 1486810101, 203094476, 1990363418, 197794292, 3652821947, 3758645512, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 112345143 |
| Grieta | M | 4259709423 | BS | SV | BS | AS | 3958417570, 1377274412, 501815068, 1783825372, 203094476, 1990363418, 197794292, 3652821947, 3758645512, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 112345143, 3101164718 |
| Confluencia | E | 4269987990 | BI | V | BI | V | 3538098588, 720259466, 1174869237, 1783825372, 1486810101, 203094476, 438106166, 1806568190, 3517267764, 2178457119, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 703904464 |
| Confluencia | M | 4269987985 | BI | V | BI | V | 3538098588, 720259466, 501815068, 1783825372, 203094476, 438106166, 1806568190, 3517267764, 2178457119, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 703904464, 3101164718 |
| Profundidades Rotas | E | 2875391872 | SI | ASV | SI | A | 1651706850, 2288210988, 1174869237, 1783825372, 1486810101, 203094476, 3307318061, 40182179, 1598472557, 95459596, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 998275325 |
| Profundidades Rotas | M | 2875391879 | SI | ASV | SI | A | 1651706850, 2288210988, 501815068, 1783825372, 203094476, 3307318061, 40182179, 1598472557, 95459596, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 998275325, 3101164718 |
| Profundidades Olvidadas | E | 699527776 | BI | A | SI | AV | 3139381566, 3171609188, 1174869237, 1783825372, 1486810101, 203094476, 438106166, 1806568190, 186409259, 3758645512, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 2139004924 |
| Profundidades Olvidadas | M | 699527783 | BI | A | SI | AV | 3139381566, 3171609188, 501815068, 1783825372, 203094476, 438106166, 1806568190, 186409259, 3758645512, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 2139004924, 3101164718 |
| Profundidades Florecientes | E | 3995113176 | SI | ASV | SI | ASV | 1651706850, 2288210988, 1174869237, 1783825372, 1486810101, 203094476, 3307318061, 40182179, 186409259, 795009574, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 998275325 |
| Profundidades Florecientes | M | 3995113183 | SI | ASV | SI | ASV | 1651706850, 2288210988, 501815068, 1783825372, 203094476, 3307318061, 40182179, 186409259, 795009574, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 998275325, 3101164718 |
| Extracción | E | 1509764568 | SI | AV | SI | AV | 2833087500, 2650740350, 1174869237, 1783825372, 1486810101, 203094476, 3307318061, 40182179, 186409259, 2743796883, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 3566681029 |
| Extracción | M | 1509764575 | SI | AV | SI | AV | 2833087500, 2650740350, 501815068, 1783825372, 203094476, 3307318061, 40182179, 186409259, 2743796883, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 3566681029, 3101164718 |
| Sepulcro | E | 212477861 | BI | AS | BI | AS | 3230561446, 3119632620, 1174869237, 1783825372, 1486810101, 203094476, 438106166, 1806568190, 3517267764, 2626834038, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 2139004924 |
| Sepulcro | M | 212477858 | BI | AS | BI | AS | 3230561446, 3119632620, 501815068, 1783825372, 203094476, 438106166, 1806568190, 3517267764, 2626834038, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 2139004924, 3101164718 |
| Metamorfosis | E | 283251614 | SI | AS | SI | AS | 3230561446, 3119632620, 1174869237, 1783825372, 1486810101, 203094476, 3307318061, 40182179, 186409259, 795009574, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 703904464 |
| Metamorfosis | M | 283251609 | SI | AS | SI | AS | 3230561446, 3119632620, 501815068, 1783825372, 203094476, 3307318061, 40182179, 186409259, 795009574, 2691200658, 426976067, 3196075844, 3809788899, 3810297122, 703904464, 3346897368 |

## Diccionario de modificadores de las 54 variantes

| Hash | Nombre español |
| --- | --- |
| 40182179 | Enemigos campeones |
| 95459596 | Lanzacohetes sobrecargado |
| 112345143 | Cuchillo caliente |
| 166293531 | Empatía |
| 186409259 | Amenaza de arco |
| 197794292 | Enemigos campeones |
| 203094476 | Reanimaciones limitadas |
| 321244196 | Sorpresa |
| 426976067 | Oleada solar |
| 438106166 | Enemigos campeones |
| 501815068 | Modificadores maestros |
| 703904464 | Tierra calcinada |
| 720259466 | Enemigos con escudos |
| 795009574 | Ametralladora sobrecargada |
| 965929096 | Escasez |
| 998275325 | Epitafio |
| 1174869237 | Modificadores expertos |
| 1282934989 | Fusil de francotirador sobrecargado |
| 1326581064 | Espada sobrecargada |
| 1377274412 | Enemigos con escudos |
| 1486810101 | Equipamiento bloqueado |
| 1553093202 | Enemigos con escudos |
| 1598472557 | Amenaza de atadura |
| 1651706850 | Enemigos con escudos |
| 1783825372 | Sin nombre |
| 1806568190 | Enemigos campeones |
| 1990363418 | Enemigos campeones |
| 2139004924 | Hoguera |
| 2178457119 | Fusil de rastreo sobrecargado |
| 2288210988 | Enemigos con escudos |
| 2626834038 | Fusil de fusión sobrecargado |
| 2650740350 | Enemigos con escudos |
| 2691200658 | Oleada de arco |
| 2743796883 | Guja sobrecargada |
| 2833087500 | Enemigos con escudos |
| 2965677044 | Enemigos con escudos |
| 3021161702 | ¡Arac-NO! |
| 3101164718 | Antirradar |
| 3119632620 | Enemigos con escudos |
| 3132780533 | Escopeta sobrecargada |
| 3139381566 | Enemigos con escudos |
| 3171609188 | Enemigos con escudos |
| 3196075844 | Oleada de vacío |
| 3230561446 | Enemigos con escudos |
| 3307318061 | Enemigos campeones |
| 3320777106 | Fusil de fusión lineal sobrecargado |
| 3346897368 | Atrición |
| 3517267764 | Amenaza solar |
| 3538098588 | Enemigos con escudos |
| 3566681029 | Escudo de saqueador |
| 3652821947 | Amenaza de vacío |
| 3758645512 | Lanzagranadas sobrecargado |
| 3809788899 | Oleada de estasis |
| 3810297122 | Oleada de atadura |
| 3958417570 | Enemigos con escudos |
| 4230548176 | Pestilencia |
