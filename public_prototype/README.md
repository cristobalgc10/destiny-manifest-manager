# Prototipo público y portada observada

`/` lee el endpoint Django `/api/public/home/` desde el servidor SvelteKit. Muestra actividades y ofertas publicadas por el capturador, con fecha, origen y estado de frescura. `/activities/[hash]` y `/vendors/[hash]` muestran el detalle de esos registros observados. La portada no consulta Bungie durante cada visita ni convierte la hora del reset en prueba de publicación.

`/activities` y `/vendors` siguen siendo directorios de muestra basados en definiciones estáticas de la captura 2 del Manifest. Sus artículos posibles no representan existencias actuales. `/items/[hash]` conserva las fichas de objeto del prototipo. No mezclar esas muestras con las ofertas observadas de la portada.

## Ejecutar

Con Node 24 y el endpoint Django accesible localmente:

```sh
npm ci
npm run dev
```

Definir `HOME_API_URL` en el entorno del proceso SvelteKit, por ejemplo `http://127.0.0.1:8000/api/public/home/`. Si falta la URL o falla el endpoint, la portada muestra el estado no disponible sin sustituirlo por datos de muestra. Abrir `http://127.0.0.1:5173/` para la portada, `/activities` para el directorio y `/vendors` para vendedores. Añadir `?lang=en` para inglés. `npm test`, `npm run check` y `npm run build` verifican reglas, componentes y empaquetado.

El despliegue público necesita enrutar `/api/public/` hacia Django y ejecutar SvelteKit en el VPS web. Este directorio aún no está publicado. La presentación de eventos temporales, incluido Estandarte de Hierro, se revisará con el propietario en el reset semanal del 29 de septiembre de 2026 antes de programarla.

Consulta la [especificación de la portada](../docs/superpowers/specs/2026-09-25-public-home-design.md) y [ADR-0014](../docs/adr/0014-public-home-read-contract.md).
