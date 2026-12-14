# ADR-0019: portal administrativo público con segundo factor TOTP

**Estado:** Accepted; implementado. **Fecha:** 2026-12-14. Sustituye la parte de acceso de [ADR-0010](0010-admin-alerts-and-access.md) que limitaba el portal a una ruta de red de confianza.

## Contexto

El portal se administraba solo por loopback o túnel. Publicarlo por HTTPS facilita la operación diaria, pero una contraseña sola no basta para un panel que encola importaciones, gestiona la cuenta Bungie vinculada y guarda el token de Telegram.

## Decisión

Todo `/admin/` exige contraseña y un código TOTP de seis dígitos (RFC 6238). Solo quedan exentos el login, el paso del código, el cierre de sesión y el logotipo. Un usuario sin dispositivo inscrito no puede entrar.

- El secreto se cifra con una clave Fernet propia, `PORTAL_TOTP_ENCRYPTION_KEY`, sin recurrir a otras claves. El rol PostgreSQL del portal solo puede leer el dispositivo y actualizar el último paso usado, de modo que cada código sirve una sola vez.
- La inscripción solo se hace por consola (`enroll_totp`), nunca desde la web. Reinscribir sustituye el secreto y cierra las sesiones verificadas del usuario.
- Cinco códigos erróneos en 15 minutos bloquean el paso del código. Cada bloqueo consecutivo dobla la espera, hasta 24 h, y solo un código válido reinicia la escalada. `clear_otp_lock` lo desbloquea por consola.
- Se auditan `auth.otp.success`, `auth.otp.failed`, `auth.otp.enrolled` y `auth.otp.locked`. El bloqueo avisa por Telegram si los avisos de fallo están activos.
- HSTS del portal por defecto a un año.

## Consecuencias

Perder el autenticador exige acceso a la consola del servidor para reinscribir. Las pruebas de aceptación (`test_totp.py`) fijan este contrato. Las claves WebAuthn y los códigos de recuperación quedan fuera de alcance.
