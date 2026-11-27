
import os
import struct

BASE = r"F:\PS3\SAVEDATA"
CARPETAS = [
    "BLJM60098EOPTION01",
    "BLJM60098ML02",
    "BLJM60098EEDIT01"
]

def analizar(ruta):
    with open(ruta, "rb") as f:
        data = f.read()

    if data[:4] != b"\x00PSF":
        return ["ERROR: firma PSF no reconocida"]

    version, key_start, data_start, count = struct.unpack_from(
        "<IIII", data, 4
    )

    resultados = [
        f"Tamaño: {len(data)} bytes",
        f"Versión: 0x{version:08X}",
        f"Entradas: {count}",
        ""
    ]

    for i in range(count):
        pos = 20 + i * 16
        key_off, fmt, length, max_len, value_off = struct.unpack_from(
            "<HHIII", data, pos
        )

        key_pos = key_start + key_off
        key_end = data.find(b"\x00", key_pos)
        key = data[key_pos:key_end].decode("utf-8", errors="replace")

        value_pos = data_start + value_off
        raw = data[value_pos:value_pos + length]

        if fmt == 0x0204:
            value = raw.rstrip(b"\x00").decode(
                "utf-8", errors="replace"
            )
        elif fmt == 0x0404 and length == 4:
            value = str(struct.unpack("<I", raw)[0])
        else:
            value = raw.hex(" ").upper()

        resultados.append(f"{key} = {value}")

    return resultados

salida = []

for carpeta in CARPETAS:
    ruta = os.path.join(BASE, carpeta, "PARAM.SFO")
    salida.append("=" * 55)
    salida.append(carpeta)

    if os.path.isfile(ruta):
        salida.extend(analizar(ruta))
    else:
        salida.append("PARAM.SFO no encontrado")

    salida.append("")

destino = os.path.join(BASE, "WE2009_SFO.txt")

with open(destino, "w", encoding="utf-8") as f:
    f.write("\n".join(salida))

print("\n".join(salida))
print("\nInforme guardado en:", destino)