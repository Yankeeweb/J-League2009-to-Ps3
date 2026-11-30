import os
import struct
import traceback
import zlib

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PS3_ORIG = os.path.join(BASE_DIR, "DATA.BIN")
PC_EDITED = os.path.join(BASE_DIR, "LAB_ATTACK_74.bin")
PS3_REBUILT = os.path.join(BASE_DIR, "LAB_DATA_PS3_CRC_OK.BIN")

PS3_PLAYERS_OFFSET = 0x20
PC_PLAYERS_OFFSET = 0x120
RECORD_SIZE = 0xD8
TARGET_SLOT = 1
TARGET_ID = 9


def rol8(val: int, bits: int) -> int:
    bits &= 7
    return (((val << bits) & 0xFF) | (val >> (8 - bits))) & 0xFF


def compute_ps3_crc32(buf: bytearray) -> int:
    temp = bytearray(buf)
    temp[0x08:0x0C] = b"\x00\x00\x00\x00"
    return zlib.crc32(temp) & 0xFFFFFFFF


def run_prueba_d():
    if os.path.exists(PS3_REBUILT):
        raise FileExistsError(f"Ya existe {PS3_REBUILT}. Renómbralo o elimínalo antes.")

    with open(PS3_ORIG, "rb") as f:
        ps3_data = bytearray(f.read())

    # 1. Verificar integridad del DATA.BIN original antes de empezar
    orig_crc_stored = struct.unpack(">I", ps3_data[0x08:0x0C])[0]
    orig_crc_calc = compute_ps3_crc32(ps3_data)
    assert orig_crc_stored == orig_crc_calc, (
        f"El DATA.BIN original no pasa la verificación CRC-32: "
        f"0x{orig_crc_stored:08X} != 0x{orig_crc_calc:08X}"
    )

    # 2. Leer el cambio de Attack desde LAB_ATTACK_74.bin
    with open(PC_EDITED, "rb") as f:
        f.seek(PC_PLAYERS_OFFSET + TARGET_SLOT * RECORD_SIZE)
        pc_rec = f.read(RECORD_SIZE)

    assert struct.unpack("<I", pc_rec[0:4])[0] == TARGET_ID, "ID inesperado en PC"
    pc_attack_byte = pc_rec[0x76]
    ps3_attack_byte = rol8(pc_attack_byte, 1)

    ps3_rec_offset = PS3_PLAYERS_OFFSET + TARGET_SLOT * RECORD_SIZE
    assert struct.unpack(">I", ps3_data[ps3_rec_offset:ps3_rec_offset + 4])[0] == TARGET_ID, "ID inesperado en PS3"

    # 3. Aplicar exclusivamente el byte convertido de Attack (+0x76)
    ps3_data[ps3_rec_offset + 0x76] = ps3_attack_byte

    # 4. Recalcular y escribir el nuevo CRC-32 en Big Endian en 0x08..0x0B
    new_crc = compute_ps3_crc32(ps3_data)
    ps3_data[0x08:0x0C] = struct.pack(">I", new_crc)

    # 5. Guardar archivo reconstruido
    with open(PS3_REBUILT, "wb") as f:
        f.write(ps3_data)

    # 6. Auditoría independiente sobre el archivo escrito en disco
    with open(PS3_ORIG, "rb") as fa, open(PS3_REBUILT, "rb") as fb:
        da = fa.read()
        db = fb.read()

    assert len(da) == len(db) == 3747344, "Tamaño incorrecto"
    verify_crc_stored = struct.unpack(">I", db[0x08:0x0C])[0]
    verify_crc_calc = compute_ps3_crc32(bytearray(db))
    assert verify_crc_stored == verify_crc_calc == new_crc, "Fallo en auditoría independiente de CRC-32"

    diffs = [(i, da[i], db[i]) for i in range(len(da)) if da[i] != db[i]]

    print("=" * 80)
    print("PRUEBA D - AUDITORÍA INDEPENDIENTE DE RECONSTRUCCIÓN PS3 + CRC-32")
    print("=" * 80)
    print(f"Archivo generado : {os.path.basename(PS3_REBUILT)} ({len(db)} bytes)")
    print(f"CRC-32 original  : 0x{orig_crc_stored:08X}")
    print(f"CRC-32 nuevo     : 0x{verify_crc_stored:08X} (Verificación independiente: OK)")
    print(f"Total bytes modificados en todo el archivo: {len(diffs)}")
    for off, ba, bb in diffs:
        print(f"  Offset 0x{off:06X}: 0x{ba:02X} -> 0x{bb:02X}")


if __name__ == "__main__":
    try:
        run_prueba_d()
    except Exception:
        traceback.print_exc()
    input("\nPresiona ENTER para cerrar...")
