#!/usr/bin/env python3
"""Decodificador de SOLO LECTURA de cara/pelo en EDIT01 de PES/WE 2009.
Uso: python pes09_face_decoder.py ARCHIVO [id1 id2 ...]
Detecta plataforma (PC little-endian / PS3 descifrado big-endian), valida CRC32
y muestra modo, slot de cara y slot de pelo. No modifica ningún archivo.
Reglas deducidas empíricamente (ver informe); NO son especificación oficial.
"""
import struct, sys, zlib

REC = 216
FACE_BASE, HAIR_OFFSET = 726, 3592   # slot = indice + 726 ; pelo = cara + 3592


def detect(b):
    """Devuelve ('PC'|'PS3', inicio_de_registros, crc_ok)."""
    if len(b) > 0x120:                       # PC: cabecera de 0x20 bytes en 0x100
        ln, st = struct.unpack_from('<II', b, 0x104)[0], struct.unpack_from('<I', b, 0x108)[0]
        if ln == len(b) - 0x120:
            z = bytearray(b); z[0x108:0x10C] = b'\0' * 4
            return 'PC', 0x120, zlib.crc32(bytes(z[0x100:])) & 0xFFFFFFFF == st
    ln, st = struct.unpack_from('>II', b, 4)    # PS3 descifrado: cabecera en 0x00
    if ln == len(b) - 0x20:
        z = bytearray(b); z[8:12] = b'\0' * 4
        return 'PS3', 0x20, zlib.crc32(bytes(z)) & 0xFFFFFFFF == st
    raise SystemExit('Formato no reconocido (¿PS3 sin descifrar o archivo distinto?)')


def records(b, start, plat):
    fmt = '<I' if plat == 'PC' else '>I'
    off, last = start, -1
    while off + REC <= len(b):
        pid = struct.unpack_from(fmt, b, off)[0]
        if pid >= 2_000_000 or pid < last:
            break
        yield pid, b[off:off + REC]
        last, off = pid, off + REC


def decode(rec, plat):
    name = rec[0x32:0x52].split(b'\0')[0].decode('utf-8', 'replace')
    if plat == 'PC':
        special = (rec[0x9F] & 0x50) == 0x50
        u16 = struct.unpack_from('<H', rec, 0xA0)[0]
        idx, hair8 = u16 & 0x7FF, rec[0xA0]
    else:
        special = (rec[0x9F] & 0x06) == 0x06
        u16 = struct.unpack_from('>H', rec, 0xA0)[0]
        idx, hair8 = u16 >> 5, (u16 >> 5) & 0xFF
    if special:
        face = idx + FACE_BASE
        return name, 'Special', face, face + HAIR_OFFSET
    return name, 'Default', 1, hair8


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    b = open(sys.argv[1], 'rb').read()
    plat, start, ok = detect(b)
    want = {int(x) for x in sys.argv[2:]}
    n = sp = 0
    print(f'{sys.argv[1]}: plataforma {plat}, CRC32 {"OK" if ok else "NO VALIDO"}')
    for pid, rec in records(b, start, plat):
        n += 1
        name, mode, face, hair = decode(rec, plat)
        sp += mode == 'Special'
        if not want or pid in want:
            print(f'  ID {pid:>7}  {name:<22} {mode:<8} cara={face:<5} pelo={hair}')
    print(f'  registros: {n}  especiales: {sp}  normales: {n - sp}')


if __name__ == '__main__':
    main()
