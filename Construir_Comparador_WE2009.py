# -*- coding: utf-8 -*-
"""Comparador integral de IDs para PES 2009 PC / Winning Eleven 2009 PS3.
Solo lectura: abre Proyecto 2.zip y genera CSV/MD nuevos. No modifica archivos fuente.
Uso: py Construir_Comparador_WE2009.py "Proyecto 2.zip" [carpeta_salida]
Requiere solo Python 3 (biblioteca estándar).
"""
import csv, hashlib, io, re, sys, zipfile
from pathlib import Path
from collections import Counter

DEFAULT_ZIP = Path(__file__).with_name('Proyecto 2.zip')
OUT_DEFAULT = Path(__file__).with_name('Comparador_WE2009_salida')
FILES = {
    'table': 'Proyecto/12_TABLA_VERSIONES_PC.csv',
    'pc_inv': 'Proyecto/EDIT01_PC_inventario.txt',
    'ps3_inv': 'Proyecto/EDIT01_PS3_inventario.txt',
    'changes': 'Proyecto/10_CAMBIOS_BASE_DATOS_PS3.csv',
    'architecture': 'Proyecto/17_ARQUITECTURA_CONVERSOR_PC_PS3.md',
}
INV_RE = re.compile(r'^\s*ID\s+(\d+)\s+(.*?)\s{2,}(Special|Default)\s+cara=(\d+)\s+pelo=(\d+)\s*$')

def read_csv(z, name):
    return list(csv.DictReader(io.StringIO(z.read(name).decode('utf-8-sig')), delimiter=';'))

def read_inventory(z, name):
    out = {}
    for line in z.read(name).decode('utf-8-sig', errors='replace').splitlines():
        m = INV_RE.match(line)
        if m:
            pid = int(m.group(1))
            out[pid] = {'name': m.group(2).strip(), 'face_type': m.group(3),
                        'face': int(m.group(4)), 'hair': int(m.group(5))}
    return out

def sha(data): return hashlib.sha256(data).hexdigest()

def main():
    zp = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_ZIP
    outdir = Path(sys.argv[2]) if len(sys.argv) > 2 else OUT_DEFAULT
    outdir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zp, 'r') as z:
        missing = [v for v in FILES.values() if v not in z.namelist()]
        if missing: raise SystemExit('Faltan archivos dentro del ZIP: ' + ', '.join(missing))
        table = read_csv(z, FILES['table'])
        pc = read_inventory(z, FILES['pc_inv'])
        ps3 = read_inventory(z, FILES['ps3_inv'])
        changes = read_csv(z, FILES['changes'])
        arch = z.read(FILES['architecture']).decode('utf-8-sig', errors='replace')
        source_hashes = {k: sha(z.read(v)) for k,v in FILES.items()}
        names = set(z.namelist())
        nested_bins = [n for n in names if n.lower().endswith(('data.bin','pes2009_edit01.bin','edit01.bin'))]
        bin_hashes = [(n, len(z.read(n)), sha(z.read(n))) for n in sorted(nested_bins)]

    # Normalize and validate the version matrix.
    rows=[]; seen=set()
    for r in table:
        pid=int(r['PlayerID'])
        if pid in seen: raise SystemExit(f'ID duplicado en tabla de versiones: {pid}')
        seen.add(pid)
        flags={k:(r[k].strip()=='1') for k in ('En 1.1','En 1.2','En 1.3','En PS3 1160')}
        p=pc.get(pid); s=ps3.get(pid)
        rows.append({
            'PlayerID':pid, 'Nombre_tabla':r['Nombre'],
            'PC_1_1':int(flags['En 1.1']), 'PC_1_2':int(flags['En 1.2']),
            'PC_1_3':int(flags['En 1.3']), 'PS3_game_data_1160':int(flags['En PS3 1160']),
            'PC_EDIT01_inventario':int(pid in pc), 'PS3_EDIT01_inventario':int(pid in ps3),
            'Estado_versiones':r['Estado'], 'Cambios_1_1_a_1_2':r['Cambios 1.1->1.2'],
            'Cambios_1_2_a_1_3':r['Cambios 1.2->1.3'],
            'Club_1_0_1_2_1_3':r['Club (1.0/1.2/1.3)'], 'Seleccion':r['Seleccion'],
            'Nota_PS3':r['Nota PS3'],
            'PC_inv_nombre':p['name'] if p else '', 'PC_inv_tipo_cara':p['face_type'] if p else '',
            'PC_inv_cara':p['face'] if p else '', 'PC_inv_pelo':p['hair'] if p else '',
            'PS3_inv_nombre':s['name'] if s else '', 'PS3_inv_tipo_cara':s['face_type'] if s else '',
            'PS3_inv_cara':s['face'] if s else '', 'PS3_inv_pelo':s['hair'] if s else '',
            'Categoria_comparacion': ('En todos los inventarios/versiones' if all(flags.values()) and p and s else
                'PC1.2 y PS3 EDIT01' if flags['En 1.2'] and s else
                'Solo game data PS3 1160' if flags['En PS3 1160'] and not s else
                'Revisar discrepancia de inventario')
        })
    rows.sort(key=lambda x:x['PlayerID'])
    table_ids={int(r['PlayerID']) for r in table}
    sets={
      'tabla_1_1':{int(r['PlayerID']) for r in table if r['En 1.1']=='1'},
      'tabla_1_2':{int(r['PlayerID']) for r in table if r['En 1.2']=='1'},
      'tabla_1_3':{int(r['PlayerID']) for r in table if r['En 1.3']=='1'},
      'tabla_ps3_1160':{int(r['PlayerID']) for r in table if r['En PS3 1160']=='1'},
      'inventario_pc':set(pc), 'inventario_ps3':set(ps3),
    }
    sums={k:len(v) for k,v in sets.items()}
    validations={
      'PC_inventory_equals_1_1': sets['inventario_pc']==sets['tabla_1_1'],
      'PS3_inventory_equals_1_2': sets['inventario_ps3']==sets['tabla_1_2'],
      'PC1_2_equals_PS3_EDIT01': sets['tabla_1_2']==sets['inventario_ps3'],
      'PS3_game_data_contains_PS3_EDIT01': sets['inventario_ps3'] <= sets['tabla_ps3_1160'],
      'table_ids_equal_PS3_game_data': table_ids==sets['tabla_ps3_1160'],
    }
    # Differences for machine-readable audit.
    diff_rows=[]
    for label,a,b in [
      ('PC_inv_vs_tabla_1_1',sets['inventario_pc'],sets['tabla_1_1']),
      ('PS3_inv_vs_tabla_1_2',sets['inventario_ps3'],sets['tabla_1_2']),
      ('PS3_game_data_no_EDIT01',sets['tabla_ps3_1160'],sets['inventario_ps3']),
      ('PC1_3_no_PS3_game_data',sets['tabla_1_3'],sets['tabla_ps3_1160']),
    ]:
      for pid in sorted(a-b): diff_rows.append({'Comparacion':label,'PlayerID':pid})
      for pid in sorted(b-a): diff_rows.append({'Comparacion':label+'_solo_segundo_conjunto','PlayerID':pid})

    csv_path=outdir/'Comparador_integral_6309_IDs.csv'
    with csv_path.open('w',newline='',encoding='utf-8-sig') as f:
      w=csv.DictWriter(f,fieldnames=list(rows[0].keys()),delimiter=';'); w.writeheader(); w.writerows(rows)
    diff_path=outdir/'Diferencias_de_conjuntos.csv'
    with diff_path.open('w',newline='',encoding='utf-8-sig') as f:
      w=csv.DictWriter(f,fieldnames=['Comparacion','PlayerID'],delimiter=';'); w.writeheader(); w.writerows(diff_rows)
    change_path=outdir/'Cambios_base_PS3_452.csv'
    with change_path.open('w',newline='',encoding='utf-8-sig') as f:
      w=csv.DictWriter(f,fieldnames=list(changes[0].keys()),delimiter=';'); w.writeheader(); w.writerows(changes)

    cats=Counter(r['Categoria'] for r in changes)
    states=Counter(r['Estado'] for r in table)
    special_pc=Counter(x['face_type'] for x in pc.values())
    special_ps3=Counter(x['face_type'] for x in ps3.values())
    pc_ps3_common=set(pc)&set(ps3)
    face_diffs=sum(pc[i]['face']!=ps3[i]['face'] for i in pc_ps3_common)
    hair_diffs=sum(pc[i]['hair']!=ps3[i]['hair'] for i in pc_ps3_common)
    name_case_only=sum(pc[i]['name'].casefold()==ps3[i]['name'].casefold() and pc[i]['name']!=ps3[i]['name'] for i in pc_ps3_common)
    report=[]
    report += ['# Comparador integral — Winning Eleven 2009 PS3 / PES 2009 PC','',
      '## Alcance y seguridad','',
      '- Análisis **solo lectura**. El ZIP fuente no se modifica; los tres archivos generados son salidas nuevas.',
      '- La tabla maestra contiene los 6.309 IDs presentes en `12_TABLA_VERSIONES_PC.csv`.',
      '- Los inventarios incluidos en el ZIP no representan ambos PC 1.2: el inventario PC coincide con PC 1.1; el inventario PS3 coincide con PC 1.2.',
      '- Por eso, el comparador conserva la etiqueta de versión y no presenta como comparación PC 1.2 vs PS3 los campos extraídos del inventario PC 1.1.', '',
      '## Recuentos', '']
    for k,v in sums.items(): report.append(f'- {k}: **{v:,}**'.replace(',','.'))
    report += ['', '## Validaciones de conjuntos','']
    for k,v in validations.items(): report.append(f'- {k}: **{"OK" if v else "NO COINCIDE"}**')
    report += ['', '## Resultado principal','',
      f'- IDs de PC 1.2: {len(sets["tabla_1_2"]):,}.'.replace(',','.'),
      f'- IDs de PS3 EDIT01 inventariados: {len(sets["inventario_ps3"]):,}.'.replace(',','.'),
      f'- Diferencia entre ambos conjuntos: {len(sets["tabla_1_2"] ^ sets["inventario_ps3"])} IDs.',
      f'- IDs de PS3 game data 1160 que no aparecen en PS3 EDIT01: {len(sets["tabla_ps3_1160"]-sets["inventario_ps3"])}.',
      f'- IDs de PC 1.3 que no aparecen en PS3 game data 1160: {len(sets["tabla_1_3"]-sets["tabla_ps3_1160"])}.', '',
      '## Categorías de `10_CAMBIOS_BASE_DATOS_PS3.csv`','']
    for k,v in cats.items(): report.append(f'- {k}: **{v}**')
    report += ['', '## Estado de versiones (columna original)','']
    for k,v in states.most_common(): report.append(f'- {k}: {v}')
    report += ['', '## Comparación cara/pelo en inventarios','',
      f'- IDs comunes PC/PS3 en inventarios: {len(pc_ps3_common)}.',
      f'- Diferencias de cara cruda: {face_diffs}.',
      f'- Diferencias de pelo crudo: {hair_diffs}.',
      f'- Nombres iguales ignorando mayúsculas pero con distinta capitalización: {name_case_only}.',
      '- Advertencia: el inventario PC es de PC 1.1 y el inventario PS3 es de PC 1.2 según la tabla de versiones. Estas diferencias no deben interpretarse como cambios puros de plataforma.',
      '- Los slots de cara/pelo son los valores interpretados por los inventarios; no se usa el escaneo bruto de DATA.BIN cifrado.', '',
      '## Trazabilidad de fuentes','', f'- ZIP: `{zp.name}`', f'- SHA-256 ZIP: `{sha(zp.read_bytes())}`', '']
    for k,h in source_hashes.items(): report.append(f'- `{FILES[k]}` — SHA-256 del contenido: `{h}`')
    report += ['', '### Binarios contenidos en el ZIP','']
    for n,size,h in bin_hashes: report.append(f'- `{n}` — {size:,} bytes — SHA-256 `{h}`'.replace(',','.'))
    report += ['', '## Límites de interpretación','',
      '- Este comparador cruza pertenencia de IDs y campos ya presentes en los inventarios. No decodifica ni compara los 118 atributos PC/PS3.',
      '- El documento de arquitectura indica que el registro mide 216 bytes y que ID/nombres/cara/pelo tienen evidencia; el resto de los atributos PS3 continúa pendiente de mapear.',
      '- Los hashes de los binarios dentro de este ZIP deben contrastarse con los archivos actuales del usuario antes de afirmar que el inventario corresponde a esos binarios.',
      '- Hashes conocidos de los archivos actuales mencionados en el proyecto: PC original `afdae15c6997da3b4071886fe22080d7605f212a631f912a9c97d149154f1d2e`; PS3 DATA.BIN `8e2db38c9f54fb58e9f3918a607a42d1ef5e3ef28e52861b40db806faec8acf2`. Los binarios equivalentes dentro del ZIP tienen hashes distintos (ver lista anterior), por lo que no se da por probada la identidad de las bases.',
      '- Hay una discrepancia de nomenclatura que queda abierta: la tabla `12_TABLA_VERSIONES_PC.csv` etiqueta la versión más nueva como PC 1.3 (6.306 IDs), mientras que `17_ARQUITECTURA_CONVERSOR_PC_PS3.md` describe los 6.309 datos de juego PS3 como equivalentes a PC 1.4. No se fuerza una reconciliación.',
      '- Los tres IDs de `En PS3 1160` que no aparecen en `En 1.3` son: 30069, 38952 y 38953.',
      '- No se generan offsets de registros PS3 desde DATA.BIN cifrado ni se intenta escribir, descifrar, cifrar o firmar partidas.', '',
      '## Archivos generados','',
      '- `Comparador_integral_6309_IDs.csv`: una fila por ID, flags de presencia por versión y campos de inventario cuando existen.',
      '- `Diferencias_de_conjuntos.csv`: IDs que explican cualquier discrepancia entre los conjuntos comparados.',
      '- `Cambios_base_PS3_452.csv`: copia normalizada del CSV fuente de 452 entradas.',
      '- `Informe_comparador_integral.md`: este informe.', '']
    (outdir/'Informe_comparador_integral.md').write_text('\n'.join(report),encoding='utf-8')
    print('COMPARADOR GENERADO')
    print('ZIP:',zp)
    print('SALIDA:',outdir)
    print('RECUENTOS:',sums)
    print('VALIDACIONES:',validations)
    print('CAMBIOS:',dict(cats))
    print('CSV:',csv_path)
    print('INFORME:',outdir/'Informe_comparador_integral.md')

if __name__=='__main__': main()
