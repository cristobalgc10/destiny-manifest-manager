# Web pública de Universo Destiny

`https://db.universodestiny.com/` sirve esta aplicación SvelteKit. La portada, los directorios, las fichas de actividad y vendedor, la búsqueda, la ficha genérica de objeto y Calendario leen proyecciones públicas de Django. Cada vista distingue definiciones del Manifest de observaciones del ciclo y muestra fecha y origen. La web no consulta Bungie durante una visita.

La portada usa `/api/public/home/`. Las rutas `/api/public/activities/`, `/api/public/vendors/`, `/api/public/search/`, `/api/public/items/` (catálogo `/items`), `/api/public/items/<hash>/`, `/api/public/changes/` (páginas `/changes`) y `/api/public/calendar/` completan la navegación. La web también sirve `/developers` (documentación de la API generada desde `/api/public/openapi.json`), los feeds Atom `/feeds/changes.xml`, `/feeds/xur.xml` y `/feeds/vendors/<hash>.xml`, `/robots.txt` y `/sitemap.xml`. Los originales autenticados y tokens permanecen fuera de estas respuestas. La ficha de cada vendedor ofrece inventario actual e historial público de ofertas observadas por fecha; Calendario muestra únicamente resets, fechas futuras declaradas y actividades pasadas observadas.

## Desarrollo y verificación

Lo más sencillo es `scripts/dev-setup.sh` desde la raíz del repositorio, que levanta portal, API con datos de prueba y esta web. Para arrancarla a mano, define `HOME_API_URL` como `http://127.0.0.1:8097/api/public/home/` si el portal Django está accesible por loopback. El lector interno añade `X-Forwarded-Proto: https` para respetar la redirección HTTPS del portal. Sin API, las vistas muestran indisponibilidad y nunca datos inventados.

```sh
npm ci
npm test
npm run check
npm run build
```

`npm run dev` abre la web local. `?lang=en` selecciona inglés. Las decisiones de contrato y seguridad están en [ADR-0015](../docs/adr/0015-public-discovery-contract.md). La web envía una Content Security Policy con nonce y cabeceras de seguridad (`svelte.config.js`, `src/hooks.server.js`).
