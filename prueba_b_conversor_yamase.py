import os
import shutil
import struct
import traceback

# ============================================================
# CONFIGURACIÓN DE LA PRUEBA B
# ============================================================
DRY_RUN = False        # True = simulación pura sin escritura; False = genera laboratorio
WRITE_REPORT = False  # True = guarda simulacion_prueba_b.txt; False = solo consola

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PS3_BIN = os.path.join(BASE_DIR, "DATA.BIN")
PC_BASE_BIN = os.path.join(BASE_DIR, "PES2009_EDIT01.bin")
PC_LAB_BIN = os.path.join(BASE_DIR, "LAB_PES2009_EDIT01.bin")
REPORT_TXT = os.path.join(BASE_DIR, "simulacion_prueba_b.txt")

PS3_PLAYERS_OFFSET = 0x20
PC_PLAYERS_OFFSET = 0x120
RECORD_SIZE = 0xD8  # 216 bytes
TOTAL_SLOTS = 6660
TARGET_ID = 9       # YAMASE (caso controlado de prueba)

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


def ror8(val: int, bits: int) -> int:
    """Rotación circular a la derecha sobre 8 bits."""
    bits &= 7
    return ((val >> bits) | ((val << (8 - bits)) & 0xFF)) & 0xFF


def find_player_by_id(path: str, base_offset: int, endian: str, target_id: int):
    if not os.path.exists(path):
        raise FileNotFoundError(f"Archivo no encontrado: {path}")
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


def build_pc_record_conservative(ps3_rec: bytes, pc_orig_rec: bytes, target_id: int) -> bytes:
    """
    Construye el registro PC conservando intactos los campos no confirmados
    de pc_orig_rec y aplicando únicamente las transformaciones verificadas.
    """
    buf = bytearray(pc_orig_rec)

    # 1. PlayerID (+0x00..+0x03): BE -> LE
    pid = struct.unpack(">I", ps3_rec[0x00:0x04])[0]
    buf[0x00:0x04] = struct.pack("<I", pid)

    # 2. Cadenas de texto (+0x04..+0x6F): copia directa
    buf[0x04:0x70] = ps3_rec[0x04:0x70]

    # 3. Nacionalidad / Índice (+0x70..+0x71): BE -> LE
    nat = struct.unpack(">H", ps3_rec[0x70:0x72])[0]
    buf[0x70:0x72] = struct.pack("<H", nat)

    # [+0x72..+0x75] SE CONSERVAN INTACTOS DE PC

    # 4. 26 Estadísticas + 26 LSB (+0x76..+0x8F): ROR 1
    for i in range(26):
        buf[0x76 + i] = ror8(ps3_rec[0x76 + i], 1)

    # [+0x90..+0x9B] SE CONSERVAN INTACTOS DE PC

    # 5. Altura (+0x9C): ROR 2 | Peso (+0x9D): ROR 1
    buf[0x9C] = ror8(ps3_rec[0x9C], 2)
    buf[0x9D] = ror8(ps3_rec[0x9D], 1)

    # [+0x9E..+0x9F] SE CONSERVAN INTACTOS DE PC

    # 6. FaceID (+0xA0..+0xA1) y HairID (+0xA2..+0xA3):
    # Limitado estrictamente al caso controlado YAMASE (ID 9, modo facial especial 0x86)
    if target_id == 9 and ps3_rec[0x9F] == 0x86:
        idx_a0 = (struct.unpack(">H", ps3_rec[0xA0:0xA2])[0] >> 5) & 0x07FF
        idx_a2 = (struct.unpack(">H", ps3_rec[0xA2:0xA4])[0] >> 5) & 0x07FF

        pc_a0_high = struct.unpack("<H", pc_orig_rec[0xA0:0xA2])[0] & 0xF800
        pc_a2_high = struct.unpack("<H", pc_orig_rec[0xA2:0xA4])[0] & 0xF800

        buf[0xA0:0xA2] = struct.pack("<H", pc_a0_high | idx_a0)
        buf[0xA2:0xA4] = struct.pack("<H", pc_a2_high | idx_a2)

    # [+0xA4..+0xD7] SE CONSERVAN INTACTOS DE PC

    pc_new_rec = bytes(buf)

    # Verificaciones estrictas de conservación de bloques no convertidos
    assert pc_new_rec[0x72:0x76] == pc_orig_rec[0x72:0x76], "Error: se alteró +0x72..+0x75"
    assert pc_new_rec[0x90:0x9C] == pc_orig_rec[0x90:0x9C], "Error: se alteró +0x90..+0x9B"
    assert pc_new_rec[0x9E:0xA0] == pc_orig_rec[0x9E:0xA0], "Error: se alteró +0x9E..+0x9F"
    assert pc_new_rec[0xA4:0xD8] == pc_orig_rec[0xA4:0xD8], "Error: se alteró +0xA4..+0xD7"
    assert len(pc_new_rec) == RECORD_SIZE, "Error: longitud distinta de 216 bytes"

    return pc_new_rec


def run_prueba_b():
    lines = []

    def log(msg=""):
        print(msg)
        lines.append(msg)

    ps3_slot, ps3_off, ps3_rec = find_player_by_id(PS3_BIN, PS3_PLAYERS_OFFSET, ">", TARGET_ID)
    pc_slot, pc_off, pc_orig_rec = find_player_by_id(PC_BASE_BIN, PC_PLAYERS_OFFSET, "<", TARGET_ID)

    # Verificaciones estrictas de identidad y longitud
    assert ps3_slot is not None, f"No se encontró ID {TARGET_ID} en PS3"
    assert pc_slot is not None, f"No se encontró ID {TARGET_ID} en PC"
    assert ps3_rec is not None and len(ps3_rec) == RECORD_SIZE, "Registro PS3 inválido"
    assert pc_orig_rec is not None and len(pc_orig_rec) == RECORD_SIZE, "Registro PC inválido"
    assert struct.unpack(">I", ps3_rec[0:4])[0] == TARGET_ID, "ID PS3 no coincide"
    assert struct.unpack("<I", pc_orig_rec[0:4])[0] == TARGET_ID, "ID PC no coincide"

    ps3_name = ps3_rec[0x32:0x60].split(b"\x00", 1)[0].decode("utf-8", errors="replace")
    pc_name = pc_orig_rec[0x32:0x60].split(b"\x00", 1)[0].decode("utf-8", errors="replace")

    modo_str = "SIMULACIÓN PURA (SIN ESCRITURA)" if DRY_RUN else "ESCRITURA EN LABORATORIO"
    log("=" * 80)
    log(f"PRUEBA B - CONVERSOR CONSERVADOR PS3 -> PC | MODO: {modo_str}")
    log("=" * 80)
    log(f"PS3: Slot {ps3_slot} (0x{ps3_off:X}) | ID={TARGET_ID} | Name='{ps3_name}'")
    log(f"PC : Slot {pc_slot} (0x{pc_off:X}) | ID={TARGET_ID} | Name='{pc_name}'")

    pc_new_rec = build_pc_record_conservative(ps3_rec, pc_orig_rec, TARGET_ID)

    log("\n1. RESUMEN DE CAMBIOS EN EL REGISTRO PC (pc_orig -> pc_new)")
    log("-" * 80)
    changed_count = 0
    for i in range(RECORD_SIZE):
        if pc_orig_rec[i] != pc_new_rec[i]:
            changed_count += 1
            desc = ""
            if 0x32 <= i <= 0x5F:
                c_old = chr(pc_orig_rec[i]) if 32 <= pc_orig_rec[i] < 127 else "."
                c_new = chr(pc_new_rec[i]) if 32 <= pc_new_rec[i] < 127 else "."
                desc = f"Name ('{c_old}' -> '{c_new}')"
            elif 0x76 <= i <= 0x8F:
                stat = STATS_PS3_ORDER[i - 0x76]
                desc = f"Stat[{stat}]: {pc_orig_rec[i] & 0x7F} -> {pc_new_rec[i] & 0x7F}"
            log(f"  +0x{i:02X}: 0x{pc_orig_rec[i]:02X} -> 0x{pc_new_rec[i]:02X} | {desc}")

    if changed_count == 0:
        log("  (Ningún byte difería en los campos mapeados)")
    else:
        log(f"\nTotal de bytes modificados en el registro: {changed_count} de 216.")

    log("\n2. VERIFICACIÓN DE BLOQUES NO TOCADOS (CONSERVADOS DE PC)")
    log("-" * 80)
    log(f"  +0x70..+0x75 (Nac/Pos)  : {pc_new_rec[0x70:0x76].hex(' ').upper()}")
    log(f"  +0x90..+0x9B (Edad/Pie) : {pc_new_rec[0x90:0x9C].hex(' ').upper()}")
    log(f"  +0x9C..+0x9F (Fis/Face) : {pc_new_rec[0x9C:0xA0].hex(' ').upper()}")
    log(f"  +0xA0..+0xA3 (Face/Hair): {pc_new_rec[0xA0:0xA4].hex(' ').upper()}")
    log(f"  +0xA4..+0xD7 (Aparienc.): {pc_new_rec[0xA4:0xD8].hex(' ').upper()}")

    if not DRY_RUN:
        if os.path.exists(PC_LAB_BIN):
            raise FileExistsError(
                f"Ya existe {PC_LAB_BIN}. Renómbralo o elimínalo manualmente antes de escribir."
            )
        shutil.copyfile(PC_BASE_BIN, PC_LAB_BIN)
        with open(PC_LAB_BIN, "r+b") as f:
            f.seek(pc_off)
            f.write(pc_new_rec)

        orig_size = os.path.getsize(PC_BASE_BIN)
        lab_size = os.path.getsize(PC_LAB_BIN)
        assert orig_size == lab_size, "Error: el tamaño del archivo cambió."
        log(f"\n[ESCRITURA OK] Generado {PC_LAB_BIN} ({lab_size} bytes, idéntico al original).")
    else:
        log("\n[SIMULACIÓN COMPLETADA] No se escribió ningún archivo en disco.")

    if WRITE_REPORT:
        with open(REPORT_TXT, "w", encoding="utf-8") as out:
            out.write("\n".join(lines))
        print(f"\nInforme guardado en: {REPORT_TXT}")


if __name__ == "__main__":
    try:
        run_prueba_b()
    except Exception:
        traceback.print_exc()
    input("\nPresiona ENTER para cerrar...")
