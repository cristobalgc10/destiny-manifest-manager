# ADR-0007: Progreso persistente de importación

**Status:** Accepted (DECIDIDO e IMPLEMENTADO).
**Date:** 2026-09-23.

**Context:** Una actualización de todos los idiomas puede tardar mucho. Los mensajes JSON de `stderr` muestran duraciones por fase, pero se pierden al consultar después de un reinicio y no permiten ver desde otra sesión qué fase sigue en curso.

**Decision:** Registrar en `import_phase` el inicio y final de cada fase principal, vinculados a `import_run`. Registrar idioma cuando corresponda, estado, tiempo, filas, bytes y error. Abrir una segunda conexión PostgreSQL solo cuando comienza una fase; confirmar los registros allí para que sean visibles durante `COPY` y durante la transacción de publicación. Ofrecer `progress [run_id]` en CLI; sin ID consulta el último intento. Recuperación marca `interrupted` las fases que permanecen `running`. El registro de progreso es diagnóstico: un fallo al abrir o escribir su conexión se muestra en `stderr` y no altera el resultado de la importación ni una publicación ya confirmada.

**Alternatives considered:** Jobs solo en memoria, como en el proyecto anterior: pierden estado al reiniciar. Escribir progreso con la conexión de publicación: la transacción larga impediría consultarlo y un rollback lo borraría. Introducir API HTTP y panel web: fuera del alcance del gestor interno.

**Consequences:** Una conexión adicional y unas pocas escrituras por fase. El progreso no forma parte de la transacción de catálogo: una fase puede figurar `ok` aunque una fase posterior haga rollback; `import_run.status` indica el resultado final. Si falla la conexión de progreso, puede faltar una fase y se conserva el aviso en logs. No se persiste porcentaje ni cada fila, evitando escrituras masivas.

**Evidence / references:** [`metrics.py`](../../manifest_manager/metrics.py), [`runner.py`](../../manifest_manager/runner.py), [`store.py`](../../manifest_manager/store.py), [`cli.py`](../../manifest_manager/cli.py), [`test_store.py`](../../tests/test_store.py).
