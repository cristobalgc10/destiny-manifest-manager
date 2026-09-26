# ADR-0016: fichas e histórico público de vendedores

**Estado:** Accepted. **Fecha:** 2026-09-26.

## Contexto

ADR-0014 permite publicar vistas derivadas y ADR-0015 ofrece fichas ligeras. La restricción anterior reservaba el histórico de vendedores. El usuario autorizó expresamente publicar el histórico de todos los vendedores capturados. Las fuentes públicas y de la cuenta vinculada conservan originales privados.

## Decisión

La ficha de vendedor usa `schema_version: 2` y acepta `day=YYYY-MM-DD` para consultar exactamente un día de reset UTC. La ruta `/api/public/vendors/<hash>/history/` usa `schema_version: 1` y pagina 20 días descendentes. Cada día cuenta una vez aunque incluya fuentes de varias clases. Una fuente publicada sin ese vendedor se distingue de una fuente ausente; un vendedor deshabilitado o sin ofertas conserva su día. Los días no se fusionan por inventario idéntico.

La respuesta expone solo nombre, descripción, facción y su descripción oficial cuando el Manifest la define, imágenes Bungie validadas, ubicación observada, fecha, estado, cobertura, próximas renovaciones declaradas, ofertas, precios, categoría visual, tipo, rareza, clase del objeto y procedencia acotada. La clase del objeto procede del Manifest de la observación; la clase observadora se conserva por separado. La ficha resuelve definiciones con la captura Manifest asociada a cada fuente. La portada conserva su proyección acotada. Los originales, JSON de cuenta, identificadores personales y credenciales siguen privados.

El Calendario mantiene actividades y resets; el histórico de vendedores se consulta en sus fichas. No se infiere cambio de rolls, rotación semanal ni disponibilidad universal a partir de una captura.

## Consecuencias

La fecha exacta ausente responde 404 y el historial vacío responde 200. Los errores de servicio se distinguen de una ficha inexistente. Las consultas paginan días en PostgreSQL y cargan solo el vendedor pedido; las definiciones se leen en lotes por captura. La publicación requiere medir y revisar con datos reales antes del despliegue.

Esta decisión amplía la frontera pública de [ADR-0014](0014-public-home-read-contract.md) y sustituye la restricción de histórico privado de vendedores descrita en [ADR-0015](0015-public-discovery-contract.md) y en la [especificación anterior](../superpowers/specs/2026-09-26-public-live-experience-design.md). Conserva ese contexto histórico sin modificar los documentos previos.
