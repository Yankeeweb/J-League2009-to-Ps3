
from pathlib import Path
import csv

CARPETA = Path(
    r"C:\Program Files (x86)\KONAMI\Pro Evolution Soccer 2009\img"
)

SALIDA = CARPETA / "inventario_img_pes2009.csv"

if not CARPETA.is_dir():
    print("ERROR: No se encuentra la carpeta:")
    print(CARPETA)
    input("\nPresiona Enter para salir...")
    raise SystemExit

archivos = sorted(
    (p for p in CARPETA.iterdir() if p.is_file()),
    key=lambda p: p.name.lower()
)

with SALIDA.open("w", newline="", encoding="utf-8-sig") as f:
    escritor = csv.writer(f, delimiter=";")
    escritor.writerow([
        "Archivo", "Extension", "Tamaño_bytes",
        "Tamaño_MB", "Firma_hex", "Es_AFS"
    ])

    for p in archivos:
        tam = p.stat().st_size
        with p.open("rb") as archivo:
            firma = archivo.read(16)

        es_afs = firma[:4] == b"AFS\x00"

        escritor.writerow([
            p.name,
            p.suffix,
            tam,
            round(tam / 1024 / 1024, 3),
            firma.hex(" ").upper(),
            "SI" if es_afs else "NO"
        ])

print(f"Archivos encontrados: {len(archivos)}")
print(f"Inventario guardado en:\n{SALIDA}")

for p in archivos:
    print(f"{p.name:25} {p.stat().st_size:>14,} bytes")

input("\nPresiona Enter para cerrar...")