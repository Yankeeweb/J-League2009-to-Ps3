# -*- coding: utf-8 -*-
"""
Analizador de guardados de Winning Eleven 2009 PS3 (BLJM60098)
SOLO LECTURA: no modifica, renombra ni borra archivos originales.

Uso:
  py analizar_we2009_ps3.py

La ruta de entrada está configurada como F:\\PS3\\SAVEDATA.
Los informes se guardan en F:\\PS3\\WE2009_ANALISIS (fuera de SAVEDATA).
"""

from pathlib import Path
import hashlib
import json
import math
import re
import csv
from datetime import datetime

ROOT = Path(r"F:\PS3\SAVEDATA")
OUT = Path(r"F:\PS3\WE2009_ANALISIS")

TARGET_NAMES = {
    "BLJM60098EEDIT01",
    "BLJM60098EOPTION01",
    "BLJM60098ML02",
}
RELATED_NAMES = {
    "PARAM.SFO", "PARAM.PFD", "ICON0.PNG", "PIC1.PNG",
    "BLJM60098EEDIT01", "BLJM60098EOPTION01", "BLJM60098ML02",
}

def sha256_file(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def entropy(data):
    if not data:
        return 0.0
    counts = [0] * 256
    for b in data:
        counts[b] += 1
    n = len(data)
    return -sum((c / n) * math.log2(c / n) for c in counts if c)

def printable_strings(data, min_len=5):
    # Extrae cadenas ASCII imprimibles; no interpreta ni modifica el archivo.
    pattern = rb"[\x20-\x7E]{" + str(min_len).encode() + rb",}"
    found = []
    for m in re.finditer(pattern, data):
        s = m.group().decode("ascii", errors="replace")
        found.append({"offset": f"0x{m.start():X}", "text": s[:240]})
    return found[:300]

def hex_preview(data, length=256):
    return " ".join(f"{b:02X}" for b in data[:length])

def inspect_file(path):
    size = path.stat().st_size
    with path.open("rb") as f:
        head = f.read(4096)
    return {
        "relative_path": str(path.relative_to(ROOT)),
        "name": path.name,
        "size_bytes": size,
        "sha256": sha256_file(path),
        "first_256_bytes_hex": hex_preview(head, 256),
        "first_4KB_entropy": round(entropy(head), 4),
        "ascii_strings": printable_strings(head, 5),
    }

def main():
    if not ROOT.exists():
        print(f"No existe la carpeta: {ROOT}")
        print("Editá ROOT al comienzo del script si la unidad USB tiene otra letra.")
        input("Enter para salir...")
        return

    OUT.mkdir(parents=True, exist_ok=True)
    all_files = [p for p in ROOT.rglob("*") if p.is_file()]
    target_files = [p for p in all_files if p.name.upper() in TARGET_NAMES]
    target_dirs = sorted({p.parent for p in target_files})

    # Inventario de archivos de SAVEDATA completo: nombre, ruta, tamaño y hash.
    inventory = []
    for p in all_files:
        try:
            inventory.append({
                "relative_path": str(p.relative_to(ROOT)),
                "name": p.name,
                "size_bytes": p.stat().st_size,
                "sha256": sha256_file(p),
            })
        except (OSError, PermissionError) as e:
            inventory.append({
                "relative_path": str(p),
                "error": str(e),
            })

    # Inspección detallada de los tres archivos objetivo y archivos auxiliares
    # de las mismas carpetas (PARAM.SFO/PFD, iconos, etc.).
    detailed = []
    for folder in target_dirs:
        for p in sorted(folder.iterdir()):
            if p.is_file():
                try:
                    detailed.append(inspect_file(p))
                except (OSError, PermissionError) as e:
                    detailed.append({"relative_path": str(p), "error": str(e)})

    report = {
        "title": "Winning Eleven 2009 PS3 - análisis de guardados (solo lectura)",
        "generated_local": datetime.now().isoformat(timespec="seconds"),
        "input_root": str(ROOT),
        "output_folder": str(OUT),
        "files_found_in_savedata": len(all_files),
        "target_files_found": [
            str(p.relative_to(ROOT)) for p in target_files
        ],
        "target_folders": [
            str(p.relative_to(ROOT)) for p in target_dirs
        ],
        "important_note": (
            "No se modificó ningún archivo original. Los hashes permiten "
            "identificar exactamente las copias analizadas."
        ),
        "inventory": inventory,
        "detailed_target_folder_files": detailed,
    }

    json_path = OUT / "WE2009_informe_completo.json"
    txt_path = OUT / "WE2009_resumen.txt"
    csv_path = OUT / "WE2009_inventario.csv"

    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        fields = ["relative_path", "name", "size_bytes", "sha256", "error"]
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(inventory)

    lines = [
        "WINNING ELEVEN 2009 PS3 - INFORME DE ANALISIS",
        "MODO: SOLO LECTURA",
        f"Carpeta examinada: {ROOT}",
        f"Archivos encontrados: {len(all_files)}",
        "",
        "ARCHIVOS OBJETIVO:",
    ]
    if target_files:
        for p in target_files:
            lines.append(f"  {p.relative_to(ROOT)} ({p.stat().st_size:,} bytes)")
    else:
        lines.append("  No se encontraron los tres nombres exactos.")
        lines.append("  Revisar el inventario CSV/JSON: quizá estén en otra carpeta o tengan extensión.")
    lines += ["", "CARPETAS QUE CONTIENEN ARCHIVOS OBJETIVO:"]
    for d in target_dirs:
        lines.append(f"  {d.relative_to(ROOT)}")
        for p in sorted(d.iterdir()):
            if p.is_file():
                lines.append(f"    {p.name} | {p.stat().st_size:,} bytes")
    lines += [
        "",
        "INFORMES GENERADOS:",
        f"  {json_path}",
        f"  {csv_path}",
        "",
        "El JSON contiene hashes SHA-256, cabeceras hexadecimales y cadenas ASCII",
        "de los archivos de la(s) carpeta(s) objetivo. No contiene copias completas.",
    ]
    txt_path.write_text("\n".join(lines), encoding="utf-8")

    print("\n".join(lines))
    print("\nListo. No se modificaron los archivos originales.")
    input("Enter para cerrar...")

if __name__ == "__main__":
    main()
