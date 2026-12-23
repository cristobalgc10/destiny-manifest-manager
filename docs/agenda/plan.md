# Plan de implementación de la agenda dinámica

**22 de diciembre de 2026. DECIDIDO.** Alcance, diseño y
[ADR-0022](../adr/0022-observed-agenda.md) aprobados. La fase 4.4.4.1 está desplegada desde el
22 de diciembre. La 4.4.4.2 y la 4.4.4.3 también están desplegadas.
La 4.4.4.4 está implementada en código, sin desplegar. Parte de la [propuesta](propuesta.md) y del
[control del día 22](ejemplos.md#resultado-del-22-de-diciembre).

## Alcance aprobado

| Decisión | Resultado |
| --- | --- |
| Bloques | Incursiones, mazmorras, Crisol semanal y diario, Estandarte, Pruebas, Alerta gran maestro, Partición, Simulación, Altares, El Manantial, Sobrecarga, Anulación, campañas Eclipse y La Reina Bruja, y presencia de Xûr |
| Evidencia | Cada bloque se contrasta con la captura del día antes de publicarse |
| Sectores perdidos | No se publican hasta completar 12 días de verificación manual |
| Nombre | «Operaciones destacadas» para las actividades con foco |
| Listas heredadas | Ocaso y Asaltos de la Vanguardia no se muestran. Se conservan en el histórico |
| Componente 202 | Aplazado |

## Idea central

La primera versión publica **solo lo observado en el ciclo vigente**. Las rotaciones no
rellenan huecos: sirven para avisar al administrador cuando lo observado no coincide.
Si falta la captura, el bloque queda «sin datos». Así una regla rota nunca llega a la web.

Esto simplifica la propuesta: no hacen falta tablas de reglas, resoluciones ni
incidencias. La agenda se calcula con una función pura sobre filas ya publicadas.

## Fases

Cada fase es una rama y un PR, y se puede desplegar sola.

### 4.4.4.1 · Datos

- Añadir a `LiveObservation` un campo JSON nullable, `interactables`, con pares únicos
  de hash e índice agrupados por clase. Una clase sin lista legible no aparece. Hoy `project_source` descarta `availableActivityInteractables`,
  la única señal de Partición. Es una migración aditiva.
- Rellenarlo en `project_source` y `run_cycle`. `NULL` significa «no extraído».
- **No subir `PROCESSOR_VERSION`.** Forma parte del digest de `LiveInventoryVersion` y
  duplicaría las versiones de inventario sin que hayan cambiado las ventas.
- No reprocesar el histórico. La agenda solo necesita el ciclo vigente.

**Hecho cuando:** una captura de prueba guarda los pares, repetirla da el mismo resultado,
una respuesta sin ese campo se publica igual y los digests de inventario no cambian.

### 4.4.4.2 · Resolución y rotaciones

- Módulo `agenda.py` sin acceso a red. Recibe observaciones y devuelve bloques con estado
  `confirmed`, `absent` o `no_data`.
- Listas de hashes y calendario de rotaciones en código, trasladados desde
  `scripts/audit_agenda.py` y los anexos. El script pasa a importarlos para no duplicarlos.
- Reglas de resolución:
  - Incursiones y mazmorras salen de los desafíos del perfil. Los hitos públicos nunca
    las confirman por sí solos: `confirmed_current` mira la fecha, no los objetivos.
  - Se usa la unión de las tres clases. Altares, por ejemplo, solo aparece en una.
  - `absent` exige las tres clases presentes en la respuesta. Si falta una, `no_data`.
  - Xûr usa las tres listas de vendedores. Un fallo de OAuth es `no_data`, no ausencia.
  - Un hash desconocido en una familia vigilada se registra para revisión y no se publica.
  - Un bloque con más o menos hashes de los esperados queda en `no_data`.

**Hecho cuando:** reproduce el 21 y el 22 de diciembre y la muestra de 87 jornadas de
`tests/fixtures/agenda_2026.csv`, y pasan los casos de martes con hitos repetidos, clase
ausente, OAuth caído, límites de las 17:00 UTC y ambos cambios de hora.

### 4.4.4.3 · Endpoint y OpenAPI

**Fase crítica:** expone datos derivados de una cuenta privada. Los tests de aceptación se
escriben antes y la revisión es `/code-review high`.

- `GET /api/public/agenda/?lang=`, de solo lectura y con lista permitida de campos: bloque,
  estado, hash, nombre e imagen localizados, `observed_at`, `valid_until` y alcance.
- No exponer progreso, requisitos, `canLead`, clase que aportó la señal ni identificadores.
- `valid_until` es el siguiente reinicio diario en todos los bloques, también en los
  semanales, porque cada día se vuelven a observar. La caché dura 60 segundos como máximo
  y nunca sobrepasa ese límite.
- Actualizar `openapi.json` y sus pruebas. `/api/public/home/` no cambia.

**Hecho cuando:** un test recorre toda la respuesta y falla ante un campo no permitido, a
las 17:00:00 UTC desaparece lo del ciclo anterior, y se mide el tiempo de respuesta frente
a los 1,8 segundos de espera del cliente.

**Medido** el 22 de diciembre de 2026 en producción, solo con lecturas y sin red ni HTTP: entre
0,12 y 0,25 segundos en diez respuestas, con 226 actividades distintas en el perfil.

### 4.4.4.4 · Administración

- Página de solo lectura en el portal: estado de cada bloque, previsto frente a observado
  y hashes sin clasificar.
- Un aviso por Telegram, con el `notify` actual, por bloque y ciclo cuando difieran. Sin
  datos de cuenta. Una fuente ausente no genera desacuerdo: de eso ya avisa
  la captura pendiente. Un bloque con datos que no encajan sí lo genera.
- Sin interruptores ni edición de reglas. Corregir una regla es un cambio de código.

**Hecho cuando:** una discrepancia simulada envía un único aviso aunque el ciclo se repita,
y una captura incompleta no envía ninguno.

## Fuera de esta entrega

- Presentación en la web SvelteKit y en Universo Destiny. Será el paso siguiente.
- Previsiones públicas y calendario futuro. Decidirlo con más reinicios contrastados.
- Inventario de Xûr en la agenda: ya está en la portada y en su ficha.
- Categorías de Operaciones, Panteón, distorsiones, bonificaciones y componente 202.

## Sectores perdidos, en paralelo

Requiere comprobación humana dentro del juego: nueve destinos durante 12 días seguidos,
más dos controles los días 14 y 28, según el [protocolo](sectores.md). Son 126
comprobaciones y no bloquean ninguna fase.

## Riesgos y vuelta atrás

| Riesgo | Tratamiento |
| --- | --- |
| Una sola cuenta observada | Indicar el alcance en la API. No afirmar disponibilidad universal |
| Una actualización cambia hashes | El bloque pasa a `no_data` o a revisión, no a un valor antiguo |
| Hitos retrasados los martes | No se usan para confirmar parejas |
| Fallo al extraer interactuables | No impide publicar el perfil |
| Reversión | Retirar la ruta. El campo nullable puede quedarse sin efecto |

Migrar y desplegar en producción requiere aprobación aparte en cada fase.
