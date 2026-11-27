
# -*- coding: utf-8 -*-
"""
WE2009 PS3 - VERIFICADOR DE BLOQUES COMPRIMIDOS
SOLO LECTURA
"""

from pathlib import Path
import zlib
import hashlib
import json
from datetime import datetime

ROOT = Path(r"F:\PS3\SAVEDATA")
OUT = Path(r"F:\PS3\WE2009_ANALISIS_V3")

FILES = [
    ("EOPTION01", "BLJM60098EOPTION01"),
    ("ML02", "BLJM60098ML02"),
    ("EEDIT01", "BLJM60098EEDIT01"),
]

MAX_OUTPUT = 16 * 1024 * 1024

def sha256(data):
    return hashlib.sha256(data).hexdigest()

def find_candidates(data):
    candidates = []

    # Posibles cabeceras ZLIB válidas
    for pos in range(len(data) - 2):
        if data[pos] != 0x78:
            continue

        cmf = data[pos]
        flg = data[pos + 1]

        if (cmf & 0x0F) == 8 and ((cmf << 8) | flg) % 31 == 0:
            candidates.append((pos, "ZLIB", 15))

    # Cabeceras GZIP
    pos = 0

    while True:
        pos = data.find(b"\x1f\x8b", pos)

        if pos == -1:
            break

        candidates.append((pos, "GZIP", 31))
        pos += 1

    return sorted(set(candidates))

def test_stream(data, offset, kind, wbits):
    try:
        obj = zlib.decompressobj(wbits)

        output = obj.decompress(
            data[offset:],
            MAX_OUTPUT
        )

        if obj.eof:
            consumed = (
                len(data[offset:])
                - len(obj.unused_data)
                - len(obj.unconsumed_tail)
            )

            return {
                "valid": True,
                "type": kind,
                "offset": hex(offset),
                "compressed_bytes": consumed,
                "decompressed_bytes": len(output),
                "output_sha256": sha256(output),
                "output_first_32_bytes": output[:32].hex(" "),
            }

        return None

    except zlib.error:
        return None

def main():
    OUT.mkdir(parents=True, exist_ok=True)

    results = []

    for label, folder_name in FILES:
        path = ROOT / folder_name / "DATA.BIN"

        print("\nAnalizando:", label)

        if not path.is_file():
            print("No encontrado:", path)
            continue

        data = path.read_bytes()

        candidates = find_candidates(data)
        valid = []

        for offset, kind, wbits in candidates:
            result = test_stream(
                data, offset, kind, wbits
            )

            if result:
                valid.append(result)

        item = {
            "save": label,
            "file": str(path),
            "file_size": len(data),
            "file_sha256": sha256(data),
            "candidates_found": len(candidates),
            "valid_streams": len(valid),
            "streams": valid,
        }

        results.append(item)

        print("Tamaño:", len(data))
        print("Candidatos:", len(candidates))
        print("Flujos válidos:", len(valid))

        for stream in valid:
            print(
                stream["type"],
                stream["offset"],
                "comprimido:",
                stream["compressed_bytes"],
                "descomprimido:",
                stream["decompressed_bytes"]
            )

    report = {
        "generated": datetime.now().isoformat(),
        "mode": "SOLO LECTURA",
        "results": results,
    }

    output = OUT / "WE2009_compression_report.json"

    output.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    summary = []

    for item in results:
        summary += [
            "------------------------------",
            "GUARDADO: " + item["save"],
            "Tamaño: " + str(item["file_size"]),
            "Candidatos: " + str(item["candidates_found"]),
            "Flujos válidos: " + str(item["valid_streams"]),
        ]

        for stream in item["streams"]:
            summary.append(
                f"{stream['type']} {stream['offset']} "
                f"entrada={stream['compressed_bytes']} "
                f"salida={stream['decompressed_bytes']} "
                f"SHA256={stream['output_sha256']}"
            )

    txt = OUT / "WE2009_compression_summary.txt"

    txt.write_text(
        "\n".join(summary),
        encoding="utf-8"
    )

    print("\nInformes guardados en:", OUT)
    print("No se modificó ningún archivo original.")

    input("\nPresioná Enter para cerrar...")

if __name__ == "__main__":
    main()