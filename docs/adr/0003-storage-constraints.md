# ADR-0003: Restricciones de almacenamiento y hosting

**Status:** Proposed para proveedor definitivo; requisitos PostgreSQL, capacidad suficiente y objetivo de coste obligatorio **0 €** DECIDIDOS para esta fase.
**Date:** Origen de requisitos no determinado; registrado 2026-09-23.

**Context:** Histórico y datasets por idioma consumen espacio. Contexto del proyecto indica que Supabase Free resultó insuficiente en escenarios evaluados; no hay medidas de esa comparación en repositorio. README documenta instalación real en mini PC.

**Decision:** Mantener PostgreSQL y evaluar capacidad con originales, espacio temporal e histórico. Buscar coste obligatorio de 0 € en esta fase. Proveedor definitivo pendiente. Despliegue configurado hoy usa `postgres:17-alpine` y bind mount en mini PC; acredita instalación actual, no selección permanente ni coste total.

**Alternatives considered:** Supabase Free, insuficiente según evaluación histórica comunicada; otras alternativas estudiadas sin comparación versionada; PostgreSQL autoalojado en mini PC, IMPLEMENTADO actualmente.

**Consequences:** Medir nuevas versiones reales y planificar backup fuera del mismo disco. Reserva `MIN_FREE_GB` protege publicaciones, pero no garantiza capacidad a largo plazo. Este ADR propuesto no autoriza cambios de infraestructura.

**Evidence / references:** Restricciones comunicadas en contexto; [`compose.yaml`](../../compose.yaml), [`README.md`](../../README.md) secciones Capacidad y Migración; [`runner.py`](../../manifest_manager/runner.py).
