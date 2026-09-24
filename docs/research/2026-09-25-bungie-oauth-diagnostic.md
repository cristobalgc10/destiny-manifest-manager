# Cobertura observada con OAuth de Bungie

**Estado:** diagnóstico real de una cuenta, 25-09-2026 (Europa/Madrid). **Fuente:** `GetMembershipsForCurrentUser`, `GetProfile?components=100,200,204` y un `GetVendors?components=400,401,402` por personaje. Informe privado conservado en el portal, sin respuestas crudas ni identificadores personales.

## Resultado

El propietario completó el flujo de «Universo Destiny» y confirmó que ve el informe. La observación terminó el 24-09-2026 a las 23:03 UTC, que corresponde al 25-09-2026 a las 01:03 CEST. El perfil se seleccionó de forma inequívoca. Las tres clases tuvieron estado `ok` en actividades y vendedores. Se usó la captura 2 del Manifest, versión `244213.26.06.29.2000-1-bnet.65864`.

| Clase | Actividades disponibles | Vendedores | Entradas de venta |
| --- | ---: | ---: | ---: |
| Titán | 168 | 230 | 2.893 |
| Cazador | 169 | 230 | 2.896 |
| Hechicero | 219 | 232 | 2.923 |

Para comparar, la muestra pública conservada el 24-09-2026 tuvo 12 hitos con 12 entradas de actividad y un vendedor con 19 artículos. Los recuentos públicos y privados describen endpoints diferentes; no deben sumarse ni tratarse como censos completos del juego. Las diferencias entre clases prueban que parte de esta vista depende del personaje. Por ello, no se publicará como rotación global sin validar cada campo.

La respuesta autenticada incluyó hashes de actividades, modificadores, vendedores y artículos en venta, además de `vendorLocationIndex` y recuentos. `vendorLocationIndex` es un índice dentro de la definición del Manifest, no una ubicación legible por sí solo. Las recompensas visibles tienen recuento; el informe del primer flujo no conservó hashes de sus artículos. El cliente desplegado después añade hashes de recompensas cuando Bungie proporciona `itemHash`, nombres de campos observados y comparación explícita entre clases en futuras capturas. El primer informe no se recalcula.

## Límites y siguiente decisión

- Esta cuenta tiene un personaje de cada clase. No demuestra que otro jugador vea el mismo Portal, los mismos vendedores ni los mismos precios.
- El endpoint de vendedores devolvió muchos más registros por personaje que `GetPublicVendors`. Para la web pública habrá que separar lo observado globalmente de lo observado con esta cuenta.
- El diagnóstico no conserva access ni refresh tokens, respuestas de perfil originales ni identificadores de cuenta/personaje. Una consulta de control al JSON guardado no encontró claves de tokens, secretos ni identificadores personales.
- El capturador diario autenticado necesita un diseño nuevo para renovación de autorización, caducidad, minimización de datos personales y validación de qué campos son compartidos.
- El histórico y las predicciones deben usar ciclos observados; una sola observación tras un reset no permite inferir una rotación futura.
