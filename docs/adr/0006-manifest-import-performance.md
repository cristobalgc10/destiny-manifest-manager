# ADR-0006: Reutilización por idioma y paralelismo acotado

**Status:** Accepted. Decisión aprobada; implementación pendiente.
**Date:** 2026-09-23.

**Context:** Una actualización de 13 idiomas tarda entre 29 y 65 minutos aun con cero o un cambio lógico en simulaciones aisladas. El staging reescribe 2,52 millones de filas y la comparación puede hacer millones de lecturas individuales. El mini PC tiene 2 CPU y 8 GiB de RAM. Consulta la [especificación](../superpowers/specs/2026-09-23-manifest-import-performance-design.md) para medidas y pruebas.

**Decision:** Reutilizar un original idéntico solo entre capturas del mismo idioma, después de verificar SHA-256 y presencia vigente. Procesar archivos distintos mediante una sola lectura SQLite y comparación SQL por conjuntos. Limpiar staging de forma transaccional con `TRUNCATE` bajo el bloqueo de importación. Ensayar 1 y 2 procesos independientes por idioma, con conexiones PostgreSQL propias; adoptar 2 solo si la mejora medida es estable. Mantener una única transacción de publicación para todos los idiomas.

**Alternativas:** Reprocesar siempre todos los archivos conserva el comportamiento actual, pero desperdicia tiempo. Paralelizar la publicación en varias transacciones compromete la visibilidad atómica y se descarta. Deduplicar entre idiomas sigue descartado por [ADR-0002](0002-no-cross-locale-deduplication.md).

**Consecuencias:** Más coordinación de workers y recuperación; menos trabajo cuando un idioma conserva bytes idénticos. Archivos reempaquetados aún requieren procesarse. Paralelismo puede empeorar rendimiento en dos CPU; las medidas deciden si se activa. Originales, historial completo, idiomas independientes y publicación atómica siguen regidos por [ADR-0001](0001-independent-locales.md) y [ADR-0005](0005-atomic-publication.md).
