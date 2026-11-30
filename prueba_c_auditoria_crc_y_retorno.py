import os
import traceback

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_TXT = os.path.join(BASE_DIR, "resultado_prueba_c.txt")

PC_PLAYERS_OFFSET = 0x120
RECORD_SIZE = 0xD8
TARGET_SLOT = 1


def rol8(val: int, bits: int) -> int:
    bits &= 7
    return (((val << bits) & 0xFF) | (val >> (8 - bits))) & 0xFF


def list_bin_files(folder: str) -> list:
    files = []
    for fn in sorted(os.listdir(folder)):
        full_path = os.path.join(folder, fn)
        if os.path.isfile(full_path) and fn.lower().endswith(".bin"):
            files.append((fn, full_path, os.path.getsize(full_path)))
    return files


def select_file(prompt_title: str, bin_files: list) -> tuple:
    while True:
        choice = input(f"\n{prompt_title} (ingresá el número y presioná ENTER): ").strip()
        if choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(bin_files):
                fn, full_path, _ = bin_files[idx]
                print(f"  -> Seleccionado: {fn}")
                return fn, full_path
        print("  [Error] Número inválido. Probá de nuevo.")


def run_prueba_c():
    bin_files = list_bin_files(BASE_DIR)

    if len(bin_files) < 2:
        print(f"Se encontraron menos de 2 archivos .bin en: {BASE_DIR}")
        return

    print("=" * 80)
    print("ARCHIVOS .BIN DETECTADOS EN LA CARPETA")
    print("=" * 80)
    for idx, (fn, _, size) in enumerate(bin_files, start=1):
        print(f"  [{idx}] {fn}  ({size:,} bytes)")

    name_init, path_init = select_file("1. Elegí el archivo LAB INICIAL (generado por Prueba B)", bin_files)
    name_no_edit, path_no_edit = select_file("2. Elegí el archivo GUARDADO SIN CAMBIOS (desde el editor)", bin_files)
    name_edit_74, path_edit_74 = select_file("3. Elegí el archivo CON ATTACK = 74 (desde el editor)", bin_files)

    lines = []

    def log(msg=""):
        print(msg)
        lines.append(msg)

    def compare_full(label: str, fname_a: str, path_a: str, fname_b: str, path_b: str):
        with open(path_a, "rb") as fa, open(path_b, "rb") as fb:
            da = fa.read()
            db = fb.read()

        log("\n" + "=" * 80)
        log(f"COMPARACIÓN COMPLETA: {label}")
        log(f"Archivo A: {fname_a} ({len(da)} bytes)")
        log(f"Archivo B: {fname_b} ({len(db)} bytes)")
        if len(da) != len(db):
            log(f"[ALERTA] Diferencia de tamaño: {len(db) - len(da):+d} bytes")
        log("=" * 80)

        limit = min(len(da), len(db))
        diffs = [(i, da[i], db[i]) for i in range(limit) if da[i] != db[i]]
        log(f"Total de bytes diferentes (en rango común): {len(diffs)}")
        for off, ba, bb in diffs:
            if off < 0x120:
                zona = "Cabecera PC"
            elif 0x120 <= off < 0x120 + 6660 * 0xD8:
                slot = (off - 0x120) // 0xD8
                rel = (off - 0x120) % 0xD8
                zona = f"Jugadores (Slot {slot}, +0x{rel:02X})"
            else:
                zona = "Área auxiliar / Pie"
            log(f"  Offset 0x{off:06X}: 0x{ba:02X} -> 0x{bb:02X} | {zona}")

    compare_full("PASO 1: LAB INICIAL vs GUARDADO SIN CAMBIOS", name_init, path_init, name_no_edit, path_no_edit)
    compare_full("PASO 2: GUARDADO SIN CAMBIOS vs ATTACK 74", name_no_edit, path_no_edit, name_edit_74, path_edit_74)

    with open(path_edit_74, "rb") as f:
        f.seek(PC_PLAYERS_OFFSET + TARGET_SLOT * RECORD_SIZE)
        rec_pc = f.read(RECORD_SIZE)

    b_pc_attack = rec_pc[0x76]
    b_ps3_attack = rol8(b_pc_attack, 1)

    log("\n" + "=" * 80)
    log("PASO 3: VERIFICACIÓN DE RETORNO PC -> PS3 (YAMASE +0x76 Attack)")
    log("=" * 80)
    log(f"  Byte PC (+0x76)           : 0x{b_pc_attack:02X} (stat={b_pc_attack & 0x7F}, MSB={b_pc_attack >> 7})")
    log(f"  Byte PS3 (ROL 1)          : 0x{b_ps3_attack:02X} (stat={b_ps3_attack >> 1}, LSB={b_ps3_attack & 1})")
    log(f"  Coincide con hipótesis 0x4A -> 0x94: {b_pc_attack == 0x4A and b_ps3_attack == 0x94}")

    with open(OUT_TXT, "w", encoding="utf-8") as out:
        out.write("\n".join(lines))
    print(f"\n[OK] Resultado completo guardado en: {OUT_TXT}")


if __name__ == "__main__":
    try:
        run_prueba_c()
    except Exception:
        traceback.print_exc()
    input("\nPresiona ENTER para cerrar...")
