# 22 — Auditoría independiente de `unnamed_1163.bin` (WE 2009 PS3)

Leyenda: **[HECHO]** comprobado con los archivos · **[DEDUCIDO]** · **[HIPÓTESIS]** · **[INCÓGNITA]**.
Archivos: `unnamed_1163.bin` de PS3 (5.120 B, SHA-256 `24018dd5…1637`), `unnamed_1160.bin` de PS3 (SHA `7c0d9285…`), `unnamed_1163.bin` y `unnamed_1160.bin` de PC (del paquete anterior). No se modificó nada. No usé el repositorio de GitHub (inaccesible); trabajé solo con los archivos subidos.

## 1. Contenedor WESYS [HECHO]
- Cabecera de 16 B: `00 01 01 'WESYS'`, tamaño comprimido `0x000013E6` (5.094) y descomprimido `0x000021E0` (8.672), ambos **big-endian**; en PC son little-endian.
- Flujo zlib en `0x10`, de 5.094 B; el archivo tiene 10 bytes de relleno a cero al final (16 + 5.094 + 10 = 5.120). Se descomprime exactamente a 8.672 B.
- Directorio: `u32 N = 13`, `u32 tabla = 8`, 13 entradas `(offset, longitud, marca 0xFFFFFFF0)` en big-endian; tabla hasta `0xA4`.
- Todos los límites son válidos; cada bloque empieza en múltiplo de `0x10`; las longitudes son múltiplos de 4; los huecos entre bloques (0 a 12 B) son ceros; el último bloque termina en `0x21D4` y quedan 12 B de relleno.
- Tus 13 offsets y longitudes coinciden con el archivo.

## 2. Bloques [HECHO salvo indicación]
Todos son **listas de IDs de jugador `u32` big-endian terminadas en un cero**. Ninguno tiene campos adicionales. Cruzados con `unnamed_1160` de PS3 (6.309 jugadores, plantillas de 281 equipos en su bloque 1, 128 B por equipo):

| Bloque | IDs | Contenido comprobado | Evidencia |
|---|---|---|---|
| 0 | 28 | Plantilla `MASTERLEAGUE DEFAULT` | 28 de 28 en el roster del equipo 220 |
| 1 | 10 | Jugadores sin equipo | ninguno está en una plantilla |
| 2 | 161 | **Todos los clásicos** (7 × 23) | conjunto idéntico a la unión de los equipos 60–66 |
| 3 | 160 | Equipos ML ocultos `HIDE1–5` (5 × 32) | todos en rosters 221–225 |
| 4 | 140 | Sin equipo, ficticios `50000–51484`, **ordenados** | 139 pasos ascendentes, 0 descendentes |
| 5 | 73 | Copias de nombre falso (ID ≥ 65.536) de selecciones | **conjunto idéntico** a las copias nacionales cuyo original está en un club |
| 6 | 73 | Los originales de B5 (ID − 65.536) en clubes | `B5[i] − 65536 = B6[i]` en las 73 posiciones |
| 7 | 73 | Sin equipo, ficticios | sin plantilla; subconjunto de B4 |
| 8 | 415 | `TEAM A` a `TEAM R` | conjunto idéntico a esos rosters |
| 9 | 35 | Japoneses Special (23 en selección, 12 en Japan) | 35 de 35 Special |
| 10 | 293 | Equipos auxiliares y selecciones ocultas (todos ≥ 65.536) | 221 + 72 por plantilla |
| 11 | 32 | Equipos auxiliares | 32 de 32 en rosters de equipos 258–271 |
| 12 | 592 | **Jugadores sin equipo** | 592 de 592 sin plantilla; únicos; en la base de datos |

### Bloque 12 [HECHO]
- 593 palabras: 592 IDs distintos de cero (**todos únicos**, todos presentes en `unnamed_1160`) más un cero final que actúa como terminador.
- **No está ordenado**: 300 pasos ascendentes y 291 descendentes. El orden sigue en un 83 % (490 de 591 pasos) el orden de equipo de la versión original, con los 59 jugadores que antes no tenían equipo repartidos entre los demás [DEDUCIDO: lista generada al recalcular las plantillas].
- Composición: 567 IDs < 65.536 y 25 ≥ 65.536; 26 son Special; **ninguno aparece en otro bloque**.
- Tus dos referencias: Hildebrand (5980) en el offset de bloque `0x2D0` (posición 180) y Ortega (1739) en `0x508` (posición 322). Ambos verificados.
- [HECHO] **No contiene un campo que indique "bloqueado"**: es una simple tabla de IDs.

## 3. Resultado central [HECHO]
**Los bloques de `unnamed_1163` son listas derivadas de las plantillas y de la base de jugadores, no estados de desbloqueo.**
- **PS3:** jugadores de la base sin plantilla = 742. La unión de los bloques 1, 4, 7 y 12 contiene exactamente esos 742 (0 de diferencia). El único jugador sin plantilla que queda fuera es el ID 0 (`DUMMY`).
- **PC (v1.2):** jugadores sin plantilla = 446; unión de los bloques 1, 4, 7 y 12 = 446 (0 de diferencia).
- B2, B5/B6 y B8 coinciden exactamente con conjuntos calculables desde las plantillas (clásicos, copias nacionales con original en club, TEAM A–R).
- [HECHO] **El `unnamed_1163` de PC del paquete pertenece a los datos v1.2**: cuadra con `unnamed_1160` de PC (5.950 jugadores) y no con `unnamed_3` (v1.0): contra la v1.0 sobran 296 IDs en el bloque 12.
- [HECHO] Los 13 bloques de PC y de PS3 tienen las mismas longitudes salvo el 12 (PC 1.188 B con 296 IDs; PS3 2.372 B con 592 IDs). Entre los demás, el bloque 3 difiere en 10 IDs y los bloques 5 y 6 en 3 (cambios de plantillas entre versiones).
- Con 8 copias nacionales (Cotterill, Teymourian, Dong, Stalteri, Altidore, Bradley, Eddie Johnson y **Hulegrase**) el original no tiene club (está en B12). Por eso **Hulegrase no aparece en B5**: la regla de B5/B6 exige que el original tenga club.

## 4. Editor de PC (`ButtonUnlockSelBlock_Click`) [HECHO en el IL]
- Lee el bloque seleccionado en `ComboBoxBlock63` y pone el campo `Lenght` de **esa fila** de la tabla en memoria (`tableFile63`) a 0. No escribe en disco.
- `BtnSaveUn1163_Click` reconstruye después el contenedor: copia entradas de 12 B con `Buffer.BlockCopy`, escribe `.bin.unz`, lo comprime con zlib y copia el resultado al destino.
- [INCÓGNITA] Cómo reubica los offsets de los bloques siguientes y qué ocurre con los datos del bloque vaciado (no desensamblé la reconstrucción completa).
- El formato PC y PS3 es el mismo salvo endianness de la cabecera WESYS y del directorio.

## 5. Hipótesis sobre disponibilidad (de menor a mayor evidencia)
1. **[Más respaldada]** El juego usa B12 (más B1, B4, B7) como **reserva de jugadores sin equipo que se pueden fichar y convocar**. Un jugador que queda sin equipo durante la partida pero **no figura en la lista** no sería seleccionable. Encaja con Ortega: en la lista de PC (v1.2) no estaba; en la de PS3 sí. Y con Kruger y Messenger, que son copias de selecciones (B5), no libres.
2. **[Respaldada]** B5/B6 mantienen la correspondencia entre copia nacional y original de club; Hulegrase se queda fuera porque su original no tiene club.
3. **[Posible]** `Unlock selected block` (Lenght = 0) vacía una de esas listas; el efecto exacto en el juego no está probado.
4. **[Sin evidencia]** Que B12 o cualquier bloque contenga estado de desbloqueo por guardado. No hay ningún campo de estado; ese registro está en `OPTION01` (máscara de logros y tabla de registros).

## 6. Estados independientes (investigación 6)
Con los datos se distinguen al menos: (a) existencia del registro (base de datos), (b) pertenencia a una plantilla (roster), (c) pertenencia a una lista derivada de `1163`. No hay evidencia de estados separados de "convocatoria" o "visibilidad en NO BELONGING" en estos archivos; **[INCÓGNITA]** dónde se decide eso.

## 7. Pruebas necesarias
1. Repetir la prueba de Ortega con una copia de `unnamed_1163` de PC a la que se añada el ID 1739 a B12 (en laboratorio) y ver si se puede fichar.
2. Comprobar con un jugador de `B12` que no estaba en PC (por ejemplo `FOWLER`, `BOWYER`) si en PS3 es fichable en Master League.
3. Vaciar B12 (Lenght = 0) en una copia y observar el efecto.
4. Leer la rutina de reconstrucción de `BtnSaveUn1163_Click` completa.
5. Comparar `DATA_Ortega.BIN` con el original (no analizado aquí).

Detalle por ID: `23_IDS_UNNAMED_1163_PS3.csv` (2.085 filas).
