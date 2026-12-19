# ADR-0020: documentación OpenAPI, CORS, datos abiertos y feeds

**Estado:** Accepted; implementado. **Fecha:** 2026-12-14. Amplía [ADR-0014](0014-public-home-read-contract.md), [ADR-0015](0015-public-discovery-contract.md) y [ADR-0016](0016-public-vendor-history.md) sin cambiar sus listas de campos permitidos.

## Contexto

La API pública solo estaba documentada en el README y no podía usarse desde otras webs. Quien quería el histórico completo tenía que paginar miles de peticiones.

## Decisión

- **OpenAPI 3.1** en `/api/public/openapi.json`, servido desde un archivo del paquete. Una prueba falla si una ruta pública y el documento divergen. La web lo presenta en `/developers`.
- **CORS** en `/api/public/`: cualquier origen, solo `GET`, `HEAD` y `OPTIONS`, sin credenciales.
- **Datos abiertos:** `export_open_data` escribe en `DATA_DIR/exports/` archivos JSON comprimidos: historial mensual de vendedores en `es` y cambios de objetos de cada actualización real del Manifest, con `index.json` (tamaño, SHA-256 y versión de esquema). El capturador lo ejecuta una vez al día tras publicar la captura diaria, y un fallo nunca detiene la captura. Se reescribe el mes actual. El anterior se congela cuando su archivo es posterior al cierre de su último ciclo y reescribirlo no cambiaría nada: sin publicaciones posteriores ni fechas `next_refresh_at` vencidas desde entonces (*actualizado el 2026-12-19, #20*). Los meses más antiguos y los cambios ya exportados solo se generan si faltan. El portal los sirve en modo de solo lectura en `/api/public/exports/` con nombres validados.
- **Feeds Atom** en la web: cambios del Manifest, Xûr y cualquier vendedor.

Los archivos solo contienen campos ya públicos en la API.

## Consecuencias

Los nombres y esquemas de los archivos pasan a ser contrato público: un cambio incompatible exige subir `schema_version`. La exportación diaria tarda varios minutos con el volumen actual ([#20](https://github.com/cristobalgc10/destiny-manifest-manager/issues/20)).
