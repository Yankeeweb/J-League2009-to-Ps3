#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Reconstruye el inventario de los 160 registros MASTERLEAGUE HIDE de WE 2009 PS3.

Uso:
  python reconstruir_masterleague_hide.py
  python reconstruir_masterleague_hide.py ruta/al/25_BASE_MAESTRA_JUGADORES_PS3.csv

El CSV de entrada debe estar en la misma carpeta que este script si no se pasa
una ruta. No modifica la base maestra ni ningún archivo del juego.
Genera: MASTERLEAGUE_HIDE_160_reconstruido.csv

IMPORTANTE:
- Los 160 registros/IDs y su grupo se extraen de la base maestra del proyecto.
- Las equivalencias reales solo se rellenan cuando están respaldadas por una
  fuente identificable. Los casos sin correspondencia quedan vacíos.
- ELAND se marca como discrepancia: la lista PES 2009 v1.40 lo identifica como
  Isah Eliakwu; un parche japonés de invierno de 2009 lo renombra como Edu Obasi.
"""

import csv
import sys
from pathlib import Path

SOURCE_URLS = (
    "https://pes.neoseeker.com/wiki/Unlockable_Players_in_PES_2009",
    "https://winningeleven.ninja-web.net/we2009/rename/classic-player.html",
    "https://w.atwiki.jp/winningeleven2009/pages/132.html",
)

# Correspondencias contrastadas en listados de PES/WE 2009.
# No completar automáticamente nombres que no estén aquí.
KNOWN = {
    "HEMNARA": ("Ivan Helguera", "confirmada", "PES 2009 v1.40; también listado como retirado en PES 2010"),
    "VASIO": ("Savio", "confirmada", "PES 2009 v1.40"),
    "EDIMARSUN": ("Edmilson", "confirmada", "PES 2009 v1.40"),
    "LONCIO": ("Francesco Lodi", "confirmada", "PES 2009 v1.40"),
    "MARINAMASSO": ("Ross McCormack", "confirmada", "PES 2009 v1.40"),
    "ELAND": ("Isah Eliakwu", "discrepancia", "PES 2009 v1.40 lo lista como Isah Eliakwu; parche japonés de invierno 2009 lo cambia a Edu Obasi"),
    "DANI CALMONA": ("Daniel Carvalho", "confirmada", "PES 2009 v1.40"),
    "DULAINGUI": ("Demba Ba", "confirmada", "PES 2009 v1.40"),
    "DZATZKIV": ("Alan Dzagoev", "confirmada", "PES 2009 v1.40"),
    "REVANT": ("Rivaldo", "confirmada", "PES 2009 v1.40; también guía japonesa WE 2009"),
    "ROMEYDA": ("Ronaldo", "confirmada", "PES 2009 v1.40; guía japonesa WE 2009"),
    "MAZMOLENO": ("Maxi Moralez", "confirmada", "PES 2009 v1.40; guía japonesa WE 2009"),
    "BALTHAN LOW": ("Vagner Love", "confirmada", "PES 2009 v1.40; guía japonesa WE 2009"),
    "VUETON": ("Juan Sebastian Veron", "confirmada", "PES 2009 v1.40; guía japonesa WE 2009"),
    "COUL LOMER": ("Claudio Lopez", "confirmada", "PES 2009 v1.40; guía japonesa WE 2009"),
    "D S LI": ("Lee Dong-Gook", "confirmada", "PES 2009 v1.40"),
    "J R AN": ("Ahn Jung-Hwan", "confirmada", "PES 2009 v1.40"),
    "MIMOUT": ("Johan Micoud", "confirmada", "PES 2009 v1.40"),
    "ROMECE": ("Laurent Robert", "confirmada", "PES 2009 v1.40"),
    "EICE MTONGHA": ("Emile Mpenza", "confirmada", "PES 2009 v1.40"),
    "DARIT": ("Edgar Davids", "confirmada", "PES 2009 v1.40"),
    "CREIBAAD": ("Patrick Kluivert", "confirmada", "PES 2009 v1.40"),
    "FROLA": ("Stefano Fiore", "confirmada", "PES 2009 v1.40"),
    "POPOCHSKI": ("Karel Poborsky", "confirmada", "PES 2009 v1.40"),
    "SIOM": ("Mehmet Scholl", "confirmada", "PES 2009 v1.40"),
    "SHIRAWTEL": ("Peter Schmeichel", "confirmada", "PES 2009 v1.40"),
    "SOLASAL": ("Ole Gunnar Solskjaer", "confirmada", "PES 2009 v1.40"),
    "SHURAK": ("Davor Suker", "confirmada", "PES 2009 v1.40"),
    "BORAMIKKI": ("Alen Boksic", "confirmada", "PES 2009 v1.40"),
    "MINILOVIC": ("Sinisa Mihajlovic", "confirmada", "PES 2009 v1.40"),
    "MIRAKENIC": ("Predrag Mijatovic", "confirmada", "PES 2009 v1.40"),
    "KAYUKIN": ("Valeri Karpin", "confirmada", "PES 2009 v1.40"),
    "MOWKERAI": ("Aleksandr Mostovoi", "confirmada", "PES 2009 v1.40"),
    "OTOKA": ("Jay-Jay Okocha", "confirmada", "PES 2009 v1.40"),
    "ATAHOA": ("Julius Aghahowa", "confirmada", "PES 2009 v1.40"),
    "OTENSE": ("Salomon Olembe", "confirmada", "PES 2009 v1.40"),
    "ELKAMA": ("Patrick M'Boma", "confirmada", "PES 2009 v1.40"),
    "MARCROAD": ("Brian McBride", "confirmada", "PES 2009 v1.40"),
    "CALMEN": ("Jorge Campos", "confirmada", "PES 2009 v1.40"),
    "BRANT": ("Cuauhtemoc Blanco", "confirmada", "PES 2009 v1.40"),
    "BORETTI": ("Jared Borgetti", "confirmada", "PES 2009 v1.40"),
    "O. COLDONA": ("Oscar Cordoba", "confirmada", "PES 2009 v1.40"),
    "CASHOO": ("Cafu", "confirmada", "PES 2009 v1.40"),
    "ROJEIO": ("Rogerio Ceni", "confirmada", "PES 2009 v1.40"),
    "SALSALO": ("Ivan Zamorano", "confirmada", "PES 2009 v1.40"),
    "CHIMRAL": ("Jose Luis Chilavert", "confirmada", "PES 2009 v1.40"),
    "REORA": ("Alvaro Recoba", "confirmada", "PES 2009 v1.40"),
    "AMONI": ("Roberto Ayala", "confirmada", "PES 2009 v1.40"),
    "ALONCAO": ("Marcos Assuncao", "confirmada", "PES 2009 v1.40"),
    "ZE ROMENTO": ("Ze Roberto", "confirmada", "PES 2009 v1.40"),
    "ROOTZ ELIQUELO": ("Luis Enrique", "confirmada", "PES 2009 v1.40"),
    "ILCAZA": ("Ivan Campo", "confirmada", "PES 2009 v1.40"),
    "SOMANI": ("Santiago Solari", "confirmada", "PES 2009 v1.40"),
    "CALZAIR": ("Santiago Canizares", "confirmada", "PES 2009 v1.40"),
    "WIEGO": ("George Weah", "confirmada", "PES 2009 v1.40"),
    "VON BOKKUR": ("Mark van Bommel", "confirmada", "PES 2009 v1.40"),
    "BOHREN": ("Zvonimir Boban", "confirmada", "PES 2009 v1.40"),
    "CHINEZAL": ("Enrico Chiesa", "confirmada", "PES 2009 v1.40"),
    "DEAN": ("Dede", "confirmada", "PES 2009 v1.40"),
    "KUBON": ("Samuel Kuffour", "confirmada", "PES 2009 v1.40"),
    "EFERVOLTZ": ("Stefan Effenberg", "confirmada", "PES 2009 v1.40"),
    "PJIROMEL": ("Michel Preud'homme", "confirmada", "PES 2009 v1.40"),
    "PARL SALSA": ("Paulo Sousa", "confirmada", "PES 2009 v1.40"),
    "SARTERIC": ("Dejan Savicevic", "confirmada", "PES 2009 v1.40"),
    "HANUE": ("Gheorghe Hagi", "confirmada", "PES 2009 v1.40"),
    "VERDONAN": ("Carlos Valderrama", "confirmada", "PES 2009 v1.40"),
    "SCIRENI": ("Enzo Scifo", "confirmada", "PES 2009 v1.40"),
    "MIL LANDELEF": ("Michael Laudrup", "confirmada", "PES 2009 v1.40"),
    "SIMANE": ("Giuseppe Signori", "confirmada", "PES 2009 v1.40"),
    "SKORIMILOV": ("Hristo Stoichkov", "confirmada", "PES 2009 v1.40"),
    "DURLMINTS": ("Kenny Dalglish", "confirmada", "PES 2009 v1.40"),
    "DELY RUN": ("Denis Law", "confirmada", "PES 2009 v1.40"),
    "IWAM RUSSEL": ("Ian Rush", "confirmada", "PES 2009 v1.40"),
    "BENUKI": ("George Best", "confirmada", "PES 2009 v1.40"),
    "PURSEL": ("Ferenc Puskas", "confirmada", "PES 2009 v1.40"),
    "ELCHERINO": ("Eusebio", "confirmada", "PES 2009 v1.40"),
    "YALEM": ("Lev Yashin", "confirmada", "PES 2009 v1.40"),
    "HUNO SAMETZ": ("Hugo Sanchez", "confirmada", "PES 2009 v1.40"),
    "FROEQUERTOLI": ("Enzo Francescoli", "confirmada", "PES 2009 v1.40"),
    "ENERZONE": ("Ewerthon", "confirmada", "PES 2009 v1.40"),
    "ZACCRITO": ("Cristian Zaccardo", "confirmada", "PES 2009 v1.40"),
    "RONDO": ("Frank Rost", "confirmada", "PES 2009 v1.40"),
    "PARGOE": ("Christian Pander", "confirmada", "PES 2009 v1.40"),
    "HARMEY": ("Mike Hanke", "confirmada", "PES 2009 v1.40"),
    "KISLANIC": ("Mladen Krstajic", "confirmada", "PES 2009 v1.40"),
    "MAJU FREITON": ("Manuel Friedrich", "confirmada", "PES 2009 v1.40"),
    "ROMELS": ("Simon Rolfes", "confirmada", "PES 2009 v1.40"),
    "WAQUIRSON": ("Washington", "confirmada", "PES 2009 v1.40"),
    "FAMLAN": ("Jefferson Farfan", "confirmada", "PES 2009 v1.40"),
    "DERCO": ("Carlos Diogo", "confirmada", "PES 2009 v1.40"),
    "SLATEL": ("Rudolf Skacel", "confirmada", "PES 2009 v1.40"),
    "REYKINCE": ("Michael Rensing", "confirmada", "PES 2009 v1.40"),
    "LANE": ("Christian Lell", "confirmada", "PES 2009 v1.40"),
    "ALOAR": ("Rene Adler", "confirmada", "PES 2009 v1.40"),
    "KOCAMOGA": ("Robin Nelisse", "confirmada", "PES 2009 v1.40"),
    "EZOJAZOL": ("Orlando Engelaar", "confirmada", "PES 2009 v1.40"),
    "BOULEZOZE": ("Khalid Boulahrouz", "confirmada", "PES 2009 v1.40"),
    "SANT": ("Tinga", "confirmada", "PES 2009 v1.40"),
    "BOGLON": ("Marcelo Bordon", "confirmada", "PES 2009 v1.40"),
    "BARMINHO": ("Fernando Baiano", "confirmada", "PES 2009 v1.40"),
    "SCHTORMOND": ("Jan Schlaudraff", "confirmada", "PES 2009 v1.40"),
    "WIRG": ("Tim Wiese", "confirmada", "PES 2009 v1.40"),
    "JOCHIMA": ("Jermaine Jones", "confirmada", "PES 2009 v1.40"),
    "HIGORE": ("Rene Higuita", "confirmada", "PES 2009 v1.40"),
    "LANDROAM": ("Brian Laudrup", "confirmada", "PES 2009 v1.40"),
    "RONA KIRA": ("Roger Milla", "confirmada", "PES 2009 v1.40"),
    "AGURASSEL": ("Mimoun Azaouagh", "confirmada", "PES 2009 v1.40"),
    "KEALMEIG": ("Stefan Kiessling", "confirmada", "PES 2009 v1.40"),
    "CRUNARI": ("Cristiano Lucarelli", "confirmada", "PES 2009 v1.40"),
    "HURANZE": ("Aaron Hunt", "confirmada", "PES 2009 v1.40"),
    "PURUZA": ("Antonio Puerta", "confirmada", "PES 2009 v1.40"),
    "BUSSARANA": ("Emilio Butragueno", "confirmada", "PES 2009 v1.40"),
    "WORKOLANN": ("Heiko Westermann", "confirmada", "PES 2009 v1.40"),
    "NULSHERAN": ("Nuri Sahin", "confirmada", "PES 2009 v1.40"),
    "HECTOR": ("Patrick Helmes", "confirmada", "PES 2009 v1.40"),
    "RAFNAL": ("Rafinha", "confirmada", "PES 2009 v1.40"),
    "NOLAND": ("Manuel Neuer", "confirmada", "PES 2009 v1.40"),
    "DAL DENGHI": ("David Degen", "confirmada", "PES 2009 v1.40"),
    "RARA SORAN": ("Rafael Sobis", "confirmada", "PES 2009 v1.40"),
    "BCARU": ("Breno", "confirmada", "PES 2009 v1.40"),
    "EL SORKU": ("Jose Ernesto Sosa", "confirmada", "PES 2009 v1.40"),
    "HUBELMEIS": ("Mats Hummels", "confirmada", "PES 2009 v1.40"),
    "TOJIKLABE": ("Toni Kroos", "confirmada", "PES 2009 v1.40"),
    "PARANCHI": ("Alberto Paloschi", "confirmada", "PES 2009 v1.40"),
    "TAGARD": ("Serdar Tasci", "confirmada", "PES 2009 v1.40"),
    "MEIAR": ("Marko Marin", "confirmada", "PES 2009 v1.40"),
    "KOTTJIB": ("Umit Korkmaz", "confirmada", "PES 2009 v1.40"),
    "HETANOQUI": ("Henrique", "confirmada", "PES 2009 v1.40"),
    "OGURA": ("Shinji Ono", "discrepancia", "PES 2009 v1.40 lo identifica como Shinji Ono; otras listas/ediciones lo asocian a Masashi Oguro. No resolver sin fijar edición/región."),
    "M D HO": ("Hong Myung-Bo", "confirmada", "PES 2009 v1.40"),
    "ALBERT": ("Alessandro Santos", "confirmada", "PES 2009 v1.40"),
    "STJANORIC": ("Dragan Stojkovic", "confirmada", "PES 2009 v1.40"),
    "MIYASHITA": ("Tsuneyasu Miyamoto", "confirmada", "PES 2009 v1.40"),
    "INAHARA": ("Junichi Inamoto", "confirmada", "PES 2009 v1.40"),
    "LAW KIT": ("Roy Keane", "confirmada", "PES 2009 v1.40"),
    "SAFACE": ("Robbie Savage", "confirmada", "PES 2009 v1.40"),
    "ANDY SCOLME": ("Andy Cole", "confirmada", "PES 2009 v1.40"),
    "FURIPASO": ("Kevin Phillips", "confirmada", "PES 2009 v1.40"),
    "CORSO": ("Fernando Couto", "confirmada", "PES 2009 v1.40"),
    "LOO CORNA": ("Rui Costa", "confirmada", "PES 2009 v1.40"),
    "ISLERO": ("Fernando Hierro", "confirmada", "PES 2009 v1.40"),
    "GULANGIALA": ("Pep Guardiola", "confirmada", "PES 2009 v1.40"),
    "MEYELENA": ("Gaizka Mendieta", "confirmada", "PES 2009 v1.40"),
    "BAMMAMU": ("Frank Baumann", "confirmada", "PES 2009 v1.40"),
    "HALAH SUMUL": ("Hakan Sukur", "confirmada", "PES 2009 v1.40"),
    "REGALIS": ("Serhiy Rebrov", "confirmada", "PES 2009 v1.40"),
    "PIDENA": ("Claudio Pizarro", "confirmada", "PES 2009 v1.40"),
    "SOIM": ("Juan Sorin", "confirmada", "PES 2009 v1.40"),
    "NIRASAKI": ("Hidetoshi Nakata", "confirmada", "PES 2009 v1.40"),
    "DAHOO": ("Ali Daei", "confirmada", "PES 2009 v1.40"),
    "FILLER": ("Robbie Fowler", "confirmada", "PES 2009 v1.40"),
    "MARKERIYO": ("Marcelinho Paraiba", "confirmada", "PES 2009 v1.40"),
    "BUZO": ("Hans-Jorg Butt", "confirmada", "PES 2009 v1.40"),
    "AGUOLA": ("Gerald Asamoah", "confirmada", "PES 2009 v1.40"),
    "KELEM": ("Sebastian Kehl", "confirmada", "PES 2009 v1.40"),
    "WANTOSE": ("Paulo Wanchope", "confirmada", "PES 2009 v1.40"),
    "DELACREZ": ("Ulises de la Cruz", "confirmada", "PES 2009 v1.40"),
    "TARNINO": ("Francesco Tavano", "confirmada", "PES 2009 v1.40"),
    "GUTIMACCI": ("Grafite", "confirmada", "PES 2009 v1.40"),
    "BIZQUA": ("Daniel Bilos", "confirmada", "PES 2009 v1.40"),
}

def norm(value):
    return " ".join((value or "").strip().upper().split())

def main():
    here = Path(__file__).resolve().parent
    source = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else here / "25_BASE_MAESTRA_JUGADORES_PS3.csv"
    output = here / "MASTERLEAGUE_HIDE_160_reconstruido.csv"

    if not source.exists():
        raise SystemExit(
            "No encuentro el CSV de entrada. Coloca 25_BASE_MAESTRA_JUGADORES_PS3.csv "
            "junto al script o pásale su ruta como argumento."
        )

    with source.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter=";")
        required = {"ID", "Nombre japones", "Nombre ingles", "Equipo(s) en plantillas"}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise SystemExit("Faltan columnas requeridas: " + ", ".join(sorted(missing)))
        rows = [
            row for row in reader
            if "MASTERLEAGUE HIDE" in (row.get("Equipo(s) en plantillas") or "").upper()
        ]

    rows.sort(key=lambda r: int(r["ID"]))
    if len(rows) != 160:
        raise SystemExit(
            f"Se esperaban 160 filas MASTERLEAGUE HIDE, pero se encontraron {len(rows)}. "
            "No se generó el resultado para evitar publicar un inventario parcial."
        )

    fields = [
        "ID", "Nombre japones", "Nombre ficticio", "Grupo",
        "ID relacionado", "En EDIT01 PS3 base", "En unnamed_1160 PS3",
        "Nombre real candidato", "Estado equivalencia", "Fuente/observacion",
        "Fuentes generales"
    ]

    with output.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, delimiter=";")
        writer.writeheader()
        for row in rows:
            fake = (row.get("Nombre ingles") or "").strip()
            real, status, note = KNOWN.get(norm(fake), ("", "pendiente", "Sin equivalencia incorporada; revisar fuentes y edición"))
            writer.writerow({
                "ID": row.get("ID", ""),
                "Nombre japones": row.get("Nombre japones", ""),
                "Nombre ficticio": fake,
                "Grupo": row.get("Equipo(s) en plantillas", ""),
                "ID relacionado": row.get("ID relacionado", ""),
                "En EDIT01 PS3 base": row.get("En EDIT01 PS3 base", ""),
                "En unnamed_1160 PS3": row.get("En unnamed_1160 PS3", ""),
                "Nombre real candidato": real,
                "Estado equivalencia": status,
                "Fuente/observacion": note,
                "Fuentes generales": " | ".join(SOURCE_URLS),
            })

    mapped = sum(1 for r in rows if norm(r.get("Nombre ingles")) in KNOWN)
    print(f"Inventario generado: {output}")
    print(f"Registros MASTERLEAGUE HIDE: {len(rows)}")
    print(f"Equivalencias incorporadas: {mapped}")
    print(f"Pendientes de identificar/verificar: {len(rows) - mapped}")
    print("No se modificó ningún archivo de origen.")

if __name__ == "__main__":
    main()
