# ADR-0017: portada WordPress con datos vivos acotados

**Estado:** Accepted. **Fecha:** 2026-09-28.

## Contexto

La portada editorial de `www.universodestiny.com` usa WordPress, Newspaper y tagDiv. Su franja Banshee/Guías/Xûr muestra artículos estáticos. El portal Django ya publica `/api/public/home/` bajo ADR-0014. El usuario quiere datos observados en esa franja, sin enlaces ni solicitudes del navegador a `db.universodestiny.com` por ahora. WordPress y la web SvelteKit son despliegues distintos en el mismo VPS web.

## Decisión

Un plugin WordPress independiente del tema padre leerá el contrato público existente por el túnel local del VPS web. El plugin seleccionará y limitará a tres tarjetas: actividad en rotación, vendedor destacado y botín observado. Publicará solo esos campos mediante una ruta REST de WordPress del mismo origen; un shortcode reemplazará la franja de la portada. La página WordPress podrá seguir en caché porque las tarjetas se actualizarán desde la ruta REST. El plugin no conocerá secretos de Bungie, credenciales de PostgreSQL ni originales autenticados.

Una observación sin confirmación de ciclo seguirá etiquetada como observada. Los datos anteriores mostrarán fecha y estado antiguo. Xûr no se presentará como físicamente presente por aparecer solo en el vendedor público. No se mostrarán enlaces a la DB. El plugin se versionará en este repositorio y su despliegue conservará una copia exacta del contenido previo de la página.

## Consecuencias

La API de Django no cambia. WordPress depende de su disponibilidad para renovar tarjetas, con caché de 60 segundos y último dato válido fechado durante un máximo de siete días. La reversión restaura el contenido de la página y desactiva el plugin. La página, el tema padre, el capturador y PostgreSQL permanecen independientes.
