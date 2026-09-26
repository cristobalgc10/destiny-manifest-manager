# Web pública de Universo Destiny

`https://db.universodestiny.com/` sirve SvelteKit desde el VPS web. La portada, los directorios, las fichas de actividad y vendedor, la búsqueda, la ficha genérica de objeto y Calendario leen proyecciones públicas de Django. Cada vista distingue definiciones del Manifest de observaciones del ciclo y muestra fecha y origen. La web no consulta Bungie durante una visita.

La portada usa `/api/public/home/`. Las rutas `/api/public/activities/`, `/api/public/vendors/`, `/api/public/search/`, `/api/public/items/<hash>/` y `/api/public/calendar/` completan la navegación. Los originales autenticados y tokens permanecen fuera de estas respuestas. La ficha de cada vendedor ofrece inventario actual e historial público de ofertas observadas por fecha; Calendario muestra únicamente resets, fechas futuras declaradas y actividades pasadas observadas.

## Desarrollo y verificación

Definir `HOME_API_URL` como `http://127.0.0.1:8000/api/public/home/` si el portal Django está accesible por loopback. El lector interno añade `X-Forwarded-Proto: https` para respetar la redirección HTTPS del portal. Sin API, las vistas muestran indisponibilidad y nunca datos inventados.

```sh
npm ci
npm test
npm run check
npm run build
```

`npm run dev` abre la web local. `?lang=en` selecciona inglés. La unidad de producción está en `deploy/destiny-public-site.service`; Plesk incluye `deploy/plesk-db-admin.conf`. Las decisiones de contrato y seguridad están en [ADR-0015](../docs/adr/0015-public-discovery-contract.md). La decisión editorial sobre Estandarte de Hierro y otros eventos temporales queda pendiente de la revisión del reset semanal del 29 de septiembre de 2026.
