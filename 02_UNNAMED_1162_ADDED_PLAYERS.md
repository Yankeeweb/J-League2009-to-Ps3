# 02 — `unnamed_1162` / Added Players (parcial)

[CONFIRMADO con `unnamed_1162.bin`, 112 B] Contenedor WESYS sin comprimir (`flag = 00`, cuerpo de 96 B). Directorio: N = 3, tabla en 8, entradas `(offset, longitud, 0xFFFFFFF0)` = `(0x30,4)`, `(0x40,4)`, `(0x50,4)`. Cada bloque de 4 B contiene un u32: `0x136E` (4974), `0x111F` (4383) y `0x173E` (5950).

[CONFIRMADO en el IL] `Editeur.LireUnamed1162` lee el archivo, toma un `UInt16` en el offset de archivo 96 (= `0x173E` aquí), carga una tabla de jugadores, filtra `PlayerID > 0` y calcula `NbPlayerWanted`, `Min ID` y `Max ID`; usa la constante 6659.

[PENDIENTE] Significado de los tres valores, de 6659 y del algoritmo de asignación de IDs. Falta leer `ButtonAcceptAddPlayers_Click` completo.
