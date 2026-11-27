
from pathlib import Path
import hashlib

ROOT = Path(r"F:\PS3\SAVEDATA")

folders = [
    "BLJM60098EOPTION01",
    "BLJM60098ML02",
    "BLJM60098EEDIT01"
]

output = ROOT.parent / "WE2009_CABECERAS.txt"

lines = []

for folder in folders:

    path = ROOT / folder / "DATA.BIN"

    if not path.exists():
        lines.append(f"\nNO ENCONTRADO: {path}")
        continue

    data = path.read_bytes()

    lines.append("=" * 60)
    lines.append(f"GUARDADO: {folder}")
    lines.append(f"TAMANO: {len(data)} bytes")
    lines.append(
        "SHA256: " + hashlib.sha256(data).hexdigest()
    )

    lines.append("\nPRIMEROS 256 BYTES:")

    for offset in range(0, min(256, len(data)), 16):

        chunk = data[offset:offset + 16]

        hex_data = " ".join(
            f"{b:02X}" for b in chunk
        )

        ascii_data = "".join(
            chr(b) if 32 <= b <= 126 else "."
            for b in chunk
        )

        lines.append(
            f"{offset:08X}  {hex_data:<47}  {ascii_data}"
        )

    lines.append("\nULTIMOS 64 BYTES:")
    lines.append(data[-64:].hex(" ").upper())

text = "\n".join(lines)

output.write_text(text, encoding="utf-8")

print(text)
print("\nInforme guardado en:")
print(output)

input("\nPresiona Enter para salir...")
