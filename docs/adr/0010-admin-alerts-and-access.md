# ADR-0010: Acceso y avisos del portal privado

**Estado:** Accepted. **Fecha:** 2026-09-24.

## Contexto

El portal tiene una sola cuenta administradora prevista. Debe guardar el token de Telegram y avisar de fallos sin afectar la publicación del Manifest. El acceso por Internet se contempla para más adelante.

## Decisión

Se usa autenticación y sesión de Django, formularios con CSRF y limitación de cinco fallos de inicio de sesión por cuenta e IP en quince minutos, persistida en PostgreSQL. No se confía en `X-Forwarded-For` sin configurar un proxy de confianza. La primera exposición es local. El segundo factor se difiere según la decisión del usuario; antes de exponer el portal en Internet se revisarán HTTPS, proxy, cabeceras, sesiones y este riesgo.

El token Telegram se cifra con Fernet usando una clave de entorno separada de PostgreSQL. La clave debe conservarse junto al procedimiento de recuperación. El portal no vuelve a mostrar el token y el registro de auditoría omite su valor. Los avisos tienen clave de evento para suprimir duplicados ya enviados; los fallidos se reintentan hasta tres veces. Telegram se invoca después de cerrar la tarea del trabajador, y cualquier fallo de aviso es independiente del puntero publicado.

## Consecuencias

Si se pierde la clave de cifrado, el token guardado no se puede recuperar y habrá que configurarlo de nuevo. La entrega a Telegram puede repetirse si el proceso cae después de que Telegram acepte el mensaje pero antes de registrar el éxito. Sin monitorización externa no habrá aviso cuando caiga el equipo completo.
