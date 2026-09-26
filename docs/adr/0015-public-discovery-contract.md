# ADR-0015: lecturas públicas de descubrimiento

**Estado:** Accepted. **Fecha:** 2026-09-26.

## Contexto

ADR-0014 permite una proyección pública de observaciones. La nueva portada necesita arte, inventario y recompensas observadas; búsqueda, fichas y Calendario requieren lecturas independientes. El volumen de vendedores capturados por tres clases impide devolver todo el inventario en la portada. Los originales de cuenta y sus identificadores deben seguir privados.

## Decisión

La portada cambia a `schema_version: 2`, con resúmenes acotados y totales calculados sobre observaciones publicadas. Actividades y vendedores tienen listados paginados y fichas por hash. Búsqueda y ficha genérica leen definiciones de la captura publicada del Manifest. Calendario entrega un solo mes. Cada ruta devuelve campos permitidos, procedencia y fecha cuando se basa en observaciones, y `Cache-Control: public, max-age=60`. Las definiciones enlazadas a una observación proceden de su `manifest_capture_id`.

Una ficha de actividad acepta opcionalmente `day=YYYY-MM-DD` para abrir solo una observación publicada de ese día de reset. Así, los enlaces de días pasados en Calendario conservan su contexto incluso tras una rotación; una observación ausente responde 404. Las ventas de un vendedor solo se agregan entre fuentes del mismo día de reset. Una fuente anterior puede mostrarse como estado anterior si no hay una observación nueva de ese vendedor, pero sus ofertas no se mezclan con un inventario nuevo. Una definición del Manifest sin observación se presenta como definición con disponibilidad no comprobada.

Se permiten ofertas capturadas con la cuenta vinculada, señaladas con origen y variantes por clase. No se exponen originales, tokens, identificadores de cuenta o personaje ni JSON administrativo. Una recompensa de definición se distingue de una observada. El paso del reset no confirma nuevas observaciones. Fechas futuras en Calendario requieren evidencia temporal fiable; el historial de inventarios de vendedores no se publica allí.

La web SvelteKit consume estas rutas desde el servidor. El navegador no recibe acceso a PostgreSQL ni credenciales de Bungie. Los medios Bungie se limitan a rutas `/common/` y `/img/` validadas.

## Consecuencias

Las fichas y directorios pueden cargar detalle sin hacer crecer la portada. Cada ampliación de campos públicos requiere revisión de privacidad y versión. El despliegue público necesita enrutar `/api/public/` al portal Django y conservar `/admin/` y la protección del retorno OAuth.
