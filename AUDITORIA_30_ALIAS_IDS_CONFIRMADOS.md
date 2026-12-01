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