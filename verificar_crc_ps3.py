import os
import struct
import traceback
import zlib

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PS3_BIN = os.path.join(BASE_DIR, "DATA.BIN")


def crc32_custom(data: bytes, poly: int, init: int, xorout: int, refin: bool, refout: bool) -> int:
    def reflect(val, width):
        res = 0
        for _ in range(width):
            res = (res << 1) | (val & 1)
            val >>= 1
        return res

    crc = init
    for b in data:
        if refin:
            b = reflect(b, 8)
        crc ^= (b << 24)
        for _ in range(8):
            if crc & 0x80000000:
                crc = ((crc << 1) ^ poly) & 0xFFFFFFFF
            else:
                crc = (crc << 1) & 0xFFFFFFFF
    if refout:
        crc = reflect(crc, 32)
    return (crc ^ xorout) & 0xFFFFFFFF


def run():
    with open(PS3_BIN, "rb") as f:
        data = f.read()

    stored_be = struct.unpack(">I", data[0x08:0x0C])[0]
    stored_le = struct.unpack("<I", data[0x08:0x0C])[0]
    payload = data[0x20:]  # Exactamente 0x00392DF0 = 3.747.312 bytes

    print(f"Valor almacenado en PS3 0x08..0x0B: BE=0x{stored_be:08X} | LE=0x{stored_le:08X}")
    print(f"Longitud payload (0x20 -> EOF): {len(payload)} bytes (0x{len(payload):X})\n")

    # Pruebas rápidas con zlib.crc32 (polinomio 0x04C11DB7 reflejado)
    c_std = zlib.crc32(payload) & 0xFFFFFFFF
    c_jam = (~c_std) & 0xFFFFFFFF
    c_init0 = (zlib.crc32(payload, 0xFFFFFFFF) ^ 0xFFFFFFFF) & 0xFFFFFFFF
    c_adler = zlib.adler32(payload) & 0xFFFFFFFF

    print(f"1. CRC-32 estándar (ISO-HDLC) : 0x{c_std:08X}")
    print(f"2. JAMCRC (sin xorout)        : 0x{c_jam:08X}")
    print(f"3. CRC-32 (init=0, xorout=0)  : 0x{c_init0:08X}")
    print(f"4. Adler-32                   : 0x{c_adler:08X}")

    # Variantes no reflejadas (típicas de PowerPC / PS3 / BZIP2 / POSIX)
    c_bzip2 = crc32_custom(payload, 0x04C11DB7, 0xFFFFFFFF, 0xFFFFFFFF, False, False)
    c_mpeg2 = crc32_custom(payload, 0x04C11DB7, 0xFFFFFFFF, 0x00000000, False, False)
    c_posix = crc32_custom(payload, 0x04C11DB7, 0x00000000, 0xFFFFFFFF, False, False)
    c_castagnoli = crc32_custom(payload, 0x1EDC6F41, 0xFFFFFFFF, 0xFFFFFFFF, True, True)

    print(f"5. CRC-32/BZIP2 (no reflejado): 0x{c_bzip2:08X}")
    print(f"6. CRC-32/MPEG-2              : 0x{c_mpeg2:08X}")
    print(f"7. CRC-32/POSIX (cksum)       : 0x{c_posix:08X}")
    print(f"8. CRC-32C (Castagnoli)       : 0x{c_castagnoli:08X}")


if __name__ == "__main__":
    try:
        run()
    except Exception:
        traceback.print_exc()
    input("\nPresiona ENTER para cerrar...")
