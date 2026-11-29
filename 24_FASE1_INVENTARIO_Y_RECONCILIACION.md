# 24 — Recuperación de jugadores desaparecidos (WE 2009 PS3): Fase 1 y adelanto de Fase 2–4

Leyenda: **[HECHO]** comprobado en los binarios · **[DEDUCIDO]** · **[HIPÓTESIS]** · **[INCÓGNITA]**. Solo lectura; ningún archivo original se modificó.

## 1. Inventario de `Claude.zip` (13 archivos)
| Archivo | Bytes | SHA-256 (completo) | Naturaleza | Función |
|---|---:|---|---|---|
| `DATA_Ortega.BIN` | 3.747.344 | `db8c1805…496e` | EDIT01 de PS3 **descifrado**, CRC válido, derivado | Basado en `DATA_GERMANY_TEST`: difiere en 201 bytes (189 en registros; cinco cambios en la plantilla de Alemania: Lehmann/Hildebrand intercambiados, y los IDs reales 1010 y 2219 en lugar de 66546 y 67755). Experimento del usuario |
| `unnamed_1160.bin` | 591.248 | `7c0d9285…19bb6` | Extracción PS3 (WESYS big-endian), descomprime a 1.483.488 B | Base de datos de jugadores y plantillas |
| `unnamed_1162.bin` | 112 | `87b53b1c…39fd6` | Extracción PS3, sin comprimir | 3 valores `u32` |
| `unnamed_1163.bin` | 5.120 | `24018dd5…1637` | Extracción PS3 | 13 listas de IDs (ver `22_…`) |
| `unnamed_1165.bin` | 17.152 | `a84d4fcc…6a8b` | Extracción PS3 | Sin analizar en esta fase |
| `unnamed_1166.bin` | 992 | `c0cc623d…b25a` | Extracción PS3 | 39 listas de equipos (ver `04_…`) |
| `EDIT01_PS3_inventario.txt` | 396.634 | `52d53084…18fc` | Informe del usuario | Inventario del EDIT01 base (5.950 jugadores, 899 Special, 5.051 normales); **coincide con los IDs del EDIT01 `d35cadff`** |
| `Auditoria_detallada_452.csv` | 53.751 | `68f57948…7497` | Informe del usuario | Versión ampliada de `10_CAMBIOS_BASE_DATOS_PS3.csv`: 452 filas, pero **428 IDs distintos** (24 aparecen en dos categorías) |
| `10_CAMBIOS_BASE_DATOS_PS3.csv` | 32.018 | `511685cd…5603` | Informe previo (mío) | 359 + 42 + 51 = 452 filas |
| `Duplicate_Players.txt` | 6.174 | `870c66d2…e69e` | Exportación del editor PC (12/5/2026) | 107 pares; **los 107 cumplen `ID alterno = ID base + 65.536`** |
| `Comparador_WE2009_PC_PS3.py` | 20.698 | `a51c8810…f046` | Script del usuario | Solo lectura; usa ventanas `tkinter`, funciona en Windows |
| `03_UNNAMED_1163_…md`, `20_AUDITORIA_25_…md` | — | — | Informes previos (míos) | `03` queda superado por `22_AUDITORIA_UNNAMED_1163_PS3.md` |

No hay archivos repetidos entre sí ni versiones incompatibles. **Binarios originales: ninguno**; todo son extracciones (`unnamed_*`) o archivos derivados (EDIT01 modificados). Los `unnamed_*` de PC y PS3 son distintos aunque se llamen igual: PC usa cabecera little-endian y PS3 big-endian.

## 2. Cifras reconciliadas [HECHO]
| Archivo | Jugadores (incluye `DUMMY`) | Ranuras vacías | Plantillas libres |
|---|---:|---:|---:|
| EDIT01 PS3 base (`d35cadff`) | **5.950** | **550** | 160 |
| EDIT01 PS3 prueba Klose (`6bf2f3eb`) | 6.309 | 191 | 160 |
| EDIT01 PS3 `DATA_Ortega` (`db8c1805`) | 6.309 | 191 | 160 |
| PC v1.1 / v1.2 / v1.3 / v1.4 | 5.647 / 5.950 / 6.306 / 6.309 | 852 / 550 / 194 / 191 | 160 |
| `unnamed_1160` PS3 | 6.309 | — | — |

- **Las 550 ranuras vacías son solo del EDIT01 base.** Los EDIT01 de 6.309 jugadores tienen 191 libres. Total de ranuras: 6.660 (6.500 ordinarias + 160 plantillas libres).
- El conjunto de 359 es exacto: **359 IDs están en `unnamed_1160` y no en el EDIT01 base**. Los 452 de las auditorías previas son 359 + 42 + 51 filas (428 IDs distintos). Las cifras 5.647 / 5.950 / 6.306 / 6.309 son versiones distintas de la misma base, no contradicciones.

## 3. `unnamed_1160`: estructura [HECHO]
Directorio WESYS `N = 4`, marcas `0xFFFFFFF0`:
| Bloque | Offset | Bytes | Contenido |
|---|---|---:|---|
| 0 | `0x40` | 1.362.744 | **6.309 registros de jugador de 216 B** (ID `u32` BE, nombres, camiseta y zona numérica), mismo formato que EDIT01 |
| 1 | `0x14CB80` | 35.968 | **281 plantillas de 128 B** (32 `u32` por equipo; 23 usados) |
| 2 | `0x155800` | 8.992 | 281 registros de 32 B: lista de 23 índices (valores `0x01`–`0x22`, relleno `0xFF`) por equipo; [INCÓGNITA] su función (posible orden de alineación) |
| 3 | `0x157B20` | 75.708 | **6.309 registros de 12 B**, uno por jugador y en el mismo orden: los 4 primeros bytes son el ID; [INCÓGNITA] el resto (por ejemplo `0A 01…`, `16 01…`) |

- [HECHO] **El bloque 0 es una base de jugadores completa**, no solo una tabla de nombres: 6.307 de sus 6.309 registros son idénticos byte a byte a los del EDIT01 de prueba (las dos diferencias son los registros editados por el usuario).
- [HECHO] Las 281 plantillas del bloque 1 son **idénticas** (281 de 281) a las del EDIT01 de prueba. En el EDIT01 base solo coinciden 145 de 281.
- [HECHO] Los 359 IDs ausentes del EDIT01 base **están en plantillas de `unnamed_1160`** (359 de 359). Las plantillas del EDIT01 base no referencian ningún jugador que le falte.

## 4. Por qué "desaparecen" [DEDUCIDO con evidencia]
El EDIT01 base de PS3 es una **instantánea anterior (datos de PC 1.2)**, coherente consigo misma, mientras que los datos del juego (`unnamed_1160`) son más recientes (1.4). No hay una lista de bloqueo ni una referencia rota: los 359 jugadores simplemente no están en esa instantánea. Quien cargue ese EDIT01 no los verá; un EDIT01 construido desde `unnamed_1160` los contiene (es el caso de tu archivo de prueba).
- [HECHO] Los jugadores sin plantilla (743 en la base, 742 sin `DUMMY`) coinciden exactamente con los bloques 1, 4, 7 y 12 de `unnamed_1163` (`22_…`); esas listas se derivan de las plantillas, no son bloqueos.
- [INCÓGNITA] Si el juego exige que `unnamed_1163` coincida con las plantillas al usar un EDIT01 de 6.309 jugadores.

## 5. Correcciones al resumen de estado
1. **"No está demostrado que 1160 sea una base completa"** → sí lo está (sección 3).
2. **"Los bloques 5 y 12"** → B5/B6 son pares copia nacional/original con club; B12 son jugadores sin equipo; Hulegrase no está en B5 porque su original (Hildebrand) no tiene club. Detalle en `22_…`.
3. **Botón de desbloqueo** → el IL muestra que pone `Lenght = 0` de la fila elegida en una tabla en memoria; la reconstrucción de offsets sigue sin leer.
4. **"550 ranuras vacías"** → válido solo para el EDIT01 base.
5. El tipo (Default) y la cara (Special) de Ortega no los he reverificado.

## 6. Archivos entregados en esta fase
`25_BASE_MAESTRA_JUGADORES_PS3.csv` (6.309 IDs, categorías A–G con evidencia y confianza), `26_AUSENTES_EDIT01_PS3.csv` (359), `27_DUPLICADOS_Y_ALTERNATIVOS.csv` (302 filas con relación +65.536; 214 pertenecen a la lista de 107) y `23_IDS_UNNAMED_1163_PS3.csv` (listas de 1163).

## 7. Prueba mínima propuesta (sin modificar nada más)
El archivo de prueba del usuario ya contiene los 359 jugadores. Cargarlo en la PS3 y comprobar que **Elanga (1501), Vonk (1511), Gallardo (1748) y Lupatelli (2209)** aparecen en las plantillas de `26_…` (columna "Equipo(s)") confirmaría que la causa es la instantánea antigua. No hace falta tocar bytes.

## 8. Pendiente
Las categorías de la base maestra son por reglas de evidencia (la categoría C es solo "pertenece a una lista auxiliar de equipo especial" y no demuestra bloqueo). Faltan: significado de `unnamed_1165`, de los bloques 2 y 3 de `unnamed_1160`, comportamiento de `unnamed_1163` con EDIT01 de 6.309 jugadores y los scripts de auditoría reproducibles.
