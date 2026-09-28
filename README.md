# Universo Destiny: Manifest, capturas y web pública

Universo Destiny conserva el Manifest de Destiny 2 y observa actividades y vendedores tras cada reset. El gestor CLI importa las definiciones de todos los idiomas anunciados por Bungie. El portal Django administra capturas y cuenta vinculada, y expone una API pública de solo lectura. La web SvelteKit muestra datos vigentes, búsqueda, Calendario, fichas de objetos y vendedores e historial de ofertas observadas. Originales autenticados, tokens e identificadores de cuenta quedan fuera de la API pública.

**Entorno operativo:** PostgreSQL, gestor, capturador diario y portal Django corren en el VPS de datos `<data-vps>`. La [web pública](https://db.universodestiny.com/) corre en el VPS web `<web-vps>`; `/admin/` y `/api/public/` llegan al portal por un túnel SSH restringido. El mini PC quedó libre de recursos de este proyecto. Hay copias diarias de PostgreSQL y originales en el VPS web, con verificación. El respaldo del corte está en `data/backups/2026-09-24/` del portátil; la copia posterior del entorno con la clave de la cuenta vinculada está en `data/backups/2026-09-25/runtime.env`. Ambas rutas están fuera de Git y los secretos no viajan con el respaldo diario. Usa `docker --context docker-vps exec db-universo-destiny-manager-1 manifest-manager ...` para consultas. Ejecuta cambios Compose por SSH desde `/opt/destiny-manifest-manager` con `-p db-universo-destiny`; **no uses Compose local contra producción**. Consulta [arquitectura](docs/architecture.md), [despliegue del capturador](docs/operations/2026-09-25-live-capture-rollout.md), [release público](docs/operations/2026-09-26-public-site-release.md) y [cambio de VPS](docs/operations/2026-09-24-vps-cutover.md). Los pasos con `docker-minipc` documentan solo la instalación original.

## Requisitos de la instalación original

- Docker y Docker Compose en el mini PC.
- Una clave de la [aplicación de Bungie](https://www.bungie.net/en/Application).
- Espacio para descargar y descomprimir todos los idiomas, PostgreSQL y las capturas que se quieran conservar. El umbral mínimo provisional es 25 GiB libres, fijado tras la primera carga de 13 idiomas.

## Puesta en marcha original en mini PC

**Procedimiento histórico:** estos pasos no sirven para operar el VPS actual.

1. Copia `.env.example` a `.env` y rellena la contraseña, la clave de Bungie y `MANIFEST_DATA_DIR` con una ruta **absoluta del mini PC**. `.env` está excluido de Git.
2. Crea ese directorio en el mini PC y comprueba que tiene espacio suficiente. El contexto Docker remoto interpreta los bind mounts en el mini PC, aunque Compose se ejecute desde Windows.
3. Añade a `.env` `DJANGO_SECRET_KEY`, `TELEGRAM_ENCRYPTION_KEY` (clave Fernet), `PORTAL_DB_PASSWORD` (distinta de PostgreSQL), `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS` y `PORTAL_HTTPS`. La plantilla documenta los nombres; genera secretos aleatorios y conserva también la clave Fernet al hacer copias de recuperación.
4. Antes de actualizar una instalación existente, crea y comprueba un volcado `pg_dump -Fc` y copia los originales. Aplica el procedimiento de [despliegue del portal](docs/operations/admin-portal.md), que ensaya migraciones y backfill en un clon antes de iniciar el nuevo trabajador.
5. Consulta `docker --context docker-minipc compose logs -f manager` y `docker --context docker-minipc compose run --rm manager status`.

El trabajador del Manifest consulta la programación guardada en PostgreSQL; inicialmente comprueba Bungie cada hora en el minuto 17 UTC. Lee todas las entradas de `mobileWorldContentPaths` en cada sondeo: si cambia la versión, una ruta o el conjunto de idiomas, prepara una nueva captura completa. Cada original se guarda en `archives/<idioma>/`. Las ejecuciones manuales y programadas comparten un bloqueo en PostgreSQL. Un idioma incompleto o inválido detiene la publicación de todos; los fallos se registran en `import_run` y no alteran el catálogo publicado. El capturador independiente de actividades y vendedores se programa a las 17:01 UTC tras cada reset, con reintentos por fuente.

El portal se limita inicialmente a `127.0.0.1:8097` en el mini PC. Se accede desde otro equipo con un túnel SSH a ese puerto y `http://localhost:8097/admin/`. Una sola cuenta administradora se crea con `bootstrap_admin`; la contraseña inicial se escribe en un archivo privado, nunca en el log. El portal ofrece estado, programación, cola de acciones, capturas, búsqueda e historial, comparación por campos y avisos Telegram. No ejecuta importaciones dentro de peticiones HTTP.

## Comandos del entorno operativo

Usa `docker --context docker-vps exec db-universo-destiny-manager-1 manifest-manager <comando>` para consultas. Una importación manual o mantenimiento que necesite Compose se ejecuta en el VPS por SSH tras revisar su impacto:

| Comando | Resultado |
| --- | --- |
| `status` | Captura e idiomas vigentes, intentos recientes y uso de disco |
| `progress` | Fases persistidas del último intento, incluido el estado durante una importación |
| `progress <run_id>` | Fases de un intento concreto por idioma, duración, filas, bytes y error |
| `capacity` | Espacio libre, tamaño de originales y base de datos |
| `snapshots` | Capturas publicadas, idiomas y fechas de detección |
| `get fr DestinyInventoryItemDefinition 123 --capture 2` | JSON completo de un objeto en un idioma y una captura |
| `changes 2 --locale fr` | Altas, modificaciones, desapariciones y reapariciones |
| `diff 1 2 fr DestinyInventoryItemDefinition 123` | Diferencias por ruta de campo |
| `verify` | Comprueba SHA-256 de todos los originales registrados |
| `poll` | Fuerza una comprobación de Bungie |
| `inspect /data/archives/archivo.content` | Tablas, recuentos y columnas del SQLite |
| `import-local --version prueba --file es=/data/es.content --file en=/data/en.content --file fr=/data/fr.content` | Importa todos los archivos indicados |

`inspect` también funciona sin PostgreSQL con `python -m manifest_manager inspect <archivo>`.

`progress` devuelve el intento más reciente y sus fases en orden. Cada fase indica `locale` (nulo para publicación global), `status`, inicio, fin, duración, filas, bytes y error. Durante una fase larga aparece `running`; tras un reinicio, la recuperación la marca `interrupted`. Usa el UUID de `status.recent_runs` para consultar un intento anterior. Estos datos son diagnósticos; solo `import_run.status=published` y el puntero vigente confirman la publicación.

Las claves se guardan como texto. Para los `id` enteros negativos de SQLite se expone su equivalente `uint32`, como documenta [Bungie](https://github.com/Bungie-net/api/wiki/Obtaining-Destiny-Definitions-%22The-Manifest%22).

## SQL de consulta

La captura actual está en `catalog_pointer`. Para una captura concreta, una presencia es válida si `from_capture <= id` y `until_capture` es nulo o mayor que `id`. Ejemplo:

```sql
SELECT r.body, r.columns
FROM presence p JOIN revision r ON r.id = p.revision_id
WHERE p.locale = 'es' AND p.type = 'DestinyInventoryItemDefinition'
  AND p.key = '123' AND p.from_capture <= 2
  AND (p.until_capture IS NULL OR p.until_capture > 2);
```

Las filas de `change_event` contienen el tipo de cambio y las revisiones anterior y nueva. `capture_source` conserva las rutas, hashes, recuentos y esquemas de los originales.

## Capacidad y conservación

Después de cada importación, registra `capacity`, el tamaño de los originales y el tiempo de importación. Repite tras una actualización real para medir el crecimiento histórico. Ajusta `MIN_FREE_GB` para reservar espacio suficiente para todos los archivos descargados, su descompresión temporal y el crecimiento de PostgreSQL. La descompresión usa `/data/tmp` en el mismo volumen; si se agota el espacio durante la importación, la transacción no publica la captura. El gestor **pausa nuevas publicaciones** cuando no queda la reserva; nunca rota originales ni capturas aceptadas. En producción, `archives/<idioma>`, `tmp` y `postgres` bajo `MANIFEST_DATA_DIR` comparten el disco del VPS de datos. Las [copias diarias externas](docs/operations/2026-09-25-live-capture-rollout.md) cubren base y originales; la copia del portátil solo representa el estado del corte.

Medición del contexto `docker-minipc` (23 de septiembre de 2026): Docker dispone de 8 GiB de RAM. Tras ampliar el almacenamiento, `/srv/destiny-manifest` mostró aproximadamente 124,7 GB libres (211,2 GB de capacidad) antes de importar. No se puede fijar un plazo de conservación hasta completar dos versiones reales.

Primera importación real limitada a `es` y `en` (23 de septiembre de 2026, versión `244213.26.06.29.2000-1-bnet.65864`): 83 tablas y 193 555 registros por idioma; originales de 74 700 213 bytes; PostgreSQL de 1 375 221 427 bytes justo después de publicar y 875 583 155 bytes tras recuperar espacio temporal; aproximadamente 4 min 20 s entre detección y publicación. Esa medición **no** determina el consumo de todos los idiomas ni el crecimiento histórico.

Ampliación real a los 13 idiomas anunciados por Bungie el mismo día: `de`, `en`, `es`, `es-mx`, `fr`, `it`, `ja`, `ko`, `pl`, `pt-br`, `ru`, `zh-chs` y `zh-cht`. La captura 2 contiene 2 516 197 registros: 193 555 por idioma salvo `zh-chs` y `zh-cht`, con 193 546 cada uno. Los 15 originales registrados entre ambas capturas suman 499 921 495 bytes y superan la verificación SHA-256. PostgreSQL ocupaba 8 796 747 443 bytes y quedaban 112 423 321 600 bytes libres después de publicar. La carga completa tardó aproximadamente 2 h 45 min en este mini PC; las inserciones y comprobaciones de referencias en PostgreSQL dominaron el tiempo. La marca `published_at` de la captura 2 se corrigió al primer momento en que se observó publicada (09:03:25 UTC), por lo que es una cota superior cercana del commit, no su instante exacto. Las futuras publicaciones registran la hora al terminar el trabajo de la transacción.

La reserva se elevó a 25 GiB para dar margen a una importación completa y a sus archivos temporales. Falta medir el crecimiento y el tiempo de una **nueva versión real** de Bungie antes de fijar un plazo de conservación o dar por optimizado el rendimiento recurrente.

## Rendimiento de la versión optimizada

Si un original conserva el mismo SHA-256 y el idioma sigue presente, el gestor reutiliza sus recuentos y esquemas de la captura vigente **del mismo idioma**. Mantiene el original y `capture_source` independientes. Un ZIP con bytes distintos se inspecciona y carga aunque sus definiciones no cambien. Cada SQLite se abre una vez por idioma procesado; PostgreSQL compara por conjuntos, inserta solo revisiones nuevas y libera el espacio físico de `stage_row` con `TRUNCATE` transaccional. Las fases emiten duraciones y filas en stderr para localizar el siguiente cuello.

Se probaron uno y dos procesos de staging con cuatro ZIP reales, tres veces cada variante. Las medianas fueron 298,46 s y 283,60 s: un 4,98 % de mejora, por debajo del umbral del 15 % acordado. El código mantiene un proceso. Las medidas SQL y sus límites figuran en el [informe de rendimiento](docs/performance/2026-09-23-import-benchmark.md). Los tiempos de la primera importación documentan la imagen anterior a estas optimizaciones.

En una copia aislada de la captura real, una publicación de 13 idiomas con un ZIP reempaquetado tardó 124,24 s; con los 13 originales idénticos y rutas nuevas, 15,37 s. Ambas conservaron recuentos y esquemas y generaron cero cambios. La primera prueba de 13 ZIP modificados quedó interrumpida por un reinicio abrupto del mini PC y no aportó tiempo total. La recuperación borró staging sin mover el puntero. Consulta el informe antes de usar estos tiempos para planificar una actualización real.

Un ensayo posterior con los 13 ZIP modificados en sus metadatos, que forzó reprocesar 2.516.197 filas sin cambiar definiciones, tardó 16 min 34 s en un clon limitado a 1,5 CPU y 2 GiB por contenedor. Publicó sin cambios falsos y verificó los 13 SHA-256. Consulta [el informe completo](docs/performance/2026-09-23-full-13-locale-rehearsal.md) para fases, recursos y límites de la comparación.

En el VPS final, el mismo tipo de ensayo tardó **7 min 00 s** con esos límites y **6 min 42 s** sin límites explícitos. Consulta la [comparación y sus límites](docs/performance/2026-09-24-vps-13-locale-benchmark.md).

## Procedimiento histórico de migración desde el mini PC

El mini PC ya no conserva los datos de este proyecto. Para recuperación vigente usa el respaldo del portátil y el [procedimiento del cambio operativo](docs/operations/2026-09-24-vps-cutover.md). Los comandos siguientes documentan el procedimiento histórico y no deben ejecutarse contra el mini PC limpio.

Con el gestor detenido (`docker --context docker-minipc compose stop manager`), exporta PostgreSQL. Desde el directorio del proyecto en Windows, el volcado se crea dentro del contenedor remoto y se copia en modo binario:

```powershell
New-Item -ItemType Directory -Force backups | Out-Null
docker --context docker-minipc compose exec -T db pg_dump -U manifest -d manifest -Fc -f /tmp/manifest.dump
$dbContainer = docker --context docker-minipc compose ps -q db
docker --context docker-minipc cp "${dbContainer}:/tmp/manifest.dump" backups/manifest.dump
docker --context docker-minipc compose run --rm manager verify
```

Copia los originales al proyecto local antes de moverlo: `docker --context docker-minipc cp "${managerContainer}:/data/archives" archives`, donde `$managerContainer = docker --context docker-minipc compose ps -q manager`. Copia a otro equipo `compose.yaml`, `Dockerfile`, `pyproject.toml`, `manifest_manager/`, `.env`, `archives/` y `backups/manifest.dump`. Crea un `postgres` vacío bajo el nuevo `MANIFEST_DATA_DIR`; no copies el directorio de datos en bruto si vas a restaurar el volcado. Copia `archives/` al nuevo `MANIFEST_DATA_DIR` manteniendo `/data/archives` dentro del contenedor. En el equipo nuevo, inicia solo PostgreSQL e importa el volcado antes de arrancar el gestor:

```powershell
docker --context docker-minipc compose up -d db
$dbContainer = docker --context docker-minipc compose ps -q db
docker --context docker-minipc cp backups/manifest.dump "${dbContainer}:/tmp/manifest.dump"
docker --context docker-minipc compose exec -T db pg_restore -U manifest -d manifest --clean --if-exists --no-owner /tmp/manifest.dump
docker --context docker-minipc compose run --rm manager verify
docker --context docker-minipc compose up -d manager
```

El procedimiento se ensayó con datos sintéticos y con la primera captura real en un segundo proyecto Docker aislado. Tras restaurar el volcado real de 96 293 583 bytes, coincidieron una captura, 387 110 revisiones, 387 110 presencias, 387 110 eventos y dos registros de origen; `verify` confirmó ambos SHA-256 con los originales montados. El volcado temporal y el entorno de prueba se retiraron después. Los originales del mismo mini PC permiten recuperar errores de importación, pero no una pérdida física del equipo.

## Pruebas

`python -m unittest discover -s tests -v` ejecuta pruebas sin red. Las pruebas de PostgreSQL requieren una base dedicada y `TEST_DATABASE_URL`; **vacían las tablas del gestor** en esa base. No apuntes `TEST_DATABASE_URL` a producción.
