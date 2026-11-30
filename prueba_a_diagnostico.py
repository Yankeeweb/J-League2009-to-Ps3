import os
import struct
import sys
import traceback

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PS3_BIN = os.path.join(BASE_DIR, "DATA.BIN")
PC_BIN = os.path.join(BASE_DIR, "PES2009_EDIT01.bin")
OUT_TXT = os.path.join(BASE_DIR, "resultado_prueba_a.txt")

PS3_PLAYERS_OFFSET = 0x20
PC_PLAYERS_OFFSET = 0x120
RECORD_SIZE = 0xD8  # 216 bytes
TOTAL_SLOTS = 6660
TARGET_ID = 9       # YAMASE

STATS_PS3_ORDER = [
    "Attack", "Defence", "BodyBalance", "Stamina",
    "Top Speed", "Acceleration", "Response", "Agility",
    "Dribble Acc", "Dribble Speed", "S Pass Acc", "S Pass Speed",
    "L Pass Acc", "L Pass Speed", "Shot Acc", "Shot Power",
    "Shot Technique", "FK Acc", "Swerve", "Heading",
    "Jump",
    "Teamwork",       # +0x8B
    "Technique",      # +0x8C
    "Aggression",     # +0x8D
    "Mentality",      # +0x8E
    "GK Skills",      # +0x8F
]

OF140_YAMASE = {
    "Attack": 73, "Defence": 58, "BodyBalance": 69, "Stamina": 79,
    "Top Speed": 76, "Acceleration": 78, "Response": 77, "Agility": 80,
    "Dribble Acc": 81, "Dribble Speed": 80, "S Pass Acc": 80, "S Pass Speed": 71,
    "L Pass Acc": 78, "L Pass Speed": 73, "Shot Acc": 73, "Shot Power": 77,
    "Shot Technique": 76, "FK Acc": 77, "Swerve": 78, "Heading": 71,
    "Jump": 73, "Teamwork": 72, "Technique": 82, "Aggression": 80,
    "Mentality": 70, "GK Skills": 50
}


def find_player_by_id(path: str, base_offset: int, endian: str, target_id: int):
    if not os.path.exists(path):
        raise FileNotFoundError(f"No se encuentra el archivo: {path}")
    file_size = os.path.getsize(path)
    fmt = f"{endian}I"
    with open(path, "rb") as f:
        for slot in range(TOTAL_SLOTS):
            offset = base_offset + slot * RECORD_SIZE
            if offset + RECORD_SIZE > file_size:
                break
            f.seek(offset)
            rec = f.read(RECORD_SIZE)
            pid = struct.unpack(fmt, rec[0x00:0x04])[0]
            if pid == target_id:
                return slot, offset, rec
    return None, None, None


def test_encodings(raw_bytes: bytes) -> dict:
    trimmed_1 = raw_bytes.split(b"\x00", 1)[0]
    trimmed_2 = raw_bytes.split(b"\x00\x00", 1)[0]
    results = {}
    for enc, buf in [("UTF-8", trimmed_1), ("Shift-JIS", trimmed_1), ("UTF-16LE", trimmed_2)]:
        try:
            results[enc] = buf.decode(enc)
        except Exception as e:
            results[enc] = f"<Error: {e}>"
    return results


def run_prueba_a():
    lines = []
    def log(msg=""):
        print(msg)
        lines.append(msg)

    ps3_slot, ps3_off, ps3_rec = find_player_by_id(PS3_BIN, PS3_PLAYERS_OFFSET, ">", TARGET_ID)
    pc_slot, pc_off, pc_rec = find_player_by_id(PC_BIN, PC_PLAYERS_OFFSET, "<", TARGET_ID)

    if ps3_rec is None or pc_rec is None:
        log(f"No se encontró PlayerID {TARGET_ID} en alguno de los archivos.")
        log(f"PS3 encontrado: {ps3_rec is not None} | PC encontrado: {pc_rec is not None}")
    else:
        log("=" * 80)
        log(f"PRUEBA A - DIAGNÓSTICO DE SOLO LECTURA (PlayerID {TARGET_ID} - YAMASE)")
        log("=" * 80)
        log(f"PS3 -> Slot: {ps3_slot} | Offset: 0x{ps3_off:X}")
        log(f"PC  -> Slot: {pc_slot} | Offset: 0x{pc_off:X}")

        log("\n1. ANÁLISIS DE CADENAS DE TEXTO (+0x04..+0x6F)")
        log("-" * 80)
        log(f"PS3 +0x04..+0x31 (JP): {test_encodings(ps3_rec[0x04:0x32])}")
        log(f"PC  +0x04..+0x31 (JP): {test_encodings(pc_rec[0x04:0x32])}")
        log(f"PC  +0x04..+0x31 HEX : {pc_rec[0x04:0x32].hex(' ').upper()}")

        ps3_name = ps3_rec[0x32:0x60].split(b"\x00", 1)[0].decode("utf-8", errors="replace")
        pc_name = pc_rec[0x32:0x60].split(b"\x00", 1)[0].decode("utf-8", errors="replace")
        ps3_shirt = ps3_rec[0x60:0x70].split(b"\x00", 1)[0].decode("ascii", errors="replace")
        pc_shirt = pc_rec[0x60:0x70].split(b"\x00", 1)[0].decode("ascii", errors="replace")
        log(f"PS3 Name='{ps3_name}' | Shirt='{ps3_shirt}'")
        log(f"PC  Name='{pc_name}' | Shirt='{pc_shirt}'")

        log("\n2. VOLCADO HEXADECIMAL COMPLETO (216 BYTES) - PS3 vs PC")
        log("-" * 80)
        for row in range(0, RECORD_SIZE, 16):
            ps3_hex = " ".join(f"{b:02X}" for b in ps3_rec[row:row + 16])
            pc_hex = " ".join(f"{b:02X}" for b in pc_rec[row:row + 16])
            log(f"+0x{row:02X} | PS3: {ps3_hex:<47} | PC: {pc_hex}")

        log("\n3. COTEJO DE +0x76..+0x8F CONTRA OF140.csv")
        log("-" * 80)
        log(f"{'Offset':<6} | {'Atributo':<15} | {'OF140':<5} | {'PS3 Hex (>>1)':<14} | {'PC Hex (Dec)':<14} | {'PC (>>1)'}")
        for i, stat in enumerate(STATS_PS3_ORDER):
            off = 0x76 + i
            b_ps3 = ps3_rec[off]
            b_pc = pc_rec[off]
            of_val = OF140_YAMASE[stat]
            log(
                f"+0x{off:02X}  | {stat:<15} | {of_val:<5} | "
                f"0x{b_ps3:02X} ({b_ps3 >> 1:2d})     | "
                f"0x{b_pc:02X} ({b_pc:3d})     | {b_pc >> 1}"
            )

    with open(OUT_TXT, "w", encoding="utf-8") as out:
        out.write("\n".join(lines))
    print(f"\n[OK] Resultado guardado en: {OUT_TXT}")


if __name__ == "__main__":
    try:
        run_prueba_a()
    except Exception:
        traceback.print_exc()
    input("\nPresiona ENTER para cerrar esta ventana...")
