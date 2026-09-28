# ADR-0011: VPS separado para PostgreSQL y trabajador

**Estado:** Accepted; operativo desde 2026-09-24. **Fecha:** 2026-09-24.

## Contexto

El mini PC ejecuta PostgreSQL, trabajador y portal. El usuario quiere que PostgreSQL y el trabajador residan en un servicio distinto de su VPS web actual. El presupuesto inicial ronda 6 € al mes. El portal usa plantillas Django y accede tanto a PostgreSQL como a los originales; separarlo como frontend estático exigiría una nueva API y otro despliegue. El VPS web existente ya ejecuta Plesk y tiene poca RAM libre. El usuario delegó la ubicación final del proceso del portal.

## Decisión

Preparar un VPS separado con PostgreSQL, trabajador y portal en Docker Compose. Mantener PostgreSQL sin puerto público, el portal vinculado solo a loopback y los originales en el mismo volumen persistente del VPS. Plesk, en el VPS web, termina HTTPS para `db.universodestiny.com/admin/` y reenvía esa ruta por un túnel SSH persistente y restringido al portal. La raíz del subdominio queda para la futura web pública. El mini PC seguirá siendo el entorno operativo hasta verificar una copia actual, la restauración, la capacidad, la ejecución del trabajador y el acceso público del portal. Detener el trabajador antiguo antes de activar el nuevo para evitar sondeos duplicados.

El VPS contratado para la prueba es Contabo Cloud VPS 4: 4 vCPU, 8 GB RAM y 100 GB SSD, contrato inicial de un mes. El precio comprobado en el configurador español fue 6,66 € con IVA para ese mes, sin complementos. Esta elección prueba capacidad y rendimiento; no garantiza suficiente espacio para un histórico indefinido. Se conserva la reserva de 25 GiB y se pausarán capturas nuevas si falta espacio.

## Consecuencias

El VPS nuevo es operativo tras el [cambio verificado](../operations/2026-09-24-vps-cutover.md). Su disco único no constituye una copia externa: la recuperación ante pérdida del VPS exige conservar un respaldo fuera de él. Tras las [pruebas finales](../performance/2026-09-24-vps-13-locale-benchmark.md), se retiraron datos y recursos del mini PC; volcado, originales y secretos del instante del cambio se conservaron en el portátil. Falta una copia externa periódica para capturas posteriores. El VPS web no ejecuta Django ni se conecta a PostgreSQL; solo sirve HTTPS y el proxy. El túnel tiene un usuario y clave dedicados que permiten abrir exclusivamente el puerto loopback del portal. Si cae el túnel, Plesk debe mostrar un error sin exponer PostgreSQL. El portal confía en `X-Forwarded-Proto` y `X-Real-IP` solo con configuración explícita y cuando Plesk sobrescribe ambos valores. Se mantienen las sesiones, CSRF, auditoría y limitación de intentos.

Este ADR sustituye la ubicación objetivo del [ADR-0003](0003-storage-constraints.md). Mantiene la independencia de idiomas, los originales, el histórico y la publicación atómica.

## Estado posterior

El [cambio de VPS](../operations/2026-09-24-vps-cutover.md) terminó el 24 de septiembre. Desde el 25 de septiembre hay [copias externas diarias y verificación en el VPS web](../operations/2026-09-25-live-capture-rollout.md); se ensayó la primera restauración en una base desechable. La [web pública SvelteKit](../operations/2026-09-26-public-site-release.md) ocupa ahora la raíz del subdominio. El texto de la decisión anterior conserva las condiciones y pasos originales.
