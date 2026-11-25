# 01 — Estructura del programa

## Ejecutable (`PROEVOEditeur2009`)
| Tipo | Métodos | Función (según nombres e IL; [DEDUCIDO] salvo indicación) |
|---|---|---|
| `Editeur` | 8.062 | Ventana principal: apertura/guardado de EDIT01, pestañas de jugadores, equipos, 1162/1163/1166, CSV |
| `BAL_Editor`, `BAL`, `PlayerBAL_*` | 1.322 / 71 / 243 | Editor de balones y datos de jugador de apoyo |
| `FMtoPES` | 1.085 | Conversor Football Manager → PES |
| `ML_Editor`, `ML`, `Team09LM`, `Kits09LM` | 664 / 24 / 28 / 82 | Editor de Master League (`PES2009_ML01.bin`) |
| `Options`, `STREditor`, `ZlibEditor`, `FaceRelink`, `ChantsRelink`, `BannerRelink`, `ImportTeamCSV`, `ReplacedPlayers` | — | Herramientas auxiliares |
| `Module1` | 24 | Funciones comunes, incl. `excelToTable(xlsFile, sheet)` → `DataTable` (Excel por Interop) [CONFIRMADO por el XML] |
| `mZlib`, `DataCompress` | 5 / 6 | Compresión zlib para `.bin`/`.unz` |

## Bibliotecas de datos (`PES2009Lib.dll`, VB.NET, 1.4.0.0) [CONFIRMADO]
`Player09` (247 métodos; campo `playerData`, array de bytes del registro), `Team09`, `Formation09`, `Rosters09`, `Numbers09`, `Kits09`, `Other09`, `Stadium09`, `League09` y sus versiones `*OF2` (segundo Option File). `PES2008Lib.dll` (159 tipos) sirve a la versión de 2008.

## Calculadora CRC (`checksum.dll`) [CONFIRMADO]
Clase `PesComplete.CRC32` con tabla de 256 entradas y polinomio `0xEDB88320` (CRC-32 estándar).
