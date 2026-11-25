
# -*- coding: utf-8 -*-
"""
COMPARADOR ESTRUCTURAL WINNING ELEVEN 2009 PC / PS3
Python 3 - Windows 10
SOLO LECTURA: nunca modifica los archivos de entrada.

PC conocido:
  Base de tabla: 0x120
  Registro:      0xD8 (216 bytes)
  Cantidad:      6660

PS3:
  No se presupone base, stride ni offsets.
  Se buscan IDs de referencia y se evalua la alineacion.
"""

import os
import csv
import struct
import traceback
from collections import defaultdict
from datetime import datetime
import tkinter as tk
from tkinter import filedialog, messagebox


# ------------------------------------------------------------
# REFERENCIAS CONOCIDAS
# ID, nombre, FaceSlot, HairSlot
# ------------------------------------------------------------

ANCHORS = [
    (0,   "Dummy",          1674, 5266),
    (9,   "Yamase",         1355, 4947),
    (11,  "Bando",          1379, 4971),
    (65,  "Suzuki",         1347, 4939),
    (72,  "Abe",            1319, 4911),
    (135, "Nakazawa",       1339, 4931),
    (155, "Kawaguchi",      1327, 4919),
    (163, "Nakamura",       1336, 4928),
    (209, "Takahara",       1348, 4940),
    (220, "Maeda",          1740, 5332),
    (221, "Narazaki",       1340, 4932),
    (250, "Endo",           1322, 4914),
    (277, "Okubo",          1739, 5331),
    (320, "Tulio",          1351, 4943),
    (329, "Komano",         1328, 4920),
    (442, "Terada",         1840, 5432),
    (557, "Park Ji Sung",   1401, 4993),
    (558, "Matsui",         1331, 4923),
    (632, "Tamada",         1349, 4941),
    (658, "Hashimoto",      1376, 4968),
    (721, "Dunne",          1236, 4828),
    (726, "Kilbane",        1232, 4824),
    (729, "Robbie Keane",   1225, 4817),
    (734, "Finnan",         1229, 4821),
    (736, "Duff",           1222, 4814),
]

PC_BASE = 0x120
PC_STRIDE = 0xD8
PC_COUNT = 6660

# Campos de un byte con mascara simple.
# Se excluyen campos superpuestos/ambiguos y codificaciones
# no lineales. Los valores son los almacenados en el registro.
SIMPLE_FIELDS = [
    ("Acceleration",       0x7B, 0x7F),
    ("Age",                0xD6, 0xFF),
    ("Aggression",         0x8D, 0x7F),
    ("Agility",            0x7D, 0x7F),
    ("Attack",             0x76, 0x7F),
    ("BodyBalance",        0x78, 0x7F),
    ("Defence",            0x77, 0x7F),
    ("DribbleAcc",         0x7E, 0x7F),
    ("DribbleSpeed",       0x7F, 0x7F),
    ("FKAcc",              0x87, 0x7F),
    ("GKSkill",            0x8F, 0x7F),
    ("Header",             0x89, 0x7F),
    ("Jump",               0x8A, 0x7F),
    ("LongPassAcc",        0x82, 0x7F),
    ("LongPassSpeed",      0x83, 0x7F),
    ("Mentality",          0x8E, 0x7F),
    ("Response",           0x7C, 0x7F),
    ("ShootAcc",           0x84, 0x7F),
    ("ShootPower",         0x85, 0x7F),
    ("ShootTechnique",     0x86, 0x7F),
    ("ShortPassAcc",       0x80, 0x7F),
    ("ShortPassSpeed",     0x81, 0x7F),
    ("Stamina",            0x79, 0x7F),
    ("Swerve",             0x88, 0x7F),
    ("TeamWork",           0x8B, 0x7F),
    ("Technique",          0x8C, 0x7F),
    ("TopSpeed",           0x7A, 0x7F),
    ("Weight",             0x9D, 0x7F),
]


def read_file(path):
    with open(path, "rb") as f:
        return f.read()


def sha256(data):
    import hashlib
    return hashlib.sha256(data).hexdigest()


def u32le(data, pos):
    if pos < 0 or pos + 4 > len(data):
        return None
    return struct.unpack_from("<I", data, pos)[0]


def extract_face(record):
    if len(record) < 0xA4:
        return None
    return record[0xA2] | ((record[0xA3] & 0x07) << 8)


def extract_hair(record):
    if len(record) < 0xA2:
        return None
    return record[0xA0] | ((record[0xA1] & 0x07) << 8)


def extract_simple_fields(record):
    result = {}
    for name, offset, mask in SIMPLE_FIELDS:
        if offset < len(record):
            value = record[offset] & mask
            shift = 0
            while shift < 8 and ((mask >> shift) & 1) == 0:
                shift += 1
            result[name] = value >> shift
    return result


def find_all_id_positions(data, player_id):
    """Busca el ID como UInt32 little-endian."""
    pattern = struct.pack("<I", player_id)
    positions = []
    start = 0

    while True:
        pos = data.find(pattern, start)
        if pos < 0:
            break
        positions.append(pos)
        start = pos + 1

    return positions


def anchor_dict():
    return {
        pid: {"name": name, "face": face, "hair": hair}
        for pid, name, face, hair in ANCHORS
    }


def inspect_record(data, start, stride):
    if start < 0 or start + stride > len(data):
        return None

    record = data[start:start + stride]
    if len(record) < 0xD8:
        return None

    pid = u32le(record, 0)
    face = extract_face(record)
    hair = extract_hair(record)

    return {
        "start": start,
        "record": record,
        "id": pid,
        "face": face,
        "hair": hair,
    }


# ------------------------------------------------------------
# ANALISIS PC: estructura conocida
# ------------------------------------------------------------

def analyze_pc(data):
    results = {}
    table_end = PC_BASE + PC_COUNT * PC_STRIDE

    if len(data) < table_end:
        raise ValueError(
            "El archivo PC es demasiado pequeño para la tabla "
            "de 6660 registros desde 0x120."
        )

    for pid, name, expected_face, expected_hair in ANCHORS:
        hits = []

        for slot in range(PC_COUNT):
            start = PC_BASE + slot * PC_STRIDE
            record = data[start:start + PC_STRIDE]
            found_id = u32le(record, 0)

            if found_id == pid:
                face = extract_face(record)
                hair = extract_hair(record)

                hits.append({
                    "slot": slot,
                    "offset": start,
                    "face": face,
                    "hair": hair,
                    "face_ok": face == expected_face,
                    "hair_ok": hair == expected_hair,
                    "record": record,
                })

        results[pid] = hits

    return results


# ------------------------------------------------------------
# ANALISIS PS3: busqueda independiente
# ------------------------------------------------------------

def analyze_ps3(data):
    refs = anchor_dict()
    occurrences = defaultdict(list)
    all_hits = []

    # El ID 0 se excluye del escaneo general:
    # una secuencia de cuatro ceros produce demasiados falsos positivos.
    for pid, info in refs.items():
        if pid == 0:
            continue

        positions = find_all_id_positions(data, pid)

        for pos in positions:
            rec = inspect_record(data, pos, PC_STRIDE)
            if rec is None:
                continue

            face_ok = rec["face"] == info["face"]
            hair_ok = rec["hair"] == info["hair"]

            item = {
                "id": pid,
                "name": info["name"],
                "offset": pos,
                "face": rec["face"],
                "hair": rec["hair"],
                "face_ok": face_ok,
                "hair_ok": hair_ok,
                "both_ok": face_ok and hair_ok,
                "record": rec["record"],
            }

            occurrences[pid].append(item)
            all_hits.append(item)

    # Evaluacion de posibles strides.
    # Se buscan posiciones de IDs diferentes que compartan
    # el mismo residuo modulo el tamaño de registro.
    stride_scores = []

    for stride in range(128, 513):
        buckets = defaultdict(dict)

        for hit in all_hits:
            residue = hit["offset"] % stride
            pid = hit["id"]

            old = buckets[residue].get(pid)
            score = 2 if hit["both_ok"] else (
                1 if hit["face_ok"] or hit["hair_ok"] else 0
            )

            if old is None or score > old["score"]:
                buckets[residue][pid] = {
                    "score": score,
                    "offset": hit["offset"],
                    "both_ok": hit["both_ok"],
                }

        best_residue = None
        best_unique = 0
        best_graphic = 0
        best_score = -1

        for residue, players in buckets.items():
            unique = len(players)
            graphic = sum(
                1 for x in players.values() if x["both_ok"]
            )
            score = unique + graphic * 2

            if score > best_score:
                best_score = score
                best_residue = residue
                best_unique = unique
                best_graphic = graphic

        stride_scores.append({
            "stride": stride,
            "residue": best_residue,
            "unique_ids": best_unique,
            "face_hair_matches": best_graphic,
            "score": best_score,
        })

    stride_scores.sort(
        key=lambda x: (
            x["face_hair_matches"],
            x["unique_ids"],
            x["score"]
        ),
        reverse=True
    )

    # Mejor candidato por ID: prioriza coincidencia simultanea
    # de cara y pelo; luego coincidencia parcial.
    selected = {}

    for pid, hits in occurrences.items():
        if not hits:
            continue

        hits_sorted = sorted(
            hits,
            key=lambda h: (
                h["both_ok"],
                h["face_ok"] + h["hair_ok"],
                -h["offset"]
            ),
            reverse=True
        )
        selected[pid] = hits_sorted[0]

    return occurrences, selected, stride_scores, all_hits


# ------------------------------------------------------------
# COMPARACION DE CAMPOS
# ------------------------------------------------------------

def compare_fields(pc_hits, ps3_selected):
    rows = []

    for pid, name, expected_face, expected_hair in ANCHORS:
        pc_list = pc_hits.get(pid, [])
        ps3_hit = ps3_selected.get(pid)

        pc_hit = None
        if pc_list:
            # Elegir el registro PC que tenga las referencias
            # graficas esperadas.
            pc_sorted = sorted(
                pc_list,
                key=lambda x: (
                    x["face_ok"] and x["hair_ok"],
                    x["face_ok"] + x["hair_ok"]
                ),
                reverse=True
            )
            pc_hit = pc_sorted[0]

        if pc_hit is None or ps3_hit is None:
            rows.append({
                "id": pid,
                "name": name,
                "field": "PLAYER_STATUS",
                "pc_value": "FOUND" if pc_hit else "NOT_FOUND",
                "ps3_value": "FOUND" if ps3_hit else "NOT_FOUND",
                "status": "INCOMPLETE",
            })
            continue

        pc_fields = extract_simple_fields(pc_hit["record"])
        ps3_fields = extract_simple_fields(ps3_hit["record"])

        for field in pc_fields:
            a = pc_fields[field]
            b = ps3_fields.get(field)

            if b is None:
                status = "PS3_FIELD_UNAVAILABLE"
            elif a == b:
                status = "SAME_RAW_VALUE"
            else:
                status = "DIFFERENT_RAW_VALUE"

            rows.append({
                "id": pid,
                "name": name,
                "field": field,
                "pc_value": a,
                "ps3_value": b,
                "status": status,
            })

    return rows


# ------------------------------------------------------------
# EXPORTACION
# ------------------------------------------------------------

def write_csv(path, rows, columns):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=columns,
            delimiter=";"
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def run_comparison(pc_path, ps3_path):
    pc_data = read_file(pc_path)
    ps3_data = read_file(ps3_path)

    pc_hits = analyze_pc(pc_data)
    ps3_occ, ps3_selected, stride_scores, ps3_all_hits = analyze_ps3(
        ps3_data
    )

    comparisons = compare_fields(pc_hits, ps3_selected)

    out_dir = os.path.join(
        os.path.dirname(os.path.abspath(pc_path)),
        "RESULTADO_COMPARADOR_PC_PS3_" +
        datetime.now().strftime("%Y%m%d_%H%M%S")
    )
    os.makedirs(out_dir, exist_ok=True)

    # 1. Resumen de cada jugador en PC y PS3.
    summary_rows = []

    for pid, name, exp_face, exp_hair in ANCHORS:
        pc_list = pc_hits.get(pid, [])
        ps3_hit = ps3_selected.get(pid)

        pc_best = None
        if pc_list:
            pc_best = sorted(
                pc_list,
                key=lambda x: (
                    x["face_ok"] and x["hair_ok"],
                    x["face_ok"] + x["hair_ok"]
                ),
                reverse=True
            )[0]

        summary_rows.append({
            "ID": pid,
            "Nombre": name,
            "PC_encontrado": bool(pc_best),
            "PC_slot": pc_best["slot"] if pc_best else "",
            "PC_offset": hex(pc_best["offset"]) if pc_best else "",
            "PC_face": pc_best["face"] if pc_best else "",
            "PC_hair": pc_best["hair"] if pc_best else "",
            "PC_face_ok": pc_best["face_ok"] if pc_best else "",
            "PC_hair_ok": pc_best["hair_ok"] if pc_best else "",
            "PS3_encontrado": bool(ps3_hit),
            "PS3_offset": hex(ps3_hit["offset"]) if ps3_hit else "",
            "PS3_face": ps3_hit["face"] if ps3_hit else "",
            "PS3_hair": ps3_hit["hair"] if ps3_hit else "",
            "PS3_face_ok": ps3_hit["face_ok"] if ps3_hit else "",
            "PS3_hair_ok": ps3_hit["hair_ok"] if ps3_hit else "",
            "Face_esperada": exp_face,
            "Hair_esperado": exp_hair,
        })

    write_csv(
        os.path.join(out_dir, "01_RESUMEN_25_JUGADORES.csv"),
        summary_rows,
        list(summary_rows[0].keys())
    )

    # 2. Todas las apariciones de IDs en PS3.
    hit_rows = []
    for hit in ps3_all_hits:
        hit_rows.append({
            "ID": hit["id"],
            "Nombre": hit["name"],
            "Offset_decimal": hit["offset"],
            "Offset_hex": hex(hit["offset"]),
            "FaceSlot_leido": hit["face"],
            "HairSlot_leido": hit["hair"],
            "Face_correcta": hit["face_ok"],
            "Hair_correcto": hit["hair_ok"],
            "Ambos_correctos": hit["both_ok"],
        })

    write_csv(
        os.path.join(out_dir, "02_APARICIONES_IDS_PS3.csv"),
        hit_rows,
        [
            "ID", "Nombre", "Offset_decimal", "Offset_hex",
            "FaceSlot_leido", "HairSlot_leido",
            "Face_correcta", "Hair_correcto", "Ambos_correctos"
        ]
    )

    # 3. Evaluacion de strides.
    write_csv(
        os.path.join(out_dir, "03_CANDIDATOS_STRIDE_PS3.csv"),
        stride_scores,
        [
            "stride", "residue", "unique_ids",
            "face_hair_matches", "score"
        ]
    )

    # 4. Comparacion de valores simples.
    write_csv(
        os.path.join(out_dir, "04_COMPARACION_CAMPOS.csv"),
        comparisons,
        ["id", "name", "field", "pc_value", "ps3_value", "status"]
    )

    # 5. Informe legible.
    lines = []
    lines.append("COMPARADOR ESTRUCTURAL WE2009 PC / PS3")
    lines.append("=" * 58)
    lines.append("MODO: SOLO LECTURA")
    lines.append("")
    lines.append("ARCHIVO PC: " + pc_path)
    lines.append("TAMANO PC: " + str(len(pc_data)))
    lines.append("SHA256 PC: " + sha256(pc_data))
    lines.append("")
    lines.append("ARCHIVO PS3: " + ps3_path)
    lines.append("TAMANO PS3: " + str(len(ps3_data)))
    lines.append("SHA256 PS3: " + sha256(ps3_data))
    lines.append("")
    lines.append("ESTRUCTURA PC UTILIZADA:")
    lines.append("  Base = 0x120")
    lines.append("  Stride = 0xD8 (216)")
    lines.append("  Slots = 6660")
    lines.append("")
    lines.append("RESULTADOS DE LOS 25 JUGADORES")
    lines.append("-" * 58)

    pc_ok = 0
    ps3_found = 0
    ps3_graphics = 0

    for row in summary_rows:
        if row["PC_encontrado"]:
            pc_ok += 1
        if row["PS3_encontrado"]:
            ps3_found += 1
        if row["PS3_face_ok"] and row["PS3_hair_ok"]:
            ps3_graphics += 1

        lines.append(
            "{:4} {:16} PC={} PS3={} PS3_face={} PS3_hair={}".format(
                row["ID"],
                row["Nombre"],
                row["PC_encontrado"],
                row["PS3_encontrado"],
                row["PS3_face_ok"],
                row["PS3_hair_ok"]
            )
        )

    lines.append("")
    lines.append("PC: jugadores encontrados = {}/25".format(pc_ok))
    lines.append("PS3: IDs encontrados = {}/24 (Dummy excluido)".format(
        ps3_found
    ))
    lines.append("PS3: cara y pelo coincidentes = {}/24".format(
        ps3_graphics
    ))

    lines.append("")
    lines.append("MEJORES CANDIDATOS DE STRIDE PS3")
    lines.append("-" * 58)

    for item in stride_scores[:20]:
        lines.append(
            "stride={:3} residue={} IDs={} face+hair={} score={}".format(
                item["stride"],
                item["residue"],
                item["unique_ids"],
                item["face_hair_matches"],
                item["score"]
            )
        )

    lines.append("")
    lines.append("ADVERTENCIAS")
    lines.append("-" * 58)
    lines.append(
        "1. Un ID encontrado fuera de una tabla no demuestra que sea "
        "un registro de jugador."
    )
    lines.append(
        "2. El ranking de stride es exploratorio: puede detectar "
        "alineaciones accidentales."
    )
    lines.append(
        "3. Se probaron FaceSlot y HairSlot de PC en los mismos "
        "offsets relativos para PS3; si difieren, no implica "
        "necesariamente que el jugador sea distinto."
    )
    lines.append(
        "4. Los campos comparados son valores crudos con mascaras "
        "simples. No se aplican transformaciones de guardado."
    )
    lines.append(
        "5. No se ha demostrado que DATA.BIN y EDIT01_PS3.bin "
        "sean equivalentes."
    )
    lines.append("")
    lines.append("No se modifico ningun archivo de entrada.")

    report_path = os.path.join(out_dir, "00_INFORME_GENERAL.txt")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    return out_dir, lines


# ------------------------------------------------------------
# INTERFAZ
# ------------------------------------------------------------

def main():
    root = tk.Tk()
    root.withdraw()

    messagebox.showinfo(
        "Comparador WE2009",
        "Selecciona primero el archivo de edicion de PES 2009 PC.\n\n"
        "Despues selecciona el archivo de Winning Eleven 2009 PS3 "
        "que quieras analizar.\n\n"
        "El analisis es exclusivamente de lectura."
    )

    pc_path = filedialog.askopenfilename(
        title="Seleccionar PES2009_EDIT01.bin (PC)",
        filetypes=[
            ("Archivos BIN", "*.bin"),
            ("Todos los archivos", "*.*")
        ]
    )
    if not pc_path:
        return

    ps3_path = filedialog.askopenfilename(
        title="Seleccionar archivo de datos de WE2009 PS3",
        filetypes=[
            ("Archivos BIN", "*.bin"),
            ("Todos los archivos", "*.*")
        ]
    )
    if not ps3_path:
        return

    try:
        out_dir, lines = run_comparison(pc_path, ps3_path)

        messagebox.showinfo(
            "Analisis terminado",
            "Analisis completado.\n\n"
            "Resultados guardados en:\n" + out_dir +
            "\n\nNo se modificaron los archivos originales."
        )

        # Abrir carpeta de resultados en Windows.
        os.startfile(out_dir)

    except Exception as exc:
        error = (
            "El analisis no pudo completarse.\n\n"
            + str(exc)
            + "\n\n"
            + traceback.format_exc()
        )
        messagebox.showerror("Error", error)


if __name__ == "__main__":
    main()
