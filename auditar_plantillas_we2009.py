#!/usr/bin/env python3
# Auditor de plantillas de Winning Eleven 2009 PS3
# SOLO LECTURA: no modifica DATA.BIN.
#
# Uso:
#   python auditar_plantillas_we2009.py DATA.BIN
#
# Genera:
#   auditoria_plantillas.csv
#   auditoria_plantillas.txt

import csv
import hashlib
import struct
import sys
from pathlib import Path

ROSTER_OFFSET = 0x15F380
NUMBERS_OFFSET = 0x168000
TEAM_COUNT = 281
SLOTS_PER_TEAM = 32
ROSTER_SLOT_SIZE = 4
NUMBER_SLOT_SIZE = 1
PLAYER_ID_TO_FIND = 1739

EXPECTED_ROSTER_SIZE = TEAM_COUNT * SLOTS_PER_TEAM * ROSTER_SLOT_SIZE
EXPECTED_NUMBERS_SIZE = TEAM_COUNT * SLOTS_PER_TEAM * NUMBER_SLOT_SIZE
EXPECTED_END = NUMBERS_OFFSET + EXPECTED_NUMBERS_SIZE


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_u32_be(data: bytes, offset: int) -> int:
    return struct.unpack_from(">I", data, offset)[0]


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("DATA.BIN")
    if not path.is_file():
        raise SystemExit(
            f"No encuentro {path}\n"
            "Arrastrá DATA.BIN sobre el script o ejecutalo desde su carpeta."
        )

    data = path.read_bytes()
    if len(data) < EXPECTED_END:
        raise SystemExit(
            f"Archivo demasiado corto: {len(data):,} bytes. "
            f"Se necesitan al menos {EXPECTED_END:,} bytes "
            f"(hasta 0x{EXPECTED_END:X})."
        )

    print("=== AUDITORÍA DE PLANTILLAS WE2009 PS3 ===")
    print("Modo: SOLO LECTURA")
    print(f"Archivo: {path.resolve()}")
    print(f"Tamaño: {len(data):,} bytes")
    print(f"SHA-256: {sha256(data)}")
    print()

    matches = []
    rows = []

    for team in range(TEAM_COUNT):
        team_roster = []
        team_numbers = []

        for slot in range(SLOTS_PER_TEAM):
            roster_pos = ROSTER_OFFSET + (
                team * SLOTS_PER_TEAM + slot
            ) * ROSTER_SLOT_SIZE
            number_pos = NUMBERS_OFFSET + (
                team * SLOTS_PER_TEAM + slot
            ) * NUMBER_SLOT_SIZE

            raw_id = data[roster_pos:roster_pos + 4]
            pid = read_u32_be(data, roster_pos)
            shirt = data[number_pos]

            team_roster.append((slot, pid, raw_id.hex(" ").upper(), roster_pos))
            team_numbers.append((shirt, number_pos))

            if pid == PLAYER_ID_TO_FIND:
                matches.append({
                    "team_index": team,
                    "slot": slot,
                    "player_id": pid,
                    "raw_id": raw_id.hex(" ").upper(),
                    "shirt_raw": f"{shirt:02X}",
                    "shirt_offset": f"0x{number_pos:X}",
                    "roster_offset": f"0x{roster_pos:X}",
                })

        nonzero_ids = sum(1 for _, pid, _, _ in team_roster if pid != 0)
        all_ff_ids = sum(1 for _, pid, raw, _ in team_roster if raw == "FF FF FF FF")
        shirt_ff = sum(1 for shirt, _ in team_numbers if shirt == 0xFF)

        rows.append({
            "team_index": team,
            "nonzero_roster_values": nonzero_ids,
            "roster_FFFFFFFF_count": all_ff_ids,
            "shirt_FF_count": shirt_ff,
            "roster_hex": " | ".join(
                f"{slot:02d}:{raw}" for slot, _, raw, _ in team_roster
            ),
            "shirt_hex": " ".join(f"{shirt:02X}" for shirt, _ in team_numbers),
        })

    csv_path = path.with_name("auditoria_plantillas.csv")
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    txt_path = path.with_name("auditoria_plantillas.txt")
    with txt_path.open("w", encoding="utf-8") as f:
        f.write("AUDITORÍA DE PLANTILLAS WE2009 PS3 - SOLO LECTURA\n")
        f.write(f"Archivo: {path.resolve()}\n")
        f.write(f"Tamaño: {len(data)} bytes\n")
        f.write(f"SHA-256: {sha256(data)}\n\n")
        f.write(f"Jugador buscado: {PLAYER_ID_TO_FIND}\n")
        f.write(f"Coincidencias: {len(matches)}\n\n")
        if matches:
            for m in matches:
                f.write(
                    f"Equipo índice {m['team_index']:03d}, "
                    f"slot {m['slot']:02d}, "
                    f"ID {m['player_id']}, bytes {m['raw_id']}, "
                    f"dorsal raw 0x{m['shirt_raw']}, "
                    f"offset plantilla {m['roster_offset']}, "
                    f"offset dorsal {m['shirt_offset']}\n"
                )
        else:
            f.write("No se encontró el ID en las 281 plantillas.\n")

        f.write("\nRESUMEN POR EQUIPO\n")
        for row in rows:
            f.write(
                f"Equipo {row['team_index']:03d}: "
                f"valores roster != 0: {row['nonzero_roster_values']:02d}; "
                f"IDs FFFFFFFF: {row['roster_FFFFFFFF_count']:02d}; "
                f"dorsales FF: {row['shirt_FF_count']:02d}\n"
            )
            f.write(f"  Roster: {row['roster_hex']}\n")
            f.write(f"  Dorsales: {row['shirt_hex']}\n")

    print(f"CSV generado: {csv_path}")
    print(f"Informe generado: {txt_path}")
    print()
    print(f"ID buscado: {PLAYER_ID_TO_FIND}")
    print(f"Coincidencias: {len(matches)}")
    for m in matches:
        print(
            f"  Equipo {m['team_index']:03d}, slot {m['slot']:02d}, "
            f"ID bytes [{m['raw_id']}], dorsal raw 0x{m['shirt_raw']}, "
            f"roster {m['roster_offset']}"
        )

    print()
    print("NOTA: el script no asigna nombres a los índices de equipo,")
    print("no interpreta automáticamente los IDs cero/FFFFFFFF como vacíos")
    print("y no modifica ni recalcula el CRC de DATA.BIN.")


if __name__ == "__main__":
    main()
