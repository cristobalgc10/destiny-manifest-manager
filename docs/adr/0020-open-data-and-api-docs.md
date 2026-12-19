# ADR-0020: documentación OpenAPI, CORS, datos abiertos y feeds

**Estado:** Accepted; implementado. **Fecha:** 2026-12-14. Amplía [ADR-0014](0014-public-home-read-contract.md), [ADR-0015](0015-public-discovery-contract.md) y [ADR-0016](0016-public-vendor-history.md) sin cambiar sus listas de campos permitidos.

## Contexto

La API pública solo estaba documentada en el README y no podía usarse desde otras webs. Quien quería el histórico completo tenía que paginar miles de peticiones.

## Decisión

- **OpenAPI 3.1** en `/api/public/openapi.json`, servido desde un archivo del paquete. Una prueba falla si una ruta pública y el documento divergen. La web lo presenta en `/developers`.
- **CORS** en `/api/public/`: cualquier origen, solo `GET`, `HEAD` y `OPTIONS`, sin credenciales.
- **Datos abiertos:** `export_open_data` escribe en `DATA_DIR/exports/` archivos JSON comprimidos: historial mensual de vendedores en `es` y cambios de objetos de cada actualización real del Manifest, con `index.json` (tamaño, SHA-256 y versión de esquema). El capturador lo ejecuta una vez al día tras publicar la captura diaria, y un fallo nunca detiene la captura. Del mes actual y del anterior solo se recalculan los días que pueden haber cambiado desde que se generó el archivo: los de un ciclo entonces abierto, los publicados después y los que tienen una fecha `next_refresh_at` vencida desde entonces. El resto se copia del archivo, y si no cambia ningún día el mes queda congelado (*actualizado el 2026-12-19, #20*). Una corrección de la proyección no llega a los días ya exportados: hay que borrar el archivo para regenerarlo. Los meses más antiguos y los cambios ya exportados solo se generan si faltan. El portal los sirve en modo de solo lectura en `/api/public/exports/` con nombres validados.
- **Feeds Atom** en la web: cambios del Manifest, Xûr y cualquier vendedor.

Los archivos solo contienen campos ya públicos en la API.

## Consecuencias

Los nombres y esquemas de los archivos pasan a ser contrato público: un cambio incompatible exige subir `schema_version`. La exportación diaria tarda varios minutos con el volumen actual ([#20](https://github.com/cristobalgc10/destiny-manifest-manager/issues/20)).
