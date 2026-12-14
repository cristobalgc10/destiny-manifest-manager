# Viabilidad de recuperar versiones antiguas del Manifest

**Estado:** investigación, 14-12-2026. **DESCARTADO** el mismo día: sin originales de Bungie de la mayoría de versiones en los 13 idiomas, no se recuperan versiones anteriores a la primera captura propia (opción D). El documento queda como evidencia por si aparece una fuente nueva.

## Conclusión comprobable

No es posible reconstruir el histórico completo en los 13 idiomas. Bungie solo sirve los originales de la versión vigente, y las copias de terceros cubren casi siempre solo `en`. Sí es viable una recuperación parcial en inglés con procedencia trazable, pero no encaja en el modelo de capturas actual sin un ADR.

## Pruebas realizadas

1. **Lista de versiones pasadas.** El repositorio público [`unisys12/flat-destiny`](https://github.com/unisys12/flat-destiny) guarda `manifest.json` con GitHub Flat Data. Su historial de git (110 commits, del 12-04-2023 al 20-10-2026) da **110 versiones distintas** con las rutas `.content` de los 13 idiomas. No cubre todos los cambios: el muestreo es aproximadamente semanal.
2. **CDN de Bungie.** `HEAD` (y `GET` con rango en una muestra) sobre `www.bungie.net` para `en`, `es` y `ja` de esas 110 versiones: **109 devuelven 404**. Solo responde la vigente (`245114.26.10.13.2000-1-bnet.66137`, 200, ~36 MB en `en`).
3. **Wayback Machine** (CDX, `statuscode:200`, una fila por URL):

   | Ruta | `en` | Cada uno de los otros 12 idiomas |
   | --- | --- | --- |
   | `sqlite/<idioma>/world_sql_content_*.content` | 26 archivos; el más antiguo, de 2018 | 0 a 2 |
   | `json/<idioma>/*` (componentes JSON) | ≥ 10 000 filas (se alcanzó el límite de la consulta) | 3 a 13 |

   De las 110 versiones conocidas, **18 tienen copia SQLite en `en`** y ninguna en otro idioma. Hay además 8 archivos `en` de versiones que no figuran en la lista; habría que datarlos por la fecha de la copia. No se ha medido qué versiones cubren los componentes JSON en `en`.
4. **¿Se puede verificar un archivo aportado por la comunidad?** El hash del nombre no es el MD5 del `.content` ni el del SQLite interior: para la versión vigente en inglés el nombre lleva `4cb61ea5…`, el ZIP da `1f8645c0…` y el SQLite `e6f5f203…`. **No hay forma criptográfica de comprobar que un archivo aportado por terceros es el original de Bungie.** Solo se puede comprobar la coherencia: el nombre del archivo interior coincide con la ruta conocida y el SQLite es legible.

## Choques con el diseño actual

- **Orden temporal.** `presence` guarda intervalos `from_capture`/`until_capture` y una presencia abierta por definición. `change_event` se calcula contra la captura vigente, y la publicación mueve `catalog_pointer`. Importar hoy una versión de 2023 con `import-local` la publicaría como vigente y registraría como cambios la diferencia entre 2026 y 2023.
- **Idiomas.** [ADR-0001](../adr/0001-independent-locales.md) exige el conjunto anunciado completo en el sondeo. Una recuperación sería casi siempre solo `en`. `import-local` acepta subconjuntos, pero mezclar capturas de un idioma con capturas de 13 rompe la comparación entre capturas.
- **Procedencia.** `capture_source` registra hoy un original de Bungie o una importación local. Una copia de Wayback necesita su URL, la fecha de la copia y un nivel de confianza; un archivo de la comunidad necesita otro nivel, sin verificación posible.
- **Formato.** Los componentes JSON no son el original `.content` que conservamos. Usarlos implica guardar otra clase de original.
- **Redistribución.** Servir originales antiguos de Bungie en descarga pública requiere revisar antes los términos de la API.

## Opciones

| Opción | Qué se gana | Coste y riesgo |
| --- | --- | --- |
| A. **Archivo separado de originales recuperados**, sin línea temporal de cambios: catálogo de versiones conocidas (versión, fecha observada, rutas por idioma) con estado `available`, `wayback` o `missing`, y el original cuando exista | Lista pública de versiones conocidas desde 2023, con 18 + 8 originales `en` verificables por procedencia. No toca `presence` ni `catalog_pointer` | Bajo. Necesita un ADR para la nueva clase de captura y para la procedencia |
| B. **Línea temporal histórica `en`** independiente de la vigente, con su propia `presence` y sus propios cambios | Diferencias entre versiones antiguas en inglés | Alto: segunda línea temporal en el esquema, huecos grandes entre copias, un solo idioma |
| C. **Aportaciones de la comunidad** encima de A, marcadas como no verificables | Puede cubrir huecos y otros idiomas | Moderado: no se pueden autenticar; hay que moderarlas |
| D. **No recuperar**: dar por hecho que el archivo empieza en la primera captura propia | Ninguno | Ninguno |

Decisión: **D**. El archivo empieza en la primera captura propia. Revisar solo si aparece una fuente con originales de Bungie en todos los idiomas.

## Reproducir

Las consultas usan solo endpoints públicos: la API de GitHub para el historial de `manifest.json`, `HEAD` contra `www.bungie.net` y el índice CDX de `web.archive.org`. No requieren clave de Bungie ni descargan originales antiguos.
