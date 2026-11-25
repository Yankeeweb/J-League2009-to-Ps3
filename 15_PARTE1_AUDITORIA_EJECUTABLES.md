# 15 — Parte I: auditoría de ejecutables (PES 2009 PC y WE 2009 PS3)

Leyenda: **[CONFIRMADO]** leído directamente en el archivo · **[DEDUCIDO]** inferido de datos · **[PENDIENTE]** sin comprobar.
Modo de solo lectura. Los archivos originales no se modificaron. Herramientas: lector PE propio, `objdump` 2.42 (desensamblado lineal x86; no hay Ghidra ni referencias cruzadas automáticas).

## 1. `pes2009.exe` (PC)

| Dato | Valor |
|---|---|
| Tamaño | 49.684.400 B |
| SHA-256 | `6c5f1b045017560917de1d1bee669cad3a49a0773fd859810420285365d433e2` |
| Formato / arquitectura | PE32, x86 (`machine 0x14C`), subsistema GUI, ImageBase `0x400000` |
| Fecha de compilación (cabecera) | 1238747714 (3-abr-2009) |
| Entry point | RVA `0x2F60C36`, dentro de la sección `.securom` |
| Secciones | `.text` 0xB3A000 B (entropía 6,59), `.rdata`, `.data`, `.tls`, `.rsrc` (7,43), `Stext`, `Sitext`, `Srdata`, `Sdata`, `Sidata`, `.securom` 0x121DFB0 B (7,73) |

- [CONFIRMADO] El ejecutable contiene una sección `.securom` y secciones `S*`: restos o envoltorio de protección SecuROM. `.text` tiene entropía de código normal (no cifrada). Los punteros de la IAT de `.rdata` son direcciones absolutas de DLL de Windows, lo que sugiere un ejecutable volcado o modificado, no el original de disco.
- [CONFIRMADO] En las secciones de este ejecutable, RVA y offset de archivo coinciden (`raw == va`), así que offset = VA − 0x400000 en `.text`.
- [CONFIRMADO] Importa KERNEL32, USER32, GDI32, ADVAPI32, SHELL32, ole32, d3dx9_30, d3d9, DDRAW, DSOUND, WINMM, DINPUT8, WININET, iphlpapi, WSOCK32, entre otras; delay-import de WS2_32 y XINPUT1_1.
- [CONFIRMADO] Rutas de compilación en cadenas: `D:\soccer\pes09_master_eu\pes09\prg\system\...` (por ejemplo `sysFileData.cpp`, `sysStorage.cpp`, `Language.cpp`, `LanguageSubMenu.h`, `LanguageReload.h`).
- [PENDIENTE] Exports (no hay directorio de exportación) y análisis completo de recursos (`.rsrc`, 0x16CF8 B).

## 2. `EBOOT.BIN` (PS3, Data Pack 2.30)

| Dato | Valor |
|---|---|
| Tamaño | 25.364.272 B |
| SHA-256 | `600d474af73d2db9c2688d50cb81c8892c07d77ac3d63b596960edad6233ef8f` |
| Contenedor | SELF (`SCE\0`), versión 2, key revision `0x1`, cabecera `0xA80`, datos `0x182FC78` |
| Tipo de aplicación | `self_type 0x8`, auth ID `0x1010000001000003`, vendor `0x01000002` |
| ELF embebido | ELF64 big-endian, `e_machine 0x15` (PowerPC64), `e_type 2`, entry `0x14AAEF0`, 8 cabeceras de programa, 31 secciones |

Segmentos del ELF (de las cabeceras que están sin cifrar en la SELF):

| PH | Tipo | VAddr | Tamaño en fichero | Tamaño en memoria | Offset ELF |
|---|---|---|---|---|---|
| 0 | LOAD (código) | `0x10000` | `0x1456EC8` | `0x1456EC8` | `0x0` |
| 1 | LOAD (datos) | `0x1470000` | `0x3CC820` | `0x781910` | `0x1460000` |
| 5 | TLS | `0x1566D28` | `0x8` | `0x204` | `0x1556D28` |
| 6/7 | PS3 PARAM / PRX PARAM | `0x1466E80` / `0x1466EA0` | `0x20` / `0x28` | | |

- [CONFIRMADO] Las secciones SELF 0 y 1 (código y datos) están **cifradas y sin comprimir** (sus tamaños coinciden con los del ELF). Las de parámetros (TLS, PARAM) van sin cifrar.
- [CONFIRMADO] **Los offsets SELF y ELF no coinciden**: por ejemplo, el código está en el offset SELF `0xA80` y en el offset ELF `0x0`; los datos en `0x1460A80` frente a `0x1460000`.
- [PENDIENTE] **No existe un ELF descifrado**. La clave de descifrado no está en los archivos y no puedo obtenerla. Hasta que haya un ELF válido no se puede analizar el código PowerPC, buscar la tabla de dificultades ni las rutinas de IA.
- Nota: el `EBOOT.BIN` del disco (24.956.256 B) y el del Data Pack 2.30 (25.364.272 B) son archivos distintos. Solo he leído el de la actualización.

## 3. Sistema de archivos de recursos y selección de idioma/región en PC

[CONFIRMADO en el ejecutable]
- Hay una **tabla de 16 descriptores** en VA `0x133E4A0` (offset `0xF3E4A0`), 16 bytes cada uno: puntero a ruta, puntero a plantilla de nombre, flags y un campo final.

| N | Archivo / plantilla | Flags | Ruta de origen |
|---|---|---|---|
| 0–11 | `cv00.img` … `cv0b.img` | `0x5` | `pes09_win_dat/dat/common/various/...` (anime, ball, boot, demo, light, mn, pl, sh, sound, st, symbol, test) |
| 12 | `rv0c_%c.img` | `0x6` | `pes09_win_dat/dat/region/various/%c/mn` |
| 13 | `cs0d.img` | `0x9` | `pes09_snd/dat/common/sound` |
| 14 | `rs0e_%c.img` | `0xA` | `pes09_snd/dat/region/sound/%c` |
| 15 | `cv0f.img` | `0x10` | `pes09_win_dat/dat/common/various/dlc` |

- [CONFIRMADO] La rutina en VA `0xC54800` (llamada desde `0xC5499A` y `0xC549FD`) toma un índice de archivo y un índice de región. Si el flag `0x2` del descriptor está activo (solo `rv0c` y `rs0e`), llama a la función de formato con la **letra tomada de la cadena `efgisjkcupqm`** (VA `0xFF0C18`) según el índice de región.
- [CONFIRMADO] La cadena contiene 12 letras de región: `e f g i s j k c u p q m`. Incluye la `j`.
- [DEDUCIDO] El índice de región/idioma elige a la vez `rv0c_<letra>.img` (menús de región) y `rs0e_<letra>.img` (sonido de región, es decir, comentarios). Por tanto, el código ya conoce una región `j`.
- [PENDIENTE] Qué variable guarda el índice de región, qué orden de letras corresponde a qué idioma del menú, y si la lista del menú está limitada a un subconjunto de las 12 letras. Hace falta seguir las referencias cruzadas de `Language.cpp` / `LanguageSubMenu.h`.

## 4. Correspondencia con PS3 [CONFIRMADO en el listado de la ISO]
PS3 tiene la misma estructura de 16 archivos: `cv00`–`cv0b`, `rv0c_e` y `rv0c_j`, `cs0d`, `rs0e_e` y `rs0e_j`, `cv0f`. Solo difieren en que el disco japonés incluye las variantes `e` y `j`.

| Funcionalidad | PC | PS3 | Diferencia | Viabilidad de adaptación |
|---|---|---|---|---|
| Esquema de 16 archivos | Sí | Sí, mismos nombres | Misma lógica de nombres | [PENDIENTE] comprobar formato interno |
| Región `j` en el código | Presente en la tabla de letras | Variante `j` en disco | — | Posible; falta verificar que el menú de PC permita elegirla |
| Super Star | [PENDIENTE] | [PENDIENTE] | Sin evidencia: el ejecutable de PC no contiene las cadenas "Super Star", "Top Player", "Beginner" ni "Amateur" | No evaluable sin ELF de PS3 |
| Comentarios | `rs0e_%c` | `rs0e_e` / `rs0e_j` | Formato interno sin comparar | [PENDIENTE] |

## 5. Pruebas necesarias
1. ELF descifrado del `EBOOT.BIN` (con las herramientas y claves del propio usuario).
2. Cabeceras (primeros 2 MB) de `rs0e_j.img`, `rs0e_e.img`, `rv0c_e.img`, `rv0c_j.img` de PS3.
3. Lista de archivos de la instalación de PC (`dat/region/sound/*`, `dat/region/various/*`, `rs0e_*`, `rv0c_*`) y sus cabeceras.
4. Cabeceras equivalentes de PC para comparar formatos.
5. Seguir en `pes2009.exe` las referencias a `Language.cpp` para localizar la variable de idioma y la lista del menú.
