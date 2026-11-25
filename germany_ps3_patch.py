#!/usr/bin/env python3
"""Seleccion de Alemania en WE2009 PS3 (BLJM60098): nombres reales y caras.

Compatible con Windows 10 y Python 3.8+ (solo biblioteca estandar).

Uso (nunca sobrescribe el original):
  python germany_ps3_patch.py check  DATA.BIN
  python germany_ps3_patch.py build  DATA.BIN --out DATA_GERMANY_TEST.BIN [--no-faces] [--no-names]

* DATA.BIN debe ser el EDIT01 de PS3 DESCIFRADO (cabecera big-endian en 0x00).
* "check" es de solo lectura: valida CRC, localiza los 23 registros y muestra el plan.
* "build" escribe un archivo NUEVO; se niega a escribir sobre la entrada.
* Solo se tocan: nombre EN (+0x32..+0x5F), camiseta (+0x60..+0x6F), byte +0x9F y
  +0xA0..+0xA3 de los 23 registros, y el CRC de cabecera. Se comprueba al final.
"""
import argparse, csv, os, struct, sys, zlib

REC = 216
SLOTS = 6660
BASE = 0x20  # inicio de registros (PS3)
FACE_BASE = 726      # slot de cara = indice + 726  (confirmado en los datos)
HAIR_OFFSET = 3592   # slot de pelo = slot de cara + 3592
DEFAULT_9F = {0x80, 0x20, 0x81, 0x40, 0x21, 0x30, 0x10, 0x41, 0x31, 0x11}
SPECIAL_9F = {0x86, 0x26, 0x87, 0x46, 0x27, 0x36, 0x16, 0x47, 0x37, 0x17}

# id, nombre falso actual, nombre real, camiseta, FaceSlot, HairSlot, confianza, fuentes
# FaceSlot/HairSlot = None -> sin evidencia: no se toca la cara.
GERMANY = [
    (66563, "SCHWARZ", "LEHMANN", "LEHMANN", 915, 4507, "media", "Cyberly/CheatCC/SuperCheats; csv VirtuaRED"),
    (71944, "MERILRECKER", "MERTESACKER", "MERTESACKER", 928, 4520, "media", "Cyberly/CheatCC/SuperCheats; csv"),
    (67755, "MESSENGER", "C. METZELDER", "METZELDER", 911, 4503, "alta", "ID 2219->67755 (editor); Cyberly; registro real 2219 Special 911"),
    (69955, "FULLDRISHE", "FRIEDRICH", "FRIEDRICH", 905, 4497, "media", "Cyberly/CheatCC/SuperCheats; csv"),
    (71873, "ROME", "LAHM", "LAHM", 929, 4521, "media", "CheatCC; csv"),
    (69346, "FRUTES", "FRINGS", "FRINGS", 937, 4529, "media", "CheatCC; csv"),
    (66546, "KRUGER", "BALLACK", "BALLACK", 922, 4514, "alta", "ID 1010->66546 (editor); CheatCC; registro real 1010 Special 922"),
    (70470, "SLINSLIZEL", "SCHWEINSTEIGER", "SCHWEINSTEIGER", 907, 4499, "media", "CheatCC; csv"),
    (72062, "POMATSKI", "PODOLSKI", "PODOLSKI", 920, 4512, "media", "CheatCC; csv"),
    (68210, "KLOSE", "KLOSE", "KLOSE", 925, 4517, "alta", "CheatCC; csv; prueba previa; Klose ya editado"),
    (74877, "GOLTZ", "M. GOMEZ", "GOMEZ", None, None, "baja", "CheatCC; sin cara en csv"),
    (71516, "HULEGRASE", "HILDEBRAND", "HILDEBRAND", 936, 4528, "alta", "Cyberly/CheatCC/SuperCheats; registro real 5980 Special 936"),
    (69333, "ELKA", "ENKE", "ENKE", None, None, "media", "Cyberly/CheatCC; sin cara en csv"),
    (95771, "CASTROL", "G. CASTRO", "CASTRO", None, None, "media", "Cyberly/CheatCC; sin cara en csv"),
    (95755, "JARGAN", "JANSEN", "JANSEN", None, None, "media", "Cyberly/CheatCC; sin cara en csv"),
    (71174, "FNICH", "FRITZ", "FRITZ", None, None, "baja", "Cyberly; sin cara en csv"),
    (68523, "HITMACHER", "HITZLSPERGER", "HITZLSPERGER", None, None, "media", "Cyberly/SuperCheats; sin cara en csv"),
    (70002, "BOTANASKI", "BOROWSKI", "BOROWSKI", 935, 4527, "media", "Cyberly/SuperCheats; csv"),
    (67782, "SLOEGER", "SCHNEIDER", "SCHNEIDER", 908, 4500, "media", "Cyberly/SuperCheats; csv"),
    (101413, "HISNEIT", "HILBERT", "HILBERT", None, None, "baja", "Cyberly; sin cara en csv"),
    (71170, "TMORAUTKI", "TROCHOWSKI", "TROCHOWSKI", None, None, "baja", "Cyberly; sin cara en csv"),
    (66562, "NOGLAU", "NEUVILLE", "NEUVILLE", 926, 4518, "baja", "Cyberly; csv (O. Neuville)"),
    (70563, "KMOLO", "KURANYI", "KURANYI", 918, 4510, "baja", "Cyberly (3 paginas); csv; cara asignada a mano en PC"),
]


def read_header(b):
    if len(b) < BASE + REC * SLOTS:
        raise SystemExit("Archivo demasiado corto para una tabla de %d ranuras" % SLOTS)
    length, stored = struct.unpack_from(">II", b, 4)
    z = bytearray(b)
    z[8:12] = b"\0\0\0\0"
    crc = zlib.crc32(bytes(z)) & 0xFFFFFFFF
    return length == len(b) - 0x20, stored, crc


def slot_of(b, pid):
    for k in range(SLOTS):
        if struct.unpack_from(">I", b, BASE + REC * k)[0] == pid and (pid or k == 0):
            return k
    return None


def cstr(raw):
    return raw.split(b"\0")[0].decode("utf-8", "replace")


def put_text(rec, start, end, text):
    data = text.encode("utf-8")
    size = end - start
    if len(data) > size - 1:
        raise ValueError("texto demasiado largo: %r" % text)
    rec[start:end] = data + b"\0" * (size - len(data))


def face_state(rec):
    special = (rec[0x9F] & 0x06) == 0x06
    a0 = struct.unpack_from(">H", rec, 0xA0)[0]
    a2 = struct.unpack_from(">H", rec, 0xA2)[0]
    return special, a0 >> 5, a2 >> 5


def plan(b, names=True, faces=True):
    out = []
    for pid, fake, real, shirt, fs, hs, conf, src in GERMANY:
        k = slot_of(b, pid)
        row = dict(id=pid, fake=fake, real=real, shirt=shirt, face=fs, hair=hs, conf=conf, src=src, slot=k, ops=[], status="")
        if k is None:
            row["status"] = "NO ENCONTRADO"; out.append(row); continue
        rec = b[BASE + REC * k: BASE + REC * (k + 1)]
        cur = cstr(rec[0x32:0x60]); cur_sh = cstr(rec[0x60:0x70])
        row["cur_en"] = cur; row["cur_shirt"] = cur_sh
        known = cur.upper() in (fake.upper(), real.upper().replace("C. ", ""), real.upper())
        if not known:
            row["status"] = "OMITIDO: nombre actual inesperado (%s)" % cur; out.append(row); continue
        if names and (cur != real or cur_sh != shirt):
            row["ops"].append("nombre")
        if faces and fs is not None:
            if hs != fs + HAIR_OFFSET:
                row["status"] = "OMITIDO: cara/pelo incoherentes"; out.append(row); continue
            idx = fs - FACE_BASE
            special, i0, i2 = face_state(rec)
            v9f = rec[0x9F]
            if special:
                if i0 != idx or i2 != idx:
                    row["ops"].append("cara(ya Special: copias)")
            elif v9f in DEFAULT_9F:
                row["ops"].append("cara(Default->Special)")
            else:
                row["status"] = "OMITIDO: byte 0x9F=0x%02X sin equivalente Special" % v9f
                out.append(row); continue
        row["status"] = "aplicar" if row["ops"] else "sin cambios"
        out.append(row)
    return out


def apply(b, rows):
    out = bytearray(b)
    for r in rows:
        if r["status"] != "aplicar":
            continue
        off = BASE + REC * r["slot"]
        rec = out[off: off + REC]
        if any(o == "nombre" for o in r["ops"]):
            put_text(rec, 0x32, 0x60, r["real"])
            put_text(rec, 0x60, 0x70, r["shirt"])
        if any(o.startswith("cara") for o in r["ops"]):
            idx = r["face"] - FACE_BASE
            if not (rec[0x9F] & 0x06) == 0x06:
                rec[0x9F] = rec[0x9F] | 0x06
            for p in (0xA0, 0xA2):
                old = struct.unpack_from(">H", rec, p)[0]
                struct.pack_into(">H", rec, p, (idx << 5) | (old & 0x1F))
        out[off: off + REC] = rec
    z = bytearray(out)
    z[8:12] = b"\0\0\0\0"
    struct.pack_into(">I", out, 8, zlib.crc32(bytes(z)) & 0xFFFFFFFF)
    return bytes(out)


def verify(before, after, rows):
    problems = []
    allowed = set(range(8, 12))
    for r in rows:
        if r["status"] == "aplicar":
            o = BASE + REC * r["slot"]
            allowed |= set(range(o + 0x32, o + 0x70)) | {o + 0x9F} | set(range(o + 0xA0, o + 0xA4))
    changed = [i for i in range(len(before)) if before[i] != after[i]]
    stray = [i for i in changed if i not in allowed]
    if stray:
        problems.append("bytes fuera de lo autorizado: %s" % [hex(x) for x in stray[:8]])
    if len(before) != len(after):
        problems.append("tamano distinto")
    ok, stored, crc = read_header(after)
    if not ok or stored != crc:
        problems.append("cabecera/CRC invalidos")
    for r in rows:
        if r["status"] != "aplicar":
            continue
        o = BASE + REC * r["slot"]
        rec = after[o: o + REC]
        if "nombre" in r["ops"] and (cstr(rec[0x32:0x60]) != r["real"] or cstr(rec[0x60:0x70]) != r["shirt"]):
            problems.append("nombre mal escrito en ID %d" % r["id"])
        if any(x.startswith("cara") for x in r["ops"]):
            sp, i0, i2 = face_state(rec)
            if not (sp and i0 == i2 == r["face"] - FACE_BASE):
                problems.append("cara mal escrita en ID %d" % r["id"])
    return len(changed), problems


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("modo", choices=["check", "build"])
    ap.add_argument("entrada")
    ap.add_argument("--out")
    ap.add_argument("--no-faces", action="store_true")
    ap.add_argument("--no-names", action="store_true")
    ap.add_argument("--report", default="germany_report.csv")
    a = ap.parse_args()
    b = open(a.entrada, "rb").read()
    ok, stored, crc = read_header(b)
    print("Archivo: %s (%d bytes) | longitud valida: %s | CRC cabecera %08X | CRC calculado %08X" % (a.entrada, len(b), ok, stored, crc))
    if not ok or stored != crc:
        raise SystemExit("La cabecera o el CRC no son validos (archivo cifrado o no es EDIT01 de PS3).")
    rows = plan(b, names=not a.no_names, faces=not a.no_faces)
    for r in rows:
        print("%6d %-12s -> %-14s ranura %-5s %-28s %s" % (r["id"], r["fake"], r["real"], r["slot"], ",".join(r["ops"]) or "-", r["status"]))
    if a.modo == "check":
        return
    if not a.out:
        raise SystemExit("Indica --out ARCHIVO_NUEVO")
    if os.path.abspath(a.out) == os.path.abspath(a.entrada) or os.path.exists(a.out):
        raise SystemExit("Se niega a sobrescribir: elige un nombre de salida que no exista")
    after = apply(b, rows)
    nchg, problems = verify(b, after, rows)
    if problems:
        raise SystemExit("Verificacion fallida, no se escribe nada: %s" % problems)
    open(a.out, "wb").write(after)
    ok2, stored2, crc2 = read_header(after)
    print("Escrito %s | bytes distintos %d | CRC nuevo %08X (valido: %s)" % (a.out, nchg, stored2, stored2 == crc2))
    with open(a.report, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["ID", "Nombre original", "Nombre real", "Camiseta", "FaceID", "HairID", "Confianza", "Fuentes", "Operaciones", "Estado"])
        for r in rows:
            w.writerow([r["id"], r["fake"], r["real"], r["shirt"], r["face"] or "", r["hair"] or "", r["conf"], r["src"], ",".join(r["ops"]), r["status"]])
    print("Informe:", a.report)


if __name__ == "__main__":
    main()
