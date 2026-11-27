
# -*- coding: utf-8 -*-
"""
WINNING ELEVEN 2009 PS3 - ANALIZADOR DE SAVEDATA
MODO: SOLO LECTURA

Examina:
- BLJM60098EOPTION01
- BLJM60098ML02
- BLJM60098EEDIT01

No modifica los archivos originales.
"""

from pathlib import Path
import hashlib
import json
import math
import re
import csv
from datetime import datetime

ROOT = Path(r"F:\PS3\SAVEDATA")
OUT = Path(r"F:\PS3\WE2009_ANALISIS_V2")

SAVE_FOLDERS = [
    "BLJM60098EOPTION01",
    "BLJM60098ML02",
    "BLJM60098EEDIT01",
]

IMPORTANT_FILES = [
    "DATA.BIN",
    "PARAM.SFO",
    "PARAM.PFD",
    "ICON0.PNG",
]

SIGNATURES = {
    "PS3 PARAM": b"\x00PSF",
    "PNG": b"\x89PNG\r\n\x1a\n",
    "GZIP": b"\x1f\x8b",
    "ZIP": b"PK\x03\x04",
    "AFS": b"AFS\x00",
    "ZLIB_78DA": b"\x78\xda",
    "ZLIB_789C": b"\x78\x9c",
}

def sha256_file(path):
    h = hashlib.sha256()

    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)

    return h.hexdigest()

def calculate_entropy(data):
    if not data:
        return 0.0

    counts = [0] * 256

    for b in data:
        counts[b] += 1

    n = len(data)

    return round(
        -sum(
            (c / n) * math.log2(c / n)
            for c in counts if c
        ),
        4
    )

def get_strings(data, minimum=5, maximum=150):
    pattern = rb"[\x20-\x7E]{" + str(minimum).encode() + rb",}"

    results = []

    for match in re.finditer(pattern, data):
        results.append({
            "offset": f"0x{match.start():X}",
            "text": match.group().decode(
                "ascii", errors="replace"
            )[:maximum]
        })

        if len(results) >= 300:
            break

    return results

def scan_signatures(data):
    results = {}

    for name, signature in SIGNATURES.items():
        positions = []
        start = 0

        while True:
            pos = data.find(signature, start)

            if pos == -1:
                break

            positions.append(f"0x{pos:X}")
            start = pos + 1

            if len(positions) >= 100:
                break

        results[name] = {
            "count_found": len(positions),
            "first_offsets": positions
        }

    return results

def inspect_file(path, folder_name):
    size = path.stat().st_size

    with path.open("rb") as f:
        header = f.read(512)
        sample = f.read(1024 * 1024 - len(header))

    sample = header + sample

    # Las cadenas se buscan en el archivo completo.
    data = path.read_bytes()

    return {
        "folder": folder_name,
        "file": path.name,
        "relative_path": str(path.relative_to(ROOT)),
        "size_bytes": size,
        "sha256": sha256_file(path),
        "header_512_hex": header.hex(" ").upper(),
        "entropy_first_1MB": calculate_entropy(sample),
        "signatures": scan_signatures(data),
        "ascii_strings": get_strings(data),
    }

def main():

    if not ROOT.exists():
        print("ERROR: No existe F:\\PS3\\SAVEDATA")
        input("Enter para salir...")
        return

    OUT.mkdir(parents=True, exist_ok=True)

    results = []
    inventory = []
    missing = []

    for folder_name in SAVE_FOLDERS:

        folder = ROOT / folder_name

        if not folder.is_dir():
            missing.append(folder_name)
            continue

        for filename in IMPORTANT_FILES:

            path = folder / filename

            if not path.is_file():
                continue

            try:
                result = inspect_file(path, folder_name)
                results.append(result)

                inventory.append({
                    "folder": folder_name,
                    "file": filename,
                    "size_bytes": path.stat().st_size,
                    "sha256": result["sha256"],
                })

            except Exception as error:
                results.append({
                    "folder": folder_name,
                    "file": filename,
                    "error": str(error),
                })

    report = {
        "title": "Winning Eleven 2009 PS3 - analisis de guardados",
        "generated": datetime.now().isoformat(
            timespec="seconds"
        ),
        "input": str(ROOT),
        "output": str(OUT),
        "mode": "SOLO LECTURA",
        "missing_folders": missing,
        "files_examined": len(results),
        "results": results,
    }

    json_path = OUT / "WE2009_analisis_detallado.json"

    json_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    csv_path = OUT / "WE2009_hashes_y_tamanos.csv"

    with csv_path.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=[
                "folder",
                "file",
                "size_bytes",
                "sha256"
            ]
        )

        writer.writeheader()
        writer.writerows(inventory)

    lines = [
        "WINNING ELEVEN 2009 PS3",
        "ANALISIS DE SAVEDATA",
        "MODO: SOLO LECTURA",
        "",
        f"Carpeta: {ROOT}",
        f"Archivos examinados: {len(results)}",
        "",
    ]

    if missing:
        lines.append("CARPETAS NO ENCONTRADAS:")

        for name in missing:
            lines.append("  " + name)

        lines.append("")

    for item in results:

        if "error" in item:
            lines.append(
                f"ERROR: {item['folder']}\\{item['file']}"
            )
            lines.append(item["error"])
            continue

        lines += [
            "----------------------------------------",
            f"GUARDADO: {item['folder']}",
            f"ARCHIVO: {item['file']}",
            f"TAMANO: {item['size_bytes']:,} bytes",
            f"SHA256: {item['sha256']}",
            f"ENTROPIA (primer MB): {item['entropy_first_1MB']}",
            "FIRMAS ENCONTRADAS:",
        ]

        for signature, info in item["signatures"].items():
            lines.append(
                f"  {signature}: {info['count_found']} "
                f"{info['first_offsets'][:10]}"
            )

        lines.append("")

    lines += [
        "INFORMES:",
        str(json_path),
        str(csv_path),
        "",
        "No se modificaron los archivos originales."
    ]

    txt_path = OUT / "WE2009_resumen.txt"

    txt_path.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

    print("\n".join(lines))
    print("\nANALISIS TERMINADO.")
    input("Presioná Enter para cerrar...")

if __name__ == "__main__":
    main()