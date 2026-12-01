# Auditoría de plantillas y registros para los 30 pares de IDs alternativos

Fecha: 2026-12-01  
Rama: fix/puente-masivo-ps3-pc  
Modo: solo lectura sobre los binarios fuente; el importador no se modifica.

## 1. Resultado verificado

El validador corregido analiza el bloque 0 de unnamed_1160 desde su offset absoluto 0x40. Cada registro mide 216 bytes y el PID ocupa los primeros cuatro bytes del registro. Los bloques 1 y 2 contienen, respectivamente, las plantillas (281 × 32 IDs) y sus dorsales (281 × 32 bytes).

| Comprobación | Resultado |
|---|---:|
| Pares del manifiesto | 30 |
| IDs PS3 primarios presentes en unnamed_1160 | 30/30 |
| IDs alternativos presentes en unnamed_1160 | 30/30 |
| IDs alternativos presentes también en EDIT01 PS3 | 30/30 |
| IDs PS3 primarios presentes en EDIT01 PC | 0/30 |
| Coincidencia de 26 atributos entre los pares en unnamed_1160 | 30/30 |
| Coincidencia de 26 atributos entre los pares en EDIT01 PS3 | 30/30 |
| Coincidencia PC→PS3 del puente, 26 atributos | 30/30 |
| IDs de plantilla no reservados sin registro en unnamed_1160 | 0 |
| IDs reservados Create Player referenciados por plantillas | 160 |
| Pares sin colisiones internas en el manifiesto | Sí |

Los 160 IDs reservados de Create Player no son referencias rotas: se excluyen del conteo de referencias huérfanas.

### Registros 1160 frente a EDIT01 PS3

- En 15/30 pares, tanto el registro primario como el alternativo son idénticos byte por byte entre unnamed_1160 y EDIT01 PS3.
- En los otros 15/30, ambos registros tienen diferencias.
- En los 15 pares con diferencias, el conjunto exacto de offsets modificados es idéntico para el registro primario y el alternativo.
- En 20/30 pares, los 26 atributos de cada registro se mantienen iguales entre unnamed_1160 y EDIT01 PS3.
- En 10/30 pares, hay cambios en atributos entre esas dos fuentes; los cambios se reflejan en ambos registros del par, conservando la igualdad de sus 26 atributos entre sí.

Esto es compatible con que algunas actualizaciones hayan modificado ambas copias en paralelo. No demuestra por sí solo la identidad civil/deportiva del jugador ni autoriza a propagar cambios automáticamente.

## 2. Referencias de plantilla por registro

Los índices de equipo son los índices 0-based de la tabla de plantillas; los nombres se resolvieron contra Teams.csv. La posición se muestra 1-based para facilitar la lectura. Los dorsales proceden del bloque 2 de unnamed_1160.

| Jugador PS3 primario | PID PS3 | Slot PS3 | Nombre alternativo | PID alternativo | Slot alternativo PS3 | Slot PC | Plantilla del PID primario | Plantilla del PID alternativo | Bloques 1163 | Fake_Players PC |
|---|---:|---:|---|---:|---:|---:|---|---|---|---|
| YÉPES | 1601 | 212 | Yepel | 67137 | 5066 | 4775 | A.C. CHIEVO VERONA #3 (33) | — | — | Sí |
| GUDJOHNSEN | 1910 | 280 | Gudbonsen | 67446 | 5111 | 4817 | FC BARCELONA #21 (7) | — | — | Sí |
| FOWLER | 1918 | 285 | Filler | 67454 | 5112 | 4818 | — | MASTERLEAGUE HIDE4 #17 (17) | B12 | Sí |
| LUCCIN | 2057 | 330 | Luetin | 67593 | 5126 | 4832 | SANT BLANCO/VERDE #18 (15) | — | — | Sí |
| KALOU | 2107 | 346 | Kadeu | 67643 | 5131 | 4837 | SC HEERENVEEN #20 (21) | — | — | Sí |
| FERRARI | 2132 | 352 | Femarri | 67668 | 5134 | 4840 | GENOA CFC #3 (13) | — | — | Sí |
| MANICHE | 4507 | 814 | Mainie | 70043 | 5303 | 5005 | MAD ROJO/BLANCO #7 (18) | — | — | Sí |
| AKALÉ | 5574 | 1070 | Arame | 71110 | 5336 | 5037 | RHU AZUL/BLANCO #20 (7) | — | — | Sí |
| D. MILITO | 6772 | 1352 | Delmilano | 72308 | 5378 | 5079 | GENOA CFC #11 (22) | — | — | Sí |
| VITTEK | 6793 | 1358 | Valzzak | 72329 | 5379 | 5080 | LOSC LILLE MÉTROPOLE #22 (14) | SLOVAKIA #11 (11) | B06 | Sí |
| MUSTAPHA | 8126 | 1691 | Murtoke | 73662 | 5412 | 5113 | MIDDLEBROOK #21 (17) | — | — | Sí |
| RICHARD DUFFY | 9161 | 1895 | Rinard Taffy | 74697 | 5428 | 5128 | POMPY #26 (24) | WALES #16 (19) | B06 | Sí |
| DUDU | 9278 | 1934 | Doregen | 74814 | 5430 | 5130 | OLYMPIACOS #7 (20) | — | — | Sí |
| ZAYATTE | 32582 | 2344 | Zaloom | 98118 | 5615 | 5316 | YORKSHIRE ORANGE #3 (24) | MOROCCO #13 (6) | — | Sí |
| SHOREY | 34613 | 2708 | Shotrage | 100149 | 5722 | 5422 | WEST MIDLANDS VILLAGE #17 (21) | — | — | Sí |
| IBRAHIMA SONKO | 34615 | 2710 | Sorin | 100151 | 5723 | 5423 | THE POTTERIES #15 (33) | SENEGAL #14 (2) | B06 | Sí |
| MANUCHO | 35462 | 3030 | Maridio | 100998 | 5740 | 5439 | YORKSHIRE ORANGE #21 (28) | MALI #11 (23) | — | Sí |
| K. CISSE | 37744 | 3692 | Kamolosilah | 103280 | 5812 | 5510 | — | MOROCCO #18 (19) | B12 | Sí |
| A. SIDIBE | 37746 | 3693 | Armositon | 103282 | 5814 | 5512 | A.J. AUXERRE #27 (20) | HONDURAS #5 (9) | — | Sí |
| M. MORENO | 37899 | 3751 | Mavela Mogelo | 103435 | 5901 | 5599 | SHAKHTAR DONETSK #23 (99) | BAHRAIN #18 (18) | — | Sí |
| M. EDU | 37920 | 3756 | Ezlo | 103456 | 5918 | 5616 | RANGERS FOOTBALL CLUB #17 (2) | UNITED STATES #17 (14) | B06 | Sí |
| REVANT | 67164 | 5068 | Rivaldo | 1628 | 217 | 214 | MASTERLEAGUE HIDE5 #19 (19) | — | B03 | No |
| PIDENA | 67189 | 5074 | Pizarro | 1653 | 223 | 220 | MASTERLEAGUE HIDE4 #20 (20) | — | B03 | No |
| ANDRAZELO | 68610 | 5255 | Andrade | 3074 | 504 | 488 | — | JUVENTUS F.C. #25 (14) | B12 | No |
| ENERZONE | 68766 | 5266 | Ewerthon | 3230 | 536 | 518 | MASTERLEAGUE HIDE5 #5 (5) | — | B03 | No |
| ORONDOR | 69148 | 5270 | Odonkor | 3612 | 583 | 563 | — | SEV VERDE/BLANCO #19 (25) | B12 | No |
| RICHA ROSSA | 70031 | 5302 | Ricardo Rocha | 4495 | 806 | 782 | — | NORTH EAST LONDON #24 (33) | B12 | No |
| GHAURI | 70653 | 5328 | Ghaly | 5117 | 964 | 936 | — | — | B12 | No |
| RARA SORAN | 100436 | 5728 | Rafael Sóbis | 34900 | 2801 | 2701 | MASTERLEAGUE HIDE5 #9 (9) | — | B03 | No |
| PARANCHI | 102804 | 5789 | Paloschi | 37268 | 3487 | 3354 | MASTERLEAGUE HIDE4 #25 (25) | — | B03 | No |

Formato de plantilla: EQUIPO #posición (dorsal). “Slot PS3 alternativo” es la posición del registro con el PID PC dentro de EDIT01 PS3; “Slot PC” es la posición del registro PC. Los slots de registros son 0-based.

## 3. Distribución de pertenencias

| Situación | Pares |
|---|---:|
| Ambos registros tienen referencia de plantilla | 8 |
| Solo el PID PS3 primario tiene referencia | 16 |
| Solo el PID alternativo tiene referencia | 5 |
| Ninguno tiene referencia | 1 |
| **Total** | **30** |

En total, 24/30 IDs primarios y 13/30 IDs alternativos aparecen en al menos una plantilla. Hay casos en los que ambas copias están asignadas a plantillas diferentes, por ejemplo VITTEK/VALZZAK (Lille y Eslovaquia), RICHARD DUFFY/RINARD TAFFY (Pompy y Gales), e IBRAHIMA SONKO/SORIN (The Potteries y Senegal).

No todos los destinos alternativos son clubes: aparecen selecciones nacionales, equipos ficticios y equipos Master League. Por eso, una equivalencia por PID no debe sustituir ni fusionar referencias de plantilla sin una regla explícita.

## 4. Interpretación y límites

Lo demostrado por los archivos es:

1. Los 30 pares tienen una relación de IDs de exactamente ±65.536.
2. Los 30 pares coinciden en los 26 atributos en EDIT01 PS3 y en unnamed_1160.
3. Los 30 IDs primarios y los 30 alternativos existen como registros distintos en la base PS3.
4. Las 30 copias alternativas también existen en EDIT01 PS3.
5. Hay 30 pares de registros y 30 IDs únicos en cada lado; no hay colisiones internas en el manifiesto.
6. Las plantillas contienen referencias a ambos IDs en 29 pares; 160 referencias adicionales corresponden a los IDs reservados de Crear Jugador.

Esto respalda una relación estructural de pares de registros con atributos iguales, pero no demuestra que todas las copias deban tratarse como un único futbolista en todos los modos. La distribución en plantillas debe conservarse y estudiarse antes de cualquier propagación de cambios.

**Decisión técnica:** no integrar estos 30 pares todavía en el importador. La siguiente implementación deberá usar claves separadas por edición y slots explícitos, y deberá definir qué hacer cuando un par tiene dos registros PS3 asignados a plantillas distintas.

## 5. Reproducibilidad

- Workflow exitoso: https://github.com/Yankeeweb/J-League2009-to-Ps3/actions/runs/46654660363
- Artefacto: alternate-player-id-crosswalk-validation.
- JSON generado: alias_crosswalk_validation.json.
- SHA-256 EDIT01 PS3: d35cadfffed16b475b127ca15742b916f76a431d16286c589674aa84dfefd760
- SHA-256 EDIT01 PC: 9c7d40cf454ab3439abc832e9ef43850d69b035bfc9cdb1793eb21f268e33c9e
- SHA-256 unnamed_1160: 7c0d92850d0808cbc7daadc9a1c0edbad612bc6c863a20a1bfe8da66a3419bb6

El validador es de solo lectura respecto de los binarios fuente. Solo genera el JSON de auditoría como artefacto de Actions.


## 6. Cruce con las plantillas actuales de EDIT01 PC y EDIT01 PS3

Se amplió el validador para leer también las plantillas del EDIT01 actual de ambas plataformas.

Offsets usados:
- PS3: plantillas 0x15F380, dorsales 0x168000, UInt32 Big Endian.
- PC: plantillas 0x15F480, dorsales 0x168100, UInt32 Little Endian.

El inicio PC se deriva del final de la tabla de 6.660 registros de 216 bytes: 0x120 + 6660 × 216 = 0x15F480. La tabla de dorsales sigue inmediatamente después de las 281 × 32 referencias. La lectura es estructuralmente consistente: cero IDs de plantilla no reservados sin registro tanto en PC como en PS3.

| Comprobación en EDIT01 actual | Resultado |
|---|---:|
| IDs PC alternativos con una referencia de plantilla PC | 30/30 |
| IDs PS3 primarios con una referencia de plantilla PS3 | 30/30 |
| IDs PS3 alternativos con referencia de plantilla PS3 | 9/30 |
| IDs PC/PS3 de plantilla no reservados sin registro | 0 |
| Pares en que la referencia PC y la referencia PS3 alternativa coinciden exactamente en equipo, posición y dorsal | 9/9 |

| Par de registros | Plantilla PC del PID alternativo | Plantilla PS3 del PID primario | Plantilla PS3 del PID alternativo |
|---|---|---|---|
| YÉPES / Yepel | MASTERLEAGUE HIDE5 #32 (32) | A.C. CHIEVO VERONA #14 (33) | — |
| GUDJOHNSEN / Gudbonsen | MASTERLEAGUE HIDE5 #8 (8) | FC BARCELONA #21 (7) | — |
| FOWLER / Filler | MASTERLEAGUE HIDE4 #16 (16) | LANCASHIRE #22 (23) | — |
| LUCCIN / Luetin | MASTERLEAGUE HIDE5 #9 (9) | SANT BLANCO/VERDE #6 (15) | — |
| KALOU / Kadeu | MASTERLEAGUE HIDE4 #13 (13) | SC HEERENVEEN #20 (21) | — |
| FERRARI / Femarri | MASTERLEAGUE HIDE4 #25 (25) | GENOA CFC #3 (13) | — |
| MANICHE / Mainie | MASTERLEAGUE HIDE5 #10 (10) | MAD ROJO/BLANCO #19 (18) | — |
| AKALÉ / Arame | MASTERLEAGUE HIDE4 #14 (14) | RHU AZUL/BLANCO #20 (7) | — |
| D. MILITO / Delmilano | MASTERLEAGUE HIDE5 #19 (19) | GENOA CFC #11 (22) | — |
| VITTEK / Valzzak | SLOVAKIA #11 (11) | LOSC LILLE MÉTROPOLE #23 (14) | SLOVAKIA #11 (11) |
| MUSTAPHA / Murtoke | MASTERLEAGUE HIDE4 #20 (20) | MIDDLEBROOK #20 (17) | — |
| RICHARD DUFFY / Rinard Taffy | WALES #16 (19) | POMPY #24 (24) | WALES #16 (19) |
| DUDU / Doregen | MASTERLEAGUE HIDE4 #31 (31) | OLYMPIACOS #18 (20) | — |
| ZAYATTE / Zaloom | MOROCCO #13 (6) | YORKSHIRE ORANGE #27 (24) | MOROCCO #13 (6) |
| SHOREY / Shotrage | MASTERLEAGUE HIDE4 #18 (18) | WEST MIDLANDS VILLAGE #5 (21) | — |
| IBRAHIMA SONKO / Sorin | SENEGAL #14 (2) | THE POTTERIES #25 (33) | SENEGAL #14 (2) |
| MANUCHO / Maridio | MALI #11 (23) | MANCHESTER UNITED #29 (26) | MALI #11 (23) |
| K. CISSE / Kamolosilah | MOROCCO #18 (19) | ATALANTA B.C. #26 (9) | MOROCCO #18 (19) |
| A. SIDIBE / Armositon | HONDURAS #5 (9) | A.J. AUXERRE #28 (20) | HONDURAS #5 (9) |
| M. MORENO / Mavela Mogelo | BAHRAIN #18 (18) | SHAKHTAR DONETSK #21 (99) | BAHRAIN #18 (18) |
| M. EDU / Ezlo | UNITED STATES #17 (14) | RANGERS FOOTBALL CLUB #17 (2) | UNITED STATES #17 (14) |
| REVANT / Rivaldo | A.E.K. ATHENS F.C. #9 (10) | MASTERLEAGUE HIDE5 #19 (19) | — |
| PIDENA / Pizarro | LONDON FC #27 (14) | MASTERLEAGUE HIDE4 #20 (20) | — |
| ANDRAZELO / Andrade | JUVENTUS F.C. #15 (14) | MASTERLEAGUE HIDE4 #26 (26) | — |
| ENERZONE / Ewerthon | MLG BLANCO/AZUL #11 (15) | MASTERLEAGUE HIDE5 #5 (5) | — |
| ORONDOR / Odonkor | SEV VERDE/BLANCO #20 (23) | MASTERLEAGUE HIDE5 #4 (4) | — |
| RICHA ROSSA / Ricardo Rocha | NORTH EAST LONDON #24 (33) | MASTERLEAGUE HIDE4 #18 (18) | — |
| GHAURI / Ghaly | NORTH EAST LONDON #22 (14) | MASTERLEAGUE HIDE4 #13 (13) | — |
| RARA SORAN / Rafael Sóbis | SEV VERDE/BLANCO #10 (25) | MASTERLEAGUE HIDE5 #9 (9) | — |
| PARANCHI / Paloschi | A.C. MILAN #21 (43) | MASTERLEAGUE HIDE4 #25 (25) | — |

Posiciones mostradas 1-based. El número entre paréntesis es el dorsal. Los nombres de equipo se resuelven mediante Teams.csv; la asignación de índices del PC se mantiene como correspondencia de trabajo y no se debe utilizar para copiar plantillas entre plataformas sin una validación independiente.

### Hallazgo de estructura

Los 9 pares en los que el ID alternativo está asignado en ambas plataformas son exactamente:
- VITTEK / VALZZAK
- RICHARD DUFFY / RINARD TAFFY
- ZAYATTE / ZALOOM
- IBRAHIMA SONKO / SORIN
- MANUCHO / MARIDIO
- K. CISSE / KAMOLOSILAH
- A. SIDIBE / ARMOSITON
- M. MORENO / MAVELA MOGELO
- M. EDU / EZLO

En esos nueve, el registro alternativo PS3 conserva la misma referencia de equipo, posición y dorsal que el registro PC. A la vez, el registro primario PS3 tiene su propia referencia de plantilla, normalmente en el club. Es evidencia de dos entradas activas del mismo conjunto estadístico en contextos de plantilla distintos.

En los otros 21 pares, el PC tiene una referencia para el PID alternativo y el PS3 tiene una referencia para el PID primario; el PID alternativo PS3 existe como registro, pero no está referenciado por una plantilla del EDIT01 actual.

**Consecuencia para el puente:** no basta con elegir el mismo PID ni con copiar una plantilla. El destino de los atributos debe resolverse por un manifiesto explícito:
- destino primario: el PID/slot PS3 del jugador correspondiente;
- destino espejo opcional: solo cuando el registro alternativo PS3 está activo en una plantilla y coincide exactamente con la referencia PC;
- nunca copiar automáticamente la plantilla PC a PS3.

La decisión de propagar estadísticas a ambos registros en los nueve casos todavía requiere una prueba controlada y una decisión de diseño. Por ahora el importador permanece sin cambios.
