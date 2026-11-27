# -*- coding: utf-8 -*-
"""
Analizador de archivos de PES 2009 (solo lectura).
Revisa:
  img\pdata.img
  img\pinfo.img
  download\cv0f.img

No modifica los archivos originales. Genera ANALISIS_PES2009\informe.txt
y muestras hexadecimales pequeñas para facilitar el análisis.
"""

from pathlib import Path
import hashlib
import math
import struct
import traceback

BASE = Path(r"C:\Program Files (x86)\KONAMI\Pro Evolution Soccer 2009")
FILES = [
    ("pdata.img", BASE / "img" / "pdata.img"),
    ("pinfo.img", BASE / "img" / "pinfo.img"),
    ("cv0f.img", BASE / "download" / "cv0f.img"),
]
OUT = BASE / "ANALISIS_PES2009"

SIGNATURES = [
    b"AFS\x00", b"CPK ", b"CRI ", b"IMG\x00", b"PK\x03\x04",
    b"\x89PNG\r\n\x1a\n", b"OggS", b"RIFF", b"FSB",
    b"DFL", b"XPR", b"ZLIB", b"\x1f\x8b", b"\x00\x00\x01\x00",
]

def human_size(n):
    units = ["B", "KB", "MB", "GB"]
    value = float(n)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            return f"{value:.2f} {unit}"
        value /= 1024
    return f"{n} B"

def printable_runs(data, min_len=5, limit=80):
    found = []
    start = None
    for i, b in enumerate(data):
        if 32 <= b <= 126 or b in (9, 10, 13):
            if start is None:
                start = i
        else:
            if start is not None and i - start >= min_len:
                raw = data[start:i]
                text = raw.decode("ascii", errors="replace").replace("\r", " ").replace("\n", " ")
                found.append((start, text[:180]))
                if len(found) >= limit:
                    break
            start = None
    if start is not None and len(data) - start >= min_len and len(found) < limit:
        raw = data[start:]
        found.append((start, raw.decode("ascii", errors="replace")[:180]))
    return found

def entropy(data):
    if not data:
        return 0.0
    counts = [0] * 256
    for b in data:
        counts[b] += 1
    total = len(data)
    return -sum((c / total) * math.log2(c / total) for c in counts if c)

def inspect_file(label, path, report):
    report.append("=" * 78)
    report.append(label)
    report.append(str(path))
    report.append("-" * 78)

    if not path.exists():
        report.append("NO ENCONTRADO.")
        report.append("")
        return

    try:
        size = path.stat().st_size
        sha256 = hashlib.sha256()
        samples = []
        with path.open("rb") as f:
            first = f.read(4096)
            sha256.update(first)
            f.seek(max(0, size - 4096))
            last = f.read(4096)
            sha256.update(last)
            # Hash completo por bloques; lectura solamente.
            f.seek(0)
            while True:
                block = f.read(1024 * 1024)
                if not block:
                    break
                sha256.update(block)

        report.append(f"Tamaño: {size:,} bytes ({human_size(size)})")
        report.append(f"SHA-256: {sha256.hexdigest()}")
        report.append(f"Entropía primeros 4 KB: {entropy(first):.4f} bits/byte")
        report.append(f"Entropía últimos 4 KB: {entropy(last):.4f} bits/byte")
        report.append("Primeros 64 bytes (hex):")
        report.append(first[:64].hex(" ").upper())
        report.append("Primeros 64 bytes (ASCII):")
        report.append("".join(chr(b) if 32 <= b <= 126 else "." for b in first[:64]))
        report.append("Últimos 64 bytes (hex):")
        report.append(last[-64:].hex(" ").upper() if last else "(vacío)")

        hits = []
        with path.open("rb") as f:
            overlap = b""
            absolute = 0
            while True:
                block = f.read(1024 * 1024)
                if not block:
                    break
                data = overlap + block
                base_offset = absolute - len(overlap)
                for sig in SIGNATURES:
                    pos = 0
                    while True:
                        idx = data.find(sig, pos)
                        if idx < 0:
                            break
                        hits.append((base_offset + idx, sig))
                        pos = idx + 1
                        if len(hits) >= 300:
                            break
                    if len(hits) >= 300:
                        break
                if len(hits) >= 300:
                    break
                overlap = data[-16:]
                absolute += len(block)

        report.append("Firmas conocidas encontradas (máximo 300):")
        if hits:
            for offset, sig in hits[:100]:
                name = next((s.decode("ascii", "replace") for s in [sig] if all(32 <= x <= 126 for x in s)), sig.hex())
                report.append(f"  offset 0x{offset:X} ({offset:,}): {name!r} [{sig.hex(' ').upper()}]")
            if len(hits) > 100:
                report.append(f"  ... {len(hits)-100} coincidencias adicionales omitidas.")
        else:
            report.append("  Ninguna de las firmas de referencia.")

        # Buscar cadenas ASCII en los primeros 2 MB, sin extraer ni modificar datos.
        with path.open("rb") as f:
            sample = f.read(min(size, 2 * 1024 * 1024))
        strings = printable_runs(sample)
        report.append("Cadenas ASCII legibles en los primeros 2 MB:")
        if strings:
            for offset, value in strings:
                report.append(f"  0x{offset:X}: {value}")
        else:
            report.append("  No se encontraron cadenas ASCII largas.")

        # Interpretación básica de los primeros bytes como enteros LE/BE.
        report.append("Interpretación de los primeros 32 bytes como enteros:")
        for i in range(0, min(32, len(first) - 3), 4):
            chunk = first[i:i+4]
            le = struct.unpack("<I", chunk)[0]
            be = struct.unpack(">I", chunk)[0]
            report.append(f"  +0x{i:02X}: {chunk.hex(' ').upper()} | LE={le:,} | BE={be:,}")

        # Guardar una muestra hexadecimal pequeña y útil.
        hex_path = OUT / (path.stem + "_muestra_hex.txt")
        with hex_path.open("w", encoding="utf-8") as h:
            h.write(f"Archivo: {path}\nTamaño: {size} bytes\n\n")
            h.write("Primeros 4096 bytes:\n")
            for i in range(0, len(first), 16):
                chunk = first[i:i+16]
                hx = " ".join(f"{b:02X}" for b in chunk)
                asc = "".join(chr(b) if 32 <= b <= 126 else "." for b in chunk)
                h.write(f"{i:08X}  {hx:<47}  {asc}\n")
            h.write("\nÚltimos 512 bytes:\n")
            tail = last[-512:]
            base_off = max(0, size - len(tail))
            for i in range(0, len(tail), 16):
                chunk = tail[i:i+16]
                hx = " ".join(f"{b:02X}" for b in chunk)
                asc = "".join(chr(b) if 32 <= b <= 126 else "." for b in chunk)
                h.write(f"{base_off+i:08X}  {hx:<47}  {asc}\n")
        report.append(f"Muestra hexadecimal: {hex_path.name}")
        report.append("")
    except Exception:
        report.append("ERROR AL ANALIZAR:")
        report.append(traceback.format_exc())
        report.append("")

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    report = [
        "ANÁLISIS DE ARCHIVOS - PRO EVOLUTION SOCCER 2009",
        "Modo: SOLO LECTURA. No se modifica ningún archivo original.",
        f"Carpeta de instalación: {BASE}",
        "",
        "NOTA: las firmas y cadenas son indicios, no una identificación definitiva del formato.",
        "",
    ]
    for label, path in FILES:
        inspect_file(label, path, report)

    report.append("=" * 78)
    report.append("FIN DEL ANÁLISIS")
    report.append("Adjuntá informe.txt y, si hace falta, los archivos *_muestra_hex.txt.")
    report_path = OUT / "informe.txt"
    report_path.write_text("\n".join(report), encoding="utf-8")

    print("Análisis terminado.")
    print(f"Informe: {report_path}")
    print("No se modificaron los archivos originales.")
    try:
        input("\nPresioná ENTER para cerrar...")
    except EOFError:
        pass

if __name__ == "__main__":
    main()
