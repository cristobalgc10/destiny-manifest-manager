# ADR-0022: Agenda pública basada en observaciones del ciclo vigente

**Estado:** Accepted; persistencia, resolución, endpoint y administración implementados. **Fecha:** 2026-12-22. Amplía [ADR-0013](0013-live-history-linked-account.md) y [ADR-0014](0014-public-home-read-contract.md) sin sustituirlos.

## Contexto

La [investigación de la agenda](../agenda/README.md) identificó rotaciones estables y el [control del 22 de diciembre](../agenda/ejemplos.md#resultado-del-22-de-diciembre) las acertó. Es una sola transición prospectiva. Además, los hitos públicos repitieron los objetivos del lunes en cinco de doce martes, con fecha nueva y estado `confirmed_current`.

## Decisión

- **Solo observado:** la agenda publica lo que muestra la captura del ciclo vigente. Una previsión nunca rellena un hueco ni se presenta como dato.
- **Fuente:** el perfil decide incursiones y mazmorras destacadas. Los hitos públicos no las confirman por sí solos.
- **Cálculo en lectura:** la agenda se deriva de observaciones publicadas mediante una función pura. No se guardan resoluciones, reglas ni incidencias.
- **Reglas en código:** las rotaciones se versionan en git y solo alimentan el contraste y los avisos administrativos.
- **Persistencia:** un campo JSON nullable en `LiveObservation` conserva hash, índice y clase de los interactuables. `PROCESSOR_VERSION` no cambia, porque alteraría los digests de inventario.
- **Contrato:** `GET /api/public/agenda/`, con esquema versionado, lista permitida de campos y alcance `account` declarado. No expone clase, progreso, requisitos ni identificadores.
- **Actualización en curso:** `updating` distingue, en cada bloque, lo que falta porque la captura del día no ha llegado o porque el Manifest aún no conoce una actividad observada. Un bloque sin datos por otra causa no lo lleva. No revela qué actividad falta.
- **Manifest nuevo:** la jornada se publica con el Manifest vigente, sin esperar al nuevo. Cuando se publica otro, las fuentes del ciclo se capturan otra vez y conservan lo anterior si la lectura falla.
- **Caducidad:** todo vence en el siguiente reinicio de las 17:00 UTC.
- **Respuestas anteriores al reinicio:** la captura las rechaza con `old_cycle` y las reintenta. En el perfil lo indica `responseMintedTimestamp`; en los vendedores, un vendedor activo cuyo `nextRefreshDate` es justo ese reinicio. Sin esas marcas se publica como hasta ahora. En las 87 jornadas de perfil y las 356 listas de vendedores archivadas no hubo ningún caso.
- **Recaptura fallida:** conserva lo ya publicado en el ciclo, anota el error, avisa y se reintenta mientras la programación diaria esté activa.
- **Operaciones destacadas:** si falta en el Manifest el tipo de alguna actividad con foco, el bloque queda sin datos en vez de publicar una lista incompleta.

## Alternativas consideradas

- **Tablas de reglas y resoluciones:** permiten auditar qué se mostró y editar sin desplegar. Añaden esquema y administración que no hacen falta mientras no se publiquen previsiones.
- **Publicar previsiones etiquetadas:** cubre los minutos entre el reinicio y la captura, pero expone errores tras una actualización.
- **Ampliar `/api/public/home/`:** mezcla dos significados en un contrato ya consumido.

## Consecuencias

- Entre las 17:00 y la captura, normalmente unos minutos, los bloques aparecen sin datos.
- Si cae OAuth, casi toda la agenda queda sin datos.
- No se guarda qué agenda se mostró. Puede recalcularse con el código y las observaciones de esa fecha, salvo los interactuables anteriores al cambio.
- Publicar previsiones en el futuro exigirá otro ADR.
