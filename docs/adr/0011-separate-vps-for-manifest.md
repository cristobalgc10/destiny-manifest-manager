# ADR-0011: VPS separado para PostgreSQL y trabajador

**Estado:** Accepted como destino; despliegue operativo aún pendiente. **Fecha:** 2026-09-24.

## Contexto

El mini PC ejecuta PostgreSQL, trabajador y portal. El usuario quiere que PostgreSQL y el trabajador residan en un servicio distinto de su VPS web actual. El presupuesto inicial ronda 6 € al mes. El portal se alojará en el VPS web existente; la conectividad privada y el despliegue público aún deben definirse y probarse.

## Decisión

Preparar un VPS separado con PostgreSQL y el trabajador en Docker Compose. Mantener la base sin puerto público y los originales en el mismo volumen persistente del VPS. El mini PC seguirá siendo el entorno operativo hasta verificar una copia actual, la restauración, la capacidad, la ejecución del trabajador y el acceso del portal. Detener el trabajador antiguo antes de activar el nuevo para evitar sondeos duplicados.

El VPS contratado para la prueba es Contabo Cloud VPS 4: 4 vCPU, 8 GB RAM y 100 GB SSD, contrato inicial de un mes. El precio comprobado en el configurador español fue 6,66 € con IVA para ese mes, sin complementos. Esta elección prueba capacidad y rendimiento; no garantiza suficiente espacio para un histórico indefinido. Se conserva la reserva de 25 GiB y se pausarán capturas nuevas si falta espacio.

## Consecuencias

El nuevo VPS es un destino de prueba hasta completar el cambio operativo. Su disco único no constituye una copia externa: la recuperación ante pérdida del VPS exige conservar un respaldo fuera de él. El portal en el VPS web necesitará un enlace privado al PostgreSQL remoto, permisos limitados y HTTPS antes del acceso público. La decisión sobre ese enlace y el modo de desplegar el portal queda abierta hasta inspeccionar el VPS web.

Este ADR sustituye la ubicación objetivo del [ADR-0003](0003-storage-constraints.md), sin afirmar que el mini PC ya haya dejado de operar. Mantiene la independencia de idiomas, los originales, el histórico y la publicación atómica.
