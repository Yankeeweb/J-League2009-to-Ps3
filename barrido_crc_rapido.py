import os
import struct
import traceback
import zlib

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PS3_BIN = os.path.join(BASE_DIR, "DATA.BIN")
OUT_TXT = os.path.join(BASE_DIR, "resultado_barrido_crc.txt")


def run():
    lines = []
    def log(msg=""):
        print(msg)
        lines.append(msg)

    with open(PS3_BIN, "rb") as f:
        data = f.read()

    stored_be = struct.unpack(">I", data[0x08:0x0C])[0]
    stored_le = struct.unpack("<I", data[0x08:0x0C])[0]
    log(f"Objetivo PS3 -> BE: 0x{stored_be:08X} | LE: 0x{stored_le:08X}\n")

    zero_crc = bytearray(data)
    zero_crc[0x08:0x0C] = b"\x00\x00\x00\x00"
    zero_crc = bytes(zero_crc)

    ff_crc = bytearray(data)
    ff_crc[0x08:0x0C] = b"\xFF\xFF\xFF\xFF"
    ff_crc = bytes(ff_crc)

    ranges = [
        ("0x00 -> EOF (con 0x08..0x0B = 0x00)", zero_crc),
        ("0x00 -> EOF (con 0x08..0x0B = 0xFF)", ff_crc),
        ("0x0C -> EOF", data[0x0C:]),
        ("0x10 -> EOF", data[0x10:]),
        ("0x20 -> EOF", data[0x20:]),
        ("0x20 -> 0x15F380 (solo 6660 jugadores)", data[0x20:0x15F380]),
        ("0x20 -> 0x168000 (jugadores + plantillas)", data[0x20:0x168000]),
        ("0x20 -> 0x16A320 (jugadores + plantillas + dorsales)", data[0x20:0x16A320]),
    ]

    for label, buf in ranges:
        c1 = zlib.crc32(buf) & 0xFFFFFFFF
        c2 = (~c1) & 0xFFFFFFFF
        c3 = (zlib.crc32(buf, 0xFFFFFFFF) ^ 0xFFFFFFFF) & 0xFFFFFFFF
        hit = ""
        if stored_be in (c1, c2, c3) or stored_le in (c1, c2, c3):
            hit = "  <--- ¡COINCIDENCIA EXACTA!"
        log(f"{label:<52} | std=0x{c1:08X} | jam=0x{c2:08X} | init0=0x{c3:08X}{hit}")

    with open(OUT_TXT, "w", encoding="utf-8") as out:
        out.write("\n".join(lines))
    print(f"\n[OK] Guardado en: {OUT_TXT}")


if __name__ == "__main__":
    try:
        run()
    except Exception:
        traceback.print_exc()
    input("\nPresiona ENTER para cerrar...")
