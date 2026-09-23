# ADR-0002: No deduplicar contenido entre idiomas

**Status:** Accepted (DECIDIDO); alternativa entre idiomas DESCARTADA.
**Date:** Original de experimento y decisión no determinada; registrado 2026-09-23.

**Context:** Se estudió compartir contenido idéntico de `es` y `en` para reducir almacenamiento. Resultado comunicado: ahorro aproximado del **7,36 %**. No hay informe, datos ni script reproducible del experimento en este repositorio.

**Decision:** Mantener datasets completos e independientes para **todos los idiomas anunciados por Bungie**. No introducir deduplicación entre idiomas sin otro ADR que reevalúe costes y complejidad. Esto permite reutilizar revisión idéntica entre capturas **del mismo idioma**, como hace `revision`.

**Alternatives considered:** Deduplicar entre idiomas: **DESCARTADO** porque ahorro observado no compensó complejidad y acoplamiento. Conservar independientes: seleccionado.

**Consequences:** Más almacenamiento; modelo y recuperación por idioma más simples. El 7,36 % es dato histórico aproximado, no predicción para nuevas versiones o todos los idiomas.

**Evidence / references:** Decisión y cifra aportadas en contexto; [`store.py`](../../manifest_manager/store.py) define `UNIQUE (locale, type, key, digest)`; [`test_runner.py`](../../tests/test_runner.py) prueba originales separados. [ADR-0001](0001-independent-locales.md).
