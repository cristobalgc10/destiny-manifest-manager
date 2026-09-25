# ADR-0014: lectura pública de datos vivos para la portada

**Estado:** Accepted. **Fecha:** 2026-09-25.

## Contexto

El capturador conserva observaciones y originales de fuentes públicas y de una cuenta vinculada. El portal Django es privado. El prototipo SvelteKit aún usa muestras estáticas y no puede presentar esas muestras como información vigente. La portada necesita una frontera de lectura pública sin acceso directo a PostgreSQL ni a los originales autenticados.

## Decisión

Django expondrá `GET /api/public/home/` sin sesión, con un esquema de respuesta versionado y una lista explícita de campos. Solo leerá observaciones publicadas y las definiciones de la captura del Manifest asociada a cada observación. La respuesta puede incluir ofertas observadas mediante la cuenta vinculada, identificadas como tales y agrupadas por clase, pero excluirá identificadores de cuenta y personaje, credenciales, originales, errores internos y JSON sin filtrar. Cada fuente conservará su hora, alcance y clasificación de frescura. Si la observación más reciente de una fuente falla, se podrá mostrar la última publicación válida con su fecha real y estado antiguo.

SvelteKit consultará este contrato desde el servidor mediante `HOME_API_URL`; no recibirá credenciales de base de datos ni llamará a Bungie al cargar la página. La respuesta tendrá caché pública breve de 60 segundos, sin almacenamiento compartido de respuestas que contengan identidad privada. Una ampliación del contrato exigirá revisión de privacidad y versión cuando cambie el significado de los campos.

## Consecuencias

La portada puede servir datos observados sin publicar la API administrativa ni los originales. El desplegar SvelteKit y enrutar `/api/public/` desde el VPS web requiere una operación posterior verificada. Las rutas del prototipo y este endpoint no implican por sí solos despliegue en producción. ADR-0013 sigue gobernando captura, originales y protección de la cuenta vinculada.
