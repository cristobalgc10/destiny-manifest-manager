# ADR-0022: Agenda pública basada en observaciones del ciclo vigente

**Estado:** Accepted; persistencia y resolución implementadas, endpoint y administración pendientes. **Fecha:** 2026-12-22. Amplía [ADR-0013](0013-live-history-linked-account.md) y [ADR-0014](0014-public-home-read-contract.md) sin sustituirlos.

## Contexto

La [investigación de la agenda](../agenda/README.md) identificó rotaciones estables y el [control del 22 de diciembre](../agenda/ejemplos.md#resultado-del-22-de-diciembre) las acertó. Es una sola transición prospectiva. Además, los hitos públicos repitieron los objetivos del lunes en cinco de doce martes, con fecha nueva y estado `confirmed_current`.

## Decisión

- **Solo observado:** la agenda publica lo que muestra la captura del ciclo vigente. Una previsión nunca rellena un hueco ni se presenta como dato.
- **Fuente:** el perfil decide incursiones y mazmorras destacadas. Los hitos públicos no las confirman por sí solos.
- **Cálculo en lectura:** la agenda se deriva de observaciones publicadas mediante una función pura. No se guardan resoluciones, reglas ni incidencias.
- **Reglas en código:** las rotaciones se versionan en git y solo alimentan el contraste y los avisos administrativos.
- **Persistencia:** un campo JSON nullable en `LiveObservation` conserva hash, índice y clase de los interactuables. `PROCESSOR_VERSION` no cambia, porque alteraría los digests de inventario.
- **Contrato:** `GET /api/public/agenda/`, con esquema versionado, lista permitida de campos y alcance `account` declarado. No expone clase, progreso, requisitos ni identificadores.
- **Caducidad:** todo vence en el siguiente reinicio de las 17:00 UTC.

## Alternativas consideradas

- **Tablas de reglas y resoluciones:** permiten auditar qué se mostró y editar sin desplegar. Añaden esquema y administración que no hacen falta mientras no se publiquen previsiones.
- **Publicar previsiones etiquetadas:** cubre los minutos entre el reinicio y la captura, pero expone errores tras una actualización.
- **Ampliar `/api/public/home/`:** mezcla dos significados en un contrato ya consumido.

## Consecuencias

- Entre las 17:00 y la captura, normalmente unos minutos, los bloques aparecen sin datos.
- Si cae OAuth, casi toda la agenda queda sin datos.
- No se guarda qué agenda se mostró. Puede recalcularse con el código y las observaciones de esa fecha, salvo los interactuables anteriores al cambio.
- Publicar previsiones en el futuro exigirá otro ADR.
