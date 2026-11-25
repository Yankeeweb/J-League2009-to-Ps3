#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WE2009 PS3 - Extractor de cabeceras para auditoría de recursos regionales.
Lee SOLO los primeros 2 MiB de cada archivo. No modifica la ISO ni los originales.

Uso:
  py extraer_cabeceras_we2009.py "X:\\PS3_GAME\\USRDIR"
  py extraer_cabeceras_we2009.py "D:\\WE2009\\PS3_GAME\\USRDIR" --mb 2

La carpeta de salida se crea junto al script: WE2009_cabeceras_2MiB
"""

import argparse
import hashlib
import math
import os
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

FILES = ("rs0e_j.img", "rs0e_e.img", "rv0c_e.img", "rv0c_j.img")
MIB = 1024 * 1024


def entropy(data):
    if not data:
        return 0.0
    counts = Counter(data)
    n = len(data)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def printable_strings(data, min_len=5):
    """Extrae cadenas ASCII imprimibles, conservando su offset."""
    results = []
    start = None
    buf = bytearray()
    for i, b in enumerate(data):
        if 32 <= b <= 126:
            if start is None:
                start = i
            buf.append(b)
        else:
            if start is not None and len(buf) >= min_len:
                results.append((start, buf.decode("ascii", errors="replace")))
            start = None
            buf.clear()
    if start is not None and len(buf) >= min_len:
        results.append((start, buf.decode("ascii", errors="replace")))
    return results


def find_signatures(data):
    signatures = {
        b"AFS\\x00": "AFS",
        b"AFS ": "AFS (variante)",
        b"RIFF": "RIFF/WAVE u otro RIFF",
        b"OggS": "Ogg",
        b"\\x1f\\x8b": "GZIP",
        b"PK\\x03\\x04": "ZIP",
        b"\\x78\\x9c": "posible zlib",
        b"\\x78\\xda": "posible zlib",
        b"\\x78\\x01": "posible zlib",
        b"CRI": "posible CRI",
        b"FSB": "FMOD Sample Bank",
        b"STR": "posible STR",
    }
    found = []
    for sig, label in signatures.items():
        pos = 0
        while True:
            pos = data.find(sig, pos)
            if pos < 0:
                break
            found.append((pos, label, sig.hex(" ")))
            pos += 1
    return sorted(found)


def hexdump(data, limit=512):
    out = []
    for off in range(0, min(len(data), limit), 16):
        chunk = data[off:off + 16]
        hx = " ".join(f"{b:02X}" for b in chunk)
        asc = "".join(chr(b) if 32 <= b <= 126 else "." for b in chunk)
        out.append(f"{off:08X}  {hx:<47}  {asc}")
    if len(data) > limit:
        out.append(f"... (vista limitada a {limit} bytes; el .bin contiene la cabecera completa)")
    return "\n".join(out)


def analyze_file(src, out_dir, amount):
    if not src.is_file():
        return None, f"[NO ENCONTRADO] {src}"

    size = src.stat().st_size
    with src.open("rb") as f:
        data = f.read(amount)

    out_bin = out_dir / f"{src.name}.head{amount // 1024}KiB.bin"
    out_bin.write_bytes(data)

    digest = hashlib.sha256(data).hexdigest()
    lines = []
    lines.append("=" * 78)
    lines.append(f"ARCHIVO: {src.name}")
    lines.append(f"RUTA: {src}")
    lines.append(f"TAMAÑO TOTAL: {size:,} bytes")
    lines.append(f"BYTES LEÍDOS: {len(data):,}")
    lines.append(f"SHA256 DE LA CABECERA LEÍDA: {digest}")
    lines.append(f"ENTROPÍA GLOBAL DE LA CABECERA: {entropy(data):.5f} bits/byte")
    lines.append(f"ARCHIVO BINARIO EXTRAÍDO: {out_bin.name}")
    lines.append("")
    lines.append("PRIMEROS 512 BYTES (HEXDUMP)")
    lines.append(hexdump(data, 512))
    lines.append("")
    lines.append("ENTROPÍA POR BLOQUES DE 64 KiB")
    block = 64 * 1024
    for off in range(0, len(data), block):
        part = data[off:off + block]
        lines.append(f"0x{off:08X} - 0x{off + len(part) - 1:08X}: {entropy(part):.5f}")
    lines.append("")
    lines.append("FIRMAS CONOCIDAS EN LOS PRIMEROS 2 MiB (NO SON IDENTIFICACIÓN DEFINITIVA)")
    sigs = find_signatures(data)
    if sigs:
        for off, label, hx in sigs[:300]:
            lines.append(f"0x{off:08X}: {label} [{hx}]")
        if len(sigs) > 300:
            lines.append(f"... {len(sigs) - 300} coincidencias adicionales omitidas")
    else:
        lines.append("No se encontraron las firmas sencillas buscadas.")
    lines.append("")
    lines.append("CADENAS ASCII IMPRIMIBLES (mínimo 5 caracteres; primeros 300)")
    strings = printable_strings(data)
    if strings:
        for off, value in strings[:300]:
            lines.append(f"0x{off:08X}: {value}")
        if len(strings) > 300:
            lines.append(f"... {len(strings) - 300} cadenas adicionales omitidas")
    else:
        lines.append("No se encontraron cadenas ASCII de longitud suficiente.")
    lines.append("")
    report_path = out_dir / f"{src.name}.analysis.txt"
    report_path.write_text("\n".join(lines), encoding="utf-8")
    return {
        "name": src.name,
        "size": size,
        "read": len(data),
        "sha256": digest,
        "entropy": entropy(data),
        "bin": out_bin.name,
        "report": report_path.name,
    }, None


def main():
    parser = argparse.ArgumentParser(
        description="Extrae los primeros 2 MiB de cuatro recursos regionales de WE2009 PS3."
    )
    parser.add_argument("usrdir", help='Ruta a PS3_GAME\\USRDIR (ISO montada o carpeta extraída)')
    parser.add_argument("--mb", type=float, default=2.0, help="Cantidad de MiB a leer por archivo (default: 2)")
    args = parser.parse_args()

    root = Path(args.usrdir).expanduser()
    if not root.exists() or not root.is_dir():
        print(f"ERROR: no existe la carpeta o no es accesible: {root}")
        print("Montá la ISO desde Windows y seleccioná la carpeta PS3_GAME\\USRDIR.")
        return 2

    amount = int(args.mb * MIB)
    if amount <= 0:
        print("ERROR: --mb debe ser mayor que cero.")
        return 2

    out_dir = Path(__file__).resolve().parent / "WE2009_cabeceras_2MiB"
    out_dir.mkdir(parents=True, exist_ok=True)

    results = []
    errors = []
    for name in FILES:
        result, error = analyze_file(root / name, out_dir, amount)
        if result:
            results.append(result)
            print(f"[OK] {name}: leídos {result['read']:,} bytes")
        else:
            errors.append(error)
            print(error)

    summary = [
        "AUDITORÍA DE CABECERAS - WINNING ELEVEN 2009 PS3 (BLJM60098)",
        f"Fecha de generación: {datetime.now().isoformat(timespec='seconds')}",
        f"Origen: {root}",
        f"Bytes máximos leídos por archivo: {amount:,}",
        "Modo: solo lectura; no se modificaron archivos originales.",
        "",
        "RESULTADOS",
    ]
    for r in results:
        summary.extend([
            f"- {r['name']}",
            f"  Tamaño total: {r['size']:,} bytes",
            f"  Cabecera leída: {r['read']:,} bytes",
            f"  SHA256 cabecera: {r['sha256']}",
            f"  Entropía: {r['entropy']:.5f} bits/byte",
            f"  Binario: {r['bin']}",
            f"  Análisis: {r['report']}",
        ])
    if errors:
        summary.extend(["", "ERRORES"] + errors)
    summary.extend([
        "",
        "IMPORTANTE:",
        "Los .bin contienen bytes originales desde el offset 0, sin conversión.",
        "Los informes de firmas/cadenas son indicios; no identifican por sí solos el formato.",
        "Para Claude, compartir los cuatro .bin y el archivo RESUMEN.txt.",
    ])
    (out_dir / "RESUMEN.txt").write_text("\n".join(summary), encoding="utf-8")

    print("")
    print(f"Terminado. Salida: {out_dir}")
    print("Compartí los cuatro .head2048KiB.bin y RESUMEN.txt con Claude.")
    if errors:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
