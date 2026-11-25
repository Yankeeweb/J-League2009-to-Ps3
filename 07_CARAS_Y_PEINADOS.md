# 07 — Caras y peinados

## Confirmado en `PES2009Lib.Player09` (IL)
- `FaceSlot` = `UInt16` en el offset **162 (0xA2)**, módulo **2048** (11 bits bajos).
- `HairSlot` = `UInt16` en el offset **160 (0xA0)**, módulo 2048.
- `FaceMode` (y `HasLinkedFace` / `HasLinkedHair`) salen de dos bytes: **b = byte 159 (0x9F)** y **c = byte 211 (0xD3)**:
  - `Default`: b en 1–8 o 129–144 con c en 0–31 o 96–127.
  - `Special`: b en 17–24, 81–88, 145–152 o 209–216 con c en 0–31.
  - `Scan`: b en 33–40, 97–104, 161–168 o 225–232 con c en 0–31.
  - `Build`: b = 128.
- Los archivos de cara/pelo se guardan como `face_<nombre>_<slot>.bin` y `hair_...` en `cv06.img` de kitserver; las caras escaneadas en `PES2009_FACE00x.bin`.

## Contraste con los archivos reales
- Esta regla del editor coincide en los **5.648 registros** del `EDIT01` fresco y en los del `77ca18` con mi regla empírica (bits 0x10 y 0x40 del byte 0x9F): 883 y 885 especiales.
- Sin registros `Scan` ni `Build` en ninguno de los dos archivos.
- Con `Faces.csv` coincide en 5.646 de 5.648; las 2 discrepancias no están verificadas una a una.

## Deducido (no está en el código leído)
Para jugadores `Special`, slot de cara = índice + 726 y slot de pelo = cara + 3592 (rangos de `cv06.img`: caras 727–1915, pelos 4319–5507). El editor muestra el índice crudo; la conversión probablemente viene de `Faces.txt`.

## PS3 [DEDUCIDO de datos, no del editor]
Mismo significado, con el orden de bits invertido. No hay código del editor para PS3.
