# 05 — Option File y EDIT01

## CRC [CONFIRMADO] (`Editeur.make_crc`)
1. Lee el archivo completo.
2. Escribe a un temporal los bytes **desde 0x100 hasta el final**.
3. Pone a cero los bytes 8–11 del temporal (el campo en `0x108`).
4. Calcula CRC-32 estándar (`0xEDB88320`, inicial `0xFFFFFFFF`, final NOT).
5. Formatea el resultado como hexadecimal y lo escribe en **little-endian a partir de `0x108`**.
Coincide con lo deducido de los archivos reales (cabecera de 0x20 bytes en `0x100`: tipo, versión, longitud en `0x104`, CRC en `0x108`).

## Archivos que maneja [CONFIRMADO por cadenas]
`PES2009_EDIT01.bin`, `PES2009_ML01.bin`, `PES2009_BL01.bin`, `PES2009_FACE00x.bin` (caras escaneadas) y `unnamed_*.bin`. Mensaje de error: *"The file is corrupted or open [PC] PES2009_EDIT01.bin"*. Permite guardar el OF en versiones de 1.00 a 1.40 y cargar un segundo OF ("OF2").

## Registro de jugador [CONFIRMADO]
Array `playerData` de 216 bytes. `Ressources\Dummy.player09` (216 B) es el registro del ID **1.048.735**, el último de los 160 IDs en blanco (`1048576–1048735`): plantilla de jugador libre.

## OPTION01 / máscara de logros
El editor no se ocupa de `OPTION01` (no aparece en las cadenas). [PENDIENTE] si la pestaña de bloqueados toca algo del guardado.

## PS3
Nada de esto está en el programa. Las diferencias de empaquetado PC/PS3 salen solo de mis comparaciones.
