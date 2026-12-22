# Propuesta técnica pendiente de aprobación

**4.4.4.0 · 21 de diciembre de 2026.** Investigación. Este documento no modifica
ADR, esquema, políticas de captura, permisos, contrato público ni interfaces.

## 1. Qué conservar y qué separar

**IMPLEMENTADO.** El trabajador diario obtiene por separado perfil, hitos y vendedores.
LiveCycle organiza el día. LiveObservation asocia la publicación, el Manifest y el
original verificado. LiveActivity, LiveVendor y LiveSale permiten lecturas acotadas.
LivePublicationAudit registra revisiones sustituidas. Ya hay portal, alertas, API
de solo lectura, Hoy, calendario, fichas y cliente compartido en Universo Destiny.

**DECIDIDO.** [Arquitectura](../architecture.md), [dominio](../domain.md),
[ADR de captura](../adr/0013-live-history-linked-account.md) y
[contrato de portada](../adr/0014-public-home-read-contract.md). Mantener las
definiciones independientes de todos los idiomas. Los originales autenticados
siguen privados. Un registro observado por la cuenta no implica acceso universal.
No cambiar el indicador de frescura de fuentes históricas para facilitar la agenda.

**PROPUESTO.** El gestor produciría una resolución por actividad, afirmación y periodo.
Reutilizar el trabajador para extraer evidencias y resolver después de cada publicación.
En el mismo lugar se podrían reprocesar fechas históricas. Las aplicaciones consumidoras
solo elegirían cómo presentar la resolución. Ningún GET público leería archivos
autenticados, haría llamadas a Bungie ni escribiría en la base.

## 2. Modelo lógico mínimo, sin fijar tablas

| Concepto | Qué conservar | Qué evita |
| --- | --- | --- |
| Identidad | Familia editorial, hash de variante, modalidad, dificultad y nodo por versión | Mezclar dos lanzamientos con el mismo nombre o contar dos veces Maestro |
| Evidencia | Señal, alcance, fuente, cobertura, fecha del juego, sello de generación, recepción y referencia privada a publicación y Manifest | Tratar como actual una respuesta antigua o inferir ausencia de una lista truncada |
| Regla | Versión, objeto que predice, anclaje UTC, secuencia, excepciones, conjunto de prueba y fecha de revisión | Desplazar todas las reglas por una excepción |
| Resolución | Resultado, nivel A–F, vigencia efectiva, elementos, motivo y revisión | Perder cómo se explicó una portada histórica |
| Incidencia | Periodo, anterior, esperado, observado, motivo y decisión administrativa | Reactivar automáticamente una regla refutada |

Antes de decidir almacenamiento, probar si las proyecciones y el registro de
publicaciones bastan para reconstruir los resultados. Para calendario y auditoría
será necesario poder distinguir la versión que se mostró de una corrección posterior.
No duplicar originales. Una decisión de persistencia o cambio de contrato requerirá
ADR y revisión independiente antes de implementar.

## 3. Flujo de evaluación

1. **Reconocer la ventana.** Día desde las 17:00 UTC, semana desde el martes y
   ventana candidata de fin de semana desde el viernes. Usar intervalos con inicio
   incluido y fin excluido. En Madrid son las 18:00 en invierno y 19:00 en verano.
   No sumar días al reloj local. Las distorsiones necesitan ventanas horarias propias.
2. **Validar la fuente.** Revisar cobertura semántica y clases, sello correspondiente
   al componente, desfase con publicación y fechas individuales. Una marca ausente,
   futura, incompatible o global se trata como incertidumbre. No confundir fecha del
   inventario, fecha de la respuesta y hora en que llegó el vendedor.
3. **Extraer hechos.** Separar listado, visibilidad, acceso, foco, desafío, objeto
   visible, premio adicional, aparición temporal y suspensión. Resolver hash y variante
   con el Manifest asociado. Las definiciones más recientes sirven para investigar
   altas, no para reinterpretar silenciosamente una fecha pasada.
4. **Resolver cada bloque.** Una observación suficiente y vigente prevalece. Si los
   hitos públicos repiten el lunes y el perfil presenta nuevos objetivos, indicar la
   contradicción y verificar el campo afectado. Una ausencia solo se confirma con
   cobertura y señal suficientes. La falta de autorización es ausencia de datos.
   Mantener confirmados los elementos válidos de una lista parcial.
5. **Usar previsiones aprobadas.** Solo para la identidad y periodicidad comprobadas.
   Si se completa una pareja con una previsión, marcar el conjunto previsto. Si no
   hay previsión aprobada, conservar la parte visible como incompleta. No pronosticar
   ventas, bonus, acceso personal, mapa del Faro o estado de servicio por calendario.
6. **Publicar sin mezclar versiones.** Revisar que las fuentes usadas sigan siendo
   las mismas al guardar la resolución. Repetir una ejecución idéntica no genera
   cambios editoriales. Una recaptura fallida no debe borrar el último resultado
   mientras conserve su vigencia. Mantener el error y la última observación válida.
7. **Caducar antes de servir.** El límite efectivo es el más temprano entre fin
   del periodo, vencimiento de la evidencia y suspensión. Al vencer se retira, aunque
   la siguiente captura continúe pendiente. Conservar otras secciones por separado.
   Mostrar revisión y hora de observación. La hora de generación nunca renueva datos.

Las etiquetas editoriales propuestas son **confirmado**, **previsto** y **sin datos**,
independientes de presente, ausente, suspendido o desconocido. La visita de Xûr,
su inventario y la selección por clase necesitan tres decisiones. Si está presente
sin ventas verificadas, no rescatar el inventario de la semana anterior.

## 4. Revisar rotaciones y cambios de juego

Registrar fase y resultados antes del siguiente corte. Una regla candidata pasa
por observación paralela sin publicación y una prueba prospectiva. Identificar
cuántos ciclos completos y cambios independientes se han contrastado. Una sola
vuelta de 6c6 es más débil que la alternancia diaria de Infiltración. Los días
repetidos de una misma semana no multiplican el número de pruebas.

Si una captura válida contradice una previsión, gana el dato nuevo. Suspender solo
la regla afectada. Si la captura carece de cobertura, registrar incertidumbre,
no un falso desacuerdo. Tras una actualización revisar nuevas familias, desapariciones,
cambios de fuente, fases y semántica de recompensas. Una actividad que antes se
lanzaba y ahora solo figura en catálogo no debe seguir anunciándose por inercia.
La revisión de un administrador podrá aprobar una versión nueva con vigencia explícita.
No modificar la regla histórica. Una desactivación verificada desde el juego o un
aviso oficial debe poder retirar el elemento y requerir evidencia de retorno.

## 5. Operación y distribución

- **Supervisión.** Integrar agenda actual, próxima previsión, cobertura de clases,
  errores de captura, diferencias, reglas suspendidas y hashes sin clasificar en
  el panel actual. Enviar por el sistema de avisos existente una alerta por incidencia
  y recuperación, sin datos de cuenta. Distinguir caída de OAuth de ausencia de Xûr.
- **API.** Diseñar después de aprobar el inventario. Considerar lecturas de presente
  y periodos para calendario con un mismo origen. Lista explícita de campos, hashes
  estables, textos localizados, enlaces persistentes, recursos gráficos opcionales,
  cobertura y vigencia. No devolver índices privados ni requisitos del perfil.
  Documentar en OpenAPI después de acordar el alcance. Mantener compatibilidad.
- **Rendimiento.** Resolver antes de la petición, agrupar consultas por versión e
  idioma y medir el tiempo frente a los 1,8 segundos de espera de la beta. La caché
  de cada consumidor y proxy debe terminar antes del primer vencimiento. No servir
  datos vencidos por una caída de red. Ignorar respuestas de revisiones anteriores.
- **Web de la DB.** Hoy agrupa bloques vigentes, el calendario separa histórico y
  previsiones, las fichas muestran variantes y fuentes sin inventar disponibilidad.
  Un hash retirado necesita una referencia histórica antes de prometer un enlace.
- **Universo Destiny.** El cliente compartido recibe resultados listos para mostrar.
  Las dos portadas eligen densidad y enlaces. Al reconectar o volver a la pestaña,
  invalidar lo vencido y recargar. Una noticia futura se vincularía a identidad,
  periodo y visita. Al caducar, conservar URL y archivo sin seguir destacándola.
  Ningún cambio en aquel repositorio en esta fase.

## 6. Decisiones para aprobar antes de implementar

| Decisión | Recomendación |
| --- | --- |
| Alcance inicial | Actividades observadas, rotatorios de incursión y mazmorra, Operaciones, Alerta gran maestro, Crisol y Xûr. Ampliar calendario con series de destino verificadas |
| Qué llamar confirmado | Definir evidencia mínima por bloque. Aceptar una cuenta como muestra delimitada o exigir otra cuenta o el juego para afirmaciones universales |
| Publicación de C | Mantener candidatas internas hasta la prueba del 22 y controles posteriores según el periodo. Mayor exigencia en eventos y ciclos vistos una vez |
| Sectores, Panteón y distorsiones | Asignar verificación manual antes de anunciar selección. No adoptar un algoritmo externo sin control propio |
| Componentes y frecuencia | Primero reprocesar. Probar 202 solo si persisten huecos relevantes. Medir coste antes de aumentar frecuencia o pedir nuevos datos |
| Calendario y correcciones | Acordar qué mostrar entre resultado originalmente publicado y corrección conocida después |
| Presentación | Usar los nombres españoles actuales del Director. Separar formato del modo, aforo y número real de participantes |

**Pruebas exigibles en la fase siguiente.** Límites de un segundo, ambos cambios de
hora, pérdida de clase y cuenta, respuestas parciales y fuera de orden, hitos del
martes, nueva versión de Manifest, datos heredados, caída de OAuth, presencia sin
inventario, regla contradictoria, suspensión y recuperación, reintentos concurrentes,
privacidad, localización y regresiones de API. Solo sobre bases desechables cuando
las pruebas modifiquen datos. No hay migraciones ni despliegue en esta investigación.
