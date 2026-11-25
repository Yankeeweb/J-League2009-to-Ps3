# 03 — `unnamed_1163` / Locked Players

Leyenda: [CONFIRMADO] leído en el IL o en el archivo real · [DEDUCIDO] · [PENDIENTE]

## Contenedor WESYS [CONFIRMADO con `unnamed_1163.bin`, 3.744 B]
Cabecera de 16 bytes: `00 01 <flag> 'WESYS' <u32 LE tamaño comprimido> <u32 LE tamaño descomprimido>`. Con `flag = 01` el cuerpo (desde el byte 16) es un flujo zlib; con `flag = 00` va sin comprimir (como `unnamed_1162`). Aquí: 3.715 B comprimidos → 7.488 B.

## Directorio de bloques [CONFIRMADO]
`u32 N` (nº de bloques) · `u32 offset_de_tabla` (= 8) · `N` entradas de 12 B `(offset, longitud, marca = 0xFFFFFFF0)`. Los bloques empiezan alineados a 16 B. Para `1163`, N = 13. Son las columnas `Index / Offset / Lenght / Offset?` que lee `LireHeader63`.

## Contenido de los bloques [CONFIRMADO: arrays de u32 = IDs de jugador]
Cada bloque es una lista de IDs de jugador (u32 LE) terminada en 0. Todos los IDs de los bloques 0, 1, 2, 4, 5, 7–12 existen en el listado por defecto (en los bloques 3 y 6, 143/160 y 69/73).

| Bloque | IDs | Rango | Coincidencia con plantillas [DEDUCIDO por nombres] |
|---|---|---|---|
| 0 | 28 | 1858–50163 | `MASTERLEAGUE DEFAULT` (28/28) |
| 1 | 10 | 1860–1879 | sin equipo claro |
| 2 | **161** | 66344–104005 | 7 clásicos × 23 = 161 (Clásico Brasil 23/23, Clásico Argentina 23/23…) |
| 3 | **160** | 65588–104048 | `MASTERLEAGUE HIDE1–5` (5 × 32 = 160) |
| 4 / 7 | 140 / 73 | 50000–51484 / 50000–50144 | jugadores ficticios (`Andrews`, `Baker`…) |
| 5 / 6 | 73 / 73 | 66337–103458 / 801–37922 | pares duplicado/original (`Kruger`/`BALLACK`) |
| 8 | 415 | 35493–52888 | `TEAM A`–`TEAM R` |
| 9 | 35 | 9–15814 | `JAPAN` |
| 10 | 293 | 66937–103502 | equipos ocultos (`TRAINING5`, `MOROCCO`) |
| 11 | 32 | 50003–51477 | `ATHLETIC CLUB SALSABIE` / `BABILAYNA CF` |
| 12 | 296 | 1029–100684 | mezcla de clubes |

## Desbloqueo [CONFIRMADO en el IL]
`ButtonUnlockSelBlock_Click` pone `Lenght = 0` en el bloque elegido: se vacía la lista de IDs bloqueados de ese bloque. Al guardar se recomprime con zlib.

## Interpretación [DEDUCIDO]
Que el bloque 2 tenga exactamente 161 IDs y el 3 exactamente 160 encaja con las selecciones clásicas y los equipos ocultos de Master League. Es decir, esas listas contienen los jugadores que el juego mantiene bloqueados hasta cumplir las condiciones. No he comprobado que "bloqueado" sea lo que significa cada lista ni cómo se combina con la máscara de logros del guardado.

## Pendiente
Efecto real en el juego, equivalente en PS3 (no hay ninguno confirmado), y `Unlock all players`.
