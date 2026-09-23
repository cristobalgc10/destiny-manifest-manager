# ADR-0006: Reutilización por idioma y paralelismo acotado

**Status:** Accepted. Ruta secuencial implementada; dos workers ensayados y descartados para este mini PC.
**Date:** 2026-09-23.

**Context:** Una actualización de 13 idiomas tarda entre 29 y 65 minutos aun con cero o un cambio lógico en simulaciones aisladas. El staging reescribe 2,52 millones de filas y la comparación puede hacer millones de lecturas individuales. El mini PC tiene 2 CPU y 8 GiB de RAM. Consulta la [especificación](../superpowers/specs/2026-09-23-manifest-import-performance-design.md) para medidas y pruebas.

**Decision:** Reutilizar un original idéntico solo entre capturas del mismo idioma, después de verificar SHA-256 y presencia vigente. Procesar archivos distintos mediante una sola lectura SQLite y comparación SQL por conjuntos. Ejecutar `ANALYZE stage_row` y `SET LOCAL work_mem='64MB'` antes de comparar. Limpiar staging de forma transaccional con `TRUNCATE` bajo el bloqueo de importación. Mantener una única transacción de publicación para todos los idiomas. Conservar staging secuencial: en tres pasadas por variante con cuatro archivos reales, dos procesos mejoraron la mediana solo un 4,98 %; el umbral de adopción acordado era 15 %.

**Alternativas:** Reprocesar siempre todos los archivos conserva el comportamiento actual, pero desperdicia tiempo. Paralelizar la publicación en varias transacciones compromete la visibilidad atómica y se descarta. Deduplicar entre idiomas sigue descartado por [ADR-0002](0002-no-cross-locale-deduplication.md).

**Consecuencias:** Menos trabajo cuando un idioma conserva bytes idénticos, sin añadir coordinación de procesos. Archivos reempaquetados aún requieren procesarse. El ajuste de memoria es local a la transacción y se midió en un clon, no supone un cambio global de PostgreSQL. [Medidas y límites](../performance/2026-09-23-import-benchmark.md). Originales, historial completo, idiomas independientes y publicación atómica siguen regidos por [ADR-0001](0001-independent-locales.md) y [ADR-0005](0005-atomic-publication.md).
