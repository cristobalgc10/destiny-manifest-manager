# Índice de decisiones arquitectónicas

**Accepted** expresa decisión vigente; no implica implementación completa. **Proposed** deja resolución abierta. Hechos implementados y discrepancias: [arquitectura](../architecture.md) y [deuda](../open-questions.md). Fecha original de decisiones históricas no acreditada; 2026-09-23 es fecha de registro documental.

| ADR | Status | Materia |
| --- | --- | --- |
| [ADR-0001](0001-independent-locales.md) | Accepted | Datasets completos e independientes por idioma. |
| [ADR-0002](0002-no-cross-locale-deduplication.md) | Accepted | Deduplicación entre idiomas descartada. |
| [ADR-0003](0003-storage-constraints.md) | Superseded by ADR-0011 | Ubicación histórica en mini PC; siguen vigentes las consideraciones de capacidad y conservación. |
| [ADR-0004](0004-version-model-open.md) | Proposed | Vocabulario de versiones pendiente; `processor_version` resuelto en ADR-0021. |
| [ADR-0005](0005-atomic-publication.md) | Accepted | Publicación completa y transaccional. |
| [ADR-0006](0006-manifest-import-performance.md) | Accepted | Reutilización por idioma y comparación por conjuntos implementadas; dos workers descartados tras ensayo. |
| [ADR-0007](0007-persisted-import-progress.md) | Accepted | Progreso persistente por idioma y fase, consultable durante la importación. |
| [ADR-0008](0008-admin-portal-boundary.md) | Accepted | Portal administrativo separado del trabajador; pantallas del hito 1 implementadas. |
| [ADR-0009](0009-revision-name-index.md) | Accepted | Índice derivado de nombres por revisión, idioma y presencia histórica. |
| [ADR-0010](0010-admin-alerts-and-access.md) | Accepted | Sesiones, limitación de intentos y avisos Telegram con token cifrado. |
| [ADR-0011](0011-separate-vps-for-manifest.md) | Accepted; operativo | PostgreSQL, trabajador y portal en VPS separado. |
| [ADR-0012](0012-one-shot-bungie-oauth-diagnostic.md) | Accepted | Diagnóstico OAuth administrativo de un solo uso; informe derivado, sin tokens persistentes. |
| [ADR-0013](0013-live-history-linked-account.md) | Accepted | Captura diaria pública y autenticada, originales privados y cuenta renovable. |
| [ADR-0014](0014-public-home-read-contract.md) | Accepted | Endpoint de portada con proyección pública y campos permitidos; SvelteKit separado de PostgreSQL. |
| [ADR-0015](0015-public-discovery-contract.md) | Accepted | Proyecciones públicas acotadas para portada, búsqueda, fichas y Calendario. |
| [ADR-0016](0016-public-vendor-history.md) | Accepted | Ficha enriquecida e histórico público diario para todos los vendedores capturados. |
| [ADR-0017](0017-wordpress-live-home-boundary.md) | Accepted | Tarjetas observadas en WordPress por túnel local, sin navegación a la DB. |
| [ADR-0018](0018-public-item-detail.md) | Accepted | Ficha adaptable de objetos, fuentes graduadas, JSON e historia pública del Manifest. |
| [ADR-0019](0019-admin-totp.md) | Accepted; implementado | Portal administrativo público por HTTPS con segundo factor TOTP obligatorio. |
| [ADR-0020](0020-open-data-and-api-docs.md) | Accepted; implementado | OpenAPI, CORS, datos abiertos descargables y feeds Atom. |
| [ADR-0021](0021-processor-version.md) | Accepted; implementado | Versión del procesador en cada ejecución y captura. |
| [ADR-0022](0022-observed-agenda.md) | Accepted; implementado | Agenda pública basada solo en observaciones del ciclo vigente. |
| [ADR-0023](0023-public-read-path.md) | Accepted; segunda entrega pendiente | Lectura pública por lotes, ventas sin duplicar y registro de tiempos. |
