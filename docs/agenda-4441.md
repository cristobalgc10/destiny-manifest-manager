# 4.4.4.1 · Evidencia de la agenda de Destiny 2

Corte del 21 de diciembre de 2026 antes del reinicio diario. Auditoría de solo lectura.
El [script](../scripts/audit_agenda.py) compara hipótesis con la cuenta observada.
No cambia la frescura de las fuentes, no publica previsiones y no consulta a Bungie.
Se mantienen [ADR-0013](adr/0013-live-history-linked-account.md) y
[ADR-0014](adr/0014-public-home-read-contract.md).

## Comprobación prospectiva del martes 22 de diciembre de 2026

**Resultado.** Las hipótesis se cumplieron. Detalle y límites en
[ejemplos](agenda/ejemplos.md#resultado-del-22-de-diciembre).

Hipótesis fijadas antes de consultar el ciclo objetivo. Comparar conjuntos sin imponer
orden editorial. Una variante maestro cuenta como la misma actividad.

| Bloque | Hipótesis para las 17:00 UTC (18:00 en Madrid) |
| --- | --- |
| Incursiones | Caída del Rey (1374392663) y Jardín de la Salvación (1042180643) |
| Mazmorras | Profecía (1077850348) y Huésped vespertino (300092127) |
| Crisol semanal | Control de impulso (2679233434) |
| Estandarte | Desaparecen Control de Estandarte y la segunda modalidad |
| Pruebas | Sin aparición de 2723561970 |
| Xûr | Sin aparición de 2190858386 en las tres listas |

Registrar aparte el modo diario, los destacados del Portal y la misión excepcional,
incluida una selección vacía. No hay predicción de sus identidades.

1. Antes del corte, conservar esta tabla y comprobar la última captura publicada.
2. Esperar al trabajador habitual de las 17:01 UTC. A las 17:05 UTC comprobar las
   observaciones de perfil y vendedores de las tres clases. Si hay reintentos, repetir
   a las 17:15 UTC o cuando terminen. No forzar capturas.
3. Ejecutar desde la raíz en un entorno autorizado del gestor con acceso al archivo.
   La imagen debe incluir `admin_portal/operations/agenda.py`, de donde salen las reglas.
   El intérprete Django recibe el script por entrada estándar. No hace falta
   instalarlo en el servidor. En un contenedor existente se puede conectar la entrada
   a `docker exec -i` con `PYTHONDONTWRITEBYTECODE=1` y
   `PGOPTIONS=-cdefault_transaction_read_only=on`.

```sh
python manage.py shell --no-imports < scripts/audit_agenda.py
```

En PowerShell local, con Django y el archivo configurados:

```powershell
$OutputEncoding = New-Object System.Text.UTF8Encoding($false)
Get-Content -Raw -Encoding utf8 scripts/audit_agenda.py | python manage.py shell --no-imports
```

4. Interpretar la última línea y revisar también los avisos previos.

| Salida | Acción |
| --- | --- |
| PENDING | No hay observaciones utilizables del día. Revisar intentos, OAuth y recepción. |
| REVIEW | Revisar campos discrepantes, cobertura, definiciones y posibles respuestas antiguas. No ajustar el anclaje automáticamente. |
| HYPOTHESES MATCH | Las seis hipótesis coinciden en la muestra y pasan los controles básicos. Contrastar vigencia y señales diarias en el juego. |

El script solo acepta publicaciones del día D en [D 17:00 UTC, D+1 17:00 UTC).
Una publicación puntual puede contener una respuesta antigua. Verificar la transición
respecto al lunes y la evidencia del juego antes de habilitar una previsión. Anotar
fecha UTC, campos observados, discrepancias y decisión por bloque. Si hay contradicción,
mantener la regla afectada fuera de uso hasta revisión. El martes sigue pendiente.

## Evidencia reproducida

87 jornadas entre el 24 de septiembre y el 20 de diciembre, ambas incluidas.
Falta el 25 de octubre. La primera y última semanas son parciales. Se leyeron los
originales dentro del gestor, con los Manifest 2 y 3 asociados. Solo se conserva
una [muestra de hashes públicos por día](../tests/fixtures/agenda_2026.csv).
Las columnas de parejas contienen hashes canónicos ordenados. El cero en la misión
indica que no había selección y el cero en Xûr indica que faltaba su hash.
La muestra permite comprobar las hipótesis sin PostgreSQL ni credenciales.

```sh
python -m unittest discover -s tests -p test_agenda_audit.py -v
```

| Señal | Resultado y límite |
| --- | --- |
| Incursiones | Dos familias por jornada. Excluir El desierto perpetuo normal y épico, ambos permanentes. Ciclo de nueve, avance de dos desde el 22 de septiembre. |
| Mazmorras | Dos familias tras excluir Equilibrio. Diez parejas desde el 29 de septiembre. Huésped y Doctrina aparecen con desafíos incluso con canLead y canJoin falsos. No se conoce la causa del bloqueo. |
| 6v6 | Nueve semanas ordinarias, una vuelta. El avance se detiene durante Estandarte. |
| Estandarte | 24 días con 2870733370 y modo 88. Erupción (2570433546) 11, Fortaleza (2684393063) 6, Tributo (2454074184) 7. |
| Pruebas | 36 días, sin solapamiento con Estandarte. La fecha solo es una hipótesis de auditoría. |
| Portal | Las tres clases coinciden en 87 jornadas. La selección depende de isFocusedActivity. Pendiente contrastar universalidad. |
| Misión excepcional | Las once misiones están disponibles cada día. Solo una está destacada en 67 días y ninguna en 20. Sin desafíos en esas once. No se verificó un rotatorio semanal independiente. |
| Sectores | Ninguna actividad directa de tipo 103143560. Los 30 pares de interactuable e índice de cada Manifest apuntan a actividades resueltas de otros tipos. Mantener sin datos. |
| Xûr | 50 jornadas con presencia en tres clases, 13 visitas. Las tres clases coinciden en las armaduras excepcionales y su orden. |

El [índice de Bungie](https://bungie-net.github.io/multi/index.html) y
[DestinyActivity](https://bungie-net.github.io/multi/schema_Destiny-DestinyActivity.html)
describen el carrusel. Los desafíos como señal de rotación y la periodicidad son
inferencias de la muestra. No extrapolar a otras cuentas o temporadas.

### Modo diario del Crisol

Hay una alternativa diaria en los 51 días sin Pruebas. Comprobar
`matchmaking.maxPlayers` antes de usar el rótulo 3c3. El modo directo 5 es compartido.

| Hash | Modalidad | Días | Máximo de jugadores |
| --- | --- | ---: | ---: |
| 4288724222 | Metal pesado, Supremacía | 10 | 6 |
| 2459426953 | Eliminación | 7 | 6 |
| 2773684844 | Arena, Colisión | 7 | 8 |
| 2585014358 | Supervivencia | 6 | 6 |
| 3078484283 | Duelo | 6 | 6 |
| 3918309429 | Dominio | 6 | 8 |
| 1548376125 | Enfrentamiento 3c3 | 3 | 6 |
| 2792232159 | Mezcla de Hardware 3c3 | 3 | 6 |
| 3814447687 | Cuenta atrás | 3 | 6 |

### Inventario de Xûr

Las 261 listas de vendedores contenían al menos 228 entradas. El script usa ese mínimo
como alarma de truncamiento específica de esta muestra. No prueba ausencia universal.
Si aparece Xûr, se exige enabled verdadero y se contrasta el orden de categorías
e índices con las ventas. Una lista incompleta queda en revisión.

Para la simulación se toman armaduras de tipo 2 y nivel 6. Se agrupan las visitas por
viernes y se excluyen las piezas presentes en todas las visitas conocidas hasta
entonces. La primera queda sin selección por falta de historial. En las doce siguientes
se obtienen tres piezas. Entre las que no han aparecido antes se conserva el orden
del inventario. Después se prioriza la aparición anterior más antigua. Una pieza por
clase. El 18 de diciembre resultaron 3400283633, 3692827145 y 1747063685.
No se encontró ninguna armadura presente en las 13 visitas. Un cambio de inventario
dentro de la visita requiere revisión antes de usar esta simulación.

### Armas excepcionales

Contraste adicional en el Manifest vigente. Se cruzó `DestinyCollectibleDefinition.sourceString`
en español con `itemHash` de `DestinyInventoryItemDefinition` de tipo 3 y nivel 6.
Estas fuentes explícitas identifican asociaciones. No garantizan una caída ni que
baste con completar esa actividad.

| Actividad | Arma | Hash |
| --- | --- | --- |
| Juramento del discípulo | Obligación Colectiva | 3505113722 |
| Cripta de la Piedra Profunda | Ojos del Mañana | 2399110176 |
| El filo de la salvación | Eufonía | 3284383335 |
| Último deseo | Mil Voces | 2069224589 |
| El fin de Crota | Abismo Necrótico | 1034055198 |
| El desierto perpetuo | Ovación Cerrada | 1202007252 |
| Caída del Rey | Toque de Maldad | 1802135586 |
| Cámara de Cristal | Mitoclasta Vex | 4289226715 |
| Raíz de las pesadillas | Finalidad Condicional | 3371017761 |
| Dualidad | Sombra del Corazón | 3664831848 |
| Ruina de la guerrera | Linaje Enterrado | 3886719505 |
| Espira de la vigía | Jerarquía de Necesidades | 4174431791 |
| Espectros de las Profundidades | Navegante | 1441805468 |

Quedan sin asociación directa verificada Jardín, Trono, Foso, Profecía, Garras,
Huésped y Doctrina. Revisar aventuras y coleccionables específicos antes de asociar
armas. No interpretar un hueco como inexistencia.

## Decisión pendiente para 4.4.4.2

Priorizar observaciones válidas. Someter incursiones, mazmorras y 6v6 al contraste
del martes. Mantener Estandarte en observación hasta el siguiente ciclo, y Pruebas,
Portal, misión diaria, vendedores y ventas sin predicción automática. No hay cambios
de modelo, permisos, frecuencia, API ni administración en esta fase.
