# Auditoría de 30 correspondencias alternativas de jugadores

**Rama:** `fix/puente-masivo-ps3-pc`  
**Archivo de datos:** `auditoria_alias_ids_30_confirmados.csv`  
**Modo:** auditoría; no modifica EDIT01 ni altera la lógica del importador.

## Resultado

Se han corroborado 30 correspondencias alternativas entre jugadores PS3 y PC que no se podían emparejar por ID literal.

Las 30 parejas cumplen:

- Diferencia de ID exactamente igual a `+65536` o `-65536`.
- Coincidencia exacta de los 26 atributos después de convertir PS3 → PC mediante ROR1.
- 30 IDs PS3 distintos y 30 IDs PC distintos dentro del conjunto; sin colisiones internas.
- Los nombres alternativos están respaldados por bases históricas de PES 2009/2010 y listas de nombres reales. En varios perfiles de PES Master, el campo `Real ID` coincide exactamente con el PID PS3.

Distribución de nombres PC:
- 21/30 aparecen en `Fake_Players.txt`.
- 9/30 no aparecen en ese catálogo.
- La ausencia en `Fake_Players.txt` no invalida el vínculo: varios son aliases de jugadores del PES-Shop o jugadores ocultos.

## Tabla de correspondencias

El CSV adjunto conserva los IDs, nombres, diferencia numérica, pertenencia a `Fake_Players.txt`, bloque de `unnamed_1163`, resultado 26/26 y nombre real.

## Hallazgos de `unnamed_1163`

Entre los 30 pares:
- B03: 5 (REVANT, PIDENA, ENERZONE, RARA SORAN, PARANCHI).
- B06: 4 (VITTEK, RICHARD DUFFY, IBRAHIMA SONKO, M. EDU).
- B12: 6 (FOWLER, K. CISSE, ANDRAZELO, ORONDOR, RICHA ROSSA, GHAURI).
- Los otros 15 no aparecen en esos tres bloques.

En el conjunto completo de 303 IDs exclusivos:
- B03 contiene 13 registros; los 13 tienen referencia de plantilla en `unnamed_1160`.
- B06 contiene 4 registros; los 4 tienen referencia de plantilla.
- B12 contiene 59 registros; los 59 no tienen referencia de plantilla en `unnamed_1160`.
- De esos 59 registros B12, 52 conservan los 26 bytes de estadísticas idénticos a `unnamed_1160`; 50 conservan idénticos los 216 bytes completos y 9 tienen alguna diferencia en el registro.

El bloque 12 actual tiene 2.372 bytes: 593 palabras de 4 bytes, incluyendo el terminador cero; por tanto, 592 IDs no nulos. Documentación anterior confirma que es una selección amplia de jugadores, pero no establece su función exacta. Que estos 59 IDs PS3-only no tengan referencia de plantilla no demuestra que todo B12 sea una lista de agentes libres ni permite etiquetarlo como tal.

## Precaución sobre nombres

La pareja MUSTAPHA (PS3 8126) ↔ MURTOKE (PC 73662) tiene vínculo de ID confirmado: el perfil de PES Master para Murtoke indica `Real ID = 8126`. Sin embargo, las listas comunitarias consultadas discrepan sobre el nombre completo asociado a Murtoke (Kiki Musampa frente a Riga Mustapha). El manifiesto conserva el vínculo de IDs y deja esa etiqueta nominal sin resolver.

## Fuentes externas principales

- PES Master — Pidena / Claudio Pizarro: https://www.pesmaster.com/pidena/pes-2009/player/67189/
- PES Master — Andrazelo / Real ID 3074: https://www.pesmaster.com/andrazelo/pes-2010/player/68610/
- PES Master — Orondor / Real ID 3612: https://www.pesmaster.com/orondor/pes-2010/player/69148/
- PES Master — Enerzone / Real ID 3230: https://www.pesmaster.com/enerzone/pes-2009/player/68766/
- PES Master — Paranchi / Alberto Paloschi: https://www.pesmaster.com/paranchi/pes-2009/player/102804/
- PES Master — Mavela Mogelo / Marcelo Martins Moreno: https://www.pesmaster.com/mavela-mogelo/pes-2009/player/103435/
- PES Master — Murtoke / Real ID 8126: https://www.pesmaster.com/murtoke/pes-2009/player/73662/
- PES Master — Delmilano / Diego Milito: https://www.pesmaster.com/delmilano/pes-2009/player/72308/
- PES Master — Gudbonsen / Eidur Gudjohnsen: https://www.pesmaster.com/gudbonsen/pes-2009/player/67446/
- PES Master — Yepel / Mario Yepes: https://www.pesmaster.com/yepel/pes-2009/player/67137/
- PES Patchs — lista de nombres reales PES 2009: https://pespatchs.com/2009/04/all-unlicenced-national-classic-unlockable-players-real-names.html
- Evo-Web — nombres de jugadores ocultos de PES 2009: https://evoweb.uk/threads/ps3-pes-2009-hidden-players.50036/page-2
- Neoseeker — listas de jugadores ocultos PES 2009: https://forums.neoseeker.com/39807/t1254631-all-classic-teams-players-thread/2.htm
- PES Patchs — nombres de selecciones nacionales: https://pespatchs.com/2009/10/pes2010-real-player-names-by-wecn.html

## Qué NO se ha hecho

- No se ha modificado el importador.
- No se han convertido estas equivalencias en una regla automática.
- No se ha editado ningún EDIT01 original.
- No se ha modificado `main` ni se ha hecho merge.

El CSV es un manifiesto de auditoría independiente. Antes de integrarlo al puente, falta ejecutar una comprobación global de colisiones contra todos los emparejamientos exactos y ambiguos, y luego añadir pruebas específicas de ida y vuelta para estas 30 equivalencias.
## Revisión global de colisiones y plantillas (2026-12-01)

Se ejecutó el validador global sobre los binarios actuales de PS3 y PC, incluyendo unnamed_1160.bin y unnamed_1163.bin.

**Resultado de integridad del manifiesto:**
- 30 filas; 30 PIDs PS3 únicos y 30 PIDs PC únicos.
- 30/30 pares conservan coincidencia 26/26 de atributos.
- 21/30 PIDs PC aparecen en Fake_Players.txt.
- No hay colisiones internas dentro de los 30 PIDs de origen ni dentro de los 30 PIDs de destino.
- Los 30 PIDs PC también existen como PIDs exactos en EDIT01 PS3. En los 30 registros PS3 de esos IDs, el nombre coincide con el nombre alternativo PC y los 26 atributos también coinciden.
- Los 30 IDs de colisión aparecen en la base de jugadores de unnamed_1160.

Esto demuestra que el candidato PC no es un ID ausente de la base PS3: existe otra copia PS3 con ese mismo PID y nombre alternativo. La correspondencia propuesta relaciona esa copia alternativa con otro registro PS3 de nombre real; por tanto, no debe tratarse como un simple jugador faltante ni como una equivalencia 1:1 ya lista para activar.

**Referencias de plantillas de unnamed_1160:**
- Registro PS3 de nombre real (ps3_pid): 24/30 tienen al menos una referencia de plantilla.
- Registro PS3 que comparte el PID PC (pc_pid): 13/30 tienen al menos una referencia.
- 8 pares tienen referencias de plantilla en ambos registros.
- 16 pares solo tienen referencias en el registro PS3 de nombre real.
- 5 pares solo tienen referencias en el registro PS3 con el PID PC.
- 1 par no tiene referencias en ninguno de los dos registros.

La coexistencia de dos copias del mismo jugador en plantillas distintas implica que el puente futuro podría necesitar propagar un mismo cambio a más de un registro PS3. No se debe implementar esa propagación hasta comprobar el contexto de roster de cada par y definir explícitamente el comportamiento uno-a-muchos.

**Estado del importador:**
- El manifiesto actual versión 1 exige que el PID PS3 y el PID PC sean numéricamente iguales.
- resolve_player_correspondence() empareja por PID literal.
- La importación recorre slot_map y escribe sobre el slot PS3 indicado.
- Por ello, la versión actual del puente no admite estas correspondencias alternativas de forma segura. Se necesitaría un esquema de manifiesto nuevo con ps3_pid, pc_pid, ps3_slot y pc_slot independientes, además de pruebas para las copias múltiples.
- No se ha cambiado el importador ni se han activado alias.

**Ejecución reproducible:**
- Workflow exitoso: https://github.com/Yankeeweb/J-League2009-to-Ps3/actions/runs/46646718981
- Artefacto: alternate-player-id-crosswalk-validation (incluye alias_crosswalk_validation.json).
- El validador registra las colisiones entre espacios de IDs como diagnósticos, no como fallos, porque las parejas usan PIDs distintos por edición. La salida no autoriza por sí sola la integración.


## Auditoría detallada de plantillas y registros (2026-12-01)

Se publicó un informe complementario con las 30 correspondencias, los slots primarios y alternativos de EDIT01 PC/PS3, las referencias de plantillas de unnamed_1160, los dorsales y las listas de unnamed_1163:

- [AUDITORIA_ROSTER_30_ALIAS_IDS.md](AUDITORIA_ROSTER_30_ALIAS_IDS.md)

La validación reproducible final está en https://github.com/Yankeeweb/J-League2009-to-Ps3/actions/runs/46654660363 y el artefacto alternate-player-id-crosswalk-validation.

La lectura correcta de unnamed_1160 es: bloque 0 comienza en el offset absoluto 0x40; cada registro de 216 bytes comienza con el PID Big Endian. El auditor ahora valida 6.308 IDs no nulos, 30/30 IDs primarios y 30/30 alternativos presentes, 30/30 pares con los 26 atributos iguales en unnamed_1160 y en EDIT01 PS3, y cero referencias de plantilla no reservadas sin registro. Los 160 IDs reservados de Crear Jugador aparecen en plantillas y se contabilizan aparte.

Además, en 15 pares ambos registros son idénticos byte por byte entre unnamed_1160 y EDIT01 PS3; en los otros 15, ambos registros tienen exactamente los mismos offsets modificados. En 20 pares los atributos se mantienen iguales entre fuentes y en 10 hay cambios de atributos aplicados simétricamente a las dos copias.

Esta auditoría no autoriza aún la integración automática: hay que preservar las dos referencias de plantilla cuando ambas copias están asignadas y definir la propagación de cambios antes de modificar el importador.


## Segunda capa: plantillas de los EDIT01 actuales

El informe complementario ahora incluye también las plantillas actuales de PC y PS3, no solamente las de unnamed_1160. Resultado: los 30 IDs PC tienen una referencia de plantilla en PC; los 30 IDs PS3 primarios tienen una referencia en PS3; solo 9 de los 30 registros PS3 alternativos tienen referencia en PS3. En esos nueve casos, la referencia alternativa PS3 coincide exactamente con la referencia PC en equipo, posición y dorsal.

Esto separa dos escenarios de correspondencia: 21 casos en los que la plantilla PS3 usa el registro primario y no la copia alternativa; y 9 casos en los que la copia alternativa PS3 también está activa en la misma plantilla que el PC. La tabla completa está en [AUDITORIA_ROSTER_30_ALIAS_IDS.md](AUDITORIA_ROSTER_30_ALIAS_IDS.md).

Validación automatizada de plantillas: https://github.com/Yankeeweb/J-League2009-to-Ps3/actions/runs/46655607750. Los offsets PC se derivan del inicio de jugadores 0x120 y el final de la tabla de 6.660 registros; los offsets PS3 ya estaban identificados. En ambas bases, cero referencias de plantilla no reservadas quedan sin registro.

No se copian plantillas entre plataformas ni se activa propagación espejo. El importador sigue intacto.


Diseño de la siguiente versión del crosswalk (sin implementación): [DISENO_MANIFIESTO_V2_ALIAS.md](DISENO_MANIFIESTO_V2_ALIAS.md). Define IDs y slots separados por edición, destino primario y candidato espejo opcional para los nueve casos con referencia de plantilla coincidente.


Se preparó además la tabla candidata [alias_crosswalk_v2_candidate.csv](alias_crosswalk_v2_candidate.csv), validada por CI: 30/30 filas, 9 destinos espejo activos con coincidencia exacta de plantilla, cero escrituras habilitadas y cero fallos. Ver [workflow de validación v2](https://github.com/Yankeeweb/J-League2009-to-Ps3/actions/runs/46657361320). El diseño está en [DISENO_MANIFIESTO_V2_ALIAS.md](DISENO_MANIFIESTO_V2_ALIAS.md).