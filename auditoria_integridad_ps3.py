import os
import struct
import traceback
import zlib

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PS3_BIN = os.path.join(BASE_DIR, "DATA.BIN")
OUT_TXT = os.path.join(BASE_DIR, "resultado_integridad_ps3.txt")


def run():
    if not os.path.exists(PS3_BIN):
        raise FileNotFoundError(f"No se encontró {PS3_BIN}")

    with open(PS3_BIN, "rb") as f:
        data = f.read()

    lines = []
    def log(msg=""):
        print(msg)
        lines.append(msg)

    log("=" * 80)
    log(f"AUDITORÍA DE CABECERA Y PIE DE ARCHIVO - PS3 ({os.path.basename(PS3_BIN)})")
    log(f"Tamaño total: {len(data)} bytes (0x{len(data):X})")
    log("=" * 80)

    log("\n1. PRIMEROS 32 BYTES (0x00 .. 0x1F):")
    for row in range(0, 0x20, 16):
        log(f"  0x{row:02X}: {data[row:row+16].hex(' ').upper()}")

    log("\n2. ÚLTIMOS 64 BYTES (EOF - 0x40 .. EOF):")
    start_tail = len(data) - 0x40
    for row in range(start_tail, len(data), 16):
        log(f"  0x{row:06X}: {data[row:row+16].hex(' ').upper()}")

    log("\n3. CANDIDATOS CRC-32 DE PS3 (Big Endian y Little Endian):")
    for off in range(0, 0x20, 4):
        val_be = struct.unpack(">I", data[off:off+4])
        val_le = struct.unpack("<I", data[off:off+4])
        log(f"  Cabecera 0x{off:02X}..0x{off+3:02X}: {data[off:off+4].hex(' ').upper()} | BE=0x{val_be:08X} | LE=0x{val_le:08X}")

    c_from_20 = zlib.crc32(data[0x20:]) & 0xFFFFFFFF
    c_from_04 = zlib.crc32(data[0x04:]) & 0xFFFFFFFF
    c_from_08 = zlib.crc32(data[0x08:]) & 0xFFFFFFFF
    log(f"\n  CRC-32(0x20 -> EOF) = 0x{c_from_20:08X} (inv=0x{(~c_from_20)&0xFFFFFFFF:08X})")
    log(f"  CRC-32(0x04 -> EOF) = 0x{c_from_04:08X} (inv=0x{(~c_from_04)&0xFFFFFFFF:08X})")
    log(f"  CRC-32(0x08 -> EOF) = 0x{c_from_08:08X} (inv=0x{(~c_from_08)&0xFFFFFFFF:08X})")

    with open(OUT_TXT, "w", encoding="utf-8") as out:
        out.write("\n".join(lines))
    print(f"\n[OK] Informe guardado en: {OUT_TXT}")


if __name__ == "__main__":
    try:
        run()
    except Exception:
        traceback.print_exc()
    input("\nPresiona ENTER para cerrar...")
