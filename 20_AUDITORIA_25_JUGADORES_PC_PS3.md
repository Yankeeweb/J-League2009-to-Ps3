# 20 — Auditoría de registros: 25 jugadores de referencia, PC frente a PS3

Leyenda: **[CONFIRMADO]** comprobado en los archivos · **[DEDUCIDO]** · **[PENDIENTE]**. Solo lectura.

## 0. Archivos usados y una advertencia
- PC: `Edit 1.2.0.0/PES2009_EDIT01.bin` (SHA-256 `900f4f17…adca`), CRC válido. Las versiones 1.1, 1.3 y 1.4 se usan solo para localizar a Messi.
- PS3: EDIT01 **descifrado** (SHA-256 `d35cadff…`), CRC válido.
- [CONFIRMADO] El `DATA.BIN` de `Proyecto_2.zip` (`PS3/SAVEDATA/BLJM60098EEDIT01/DATA.BIN`, SHA-256 `f738cd55…`) es el archivo **cifrado**: entropía 8,00 y no se reconoce como contenedor. No es el que se analiza aquí (no confundir con el descifrado).
- [CONFIRMADO] Los archivos del experimento de Messi (SHA-256 `afdae15c…` y `1d4a25ae…`) **no están en el paquete**. Lo que sigue sobre Messi se apoya en los datos del enunciado y en las versiones disponibles.

## 1. ¿Los 25 jugadores tienen registros equivalentes en PC y PS3? Sí [CONFIRMADO]
Para cada uno de los 25 IDs:
- Están en la **misma ranura (0 a 24)** de la tabla de jugadores en ambos archivos.
- Offsets: PC `0x120 + 216 × ranura` (de `0x120` a `0x1560`); PS3 `0x20 + 216 × ranura` (de `0x20` a `0x1460`). Con la cabecera restada, los offsets de carga útil son idénticos.
- ID (u32) correcto en el inicio del registro: little-endian en PC y big-endian en PS3.
- Nombre japonés idéntico byte a byte; nombre inglés y de camiseta iguales ignorando mayúsculas (25 de 25).
- Modo, cara y pelo decodificados con la regla de cada plataforma coinciden con tu tabla: **25 de 25** en PC y en PS3.
- Entre 128 y 160 de los 216 bytes son iguales; el resto es la zona numérica, empaquetada de otra forma.

## 2. Estructura del registro [CONFIRMADO salvo indicación]
| Offset | Tamaño | Contenido | Evidencia |
|---|---|---|---|
| `+0x00` | 4 | ID del jugador (LE en PC, BE en PS3) | Los 25 |
| `+0x04` a `+0x31` | 46 | Nombre japonés (UTF-8) | Los 25; el editor no lo escribe |
| `+0x32` a `+0x5F` | 46 | Nombre inglés (UTF-8) | Editor: offsets 50 a 95 |
| `+0x60` a `+0x6F` | 16 | Nombre de camiseta | Editor: offsets 96 a 111 |
| `+0x70` en adelante (hasta `+0xD7`) | 104 | Zona numérica empaquetada | Ver 3 |
| (dentro de lo anterior) `+0x70` | 2 | `UInt16` del callname | Editor, PC |

- Tamaño constante: **216 bytes**; no hay registros de longitud variable. La tabla tiene 6.660 ranuras fijas (ver `19_…`).
- Los nombres están **dentro del registro**, no en una tabla externa.
- Las otras apariciones de un ID **no son registros**: por ejemplo, el ID 7511 aparece en `0x160AA4` y `0x163E20` (PC) y en `0x1609A4` y `0x163D20` (PS3), siempre en arreglos de u32 donde todos los vecinos son IDs de jugador válidos (10 de 10): son **plantillas de equipos** (listas de IDs). En PS3 están en los mismos offsets de carga útil y con el mismo contenido en big-endian. Los equipos referencian jugadores por ID, no por ranura.

## 3. Campos identificados, con nivel de confianza
| Campo | PC | PS3 | Confianza |
|---|---|---|---|
| ID | `+0`, u32 LE | `+0`, u32 BE | Alta (25 de 25) |
| Nombres JP / EN / camiseta | `+4`, `+0x32`, `+0x60` | iguales | Alta |
| Modo de cara (Special/Default) | byte `0x9F`, bits `0x10` y `0x40` | byte `0x9F`, bits `0x04` y `0x02` | Alta (5.645 de 5.647) |
| Índice de cara (11 bits) | `UInt16` LE en `0xA2` (copia en `0xA0`) | `valor >> 5` del `UInt16` BE en `0xA0` (copia en `0xA2`) | Alta (882 de 883) |
| Pelo | cara + 3.592 (Special); byte `0xA0` (Default) | igual regla | Alta |
| Altura | byte `+156` = altura − 148 | **sin mapear** | Alta en PC; pendiente en PS3 |
| Edad, peso, atributos, posiciones, pie, nacionalidad… | 102 campos numéricos, tabla en `18_…csv` | **sin mapear** | Alta en PC; pendiente en PS3 |

## 4. ¿Special implica un tratamiento distinto? Sí [CONFIRMADO]
Special significa que el registro enlaza una cara y un pelo de `cv06.img` mediante el índice de cara; Default usa una cara genérica (cara 1) y un pelo del editor. No hay una tabla aparte: el modo está en los bits de `0x9F` del propio registro.

## 5. Experimento de Messi
- Los offsets del enunciado (`0x52638`, altura `0x15`, byte 209 `0x20`) coinciden con Messi en las versiones de datos **1.3 y 1.4** (ranura 1.561). En la 1.2 está en la ranura 1.530 (`0x50C10`), en la 1.1 en la 1.484 (`0x4E540`). El archivo del enunciado tiene, pues, datos de 1.3 o 1.4 aunque el juego sea 1.2.0.0.
- [CONFIRMADO] `+0x9C` (156): `0x15` → `0x16`. Es el campo de **altura** (editor: valor − 148): 169 cm → 170 cm. Messi mide 169 cm en la base.
- [CONFIRMADO] `+0xD1` (209): `0x20` → `0xA0` pone el **bit 7**. Ningún getter del editor lee ese bit: el único campo que usa el byte 209 es `UniformSocks` (bit 5). Es un bit no documentado. Los setters que usa el guardado no lo modifican (simulado). [PENDIENTE] su origen y significado.
- [DEDUCIDO] Las zonas A y B **no son de jugadores**:
  - Zona A (`0x17EF43`, paso `0x240`): 258 registros de 576 bytes entre el final de las equipaciones (`0x17EEB0`) y la tabla de equipos (`0x1A3…`: 258 × 576 = 148.608 B cubre el hueco exacto). Es el byte `+0x1A3` de cada registro.
  - Zona B (`0x3915D1`, paso `0x14`): registros de 20 bytes de la tabla de cánticos (`0x3915D0`, 323 entradas); el editor sitúa el cántico en `+2`, así que `+1` es otro campo.
  - En ambas, el valor es **el mismo en todas las entradas con datos** y cambia entre archivos: zona B vale 90, 119, 150 y 160 en las versiones 1.1 a 1.4, y 106, 112 en dos guardados del usuario; zona A vale 6, 6, 5 y 7 en las versiones, y 7 y 12 en esos guardados. Parece un valor de archivo repetido por entrada, no un dato de equipo.
  - La cuenta cuadra: 233 (A) + 299 (B) + 2 (altura y bit 7) + 4 (CRC) = **538** diferencias.
- Consecuencia: al hacer experimentos de campos hay que **descartar** las zonas A y B.

## 6. Respuestas a las preguntas del informe
1. **¿Registros equivalentes?** Sí, los 25 (ranura, ID, nombres, cara y pelo).
2. **Estructura:** 216 bytes fijos, tabla de 6.660 ranuras desde la carga útil 0; ID, nombre JP, nombre EN, camiseta y zona numérica (sección 2).
3. **Tamaño:** 216 bytes.
4. **Campos con evidencia:** ID, nombres, modo, cara y pelo en las dos plataformas; en PC, además, los 102 campos numéricos y de texto del editor.
5. **Diferencias:** endianness del ID, empaquetado de la zona numérica (bits desde el bajo en PC, desde el alto en PS3), mayúsculas en los nombres; mismas posiciones de ranura y offsets de carga útil.
6. **¿PC como mapa de PS3?** Sí para localizar registros y campos de identidad y apariencia. No para la zona numérica hasta derivar su empaquetado en PS3.
7. **¿Trasladar atributos?** Posible en principio (la lógica es la misma), pero hoy no está demostrado.
8. **Pasos para un editor de PS3:** (a) experimentos Rosetta: aplicar en PS3 el mismo cambio de altura de Messi y comparar bits; repetirlo por campo; (b) derivar posición, ancho y orden de bits de cada campo numérico; (c) validar con los 5.950 registros; (d) codificadores con ida y vuelta; (e) escritura con máscaras de bits y CRC BE; (f) prueba en consola con respaldo (ver `17_…`).
