import os
import zlib

def identificar_datos(data):
    if not data:
        return "Vacío"
    
    # Buscar firmas conocidas de PES / WE PS2
    if b"WEPLDATA" in data[:64]:
        return "BASE DE DATOS DE JUGADORES (PES 6 / WE 10 / PES 2007 - Firma: WEPLDATA)"
    if b"WEDB" in data[:64]:
        return "BASE DE DATOS (PES 2008 / 2009 / 2010 - Firma: WEDB)"
    if b"PES2009" in data[:128] or b"WE2009" in data[:128]:
        return "ARCHIVO DE SISTEMA / BD PES 2009"
    if b"PES2008" in data[:128] or b"WE2008" in data[:128]:
        return "ARCHIVO DE SISTEMA / BD PES 2008"
    
    # Detectar si parece tabla de nombres/textos (muchos caracteres ASCII/UTF-16 seguidos)
    imprimibles = sum(1 for b in data[:512] if 32 <= b <= 126 or b == 0)
    if len(data) > 64 and (imprimibles / min(len(data), 512)) > 0.75:
        muestra = data[:120].replace(b"\x00", b" ").decode("latin-1", errors="ignore").strip()
        muestra = " ".join(muestra.split())[:60]
        return f"POSIBLE TABLA DE TEXTOS / NOMBRES (Muestra: '{muestra}...')"
    
    # Detectar contenedores AFS o gráficos TIM2/txs
    if data[:4] == b"AFS\x00":
        return "CONTENEDOR AFS"
    if data[:4] == b"TIM2":
        return "TEXTURA / GRÁFICO PS2 (TIM2)"
    
    hex_inicio = data[:16].hex(" ").upper()
    return f"BINARIO DESCONOCIDO (Inicio hex: {hex_inicio})"

def extraer_zlib(filepath, out_dir):
    with open(filepath, "rb") as f:
        raw = f.read()

    nombre_base = os.path.splitext(os.path.basename(filepath))[0]
    resultados = []

    # Caso 1: El archivo entero es un flujo Zlib directo (ej. empieza en 78 9C)
    if len(raw) > 2 and raw[0] == 0x78 and raw[1] in (0x01, 0x5E, 0x9C, 0xDA):
        try:
            decomp = zlib.decompress(raw)
            out_name = f"{nombre_base}_descomprimido.bin"
            with open(os.path.join(out_dir, out_name), "wb") as out_f:
                out_f.write(decomp)
            tipo = identificar_datos(decomp)
            resultados.append(f"  -> [Zlib directo] Guardado como '{out_name}' ({len(decomp)} bytes) -> {tipo}")
            return resultados
        except Exception:
            pass

    # Caso 2: Contenedor múltiple de Konami (busca bloques Zlib internos)
    pos = 0
    indice = 0
    while pos < len(raw) - 2:
        if raw[pos] == 0x78 and raw[pos + 1] in (0x01, 0x5E, 0x9C, 0xDA):
            try:
                decomp_obj = zlib.decompressobj()
                decomp = decomp_obj.decompress(raw[pos:])
                if len(decomp) > 16:
                    out_name = f"{nombre_base}_parte_{indice:02d}.bin"
                    with open(os.path.join(out_dir, out_name), "wb") as out_f:
                        out_f.write(decomp)
                    tipo = identificar_datos(decomp)
                    resultados.append(f"  -> [Bloque {indice:02d} @ offset 0x{pos:X}] '{out_name}' ({len(decomp)} bytes) -> {tipo}")
                    indice += 1
                    consumidos = len(raw[pos:]) - len(decomp_obj.unused_data)
                    pos += max(consumidos, 1)
                    continue
            except Exception:
                pass
        pos += 1

    # Caso 3: No está comprimido con Zlib
    if not resultados:
        tipo = identificar_datos(raw)
        resultados.append(f"  -> [Sin compresión Zlib] ({len(raw)} bytes) -> {tipo}")

    return resultados

def main():
    carpeta_actual = os.path.dirname(os.path.abspath(__file__))
    os.chdir(carpeta_actual)

    archivos_bin = [f for f in os.listdir(carpeta_actual) if f.lower().endswith(".bin") and os.path.isfile(f)]
    
    if not archivos_bin:
        print("No se encontraron archivos .bin en esta carpeta.")
        input("\nPresiona ENTER para salir...")
        return

    carpeta_salida = os.path.join(carpeta_actual, "DESCOMPRIMIDOS")
    os.makedirs(carpeta_salida, exist_ok=True)

    lineas_informe = ["=== INFORME DE ANÁLISIS DE ARCHIVOS BIN (PES / WE PS2) ===\n"]
    print(f"Analizando {len(archivos_bin)} archivos .bin...\n")

    for archivo in sorted(archivos_bin):
        encabezado = f"Archivo: {archivo}"
        print(encabezado)
        lineas_informe.append(encabezado)
        
        detalles = extraer_zlib(archivo, carpeta_salida)
        for d in detalles:
            print(d)
            lineas_informe.append(d)
        print()
        lineas_informe.append("")

    ruta_informe = os.path.join(carpeta_actual, "INFORME_BINS.txt")
    with open(ruta_informe, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas_informe))

    print("-" * 60)
    print("¡Listo! Archivos extraídos en la carpeta: DESCOMPRIMIDOS")
    print("Informe completo guardado en: INFORME_BINS.txt")
    input("\nPresiona ENTER para cerrar esta ventana...")

if __name__ == "__main__":
    main()
