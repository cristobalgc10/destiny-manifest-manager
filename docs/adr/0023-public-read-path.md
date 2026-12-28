# ADR-0023: lectura pública por lotes y ventas sin duplicar

**Estado:** Accepted; primera entrega implementada, segunda pendiente. **Fecha:** 2026-12-28. Cambia cómo se leen los contratos de [ADR-0014](0014-public-home-read-contract.md), [ADR-0015](0015-public-discovery-contract.md), [ADR-0016](0016-public-vendor-history.md) y [ADR-0018](0018-public-item-detail.md) sin cambiar sus campos.

## Contexto

Las páginas públicas tardaban demasiado por cómo leían, no por falta de procesos:

- **Una consulta por definición.** El Calendario hacía 352 consultas, el directorio de vendedores 207 y la peor ficha de objeto, 7.825. El número crecía con las ventas, las opciones y los días.
- **Definiciones completas** para mostrar un nombre y un icono. La ficha de un casco leía 1.351 definiciones, 6,6 MB de JSON; con los campos necesarios son 1,2 MB.
- **Ventas guardadas dos veces.** `LiveInventoryVersion` conserva cada inventario distinto una sola vez. `LiveSale` lo copia para cada vendedor y día, ocupa unas cuarenta veces más y era lo que leían las páginas.
- **Búsquedas inversas sin índice.** Saber qué vendedor o actividad menciona un objeto recorría todas las definiciones de esos tipos.
- **Sin medida.** No había registro de tiempos de respuesta.

## Decisión

- **Ventas:** se leen de `LiveInventoryVersion`. `LiveSale` se elimina en dos entregas. La primera la sigue escribiendo, aunque nada la lee, para poder volver a la versión anterior. La segunda la borra tras varios días sin fallos y con copia de seguridad.
- **Definiciones:** `public_definitions.py` pide en bloque las que necesita una página y solo con los campos que se muestran. Una página usa **15 consultas como máximo**, sea cual sea el número de ventas, opciones o días.
- **Memoria por proceso:** el portal recuerda las definiciones reducidas por `revision.id`, hasta 30.000 (unos 55 MB). Una revisión publicada no cambia, así que no caduca. Las observaciones, las ventas y el puntero vigente se consultan siempre.
- **Índices:** tres índices GIN pequeños, de unos 2,5 MB en total. Dos en `revision`, para los objetos que listan los vendedores y los que recompensan actividades e hitos, solo en `es` y `en`. Otro en `LiveInventoryVersion`, para los inventarios que venden un objeto. La consulta debe usar la misma expresión que el índice.
- **Conexión:** cada proceso web reutiliza una conexión de solo lectura en autocommit y la renueva si se pierde. El límite de tiempo por consulta se fija en cada petición.
- **Orden:** las ofertas siguen el orden de la tienda (`vendor_sale_index`) y las actividades, el de captura. Antes no estaba definido y podía variar entre respuestas.
- **Registro de tiempos:** el portal anota hora, método, ruta, estado, tamaño y duración. No guarda IP, navegador ni parámetros. `scripts/latency_report.py` lo resume por ruta y separa el primer minuto de cada hora.

No cambian los campos de la API, la transacción de publicación del Manifest ni los permisos del rol del portal.

## Objetivos

- 15 consultas por página como máximo.
- p95 por debajo de 400 ms en cada ruta, y de 1 s en el primer minuto de cada hora.
- 30 peticiones simultáneas servidas en menos de 2 s con dos procesos.
- Menos del 0,1 % de las respuestas por encima de 5 s.

Las [medidas en una réplica](../performance/2026-12-28-public-read-path.md) los cumplen con el portal en marcha. Recién arrancado, el p95 de las fichas de objeto fue de 478 ms. En producción, durante los 25 primeros minutos, no se cumplieron los dos objetivos de p95: fue de 820 ms en las fichas de objeto y de 1,4 s en el primer minuto de la hora. Hay que repetir la medida con un día completo antes de decidir si hace falta otro cambio.

## Alternativas consideradas

- **Tabla derivada con definiciones reducidas:** evita la lectura lenta de la primera visita. Ocupa 71 MB, alarga la importación completa de `es` y `en` entre 24 y 47 s y añade una copia más que mantener. La memoria por proceso logra casi lo mismo sin esquema nuevo.
- **Resumen diario por vendedor:** ahorraba unos 4 ms sobre la consulta por lotes.
- **Más procesos, más tiempo de espera o una caché delante:** no abaratan cada página.
- **Eliminar también `change_event`:** se puede deducir de `presence`, pero no acelera las páginas. Queda fuera.

## Consecuencias

- Tras reiniciar el portal, la primera visita a una ficha grande tarda más porque la memoria está vacía.
- Restaurar una copia de la base puede reutilizar identificadores de revisión: hay que reiniciar el portal después.
- Los índices nuevos deben existir antes de arrancar el portal nuevo. Sin ellos las respuestas son iguales, pero más lentas.
- Un campo nuevo en una página puede exigir añadirlo a `REDUCED` en `public_definitions.py`. Las pruebas comparan las respuestas con las de la versión anterior.
- **Vuelta atrás:** en la primera entrega basta con la imagen y el `compose.yaml` anteriores; los índices no estorban. En la segunda, `LiveSale` se reconstruye desde `LiveInventoryVersion`.
