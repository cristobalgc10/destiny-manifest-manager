# ADR-0003: Restricciones de almacenamiento y hosting

**Status:** Superseded by [ADR-0011](0011-separate-vps-for-manifest.md) para la ubicación operativa. Esta decisión describe la fase original en el mini PC.
**Date:** Origen de requisitos no determinado; registrado 2026-09-23.

**Context:** Histórico y datasets por idioma consumen espacio. Supabase Free resultó insuficiente en escenarios evaluados; no hay medidas de esa comparación en repositorio. El usuario descartó Luceris y eligió ejecutar todo en Docker en el mini PC para facilitar migración. README documenta la instalación real.

**Decision:** Ejecutar PostgreSQL administrado localmente con `postgres:17-alpine` y bind mount en el mini PC, junto al gestor. Conservar originales, PostgreSQL y espacio temporal en volumen persistente local. No contratar proveedor externo ni cargos automáticos; medir capacidad tras versiones reales. Esta decisión permite migrar a otro equipo con volcado lógico y originales. No afirma que electricidad o hardware existente sean gratuitos.

**Alternatives considered:** Supabase Free, insuficiente según evaluación histórica comunicada; Luceris Cloud, descartado por decisión del usuario; PostgreSQL autoalojado en mini PC, elegido e implementado.

**Consequences:** Medir nuevas versiones reales y planificar backup fuera del mismo disco. Reserva `MIN_FREE_GB` protege publicaciones, pero no garantiza capacidad a largo plazo. Originales y base comparten un único equipo: una avería del disco puede perder ambos. Cualquier cambio de proveedor o política de conservación requiere nueva decisión.

**Evidence / references:** Restricciones comunicadas en contexto; [`compose.yaml`](../../compose.yaml), [`README.md`](../../README.md) secciones Capacidad y Migración; [`runner.py`](../../manifest_manager/runner.py).
