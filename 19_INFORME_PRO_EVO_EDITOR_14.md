# 19 — Informe: qué hace Pro Evo Editing Studio 2009 V1.4 al guardar un EDIT01

Leyenda: **[CONFIRMADO]** leído en el IL del programa o comprobado en archivos reales · **[PROBABLE]** deducido sin prueba directa · **[PENDIENTE]**.
Fuentes: `PRO EVO Editing Studio 2009.exe` y `PES2009Lib.dll` (IL desensamblado con herramientas propias; no es decompilación), `Readme.txt`, `History.txt`, archivos reales de PC y PS3, y búsqueda web. Solo lectura; el programa no se ejecutó.

## 1. Formatos que abre y modifica
- [CONFIRMADO] Abre **`PES2009_EDIT01.bin`** (filtro `*.bin`, carpeta inicial `Documentos\KONAMI\Pro Evolution Soccer 2009\save`) con `File.ReadAllBytes`. Si el archivo no es válido muestra "WRONG FILE… corrupted or open [PC] PES2009_EDIT01.bin" y "The file should have: N octets" (comprueba el tamaño).
- [CONFIRMADO] Puede abrir un **segundo Option File** (OF2) para importar datos, exportar e importar CSV (`PES2009_OF_export.csv`, y los CSV de FM→PES), y trabajar con `unnamed_*.bin` de `cv02`/`cv0f` (jugadores bloqueados `1163`, equipos `1166`, añadidos `1162`).
- [CONFIRMADO] **No hay ninguna referencia a `DATA.BIN` ni a `OPTION01`** en las cadenas del ejecutable. Solo trabaja con el archivo `EDIT01` de PC (y, en otros módulos, `PES2009_ML01.bin`, `PES2009_BL01.bin`).
- [CONFIRMADO] Es un editor **solo de PC**; no hay código para PS3.

## 2. Qué escribe al guardar (`Editeur.SaveToolStripMenuItem_Click`, `SaveAs…`)
[CONFIRMADO en el IL] El guardado **reconstruye en memoria** las siguientes tablas a partir de las tablas de datos del programa, copiando cada registro con `Buffer.BlockCopy`:

| Sección | Registros | Tamaño | Offset de archivo (PC) |
|---|---|---|---|
| Jugadores | 6.660 | 216 B | 288 (`0x120`) |
| Equipos | 6.659 | 156 B | 1.717.040 |
| Equipaciones | 258 | 328 B | 1.483.808 |
| Cánticos | 20 | 20 B | 3.741.136 |
| Ligas | 280 | 153 B | 1.771.658 |
| Estadios | 21 | 194 B | 1.767.584 |

Después llama a `FileSystem.WriteAllBytes(PathOF1Tmp, …)` y a `make_crc()`, y muestra "File Saved !".
- [CONFIRMADO] **`Guardar` sobrescribe el archivo abierto** (la ruta `PathOF1Tmp` se establece al abrir). No hay copia de seguridad en la rutina. `Guardar como…` escribe en la ruta elegida.
- [CONFIRMADO] **CRC:** `make_crc` calcula el CRC-32 estándar desde `0x100` con los bytes `0x108–0x10B` a cero y lo escribe en little-endian en `0x108`.

## 3. Cómo se identifican los jugadores
- [CONFIRMADO] Cada fila de la tabla de jugadores lleva su `PlayerID`, que el guardado escribe con `set_PlayedID`. La tabla tiene **6.660 ranuras fijas**.
- [CONFIRMADO en archivos reales] Reparto de las ranuras: PC 1.4 usa las ranuras 0–6.308 (6.309 jugadores, con el ID 0 de `DUMMY` en la 0), deja **191 ranuras vacías (ID 0)** hasta la 6.499 y reserva las **160 últimas (6.500–6.659)** para las plantillas de jugador libre (IDs `1048576–1048735`). El `EDIT01` de PS3 usa las ranuras 0–5.949 y tiene **550 ranuras vacías**.

## 4. Campos que modifica y transformaciones [CONFIRMADO]
El guardado llama a **112 setters distintos** de `Player09`: ID, nombre, nombre de camiseta, callname, 102 campos numéricos, 5 campos con valor de texto (pie dominante, lesión, estilo de saque, lado preferido, posición registrada) y modo de cara. La tabla completa (bits, bytes, rango, transformación, ida y vuelta) está en `18_TRANSFORMACIONES_GUARDADO_PC.csv`.

Transformaciones que aplica el editor, comprobadas ejecutando sus propios setters y getters:
- **Edad: se guarda como `edad − 15`.** Altura: `altura − 148`. `Shot1on1`: valor `+ 2`.
- Muchos campos de 1 en adelante se guardan **0-basados** (valor − 1): espaciado de letras, condición física, pie débil (precisión y frecuencia), estilos de regate, tiro libre y penalti, colores de muñequeras y brazaletes.
- Los atributos (ataque, defensa, etc.) se guardan **tal cual** en un byte (por ejemplo ataque en el offset 118).
- **Nombre:** UTF-8, **offsets 50 a 95** (46 B); camiseta: **96 a 111** (16 B); callname: `UInt16` en el offset 112. No cambia mayúsculas ni minúsculas: escribe el texto que tiene. **No escribe el nombre japonés (`+4`)**.
- Cara y pelo: usa las constantes **726** (cara) y **4318** (pelo) en el guardado; los campos `FaceSlot` y `HairSlot` son valores de 11 bits.
- [CONFIRMADO] **Orden de bytes:** solo little-endian de PC (`BitConverter`). No hay conversiones de endianness ni de otro tipo de plataforma.

## 5. Efectos secundarios y límites de los setters
- [CONFIRMADO] **Un guardado sin cambios no altera registros.** Simulé el guardado con los 102 setters numéricos sobre los 6.309 jugadores de la 1.4: **0 registros cambian**. Es coherente con los archivos reales (la 1.1 y un `EDIT01` guardado por el editor tienen idénticos los bytes 149, 200 y 201 de todos los jugadores).
- [CONFIRMADO] Algunos setters **sobrescriben bytes enteros**: `set_Reputation` escribe el byte 149 completo, aunque el getter solo lee sus 3 bits bajos; `Boot2` toca bytes del 200 al 201. **El guardado no los llama** (junto con `Boot1`, `Activation`, `SkinColor` y `SkinTexture`), pero otras partes del programa podrían hacerlo.
- [CONFIRMADO] Los setters de **`HasLinkedFace` y `HasLinkedHair` no son inversos exactos de sus getters** (ida y vuelta 8 de 16): dependen de los bytes `0x9F` y `0xD3` y del modo.
- [PENDIENTE] No he simulado los 5 campos de texto ni los nombres. Su transformación exacta (por ejemplo `'Right'` ↔ valor numérico) requiere ejecutar sus setters.

## 6. Limitaciones con PES 2009
- Solo PC; fija 6.660 jugadores y 6.659 equipos; la protección de tamaño de archivo impide abrir `EDIT01` de otra plataforma.
- No he encontrado código fuente. [CONFIRMADO] El paquete cita la biblioteca PESLib de Okz Editing Tools (con #ZipLib), `checksum.dll` de Mosu90 y la ayuda de zioborgo en "Add Players".
- Sin documentación técnica de formato en el propio paquete: `Readme.txt` y `History.txt` describen funciones, no estructuras.

## 7. Búsqueda web (documentación, foros, repositorios)
- <cite index="101-1">Un foro italiano confirma la existencia de una versión posterior para PES 2010: "PRO-EVO Editing Studio 2010 v2.0" de goldorakiller.</cite>
- <cite index="104-1">Hay un editor de Option File para PES 6 de código abierto en GitHub (PESEditor, de Compulsion con mejoras de Juce).</cite> Es otro juego y otro formato; sirve como referencia de método, no de estructura de PES 2009.
- <cite index="111-1">Una guía de PES 2009 explica los archivos `img` del juego (abribles con GGS y AFS Explorer).</cite> Además hay un documento sobre el mapa AFS de PES 2009 en Scribd, que corresponde al mapa que ya tenemos.
- No encontré código fuente, especificación del formato de `EDIT01` ni documentación técnica del propio editor. Las páginas que aparecen sobre "V1.4 plus FM" son de distribución y no aportan datos verificables.

## 8. Funciones probables (sin confirmar)
- Que `Update Database` sustituya las bases (`unnamed_3` → `unnamed_1160`…) dentro del `EDIT01`; no he leído esa rutina.
- Que "Add Players" use las ranuras vacías 6.309–6.499 (191 en PC 1.4); su algoritmo de asignación de IDs no está reconstruido.

## 9. Experimentos necesarios
1. Ejecutar los setters de texto (`StrongerFoot`, `Registered`, `FavouredSide`, `Injury`, `DropKickStyle`) y de nombre con el intérprete para completar la tabla de transformaciones.
2. Comparar un `EDIT01` guardado por el editor con el original para varios tipos de cambio (nombre, edad, atributo, posición, cara) y confirmar byte a byte lo que se simula.
3. Guardar un archivo sin cambios con el programa real (en copia de laboratorio) y verificar que el SHA-256 solo cambia por el CRC.
4. Leer `ButtonUpdate_Click` y `ButtonAcceptAddPlayers_Click` completos.
5. Repetir el mismo cambio en PS3 para derivar su posición de bits (experimentos Rosetta).
