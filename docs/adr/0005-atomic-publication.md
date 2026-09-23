# ADR-0005: Publicación completa y transaccional

**Status:** Accepted (DECIDIDO e IMPLEMENTADO).
**Date:** Original no determinada; registrado 2026-09-23.

**Context:** Una versión nueva no debe reemplazar catálogo vigente si falta idioma o falla validación.

**Decision:** En el sondeo de Bungie, publicar solo tras validar **todos los idiomas anunciados**, recuentos y SHA-256. Insertar captura, fuentes, revisiones, presencias, eventos y actualizar `catalog_pointer` en transacción PostgreSQL. Fallo conserva puntero anterior; registrar ejecución fallida o interrumpida.

**Alternatives considered:** Publicar cada idioma según termina o mover puntero antes de validar: incompatibles con vista consistente; no hay evidencia de implementación histórica de esas alternativas.

**Consequences:** Importaciones largas y consumo temporal de disco. Rollback transaccional evita publicación parcial, pero originales descargados pueden quedar en disco. No existe comando para volver manualmente el puntero a captura anterior; recuperación documentada usa backup y originales.

**Evidence / references:** [`runner.py`](../../manifest_manager/runner.py), [`store.py`](../../manifest_manager/store.py), [`test_runner.py`](../../tests/test_runner.py), [`test_store.py`](../../tests/test_store.py), [`README.md`](../../README.md).
