#!/usr/bin/env python3
# Auditoría Prueba C - PES 2009
# SOLO LECTURA: no modifica ninguno de los archivos de entrada.
#
# Colocá este script en la misma carpeta que:
#   LAB_PES2009_EDIT01.bin
#   LAB_GUARDADO_SIN_CAMBIOS.bin
#   LAB_ATTACK_74.bin
#
# Ejecutar:
#   py auditoria_prueba_c.py

from pathlib import Path
import hashlib
import zlib
import sys

BASE_DIR = Path(__file__).resolve().parent

FILES = {
    "BASE": BASE_DIR / "LAB_PES2009_EDIT01.bin",
    "GUARDADO": BASE_DIR / "LAB_GUARDADO_SIN_CAMBIOS.bin",
    "ATTACK74": BASE_DIR / "LAB_ATTACK_74.bin",
}

HEADER_CRC_OFFSET = 0x108
HEADER_CRC_SIZE = 4

# Estructura ya observada en Prueba B/C
PC_PLAYER_BASE = 0x120
PLAYER_STRIDE = 0xD8
PLAYER_COUNT = 6660
PLAYER_ID_OFFSET = 0x00
ATTACK_OFFSET = 0x76
SIDE_EFFECT_OFFSETS = (0x70, 0x71, 0x96)


def read_file(path):
    if not path.is_file():
        raise FileNotFoundError(f"No se encontró: {path}")
    return path.read_bytes()


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def u32_values(data, offset):
    raw = data[offset:offset + 4]
    if len(raw) != 4:
        return raw.hex(" "), None, None
    return raw.hex(" ").upper(), int.from_bytes(raw, "little"), int.from_bytes(raw, "big")


def diff_ranges(a, b):
    if len(a) != len(b):
        print(f"  ATENCIÓN: tamaños distintos ({len(a)} vs {len(b)} bytes).")
    limit = min(len(a), len(b))
    diffs = [i for i in range(limit) if a[i] != b[i]]
    ranges = []
    if diffs:
        start = prev = diffs[0]
        for pos in diffs[1:]:
            if pos == prev + 1:
                prev = pos
            else:
                ranges.append((start, prev))
                start = prev = pos
        ranges.append((start, prev))
    return diffs, ranges


def print_diffs(label, a, b):
    print(f"\n{label}")
    diffs, ranges = diff_ranges(a, b)
    print(f"  Bytes diferentes: {len(diffs)}")
    print(f"  Bloques contiguos: {len(ranges)}")
    for start, end in ranges:
        print(f"  0x{start:06X}-0x{end:06X} ({end-start+1} byte(s))")
        # Mostrar hasta 32 bytes por bloque para evitar informes gigantes.
        stop = min(end + 1, start + 32)
        for pos in range(start, stop):
            print(f"    0x{pos:06X}: {a[pos]:02X} -> {b[pos]:02X}")
        if end - start + 1 > 32:
            print(f"    ... ({end-start+1-32} bytes omitidos)")
    return diffs


def player_slot_for_offset(offset):
    if offset < PC_PLAYER_BASE:
        return None
    rel = offset - PC_PLAYER_BASE
    slot = rel // PLAYER_STRIDE
    within = rel % PLAYER_STRIDE
    if 0 <= slot < PLAYER_COUNT:
        return slot, within
    return None


def describe_offset(offset):
    player = player_slot_for_offset(offset)
    if player:
        slot, within = player
        return f"jugador slot {slot + 1}, registro +0x{within:02X}"
    if 0x100 <= offset < PC_PLAYER_BASE:
        return "cabecera del archivo"
    return "fuera de la zona de jugadores identificada"


def report_crc_tests(data, label):
    print(f"\nCRC-32 exploratorio: {label}")
    raw = data[HEADER_CRC_OFFSET:HEADER_CRC_OFFSET + 4]
    if len(raw) == 4:
        print(f"  Campo candidato @0x{HEADER_CRC_OFFSET:X}: {raw.hex(' ').upper()}")
        print(f"  Interpretación LE: 0x{int.from_bytes(raw, 'little'):08X}")
        print(f"  Interpretación BE: 0x{int.from_bytes(raw, 'big'):08X}")
    else:
        print("  No hay 4 bytes disponibles en el offset candidato.")
        return

    # Se prueban coberturas habituales. Que coincida sería evidencia,
    # no prueba definitiva de que el formato use exactamente ese algoritmo.
    ranges = [
        ("archivo completo", 0, len(data)),
        ("desde 0x100 hasta el final", 0x100, len(data)),
        ("desde 0x120 (inicio de jugadores) hasta el final", 0x120, len(data)),
        ("cabecera 0x000-0x107", 0, 0x108),
        ("desde 0x10C hasta el final (excluye campo candidato)", 0x10C, len(data)),
        ("desde 0x120 hasta el final (datos de jugadores)", 0x120, len(data)),
    ]

    stored_le = int.from_bytes(raw, "little")
    stored_be = int.from_bytes(raw, "big")
    matches = []
    for name, start, end in ranges:
        if start > len(data):
            continue
        chunk = data[start:min(end, len(data))]
        crc = zlib.crc32(chunk) & 0xFFFFFFFF
        print(f"  zlib.crc32 {name}: 0x{crc:08X}")
        if crc in (stored_le, stored_be):
            matches.append((name, crc))
    if matches:
        print("  COINCIDENCIA con el campo candidato:")
        for name, crc in matches:
            print(f"    {name}: 0x{crc:08X}")
    else:
        print("  Sin coincidencia en estas coberturas estándar.")
        print("  Esto NO descarta CRC: podrían variar algoritmo, rango, orden o inicialización.")


def main():
    print("=" * 72)
    print("AUDITORÍA PRUEBA C - PES 2009 (SOLO LECTURA)")
    print("=" * 72)
    print(f"Carpeta: {BASE_DIR}")

    contents = {}
    for key, path in FILES.items():
        contents[key] = read_file(path)
        data = contents[key]
        print(f"\n{key}: {path.name}")
        print(f"  Tamaño: {len(data):,} bytes")
        print(f"  SHA-256: {sha256(data)}")

    base = contents["BASE"]
    saved = contents["GUARDADO"]
    attack = contents["ATTACK74"]

    if not (len(base) == len(saved) == len(attack)):
        print("\nERROR: los tres archivos no tienen el mismo tamaño.")
        print("No se continúa con comparaciones posicionales completas.")
        return 2

    print_diffs("PASO 1 - BASE -> GUARDADO SIN CAMBIOS", base, saved)
    print_diffs("PASO 2 - GUARDADO SIN CAMBIOS -> ATTACK 74", saved, attack)

    print("\nDETALLE DE CAMBIOS EN LOS BYTES DE CABECERA")
    for key, data in contents.items():
        raw, le, be = u32_values(data, HEADER_CRC_OFFSET)
        print(f"  {key}: {raw} | LE={le!r} | BE={be!r}")

    print("\nANÁLISIS DE CAMBIOS EN ATTACK 74")
    _, ranges = diff_ranges(saved, attack)
    all_changed = [pos for start, end in ranges for pos in range(start, end + 1)]
    record_changes = [p for p in all_changed if p >= PC_PLAYER_BASE]
    for pos in record_changes:
        player = player_slot_for_offset(pos)
        old, new = saved[pos], attack[pos]
        if player:
            slot, within = player
            extra = f"slot {slot + 1}, +0x{within:02X}"
            if within == ATTACK_OFFSET:
                extra += " (Attack)"
            elif within in SIDE_EFFECT_OFFSETS:
                extra += " (byte lateral a investigar)"
        else:
            extra = describe_offset(pos)
        print(f"  0x{pos:06X}: {old:02X} -> {new:02X} | {extra}")

    # Comprobación puntual de la rotación inversa para Attack.
    target = PC_PLAYER_BASE + ATTACK_OFFSET
    if target < len(saved):
        pc_byte = attack[target]
        ps3_candidate = ((pc_byte << 1) | (pc_byte >> 7)) & 0xFF
        print("\nPRUEBA DE ROTACIÓN INVERSA PARA ATTACK")
        print(f"  Byte PC guardado en +0x{ATTACK_OFFSET:02X}: 0x{pc_byte:02X}")
        print(f"  ROL1 candidato hacia PS3: 0x{ps3_candidate:02X}")
        print(f"  Valor estadístico PC (7 bits): {pc_byte & 0x7F}")
        print("  Esta operación solo verifica la transformación del byte observado;")
        print("  no demuestra por sí sola el significado del bit de bandera.")

    for key, data in contents.items():
        report_crc_tests(data, key)

    print("\nCONCLUSIÓN AUTOMÁTICA")
    print("  - Los archivos originales no fueron modificados.")
    print("  - Los CRC calculados son pruebas exploratorias, no identificación definitiva.")
    print("  - Revisar especialmente los cambios +0x70, +0x71 y +0x96 del registro.")
    print("  - No trasladar esos efectos secundarios al DATA.BIN de PS3 sin validarlos.")
    print("\nAuditoría terminada.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except FileNotFoundError as exc:
        print(f"\nERROR: {exc}")
        print("Poné los tres BIN junto al script y volvé a ejecutarlo.")
        raise SystemExit(1)
