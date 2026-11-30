
from pathlib import Path
import csv
from datetime import datetime

# ============================================================
# CONFIGURACION
# ============================================================

DATA_PATH = Path(
    r"F:\PS3\SAVEDATA\BLJM60098EEDIT01\DATA.BIN"
)

BASE = 0x20
STRIDE = 216
TOTAL_SLOTS = 6660

PLAYER_IDS = {
    0: "DUMMY",
    9: "YAMASE",
    11: "BANDO",
    72: "ABE",
    155: "KAWAGUCHI",
}

# Bloque candidato de 26 bytes
STAT_START = 0x76
STAT_END = 0x90  # exclusivo

# Orden CSV OF140
ATTRIBUTES = [
    "Attack",
    "Defence",
    "BodyBalance",
    "Stamina",
    "Top Speed",
    "Acceleration",
    "Response",
    "Agility",
    "Dribble Acc",
    "Dribble Speed",
    "S Pass Acc",
    "S Pass Speed",
    "L Pass Acc",
    "L Pass Speed",
    "Shot Acc",
    "Shot Power",
    "Shot Technique",
    "FK Acc",
    "Swerve",
    "Heading",
    "Jump",
    "Technique",
    "Aggression",
    "Mentality",
    "GK Skills",
    "Teamwork",
]

# ============================================================
# VALIDACION Y LECTURA
# ============================================================

if not DATA_PATH.exists():
    raise FileNotFoundError(
        f"No se encontro el archivo: {DATA_PATH}"
    )

data = DATA_PATH.read_bytes()

expected_size = BASE + STRIDE * TOTAL_SLOTS

if len(data) < expected_size:
    raise ValueError(
        f"Archivo demasiado pequeño: {len(data)} bytes. "
        f"Se esperaban al menos {expected_size}."
    )

print("=" * 65)
print("AUDITORIA DE ESTADISTICAS - WINNING ELEVEN 2009 PS3")
print("=" * 65)
print(f"Archivo: {DATA_PATH}")
print(f"Tamaño: {len(data):,} bytes")
print(f"SHA-256: calculando...")

import hashlib

sha256 = hashlib.sha256(data).hexdigest()
print(f"SHA-256: {sha256}")

# ============================================================
# BUSQUEDA DE JUGADORES
# ============================================================

def find_player(player_id):
    matches = []

    for slot in range(TOTAL_SLOTS):
        offset = BASE + slot * STRIDE

        current_id = int.from_bytes(
            data[offset:offset + 4],
            byteorder="big"
        )

        if current_id == player_id:
            matches.append((slot, offset))

    return matches

# ============================================================
# EXTRACCION Y ANALISIS
# ============================================================

results = []

for player_id, player_name in PLAYER_IDS.items():

    matches = find_player(player_id)

    if not matches:
        results.append({
            "id": player_id,
            "name": player_name,
            "found": False,
        })
        continue

    for slot, offset in matches:

        record = data[offset:offset + STRIDE]

        block = record[STAT_START:STAT_END]

        if len(block) != 26:
            raise ValueError(
                f"Bloque incorrecto para ID {player_id}"
            )

        decoded = [value >> 1 for value in block]
        low_bits = [value & 1 for value in block]

        results.append({
            "id": player_id,
            "name": player_name,
            "found": True,
            "slot": slot,
            "offset": offset,
            "record": record,
            "block": block,
            "decoded": decoded,
            "low_bits": low_bits,
        })

# ============================================================
# CARPETA Y ARCHIVOS DE RESULTADO
# ============================================================

output_dir = DATA_PATH.parent

txt_path = output_dir / "Auditoria_estadisticas.txt"
csv_path = output_dir / "Auditoria_estadisticas.csv"
hex_path = output_dir / "Registros_completos_216bytes.txt"

timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# ============================================================
# INFORME TXT
# ============================================================

with txt_path.open("w", encoding="utf-8") as f:

    f.write("AUDITORIA DE ESTADISTICAS - WE2009 PS3\n")
    f.write("=" * 65 + "\n")
    f.write(f"Fecha: {timestamp}\n")
    f.write(f"Archivo: {DATA_PATH}\n")
    f.write(f"Tamaño: {len(data)} bytes\n")
    f.write(f"SHA-256: {sha256}\n")
    f.write(f"Base: 0x{BASE:X}\n")
    f.write(f"Stride: {STRIDE}\n")
    f.write(f"Bloque candidato: +0x{STAT_START:X} a +0x{STAT_END-1:X}\n")

    for item in results:

        f.write("\n" + "=" * 65 + "\n")
        f.write(
            f"JUGADOR: {item['name']} | ID: {item['id']}\n"
        )

        if not item["found"]:
            f.write("NO ENCONTRADO\n")
            continue

        f.write(f"SLOT: {item['slot']}\n")
        f.write(f"OFFSET ABSOLUTO: 0x{item['offset']:X}\n")

        f.write("\nBLOQUE HEX:\n")
        f.write(item["block"].hex(" ").upper() + "\n")

        f.write("\nESTADISTICAS DECODIFICADAS (byte >> 1):\n")

        for index, attribute in enumerate(ATTRIBUTES):
            f.write(
                f"{index+1:02d}. {attribute}: "
                f"{item['decoded'][index]} "
                f"(raw=0x{item['block'][index]:02X}, "
                f"bit={item['low_bits'][index]})\n"
            )

        f.write("\nBITS INFERIORES:\n")
        f.write("".join(map(str, item["low_bits"])) + "\n")

# ============================================================
# INFORME CSV
# ============================================================

with csv_path.open(
    "w",
    newline="",
    encoding="utf-8-sig"
) as f:

    writer = csv.writer(f, delimiter=";")

    writer.writerow([
        "ID",
        "Jugador",
        "Slot",
        "Offset",
        "Atributo",
        "Byte_hex",
        "Byte_decimal",
        "Valor_decodificado",
        "Bit_inferior",
    ])

    for item in results:

        if not item["found"]:
            continue

        for index, attribute in enumerate(ATTRIBUTES):

            raw = item["block"][index]

            writer.writerow([
                item["id"],
                item["name"],
                item["slot"],
                f"0x{item['offset']:X}",
                attribute,
                f"{raw:02X}",
                raw,
                raw >> 1,
                raw & 1,
            ])

# ============================================================
# VOLCADOS COMPLETOS DE 216 BYTES
# ============================================================

with hex_path.open("w", encoding="utf-8") as f:

    f.write("REGISTROS COMPLETOS - WE2009 PS3\n")
    f.write(f"Fecha: {timestamp}\n")

    for item in results:

        f.write("\n" + "=" * 65 + "\n")

        if not item["found"]:
            f.write(f"ID {item['id']}: NO ENCONTRADO\n")
            continue

        f.write(
            f"{item['name']} | ID {item['id']} | "
            f"SLOT {item['slot']}\n"
        )

        record = item["record"]

        for start in range(0, STRIDE, 16):

            chunk = record[start:start + 16]

            hex_values = " ".join(
                f"{value:02X}" for value in chunk
            )

            f.write(f"{start:04X}: {hex_values}\n")

# ============================================================
# RESUMEN EN CONSOLA
# ============================================================

print("\nRESULTADOS")
print("-" * 65)

for item in results:

    if not item["found"]:
        print(f"{item['name']} (ID {item['id']}): NO ENCONTRADO")
        continue

    print(
        f"{item['name']} | ID {item['id']} | "
        f"SLOT {item['slot']} | "
        f"OFFSET 0x{item['offset']:X}"
    )

    print("HEX:", item["block"].hex(" ").upper())
    print("DECODIFICADO:", item["decoded"])
    print("BITS:", item["low_bits"])
    print()

print("=" * 65)
print("AUDITORIA TERMINADA")
print("Archivos generados:")
print(txt_path)
print(csv_path)
print(hex_path)
print("=" * 65)