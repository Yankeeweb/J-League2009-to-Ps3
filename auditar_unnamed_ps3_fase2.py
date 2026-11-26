
# ============================================================
# PES 2009 PS3 - AUDITORIA ESTRUCTURAL UNNAMED - FASE 2
# Solo lectura: NO modifica archivos originales.
# ============================================================

from pathlib import Path
import struct
import zlib
import csv
from datetime import datetime

# CARPETA DE TRABAJO
CARPETA = Path(
    r"C:\Users\Yankee\OneDrive\Documentos\PES2009 Editor 1.4 Files\unnamed PS3"
)

# IDs de jugadores investigados
JUGADORES = {
    1739: "ORTEGA",
    66546: "KRUGER",
    67755: "MESSENGER",
    5980: "HILDEBRAND",
    71516: "HULEGRASE",
}

ARCHIVO_TXT = CARPETA / "FASE2_informe_unnamed_PS3.txt"
ARCHIVO_CSV = CARPETA / "FASE2_coincidencias_unnamed_PS3.csv"

def buscar_patron(datos, patron):
    posiciones = []
    inicio = 0

    while True:
        pos = datos.find(patron, inicio)
        if pos == -1:
            break
        posiciones.append(pos)
        inicio = pos + 1

    return posiciones

def intentar_descomprimir(datos):
    """
    Prueba zlib desde distintos offsets iniciales.
    Devuelve los bloques descomprimidos encontrados.
    """
    resultados = []
    vistos = set()

    for inicio in range(min(64, len(datos))):
        try:
            obj = zlib.decompressobj()
            salida = obj.decompress(datos[inicio:])
            salida += obj.flush()

            if len(salida) > 0 and salida not in vistos:
                vistos.add(salida)
                resultados.append((inicio, salida))

        except zlib.error:
            pass

    return resultados

def buscar_ids(datos, archivo, origen, resultados):
    for jugador_id, nombre in JUGADORES.items():

        patrones = [
            ("32-bit LE", struct.pack("<I", jugador_id)),
            ("32-bit BE", struct.pack(">I", jugador_id)),
        ]

        for endianidad, patron in patrones:
            for pos in buscar_patron(datos, patron):
                resultados.append({
                    "archivo": archivo,
                    "origen": origen,
                    "jugador": nombre,
                    "id": jugador_id,
                    "tipo": endianidad,
                    "offset": hex(pos),
                    "offset_decimal": pos,
                })

def analizar_directorio(datos, archivo, origen, informe):
    """
    Busca marcas FFFFFFF0.
    Muestra bytes cercanos para estudiar posibles entradas
    de directorio. No presupone que cada coincidencia sea válida.
    """
    marcas = [
        ("LE", b"\xF0\xFF\xFF\xFF"),
        ("BE", b"\xFF\xFF\xFF\xF0"),
    ]

    for endianidad, marca in marcas:
        posiciones = buscar_patron(datos, marca)

        for pos in posiciones:
            inicio = max(0, pos - 8)
            fin = min(len(datos), pos + 12)
            fragmento = datos[inicio:fin]

            informe.append(
                f"  Marca FFFFFFF0 ({endianidad}) "
                f"en {hex(pos)}: {fragmento.hex(' ').upper()}"
            )

def main():
    if not CARPETA.exists():
        print("ERROR: No existe la carpeta configurada:")
        print(CARPETA)
        input("Presiona Enter para salir...")
        return

    archivos = [
        p for p in CARPETA.rglob("*")
        if p.is_file()
        and p.name not in (
            ARCHIVO_TXT.name,
            ARCHIVO_CSV.name
        )
    ]

    informe = []
    coincidencias = []

    informe.append("AUDITORIA PES 2009 PS3 - FASE 2")
    informe.append("=" * 65)
    informe.append(f"Fecha: {datetime.now()}")
    informe.append(f"Carpeta: {CARPETA}")
    informe.append(f"Archivos encontrados: {len(archivos)}")
    informe.append("Modo: SOLO LECTURA")
    informe.append("")

    for archivo in archivos:
        try:
            datos = archivo.read_bytes()
        except Exception as e:
            informe.append(f"ERROR leyendo {archivo.name}: {e}")
            continue

        informe.append("")
        informe.append("=" * 65)
        informe.append(f"ARCHIVO: {archivo.name}")
        informe.append(f"Ruta: {archivo}")
        informe.append(f"Tamaño: {len(datos)} bytes")
        informe.append(
            f"Primeros 32 bytes: {datos[:32].hex(' ').upper()}"
        )

        # Buscar IDs en el archivo original
        buscar_ids(
            datos,
            archivo.name,
            "ORIGINAL",
            coincidencias
        )

        # Buscar marcas de directorio en el original
        analizar_directorio(
            datos,
            archivo.name,
            "ORIGINAL",
            informe
        )

        # Intentar descompresión zlib
        bloques = intentar_descomprimir(datos)

        if bloques:
            informe.append("")
            informe.append(
                f"Bloques zlib encontrados: {len(bloques)}"
            )

        else:
            informe.append("No se detectó descompresión zlib.")

        for numero, (offset_inicio, descomprimido) in enumerate(
            bloques, start=1
        ):
            etiqueta = f"ZLIB_{numero}_desde_{hex(offset_inicio)}"

            informe.append("")
            informe.append(f"{etiqueta}")
            informe.append(
                f"Tamaño descomprimido: {len(descomprimido)} bytes"
            )
            informe.append(
                f"Primeros 48 bytes: "
                f"{descomprimido[:48].hex(' ').upper()}"
            )

            buscar_ids(
                descomprimido,
                archivo.name,
                etiqueta,
                coincidencias
            )

            analizar_directorio(
                descomprimido,
                archivo.name,
                etiqueta,
                informe
            )

        # Coincidencias de 16 bits: solo indicios secundarios
        informe.append("")
        informe.append("Coincidencias parciales de 16 bits:")

        for jugador_id, nombre in JUGADORES.items():
            if jugador_id > 65535:
                continue

            for endianidad, patron in [
                ("16-bit LE", struct.pack("<H", jugador_id)),
                ("16-bit BE", struct.pack(">H", jugador_id)),
            ]:
                posiciones = buscar_patron(datos, patron)

                if posiciones:
                    muestra = ", ".join(
                        hex(x) for x in posiciones[:20]
                    )
                    informe.append(
                        f"  {nombre} ({jugador_id}) "
                        f"{endianidad}: {muestra}"
                    )

    # Guardar informe TXT
    ARCHIVO_TXT.write_text(
        "\n".join(informe),
        encoding="utf-8"
    )

    # Guardar CSV
    columnas = [
        "archivo",
        "origen",
        "jugador",
        "id",
        "tipo",
        "offset",
        "offset_decimal",
    ]

    with ARCHIVO_CSV.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as f:
        escritor = csv.DictWriter(
            f,
            fieldnames=columnas
        )
        escritor.writeheader()
        escritor.writerows(coincidencias)

    print("")
    print("=" * 55)
    print("AUDITORIA FINALIZADA")
    print("=" * 55)
    print(f"Archivos examinados: {len(archivos)}")
    print(f"Coincidencias 32 bits: {len(coincidencias)}")
    print("")
    print("INFORMES GENERADOS:")
    print(ARCHIVO_TXT)
    print(ARCHIVO_CSV)
    print("")
    print("Los archivos originales no fueron modificados.")

    input("\nPresiona Enter para cerrar...")

if __name__ == "__main__":
    main()