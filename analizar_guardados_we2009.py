# -*- coding: utf-8 -*-
"""
Analizador de guardados PES / Winning Eleven 2009
SOLO LECTURA: no modifica, renombra ni elimina archivos originales.

Analiza:
  1) Guardados de PC indicados por el usuario.
  2) Guardados PS3 en F:\\PS3\\SAVEDATA, si esa unidad/carpeta está disponible.

Genera una carpeta de informes junto al directorio Documentos:
  WE2009_ANALISIS\
    INFORME_GENERAL.txt
    ARCHIVOS.csv
    CADENAS.txt
    BLOQUES_ENTROPIA.txt
    COMPARACIONES.txt
"""

from pathlib import Path
from collections import Counter, defaultdict
import hashlib
import math
import csv
import struct
import datetime
import re

# RUTA DE PC INDICADA POR EL USUARIO
PC_SAVE = Path(r"C:\Users\Yankee\OneDrive\Documentos\KONAMI\Pro Evolution Soccer 2009\save")

# RUTA PS3 YA IDENTIFICADA EN EL PROYECTO. Si no está conectada, se omite.
PS3_SAVE = Path(r"F:\PS3\SAVEDATA")

# Se excluyen archivos pequeños de sistema redundantes en el análisis de cadenas,
# pero igualmente aparecen en el inventario y sus hashes.
MAX_STRINGS_PER_FILE = 120
MIN_STRING_LENGTH = 4
BLOCK_SIZE = 4096
MAX_FILE_SIZE_FOR_BLOCK_SCAN = 100 * 1024 * 1024

OUT = Path.home() / "Documents" / "WE2009_ANALISIS"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def entropy(data):
    if not data:
        return 0.0
    counts = Counter(data)
    n = len(data)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def printable_strings(data, min_len=MIN_STRING_LENGTH):
    found = []
    # ASCII
    pat = rb"[\x20-\x7E]{" + str(min_len).encode() + rb",}"
    for m in re.finditer(pat, data):
        try:
            s = m.group().decode("ascii")
            found.append((m.start(), "ASCII", s))
        except Exception:
            pass
    # UTF-16 LE, conservando solo cadenas imprimibles básicas
    pat16 = rb"(?:[\x20-\x7E]\x00){" + str(min_len).encode() + rb",}"
    for m in re.finditer(pat16, data):
        try:
            s = m.group().decode("utf-16le")
            found.append((m.start(), "UTF16LE", s))
        except Exception:
            pass
    found.sort(key=lambda x: x[0])
    return found


def signatures(data):
    checks = [
        (b"AFS\x00", "AFS"),
        (b"PK\x03\x04", "ZIP"),
        (b"\x1f\x8b", "GZIP"),
        (b"\x89PNG\r\n\x1a\n", "PNG"),
        (b"\x7fELF", "ELF"),
        (b"PSF", "PSF/PARAM.SFO"),
        (b"RIFF", "RIFF"),
        (b"OggS", "OGG"),
        (b"ftyp", "MP4/ISO-BMFF"),
    ]
    out = []
    for sig, name in checks:
        pos = []
        start = 0
        while True:
            i = data.find(sig, start)
            if i < 0:
                break
            pos.append(i)
            start = i + 1
            if len(pos) >= 30:
                break
        if pos:
            out.append(f"{name}: " + ", ".join(f"0x{x:X}" for x in pos))
    # Cabeceras ZLIB candidatas: solo reporta, no presupone compresión.
    zpos = []
    for i in range(max(0, len(data)-1)):
        a, b = data[i], data[i+1]
        if (a & 0x0F) == 8 and (a >> 4) <= 7 and ((a << 8) + b) % 31 == 0:
            zpos.append(i)
            if len(zpos) >= 30:
                break
    if zpos:
        out.append("ZLIB candidatas (no verificadas): " + ", ".join(f"0x{x:X}" for x in zpos))
    return out


def get_files(root):
    if not root.exists():
        return []
    result = []
    for p in root.rglob("*"):
        try:
            if p.is_file():
                result.append(p)
        except (PermissionError, OSError):
            pass
    return sorted(result, key=lambda p: str(p).lower())


def safe_read(path):
    try:
        return path.read_bytes()
    except Exception as e:
        return None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    roots = []
    if PC_SAVE.exists():
        roots.append(("PC", PC_SAVE))
    if PS3_SAVE.exists():
        roots.append(("PS3", PS3_SAVE))

    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    report = [
        "ANALISIS INTEGRAL DE GUARDADOS - PES / WINNING ELEVEN 2009",
        f"Fecha: {now}",
        "MODO: SOLO LECTURA. No se modificó ningún archivo original.",
        "",
        f"PC:  {PC_SAVE} [{ 'ENCONTRADA' if PC_SAVE.exists() else 'NO ENCONTRADA' }]",
        f"PS3: {PS3_SAVE} [{ 'ENCONTRADA' if PS3_SAVE.exists() else 'NO ENCONTRADA' }]",
        f"Salida: {OUT}",
        "",
    ]

    all_records = []
    content_by_name = defaultdict(list)
    strings_lines = []
    entropy_lines = []
    compare_lines = []

    if not roots:
        report += [
            "ERROR: No se encontró ninguna de las carpetas configuradas.",
            "Revisá la ruta PC y conectá la unidad F: para analizar PS3.",
        ]
    else:
        for platform, root in roots:
            files = get_files(root)
            report += [
                "=" * 78,
                f"PLATAFORMA: {platform}",
                f"CARPETA: {root}",
                f"Archivos encontrados: {len(files)}",
                "",
            ]
            total_bytes = 0
            for path in files:
                data = safe_read(path)
                rel = str(path.relative_to(root))
                if data is None:
                    report.append(f"[ERROR DE LECTURA] {rel}")
                    continue
                size = len(data)
                total_bytes += size
                ent = entropy(data[:min(size, 1024 * 1024)])
                sigs = signatures(data[:min(size, 2 * 1024 * 1024)])
                rec = {
                    "plataforma": platform,
                    "ruta_relativa": rel,
                    "nombre": path.name,
                    "extension": path.suffix.lower(),
                    "tamano": size,
                    "sha256": sha256(data),
                    "entropia_primer_MB": f"{ent:.5f}",
                    "entropia_total": f"{entropy(data):.5f}" if size <= 20*1024*1024 else "",
                    "primeros_32_bytes": data[:32].hex(" ").upper(),
                    "ultimos_16_bytes": data[-16:].hex(" ").upper() if size else "",
                    "firmas": " | ".join(sigs),
                }
                all_records.append(rec)
                content_by_name[path.name.lower()].append((platform, rel, data, rec))

                report.append(
                    f"{rel}\n"
                    f"  Tamaño: {size:,} bytes | SHA-256: {rec['sha256']}\n"
                    f"  Entropía primer MB: {ent:.5f}\n"
                    f"  Inicio: {rec['primeros_32_bytes']}\n"
                    f"  Firmas: {'; '.join(sigs) if sigs else 'ninguna reconocida'}"
                )

                if size <= MAX_FILE_SIZE_FOR_BLOCK_SCAN:
                    for off in range(0, size, BLOCK_SIZE):
                        chunk = data[off:off+BLOCK_SIZE]
                        entropy_lines.append(
                            f"{platform}\t{rel}\t0x{off:X}\t{len(chunk)}\t{entropy(chunk):.5f}"
                        )

                # Cadenas: máximo de líneas por archivo, priorizando orden por offset.
                ss = printable_strings(data)
                if ss:
                    strings_lines.append(f"\n[{platform}] {rel} ({len(ss)} cadenas encontradas)")
                    for off, enc, value in ss[:MAX_STRINGS_PER_FILE]:
                        value = value.replace("\t", " ").replace("\r", " ").replace("\n", " ")
                        strings_lines.append(f"0x{off:08X}\t{enc}\t{value}")
                    if len(ss) > MAX_STRINGS_PER_FILE:
                        strings_lines.append(f"... omitidas {len(ss)-MAX_STRINGS_PER_FILE} cadenas adicionales")
            report.append(f"\nTamaño total de archivos: {total_bytes:,} bytes\n")

        # Comparación automática de archivos que tengan el mismo nombre en PC y PS3.
        report += ["", "=" * 78, "COMPARACION AUTOMATICA PC vs PS3", ""]
        for name, items in sorted(content_by_name.items()):
            pc_items = [x for x in items if x[0] == "PC"]
            ps3_items = [x for x in items if x[0] == "PS3"]
            if not pc_items or not ps3_items:
                continue
            for pc in pc_items:
                for ps in ps3_items:
                    _, pc_rel, pc_data, pc_rec = pc
                    _, ps_rel, ps_data, ps_rec = ps
                    same_hash = pc_rec["sha256"] == ps_rec["sha256"]
                    same_size = len(pc_data) == len(ps_data)
                    line = (
                        f"{name}: PC={pc_rel} ({len(pc_data)} bytes), "
                        f"PS3={ps_rel} ({len(ps_data)} bytes) | "
                        f"mismo tamaño={same_size} | mismo SHA256={same_hash}"
                    )
                    compare_lines.append(line)
                    report.append(line)
                    if same_size and not same_hash:
                        # Primeros offsets diferentes; útil sin generar un volcado gigante.
                        diffs = [i for i, (a, b) in enumerate(zip(pc_data, ps_data)) if a != b]
                        preview = ", ".join(f"0x{x:X}" for x in diffs[:40])
                        report.append(f"  Bytes distintos: {len(diffs):,}; primeros offsets: {preview}")
                    elif not same_size:
                        report.append("  Los tamaños difieren; no se hace comparación posicional directa.")

        # Duplicados exactos
        by_hash = defaultdict(list)
        for r in all_records:
            by_hash[r["sha256"]].append(f"{r['plataforma']}\\{r['ruta_relativa']}")
        report += ["", "=" * 78, "ARCHIVOS IDENTICOS (MISMO SHA-256)", ""]
        duplicates = 0
        for h, paths in by_hash.items():
            if len(paths) > 1:
                duplicates += 1
                report.append(f"{h}:")
                report.extend("  " + p for p in paths)
        if duplicates == 0:
            report.append("No se encontraron archivos idénticos entre los directorios analizados.")

    # CSV inventario
    csv_path = OUT / "ARCHIVOS.csv"
    fields = ["plataforma", "ruta_relativa", "nombre", "extension", "tamano",
              "sha256", "entropia_primer_MB", "entropia_total",
              "primeros_32_bytes", "ultimos_16_bytes", "firmas"]
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(all_records)

    (OUT / "INFORME_GENERAL.txt").write_text("\n".join(report), encoding="utf-8")
    (OUT / "CADENAS.txt").write_text("\n".join(strings_lines) if strings_lines else
                                     "No se encontraron cadenas imprimibles.", encoding="utf-8")
    (OUT / "BLOQUES_ENTROPIA.txt").write_text(
        "Plataforma\tArchivo\tOffset\tBytes\tEntropia\n" + "\n".join(entropy_lines),
        encoding="utf-8"
    )
    (OUT / "COMPARACIONES.txt").write_text(
        "\n".join(compare_lines) if compare_lines else
        "No se encontraron archivos con el mismo nombre en PC y PS3 para comparar.",
        encoding="utf-8"
    )

    print("\nANALISIS TERMINADO")
    print(f"Informes guardados en: {OUT}")
    print("Archivos generados:")
    for name in ["INFORME_GENERAL.txt", "ARCHIVOS.csv", "CADENAS.txt",
                 "BLOQUES_ENTROPIA.txt", "COMPARACIONES.txt"]:
        print(" -", name)
    print("\nNo se modificó ningún archivo original.")


if __name__ == "__main__":
    main()
