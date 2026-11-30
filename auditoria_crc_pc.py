import os
import struct
import traceback
import zlib

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LAB_INIT = os.path.join(BASE_DIR, "LAB_PES2009_EDIT01.bin")
LAB_NO_EDIT = os.path.join(BASE_DIR, "LAB_GUARDADO_SIN_CAMBIOS.bin")
LAB_EDIT_74 = os.path.join(BASE_DIR, "LAB_ATTACK_74.bin")
OUT_TXT = os.path.join(BASE_DIR, "resultado_auditoria_crc_pc.txt")


def crc32_jam(data: bytes) -> int:
    """CRC-32 sin inversión final (~zlib.crc32)."""
    return (~zlib.crc32(data)) & 0xFFFFFFFF


def audit_file_crc(label: str, path: str, log):
    if not os.path.exists(path):
        log(f"[Omitido] No existe {path}")
        return
    with open(path, "rb") as f:
        data = f.read()

    stored_bytes = data[0x108:0x10C]
    stored_le = struct.unpack("<I", stored_bytes)[0]
    stored_be = struct.unpack(">I", stored_bytes)[0]

    log("=" * 80)
    log(f"ARCHIVO: {label} ({os.path.basename(path)})")
    log(f"Bytes en 0x108..0x10B: {stored_bytes.hex(' ').upper()} | LE=0x{stored_le:08X} | BE=0x{stored_be:08X}")
    log("-" * 80)

    # Copia con 0x108..0x10B puesto a cero
    data_zero_crc = bytearray(data)
    data_zero_crc[0x108:0x10C] = b"\x00\x00\x00\x00"
    data_zero_crc = bytes(data_zero_crc)

    candidates = [
        ("0x120 -> EOF (datos desde tabla jugadores)", data[0x120:]),
        ("0x110 -> EOF", data[0x110:]),
        ("0x10C -> EOF", data[0x10C:]),
        ("0x000 -> EOF (con 0x108..0x10B = 0)", data_zero_crc),
        ("0x000 -> 0x108 (solo cabecera previa)", data[:0x108]),
        ("0x120 -> 0x120 + 6660*216 (solo tabla jugadores)", data[0x120:0x120 + 6660 * 216]),
    ]

    for desc, region in candidates:
        c_std = zlib.crc32(region) & 0xFFFFFFFF
        c_jam = crc32_jam(region)
        match_std = "<<< COINCIDE LE" if c_std == stored_le else ("<<< COINCIDE BE" if c_std == stored_be else "")
        match_jam = "<<< COINCIDE JAM LE" if c_jam == stored_le else ""
        log(f"  {desc:<48} | std=0x{c_std:08X} | inv=0x{c_jam:08X} {match_std}{match_jam}")

    log("\n  Volcado cabecera PC (0x000..0x11F):")
    for row in range(0, 0x120, 16):
        hex_str = " ".join(f"{b:02X}" for b in data[row:row + 16])
        log(f"    0x{row:03X}: {hex_str}")
    log("")


def run():
    lines = []
    def log(msg=""):
        print(msg)
        lines.append(msg)

    audit_file_crc("1. LAB_INICIAL", LAB_INIT, log)
    audit_file_crc("2. GUARDADO_SIN_CAMBIOS", LAB_NO_EDIT, log)
    audit_file_crc("3. ATTACK_74", LAB_EDIT_74, log)

    with open(OUT_TXT, "w", encoding="utf-8") as out:
        out.write("\n".join(lines))
    print(f"[OK] Informe guardado en: {OUT_TXT}")


if __name__ == "__main__":
    try:
        run()
    except Exception:
        traceback.print_exc()
    input("\nPresiona ENTER para cerrar...")
