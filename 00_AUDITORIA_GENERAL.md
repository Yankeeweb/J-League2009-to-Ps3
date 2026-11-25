# 00 — Auditoría general: PRO-EVO Editing Studio 2009 V1.4

Leyenda: **[CONFIRMADO]** leído en el IL o en archivos reales · **[DEDUCIDO]** inferido de datos · **[PENDIENTE]** sin probar.
Método: solo lectura. No se ejecutó el programa ni se modificó ningún archivo. No hay decompilador a C#/VB en el entorno: se usó un lector propio de metadatos .NET y un desensamblador IL (no es decompilación completa).

## 1. Archivos analizados (SHA-256)
| Archivo | SHA-256 |
|---|---|
| `PRO-EVO_Editing_Studio_2009_V1_4.zip` | `aad151d0a7b76df467467e9012f3a04b2de7045d780916e02ff27043320286a4` |
| `PRO EVO Editing Studio 2009.exe` | `c5fcf08d6338b4ab9502e97ee9c628b46574146bccefdce599ddb376af2704f7` |
| `PES2009Lib.dll` | `67eb327eaaa155c72645d0fcb45b3d5e78d30cc66a18f90a736ff2dcffaea187` |
| `PES2008Lib.dll` | `f9630ee4e69a4d3e0ac65a88fde965858642a56b4b0e1c1b53ec87b48e8d8339` |
| `checksum.dll` | `0d3520bad1e4a5cda0e20d83cbcdd234315343a30a1a653a54452afec3f5f944` |
| `zlib.net.dll` | `4167b599f36af0781b81563bd2179a6d35daa3145f0b6f99ac6d9ee1894b516a` |

## 2. Plataforma [CONFIRMADO]
- .NET Framework 2.0 (CLR v2.0.50727), arquitectura AnyCPU/x86, Windows Forms.
- Escrito en **Visual Basic .NET** (referencia `Microsoft.VisualBasic`, espacio `My`, `Module1`). Interfaz en francés/inglés.
- Ensamblado `PRO EVO Editing Studio 2009` 1.4.0.0; 47 tipos, 13.688 métodos. La clase `Editeur` concentra 8.062 métodos y 4.268 campos (casi toda la interfaz).
- Se puede recuperar el código a nivel IL; la decompilación a VB/C# requeriría ILSpy o similar.

## 3. Dependencias [CONFIRMADO]
`PES2008Lib`, `PES2009Lib`, `checksum` (CRC32), `zlib.net`, `DevIL.NET2` (imágenes), `Bass.Net` (audio), `ListViewEx`, `StickyWindow`, `VF_Button`, `acclExplorerBar`, `Interop.Microsoft.Office.Interop.Excel`, `System.Windows.Forms.DataVisualization` (gráficos; **falta** en este equipo según `Log\Initialize-Error.txt`).

## 4. Créditos y licencia (del Readme / disclaimer)
Biblioteca PESLib de Okz Editing Tools (con #ZipLib); `checksum.dll` atribuido a Mosu90; "Add Players" a zioborgo. El Readme pide conservar la integridad del paquete original.

## 5. Observaciones
- Es un editor de **Option File de PES 2009 para PC** únicamente (Readme). No hay código para PS3 en el programa.
- Los archivos `unnamed_*.bin` que maneja (`1162`, `1163`, `1166`, `21`, `24`, `25`) son datos del juego dentro de `cv_1.img`/`cv0f.img` (ruta kitserver), no del guardado.
