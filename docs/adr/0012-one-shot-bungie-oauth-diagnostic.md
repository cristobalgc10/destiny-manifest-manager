# ADR-0012: diagnóstico OAuth de Bungie sin tokens persistentes

**Estado:** Accepted. **Fecha:** 2026-09-25.

## Contexto

Las respuestas públicas de Bungie no cubren todo el Portal ni todos los vendedores. El propietario autoriza una prueba con sus tres personajes mediante la aplicación existente «Universo Destiny». Todavía no hay evidencia suficiente para diseñar una conexión permanente de cuentas.

## Decisión

El portal administrativo acepta un client secret renovado en una sesión HTTPS, lo cifra temporalmente y usa Authorization Code OAuth con `state` de un solo uso. Consulta una vez las membresías, un perfil y hasta tres respuestas de vendedores. Solo guarda un informe derivado sin identificadores personales, tokens ni respuestas crudas de la cuenta. La ruta de retorno es fija: `https://db.universodestiny.com/admin/bungie/callback/`. El informe permanece bajo acceso de superusuario.

La aplicación Bungie conserva solo permisos de lectura necesarios. El propietario regenera el secreto antes de la prueba porque el anterior apareció en la salida de una herramienta durante la inspección. El gestor del Manifest, sus originales y su puntero publicado no cambian.

## Consecuencias

El diagnóstico permite medir cobertura y diferencias entre Titan, Cazador y Hechicero sin mantener una autorización de larga duración. Una consulta por personaje no acredita que los mismos datos sean globales. La captura diaria autenticada, la renovación de tokens y la conexión de otros usuarios requieren otra decisión.
