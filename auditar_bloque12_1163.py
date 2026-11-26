
import sys
import struct
import zlib
import csv
from pathlib import Path

# ============================================================
# AUDITORIA DE unnamed_1163.bin
# Extrae y analiza el bloque 12.
# NO modifica el archivo original.
# ============================================================

PLAYER_IDS = {
    1739: "ORTEGA",
    5980: "HILDEBRAND",
    66546: "KRUGER",
    67755: "MESSENGER",
    71516: "HULEGRASE",
}

BLOCK_NUMBER = 12
WESYS_SIGNATURE = b"WESYS"
MARKER = 0xFFFFFFF0


def main():

    if len(sys.argv) < 2:
        print("Uso:")
        print("py -3 auditar_bloque12_1163.py unnamed_1163.bin")
        input("\nPresiona Enter para salir...")
        return

    source = Path(sys.argv[1])

    if not source.is_file():
        raise FileNotFoundError(
            "No se encuentra el archivo: " + str(source)
        )

    raw = source.read_bytes()

    print("Archivo:", source.name)
    print("Tamano:", len(raw), "bytes")

    # --------------------------------------------------------
    # VALIDAR CABECERA WESYS
    # --------------------------------------------------------

    if len(raw) < 16:
        raise ValueError("Archivo demasiado pequeno.")

    if raw[3:8] != WESYS_SIGNATURE:
        raise ValueError(
            "Firma WESYS incorrecta. Bytes iniciales: "
            + raw[:16].hex(" ")
        )

    print("Firma WESYS: correcta")

    expected_size = struct.unpack_from(">I", raw, 12)[0]

    # --------------------------------------------------------
    # DESCOMPRIMIR CONTENIDO ZLIB
    # --------------------------------------------------------

    try:
        decompressed = zlib.decompress(raw[16:])
    except zlib.error as error:
        raise ValueError(
            "Error al descomprimir ZLIB: " + str(error)
        )

    print("Tamano descomprimido:", len(decompressed))

    if len(decompressed) != expected_size:
        print("ADVERTENCIA: el tamano no coincide.")
        print("Cabecera:", expected_size)
        print("Real:", len(decompressed))

    # --------------------------------------------------------
    # LEER DIRECTORIO
    # --------------------------------------------------------

    if len(decompressed) < 8:
        raise ValueError("Datos descomprimidos incompletos.")

    count = struct.unpack_from(">I", decompressed, 0)[0]
    table_start = struct.unpack_from(">I", decompressed, 4)[0]

    if count > 100:
        raise ValueError("Cantidad de bloques sospechosa.")

    if table_start + count * 12 > len(decompressed):
        raise ValueError("Directorio fuera de los limites.")

    entries = []

    for index in range(count):

        pos = table_start + index * 12

        offset, length, marker = struct.unpack_from(
            ">III", decompressed, pos
        )

        if offset + length > len(decompressed):
            raise ValueError(
                "Bloque fuera de limites: " + str(index)
            )

        entries.append((offset, length, marker))

    print("Bloques detectados:", count)

    # --------------------------------------------------------
    # MOSTRAR DIRECTORIO
    # --------------------------------------------------------

    for index, (offset, length, marker) in enumerate(entries):

        print(
            "Bloque", index,
            "| Offset:", hex(offset),
            "| Longitud:", hex(length),
            "| Marker:", hex(marker)
        )

    # --------------------------------------------------------
    # EXTRAER BLOQUE 12
    # --------------------------------------------------------

    if BLOCK_NUMBER >= len(entries):
        raise ValueError("No existe el bloque 12.")

    offset, length, marker = entries[BLOCK_NUMBER]

    block = decompressed[offset:offset + length]

    prefix = source.stem + "_bloque12"

    bin_name = prefix + ".bin"
    csv_name = prefix + "_palabras.csv"
    txt_name = prefix + "_informe.txt"

    Path(bin_name).write_bytes(block)

    # --------------------------------------------------------
    # BUSCAR IDS EN BIG ENDIAN Y LITTLE ENDIAN
    # --------------------------------------------------------

    matches = []

    for pos in range(0, len(block) - 3, 4):

        be = struct.unpack_from(">I", block, pos)[0]
        le = struct.unpack_from("<I", block, pos)[0]

        if be in PLAYER_IDS:

            matches.append((
                pos,
                offset + pos,
                "BE",
                be,
                PLAYER_IDS[be]
            ))

        if le in PLAYER_IDS:

            matches.append((
                pos,
                offset + pos,
                "LE",
                le,
                PLAYER_IDS[le]
            ))

    # --------------------------------------------------------
    # GENERAR CSV
    # --------------------------------------------------------

    with open(
        csv_name,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.writer(file, delimiter=";")

        writer.writerow([
            "Offset_bloque",
            "Offset_descomprimido",
            "Endian",
            "ID",
            "Jugador"
        ])

        writer.writerows(matches)

    # --------------------------------------------------------
    # GENERAR INFORME TXT
    # --------------------------------------------------------

    with open(txt_name, "w", encoding="utf-8") as file:

        file.write("AUDITORIA unnamed_1163.bin\n")
        file.write("=" * 60 + "\n\n")

        file.write("Archivo: " + str(source.resolve()) + "\n")
        file.write("Tamano original: " + str(len(raw)) + "\n")
        file.write(
            "Tamano descomprimido: "
            + str(len(decompressed)) + "\n"
        )

        file.write("Cantidad de bloques: " + str(count) + "\n\n")

        file.write("DIRECTORIO COMPLETO\n")
        file.write("-" * 60 + "\n")

        for index, (off, size, mark) in enumerate(entries):

            file.write(
                f"Bloque {index:02d}: "
                f"offset=0x{off:X}, "
                f"longitud=0x{size:X}, "
                f"marker=0x{mark:08X}\n"
            )

        file.write("\nBLOQUE ANALIZADO\n")
        file.write("-" * 60 + "\n")

        file.write("Numero: " + str(BLOCK_NUMBER) + "\n")
        file.write("Offset: " + hex(offset) + "\n")
        file.write("Longitud: " + str(length) + " bytes\n")
        file.write("Marker: " + hex(marker) + "\n")

        file.write("\nCOINCIDENCIAS\n")
        file.write("-" * 60 + "\n")

        if not matches:

            file.write("No se encontraron coincidencias.\n")

        else:

            for pos, absolute, endian, value, name in matches:

                file.write(
                    f"{name}: ID={value}, "
                    f"Endian={endian}, "
                    f"Offset bloque=0x{pos:X}, "
                    f"Offset absoluto=0x{absolute:X}\n"
                )

        file.write("\nINTERPRETACION\n")
        file.write("-" * 60 + "\n")

        file.write(
            "Las coincidencias son indicios binarios. "
            "No demuestran por si solas que el bloque "
            "sea una lista de jugadores bloqueados, "
            "disponibles o pertenecientes a NO BELONGING.\n"
        )

    # --------------------------------------------------------
    # RESULTADO
    # --------------------------------------------------------

    print("\nAUDITORIA TERMINADA")
    print("Bloque analizado:", BLOCK_NUMBER)
    print("Offset:", hex(offset))
    print("Longitud:", length)
    print("Coincidencias:", len(matches))

    print("\nArchivos generados:")
    print(bin_name)
    print(csv_name)
    print(txt_name)

    input("\nPresiona Enter para salir...")


if __name__ == "__main__":

    try:
        main()

    except Exception as error:

        print("\nERROR:", error)
        input("\nPresiona Enter para salir...")
