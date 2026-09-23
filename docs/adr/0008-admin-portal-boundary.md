# ADR-0008: Portal administrativo separado del trabajador

**Status:** Accepted; límite portal/trabajador implementado para el hito 1. API administrativa JSON independiente aún no implementada.
**Date:** 2026-09-23.

**Context:** El Manifest Manager solo ofrece CLI. Una persona necesita consultar estado e histórico, buscar definiciones, cambiar horarios, iniciar sondeos y configurar avisos. El mismo portal incorporará después actividades en vivo. La futura web para jugadores será pública, y el lugar donde residirán portal y trabajador aún no está elegido.

**Decision:** Un servicio reúne interfaz y API administrativas. Un trabajador separado ejecuta las tareas del Manifest. El capturador de actividades previsto tendrá ejecución independiente para que una importación larga del Manifest no retrase sus consultas. PostgreSQL conserva estado y solicitudes de trabajo; no se introduce una cola externa en el hito 1. El portal no expone PostgreSQL ni ejecuta comandos Docker desde el navegador. Las operaciones de la futura web pública tendrán permisos y contrato separados. La primera cuenta será una sola cuenta administradora. La programación se guarda de forma persistente y la consulta actual por CLI sigue siendo válida durante la transición.

**Alternatives considered:** Unir interfaz e importador en un proceso reduce piezas, pero acopla solicitudes breves a operaciones largas y expone más responsabilidad en el servicio web. Separar interfaz y API en dos servicios añade despliegue y contrato sin beneficio claro para una sola persona y el alcance actual. Una herramienta de administración externa acelera algunas pantallas, pero añade dependencia y no cubre por sí sola la programación, el historial y las reglas de publicación del gestor.

**Consequences:** Las tablas del portal usan migraciones versionadas; el rol HTTP tiene permisos limitados, autenticación, auditoría y pruebas de integración. Django 5.2 y plantillas renderizadas implementan las pantallas sin API JSON separada en esta fase. Portal y trabajador pueden ejecutarse en el mismo mini PC y moverse después; compartir equipo mantiene el riesgo de avería física. El segundo factor queda aplazado por decisión del usuario y deberá revisarse antes de exponer el portal en Internet. El alojamiento definitivo sigue abierto.

**Coste:** El límite histórico de 0 € ya no rige como requisito fijo para nuevas propuestas. Este ADR no cambia el despliegue actual del mini PC descrito en [ADR-0003](0003-storage-constraints.md). Antes de elegir alojamiento se presentará coste recurrente y política de cargos variables.

**Evidence / references:** [Diseño y criterios de los dos hitos](../superpowers/specs/2026-09-23-admin-portal-and-activities-design.md), [arquitectura actual](../architecture.md), [ADR-0005](0005-atomic-publication.md), [ADR-0007](0007-persisted-import-progress.md).
