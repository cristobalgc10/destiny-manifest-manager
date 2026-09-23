# Índice de decisiones arquitectónicas

**Accepted** expresa decisión vigente; no implica implementación completa. **Proposed** deja resolución abierta. Hechos implementados y discrepancias: [arquitectura](../architecture.md) y [deuda](../open-questions.md). Fecha original de decisiones históricas no acreditada; 2026-09-23 es fecha de registro documental.

| ADR | Status | Materia |
| --- | --- | --- |
| [ADR-0001](0001-independent-locales.md) | Accepted | Datasets completos e independientes por idioma. |
| [ADR-0002](0002-no-cross-locale-deduplication.md) | Accepted | Deduplicación entre idiomas descartada. |
| [ADR-0003](0003-storage-constraints.md) | Proposed (proveedor) | PostgreSQL, capacidad y objetivo de 0 €; proveedor pendiente. |
| [ADR-0004](0004-version-model-open.md) | Proposed | Vocabulario y seguimiento de versiones pendientes. |
| [ADR-0005](0005-atomic-publication.md) | Accepted | Publicación completa y transaccional. |
| [ADR-0006](0006-manifest-import-performance.md) | Accepted | Reutilización por idioma y paralelismo acotado para acelerar importaciones. Implementación pendiente. |
