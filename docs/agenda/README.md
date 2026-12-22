# 4.4.4.0 · Inventario e investigación de la agenda de Destiny 2

**Corte del 21 de diciembre de 2026 antes del reinicio. Investigación, sin decisión de publicación.**
La unidad mínima es una afirmación sobre una actividad, un periodo y una población.
Una ficha del Manifest identifica una variante. La aparición en una lista, el permiso
para jugar, la selección editorial del juego, el desafío y la recompensa son hechos distintos.

## Resultados para decidir

1. **[Inventario de actividades y rotaciones](inventario.md)** · [472 actividades](actividades.csv), [variantes y destinos](variantes.csv), [32 tipos observados](tipos.csv), [catálogo completo por tipo](catalogo.csv), [vendedores](vendedores.md).
2. **[Sectores de mundo](sectores.md)** · [inventario bilingüe, modificadores y variantes](sectores-inventario.md).
3. **[Crisol, Estandarte, Pruebas y carreras](crisol.md)** · [listas candidatas](crisol-listas.csv).
4. **[Ejemplos de agenda por periodo](ejemplos.md)** · seis escenarios y control prospectivo.
5. **[Carencias, fuentes y permisos](fuentes.md)** · límites de la cuenta, costes y alternativas.
6. **[Propuesta de resolución y publicación](propuesta.md)** · alternativa amplia, sin contrato cerrado.
7. **[Plan de implementación](plan.md)** · alcance aprobado y diseño pendiente de aprobación.

El documento [4.4.4.1](../agenda-4441.md) y su comprobador son material exploratorio previo.
Este estudio amplía y corrige su alcance. Destacan la sustitución del antiguo Portal en la interfaz,
la Alerta gran maestro, Partición, las excepciones de Crisol y los cinco martes con objetivos públicos retrasados.

## Cómo leer el nivel de evidencia

| Clase | Alcance |
| --- | --- |
| A · directa | Campo explícito de Bungie, limitado a su significado, población e instante. |
| B · indirecta | Relación entre señales comprobada en el histórico. Requiere que sus condiciones sigan cumpliéndose. |
| C · previsión | Pauta con comprobación temporal separada. No acredita el siguiente reinicio. |
| D · externa | Publicación o cálculo de terceros. Indicar si reproduce otra fuente. |
| E · manual | Confirmación pendiente en el Director, el mapa o una comunicación editorial. |
| F · insuficiente | No se resuelve de forma fiable. Dejar vacío. |

La vigencia se evalúa aparte. Todos los ejemplos históricos han de leerse en su fecha.
Una observación A caducada continúa siendo válida para el histórico. Una previsión C
vigente nunca pasa a confirmada por el mero transcurso del tiempo.

## Muestra y replicación

Del 24 de septiembre al 20 de diciembre, 88 fechas naturales y **87 jornadas publicadas**.
El 25 de octubre hay seis entradas pendientes. No interpolar. Las 86 comparaciones
entre observaciones incluyen 85 saltos de un día y uno de dos días. Las semanas extremas
son incompletas. Usamos el día de reinicio de las 17:00 UTC, no la fecha local de lectura.

- 522 originales publicados, 87 perfiles, 87 hitos, 87 vendedores públicos y 261 listas de personaje.
  Las 14 revisiones anteriores del 24 de septiembre se contrastaron aparte. Las tres de
  hitos y las tres públicas de vendedores repitieron contenido. Cambiaron los dos perfiles
  pero no las ocho señales comparadas. Cambiaron las seis respuestas de vendedores de personaje.
- Manifest 2 para 27 perfiles y 3 para 60 desde el 21 de octubre. Cada catálogo español contiene
  4.069 definiciones de actividad, 325 sin nombre, en 77 claves de tipo. Respectivamente 428 y 469 hashes
  observados, 472 en su unión. El hash 2158644986 carece de nombre. No sustituirlo por una conjetura.
  No se detectó cambio de nombre o tipo entre observaciones de un mismo hash. Eso no prueba igualdad
  de todos los campos. En el cambio de Manifest hubo 14 altas y 11 bajas, dentro de la variación normal.
- 49.131 filas de personaje, 19.828 pares actividad/día y 14.434 comunes a las tres clases.
  Entre 225 y 230 hashes diarios en la unión. 187 se repiten en las 87 jornadas.
  1.413 altas y 1.410 bajas acumuladas. No representan lanzamientos ni retiradas del juego.
- [Jornadas](jornadas.csv) contabiliza cambios en hashes comunes respecto a la observación anterior
  si cambia alguna clase comparable. 1.198 de foco, 139 de objetivos, 1.626 de modificadores
  y 1.989 de recompensas. Se comparan identificadores de objetivo, no progreso personal.
  En recompensas se comprueban identificador, cantidad y condición de visibilidad, no todos los detalles de interfaz.
- [Diferencias](diferencias.csv) compara valores para hashes presentes en las tres clases.
  [Muestra](muestra.csv) compara conjuntos que tienen cada señal. Por ejemplo, equal_mods
  mide los hashes con algún modificador, no la igualdad del contenido de los modificadores.

### Reproducción sin acceso privado

Desde la raíz, con Python 3.11 o posterior, ejecutar
`python -X utf8 scripts/study_periods.py`. Comparar con [periodos.csv](periodos.csv).
Las fechas de actividades.csv son días de reinicio, con extremos inclusivos separados por
una barra y tramos separados por espacios. No rellenar huecos. Las columnas de clase,
foco, desafíos, visibilidad, acceso y recompensas cuentan jornadas, no instancias de botín.
Los campos de hashes contienen la unión histórica, **sin afirmar simultaneidad**.
Los cambios por hash en esa tabla comparan apariciones sucesivas, incluso si hay un intervalo
de ausencia. El detalle por versión en variantes.csv incorpora la familia de origen, variante,
modo, destino, lugar, colecciones y un extracto de descripción. «requisitos» cuenta grupos
del objeto, no obstáculos reales. [Requisitos](requisitos.csv) resume los índices de fallo
observados contra los textos de su versión. Las cadenas vacías conservan la incertidumbre.

La búsqueda de periodos 1–35 usa 53 observaciones hasta el 16 de noviembre. Se congela
la primera fase exacta por fecha y se evalúan las 34 restantes, sin realimentación.
El segundo análisis prueba por separado hipótesis semanales más largas. Congela la primera
vuelta de conjuntos semanales desde la semana del 22 de septiembre y exige que cada semana
sea internamente uniforme. El encabezado «pares_entrenamiento» queda vacío en ese análisis.
Son pruebas retrospectivas, no ciegas. Parte del histórico ya se conocía y siete días de
una semana aportan una sola transición semanal. No extrapolar un porcentaje a temporadas futuras.

### Reproducción dentro del archivo autorizado

Los scripts [study_destiny.py](../../scripts/study_destiny.py) y
[study_sectors.py](../../scripts/study_sectors.py) usan el lector del gestor. Dentro de un
entorno Django autorizado con el volumen del gestor, pasar cada archivo por entrada estándar.
La sesión debe ser de solo lectura. No requieren credenciales de Bungie ni ejecutan capturas.

```sh
PGOPTIONS=-cdefault_transaction_read_only=on PYTHONDONTWRITEBYTECODE=1 python manage.py shell --no-imports < scripts/study_destiny.py
PGOPTIONS=-cdefault_transaction_read_only=on PYTHONDONTWRITEBYTECODE=1 python manage.py shell --no-imports < scripts/study_sectors.py
```

Cada bloque empieza por `@@nombre`, seguido de cabecera y filas CSV UTF-8. Solo se extraen
agregados y definiciones públicas. Los scripts fallan si la conexión permite escritura.
El corte está fijado para reproducir los anexos, no para consultar el día actual.
Los originales permanecen en el archivo. No publicar los anexos de investigación
como API de disponibilidad personal. Los análisis específicos de vendedores, Crisol y
sectores detallan sus cruces adicionales en sus documentos.

### Revisión independiente

Se reprodujeron los desfases por fecha exacta de incursiones (25/25 a 63 días),
mazmorras (18/18 a 70 días) y Crisol (58/58 a 28 días). Los recuentos por semana
difieren al admitir otros días de una primera semana parcial. La revisión detectó
un nombre de campo erróneo en el análisis de interactuables. Corregido a
`activityInteractableElementIndex`, se repitió la lectura de las 522 respuestas,
incluyendo valores decimales en texto. Los 60 cruces por versión, interactuable e índice
resuelven sin huecos. La comprobación de hitos confirmó que los cinco martes conflictivos
repetían los objetivos del lunes. Los resultados no constituyen una prueba de universalidad.
