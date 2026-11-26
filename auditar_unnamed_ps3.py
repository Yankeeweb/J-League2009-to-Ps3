#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Auditoría de recursos unnamed de Winning Eleven / PES 2009 PS3.
SOLO LECTURA: nunca modifica los archivos de entrada.

Uso:
  python auditar_unnamed_ps3.py
  python auditar_unnamed_ps3.py "C:\\ruta\\a\\unnamed PS3"

Genera en la carpeta analizada:
  auditoria_unnamed_ps3.txt
  auditoria_unnamed_ps3.csv

Busca IDs en Little Endian y Big Endian, tanto en los archivos originales
como en posibles flujos zlib contenidos en contenedores WESYS.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import re
import struct
import zlib
from pathlib import Path
from datetime import datetime

DEFAULT_DIR = Path(
    r"C:\Users\Yankee\OneDrive\Documentos\PES2009 Editor 1.4 Files\unnamed PS3"
)

TARGETS = {
    1739: "ORTEGA",
    66546: "KRUGER",
    67755: "MESSENGER",
    5980: "HILDEBRAND",
    71516: "HULEGRASE",
}

MAX_FILE_SIZE = 512 * 1024 * 1024  # protección ante archivos inesperadamente grandes


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def find_all(data: bytes, needle: bytes):
    start = 0
    while True:
        pos = data.find(needle, start)
        if pos < 0:
            return
        yield pos
        start = pos + 1


def try_zlib_streams(data: bytes):
    """Prueba posibles comienzos de flujo zlib sin asumir una cabecera fija."""
    seen = set()
    # Los contenedores conocidos tienen cabeceras; se prueban offsets iniciales
    # acotados y también posiciones con cabeceras zlib habituales.
    candidates = set(range(0, min(64, len(data))))
    i = data.find(b"\\x78")
    while i >= 0 and i + 1 < len(data):
        if data[i + 1] in (0x01, 0x5E, 0x9C, 0xDA):
            candidates.add(i)
        i = data.find(b"\\x78", i + 1)

    for offset in sorted(candidates):
        try:
            dec = zlib.decompress(data[offset:])
            if len(dec) >= 4:
                digest = sha256(dec)
                if digest not in seen:
                    seen.add(digest)
                    yield offset, dec
        except (zlib.error, MemoryError):
            pass


def id_patterns(player_id: int):
    return {
        "LE": struct.pack("<I", player_id),
        "BE": struct.pack(">I", player_id),
        "LE16": struct.pack("<H", player_id) if player_id <= 0xFFFF else None,
        "BE16": struct.pack(">H", player_id) if player_id <= 0xFFFF else None,
    }


def scan_blob(blob: bytes, source_name: str, layer: str, rows: list, report_lines: list):
    for pid, pname in TARGETS.items():
        for endian, pattern in id_patterns(pid).items():
            if pattern is None:
                continue
            hits = list(find_all(blob, pattern))
            for pos in hits:
                # Contexto corto para ayudar a identificar arrays y registros.
                lo = max(0, pos - 8)
                hi = min(len(blob), pos + len(pattern) + 8)
                context = blob[lo:hi].hex(" ").upper()
                rows.append({
                    "archivo": source_name,
                    "capa": layer,
                    "jugador": pname,
                    "id_decimal": pid,
                    "endianidad": endian,
                    "offset_hex": f"0x{pos:X}",
                    "offset_decimal": pos,
                    "coincidencias_en_capa": len(hits),
                    "contexto_hex": context,
                })
                report_lines.append(
                    f"  {pname} ID {pid} [{endian}] en {layer}: "
                    f"offset 0x{pos:X} (decimal {pos}); contexto: {context}"
                )


def main():
    parser = argparse.ArgumentParser(
        description="Audita recursos unnamed de PES 2009 PS3 sin modificarlos."
    )
    parser.add_argument("carpeta", nargs="?", default=str(DEFAULT_DIR),
                        help="Carpeta con los recursos unnamed PS3")
    args = parser.parse_args()
    root = Path(args.carpeta).expanduser()

    if not root.exists() or not root.is_dir():
        raise SystemExit(
            f"ERROR: no existe la carpeta:\n{root}\n"
            "Comprueba la ruta o pásala como argumento entre comillas."
        )

    files = sorted(p for p in root.rglob("*") if p.is_file())
    rows = []
    lines = [
        "AUDITORÍA DE RECURSOS UNNAMED - PES 2009 PS3",
        "=" * 72,
        f"Carpeta: {root}",
        f"Fecha: {datetime.now().isoformat(timespec='seconds')}",
        "Modo: SOLO LECTURA",
        "",
        "IDs buscados:",
    ]
    for pid, name in TARGETS.items():
        lines.append(f"  {name}: {pid} (0x{pid:08X})")
    lines += ["", f"Archivos encontrados: {len(files)}", ""]

    for path in files:
        try:
            size = path.stat().st_size
            rel = str(path.relative_to(root))
            if size > MAX_FILE_SIZE:
                lines.append(f"[OMITIDO por tamaño] {rel} ({size:,} bytes)")
                continue
            data = path.read_bytes()
        except Exception as exc:
            lines.append(f"[ERROR] {path}: {exc}")
            continue

        lines += [
            "-" * 72,
            f"ARCHIVO: {rel}",
            f"Tamaño: {len(data):,} bytes",
            f"SHA256: {sha256(data)}",
            f"Primeros 32 bytes: {data[:32].hex(' ').upper()}",
        ]

        # Identificación orientativa de contenedor, sin darla por definitiva.
        if data[:5] == b"WESYS":
            lines.append("Firma inicial: WESYS (indicio; formato no validado aquí)")
        else:
            lines.append("Firma inicial: no coincide literalmente con WESYS")

        before = len(rows)
        scan_blob(data, rel, "ORIGINAL", rows, lines)

        decompressed_count = 0
        for offset, dec in try_zlib_streams(data):
            decompressed_count += 1
            layer = f"ZLIB_desde_0x{offset:X}_tam_{len(dec)}"
            lines.append(
                f"Posible flujo zlib: inicio 0x{offset:X}, "
                f"tamaño descomprimido {len(dec):,} bytes, SHA256 {sha256(dec)}"
            )
            scan_blob(dec, rel, layer, rows, lines)

        if len(rows) == before:
            lines.append("Coincidencias directas: ninguna")
        if decompressed_count == 0:
            lines.append("Flujos zlib reconocidos: ninguno")
        else:
            lines.append(f"Flujos zlib distintos reconocidos: {decompressed_count}")

    # Resumen por jugador y archivo/capa
    lines += ["", "=" * 72, "RESUMEN DE COINCIDENCIAS"]
    if not rows:
        lines.append("No se encontraron coincidencias de los IDs buscados.")
    else:
        for pid, pname in TARGETS.items():
            matches = [r for r in rows if r["id_decimal"] == pid]
            lines.append(
                f"{pname} ({pid}): {len(matches)} coincidencia(s) "
                f"en total, contando ambas endianidades y capas."
            )
            if not matches:
                lines.append("  Sin coincidencias.")
            else:
                for r in matches:
                    lines.append(
                        f"  {r['archivo']} | {r['capa']} | {r['endianidad']} | "
                        f"{r['offset_hex']}"
                    )

    txt_path = root / "auditoria_unnamed_ps3.txt"
    csv_path = root / "auditoria_unnamed_ps3.csv"

    # Solo se crean los dos informes; no se toca ningún archivo de entrada.
    txt_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    fieldnames = [
        "archivo", "capa", "jugador", "id_decimal", "endianidad",
        "offset_hex", "offset_decimal", "coincidencias_en_capa", "contexto_hex"
    ]
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print("Auditoría terminada. No se modificaron los archivos originales.")
    print(f"Archivos examinados: {len(files)}")
    print(f"Coincidencias registradas: {len(rows)}")
    print(f"Informe TXT: {txt_path}")
    print(f"Informe CSV: {csv_path}")
    print("\nIMPORTANTE: una coincidencia binaria no demuestra por sí sola que")
    print("el ID pertenezca a una lista de bloqueo, plantilla o pool libre.")


if __name__ == "__main__":
    main()
