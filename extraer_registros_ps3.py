
from pathlib import Path
import hashlib
import struct

# ============================================================
# CONFIGURACION
# ============================================================

CARPETA = Path(r"F:\PS3\SAVEDATA\BLJM60098EEDIT01")
ARCHIVO = CARPETA / "DATA.BIN"

BASE = 0x20
TAM_REGISTRO = 216
CANT_REGISTROS = 6660

JUGADORES = {
    0: "DUMMY",
    9: "YAMASE",
}

SALIDA = CARPETA / "AUDITORIA_REGISTROS_PS3.txt"

# ============================================================
# FUNCIONES
# ============================================================

def sha256_archivo(ruta):
    sha = hashlib.sha256()

    with ruta.open("rb") as f:
        for bloque in iter(lambda: f.read(1024 * 1024), b""):
            sha.update(bloque)

    return sha.hexdigest()

def extraer_registros(datos):
    resultados = {}

    for slot in range(CANT_REGISTROS):
        offset = BASE + slot * TAM_REGISTRO

        if offset + TAM_REGISTRO > len(datos):
            break

        player_id = struct.unpack_from(">I", datos, offset)[0]

        if player_id in JUGADORES and player_id not in resultados:
            resultados[player_id] = {
                "slot": slot,
                "offset": offset,
                "bytes": datos[offset:offset + TAM_REGISTRO]
            }

        if len(resultados) == len(JUGADORES):
            break

    return resultados

def formatear_hex(registro):
    lineas = []

    for inicio in range(0, len(registro), 16):
        bloque = registro[inicio:inicio + 16]
        hexadecimal = " ".join(f"{b:02X}" for b in bloque)

        texto = "".join(
            chr(b) if 32 <= b <= 126 else "."
            for b in bloque
        )

        lineas.append(
            f"{inicio:04X}: {hexadecimal:<47} |{texto}|"
        )

    return "\n".join(lineas)

# ============================================================
# EJECUCION
# ============================================================

def main():

    if not ARCHIVO.is_file():
        print("ERROR: No se encuentra DATA.BIN:")
        print(ARCHIVO)
        return

    print("Leyendo DATA.BIN...")
    datos = ARCHIVO.read_bytes()

    print(f"Tamaño: {len(datos):,} bytes")
    print(f"SHA-256: {sha256_archivo(ARCHIVO)}")

    resultados = extraer_registros(datos)

    with SALIDA.open("w", encoding="utf-8") as salida:

        salida.write("AUDITORIA EDIT01 PS3\n")
        salida.write("====================\n\n")
        salida.write(f"Archivo: {ARCHIVO}\n")
        salida.write(f"Tamaño: {len(datos)} bytes\n")
        salida.write(f"SHA-256: {sha256_archivo(ARCHIVO)}\n\n")

        for player_id, nombre in JUGADORES.items():

            salida.write("\n" + "=" * 65 + "\n")
            salida.write(f"{nombre} - ID {player_id}\n")
            salida.write("=" * 65 + "\n")

            if player_id not in resultados:
                salida.write("NO ENCONTRADO\n")
                print(f"No encontrado: {nombre} ({player_id})")
                continue

            info = resultados[player_id]
            registro = info["bytes"]

            id_leido = struct.unpack_from(">I", registro, 0)[0]

            salida.write(f"Slot: {info['slot']}\n")
            salida.write(f"Offset absoluto: 0x{info['offset']:X}\n")
            salida.write(f"Longitud: {len(registro)} bytes\n")
            salida.write(f"ID Big Endian: {id_leido}\n\n")

            salida.write(formatear_hex(registro))
            salida.write("\n")

            print(
                f"Encontrado: {nombre} | "
                f"Slot {info['slot']} | "
                f"Offset 0x{info['offset']:X}"
            )

    print("\nAuditoria terminada.")
    print(f"Resultado: {SALIDA}")

if __name__ == "__main__":
    main()