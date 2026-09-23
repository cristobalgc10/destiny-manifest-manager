# ADR-0001: Datasets completos e independientes por idioma

**Status:** Accepted (DECIDIDO e IMPLEMENTADO para todos los idiomas anunciados).
**Date:** Original no determinada; registrado 2026-09-23.

**Context:** Universo Destiny necesita consultas e histórico de todos los idiomas publicados por Bungie. La primera captura real solo incluyó `es` y `en`; una captura posterior incorporó los 13 idiomas anunciados entonces.

**Decision:** En cada sondeo, conservar dataset completo e independiente de **todos los idiomas anunciados por Bungie**. Descargar y validar cada original. Publicar una captura solo cuando esté completo el conjunto anunciado; no limitarlo a `es` y `en`.

**Alternatives considered:** Compartir contenido entre idiomas (evaluado y DESCARTADO en [ADR-0002](0002-no-cross-locale-deduplication.md)); limitar procesamiento a `es`/`en` (alcance de la primera captura real, superado por la decisión vigente de incluir todos los anunciados).

**Consequences:** Mayor uso de disco. Independencia de originales, definiciones, revisiones y consultas por idioma. Un idioma inválido impide publicar captura completa.

**Evidence / references:** Decisión comunicada en contexto de consolidación; [`source.py`](../../manifest_manager/source.py), [`runner.py`](../../manifest_manager/runner.py), [`store.py`](../../manifest_manager/store.py), [`test_runner.py`](../../tests/test_runner.py), [`test_store.py`](../../tests/test_store.py).
