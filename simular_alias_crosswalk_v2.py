#!/usr/bin/env python3
"""Simulador DRY RUN del crosswalk v2. Nunca escribe ni reconstruye binarios EDIT01."""
import argparse, csv, hashlib, json, sys, zlib
from pathlib import Path

PS3_SIZE, PC_SIZE = 3747344, 3747600
PS3_OFF, PC_OFF, STRIDE, SLOTS = 0x20, 0x120, 0xD8, 6660
STAT_OFF, STAT_COUNT, EXPECTED_ROWS = 0x76, 26, 30

def rol8(v):
    return ((v << 1) & 0xff) | (v >> 7)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def crc_pc(data):
    if len(data) != PC_SIZE: raise ValueError(f"EDIT01 PC tamaño inválido: {len(data)}")
    b = bytearray(data[0x100:]); b[8:12] = b"\0"*4
    return zlib.crc32(b) & 0xffffffff

def crc_ps3(data):
    b = bytearray(data); b[8:12] = b"\0"*4
    return zlib.crc32(b) & 0xffffffff

def validate_ps3(data):
    if len(data) != PS3_SIZE: raise ValueError(f"EDIT01 PS3 tamaño inválido: {len(data)}")
    if int.from_bytes(data[4:8],"big") != len(data)-0x20: raise ValueError("Cabecera PS3 inválida")
    actual, stored = crc_ps3(data), int.from_bytes(data[8:12],"big")
    if actual != stored: raise ValueError(f"CRC PS3 inválido: almacenado={stored:08X}, calculado={actual:08X}")
    return actual

def validate_pc(data, label):
    actual, stored = crc_pc(data), int.from_bytes(data[0x108:0x10c],"little")
    if actual != stored: raise ValueError(f"CRC PC inválido en {label}: almacenado={stored:08X}, calculado={actual:08X}")
    return actual

def rec(data, base, slot, endian):
    if not 0 <= slot < SLOTS: raise ValueError(f"Slot fuera de rango: {slot}")
    off=base+slot*STRIDE; raw=data[off:off+STRIDE]
    if len(raw)!=STRIDE: raise ValueError(f"Registro truncado en slot {slot}")
    return int.from_bytes(raw[:4],endian),raw,off

def boolval(s, field):
    v=s.strip().lower()
    if v not in ("true","false"): raise ValueError(f"Booleano inválido {field}: {s}")
    return v=="true"

def load_crosswalk(path):
    with path.open(encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
    required=("source_pc_pid","source_pc_slot","target_ps3_primary_pid","target_ps3_primary_slot",
              "target_ps3_mirror_pid","target_ps3_mirror_slot","mirror_active_in_ps3_roster",
              "mirror_roster_matches_pc_exactly","status","write_enabled")
    if len(rows)!=EXPECTED_ROWS: raise ValueError(f"Se esperaban 30 filas de crosswalk; hay {len(rows)}")
    if not rows or any(k not in rows[0] for k in required): raise ValueError("Faltan columnas del crosswalk v2")
    unique={k:set() for k in ("source_pc_pid","source_pc_slot","target_ps3_primary_pid",
                              "target_ps3_primary_slot","target_ps3_mirror_pid",
                              "target_ps3_mirror_slot","all_destination_slots")}
    out=[]
    for n,r in enumerate(rows,2):
        x=dict(r)
        for k in required[:6]:
            try: x[k]=int(r[k])
            except Exception as e: raise ValueError(f"Fila {n}: {k} no es entero") from e
        x["mirror_active_in_ps3_roster"]=boolval(r["mirror_active_in_ps3_roster"],"mirror_active")
        x["mirror_roster_matches_pc_exactly"]=boolval(r["mirror_roster_matches_pc_exactly"],"mirror_exact")
        x["write_enabled"]=boolval(r["write_enabled"],"write_enabled")
        if x["status"]!="candidate_review" or x["write_enabled"]: raise ValueError(f"Fila {n}: escritura/estado no seguro")
        if abs(x["source_pc_pid"]-x["target_ps3_primary_pid"])!=65536: raise ValueError(f"Fila {n}: delta PID no es ±65536")
        if x["target_ps3_mirror_pid"]!=x["source_pc_pid"]: raise ValueError(f"Fila {n}: PID espejo no coincide")
        if x["mirror_active_in_ps3_roster"]!=x["mirror_roster_matches_pc_exactly"]:
            raise ValueError(f"Fila {n}: espejo activo sin coincidencia exacta o viceversa")
        for k in unique:
            vals=[x["target_ps3_primary_slot"],x["target_ps3_mirror_slot"]] if k=="all_destination_slots" else [x[k]]
            for v in vals:
                if v in unique[k]: raise ValueError(f"Fila {n}: colisión {k}={v}")
                unique[k].add(v)
        out.append(x)
    return out

def check_pc_scope(base,edit):
    if len(base)!=PC_SIZE or len(edit)!=PC_SIZE: raise ValueError("Tamaño PC distinto o inválido")
    a,b=PC_OFF,PC_OFF+SLOTS*STRIDE
    for i,(x,y) in enumerate(zip(base,edit)):
        if x!=y and not (a<=i<b or 0x108<=i<0x10c):
            raise ValueError(f"Cambio PC fuera de tabla jugadores/CRC: 0x{i:X}")

def check_pc_record(base,edit,slot):
    attack_changed=base[0x76]!=edit[0x76]
    side_ok=base[0x70:0x72]==b"\0\0" and edit[0x70:0x72]==b"\xff\xff" and attack_changed
    if base[0x70:0x72]!=edit[0x70:0x72] and not side_ok:
        raise ValueError(f"Slot PC {slot}: efecto lateral desconocido +0x70..71")
    for a,b in ((0x72,0x76),(0x90,0x96),(0x97,0x9c),(0x9c,0x9e),(0x9e,0xd8)):
        if base[a:b]!=edit[a:b]: raise ValueError(f"Slot PC {slot}: campo protegido cambiado +0x{a:02X}")

def simulate(ps3,pc_base,pc_edit,rows):
    validate_ps3(ps3); validate_pc(pc_base,"baseline"); validate_pc(pc_edit,"editado")
    check_pc_scope(pc_base,pc_edit)
    primary=bytearray(ps3); with_mirrors=bytearray(ps3)
    changes=[]; ignored=[]; unmapped=[]; players=[]
    mapped={r["source_pc_slot"] for r in rows}
    for slot in range(SLOTS):
        pid0,b,_=rec(pc_base,PC_OFF,slot,"little")
        pid1,e,_=rec(pc_edit,PC_OFF,slot,"little")
        if pid0!=pid1: raise ValueError(f"PlayerID PC alterado en slot {slot}")
        check_pc_record(b,e,slot)
        if b!=e and slot not in mapped:
            unmapped.append({"pc_slot":slot,"pc_pid":pid0,"action":"no_propagado_sin_correspondencia_v2"})
    for x in rows:
        spid,ss=x["source_pc_pid"],x["source_pc_slot"]
        ppid,ps=x["target_ps3_primary_pid"],x["target_ps3_primary_slot"]
        mpid,ms=x["target_ps3_mirror_pid"],x["target_ps3_mirror_slot"]
        a,base,boff=rec(pc_base,PC_OFF,ss,"little")
        b,edit,eoff=rec(pc_edit,PC_OFF,ss,"little")
        c,p_orig,poff=rec(ps3,PS3_OFF,ps,"big")
        d,m_orig,moff=rec(ps3,PS3_OFF,ms,"big")
        if (a,b,c,d)!=(spid,spid,ppid,mpid): raise ValueError(f"PID/slot no coincide para PC {spid}/{ss}")
        mirror=x["mirror_active_in_ps3_roster"] and x["mirror_roster_matches_pc_exactly"]
        for i in range(STAT_COUNT):
            o=STAT_OFF+i
            if rol8(base[o])!=p_orig[o]: raise ValueError(f"Baseline no coincide con primario {ppid}/{ps}, stat {i}")
            if mirror and rol8(base[o])!=m_orig[o]: raise ValueError(f"Baseline no coincide con espejo {mpid}/{ms}, stat {i}")
        nchanges=0
        for i in range(STAT_COUNT):
            o=STAT_OFF+i
            if base[o]==edit[o]: continue
            new=rol8(edit[o]); primary[poff+o]=new; with_mirrors[poff+o]=new
            changes.append({"source_pc_pid":spid,"source_pc_slot":ss,"target_ps3_pid":ppid,
                "target_ps3_slot":ps,"destination":"primary","stat_index_0_based":i,
                "record_offset_hex":f"0x{o:02X}","file_offset_hex":f"0x{poff+o:X}",
                "pc_old":base[o],"pc_new":edit[o],"ps3_old_hex":f"{p_orig[o]:02X}",
                "ps3_new_hex":f"{new:02X}",
                "validation":"Attack_validado_en_consola" if i==0 else "Pendiente_validacion_individual_en_consola"})
            nchanges+=1
            if mirror:
                with_mirrors[moff+o]=new
                changes.append({"source_pc_pid":spid,"source_pc_slot":ss,"target_ps3_pid":mpid,
                    "target_ps3_slot":ms,"destination":"mirror_preview_only","stat_index_0_based":i,
                    "record_offset_hex":f"0x{o:02X}","file_offset_hex":f"0x{moff+o:X}",
                    "pc_old":base[o],"pc_new":edit[o],"ps3_old_hex":f"{m_orig[o]:02X}",
                    "ps3_new_hex":f"{new:02X}","validation":"No_aplicar_sin_aprobacion_y_prueba"})
        fields=[]
        for a,b,label in ((0x04,0x70,"nombres_textos"),(0x70,0x76,"campos_auxiliares"),(0x90,0xd8,"campos_no_validados")):
            if base[a:b]!=edit[a:b]: fields.append(label)
        if fields: ignored.append({"source_pc_pid":spid,"source_pc_slot":ss,"fields":fields,"action":"no_propagado"})
        players.append({"source_pc_pid":spid,"source_pc_slot":ss,"primary_ps3_pid":ppid,
            "primary_ps3_slot":ps,"mirror_ps3_pid":mpid,"mirror_ps3_slot":ms,
            "mirror_active_exact":mirror,"changed_stats":nchanges})
    c1=crc_ps3(primary); primary[8:12]=c1.to_bytes(4,"big")
    c2=crc_ps3(with_mirrors); with_mirrors[8:12]=c2.to_bytes(4,"big")
    validate_ps3(bytes(primary)); validate_ps3(bytes(with_mirrors))
    return {"mode":"DRY_RUN_READ_ONLY","binary_files_written":False,"manifest_rows":len(rows),
        "primary_destinations":len({x["target_ps3_primary_slot"] for x in rows}),
        "active_exact_mirror_candidates":sum(x["mirror_active_in_ps3_roster"] for x in rows),
        "primary_stat_changes":sum(x["destination"]=="primary" for x in changes),
        "mirror_preview_stat_changes":sum(x["destination"]=="mirror_preview_only" for x in changes),
        "ignored_pc_records_with_non_stat_changes":len(ignored),"unmapped_pc_records_changed_not_propagated":len(unmapped),
        "original_ps3_crc32":f"{int.from_bytes(ps3[8:12],'big'):08X}",
        "simulated_primary_only_ps3_crc32":f"{c1:08X}",
        "simulated_primary_plus_mirror_preview_crc32":f"{c2:08X}",
        "source_sha256":{"EDIT01_PS3":sha(ps3),"EDIT01_PC_BASELINE":sha(pc_base),"EDIT01_PC_EDITED":sha(pc_edit)},
        "safety":{"write_enabled_rows":0,"mirror_changes_are_preview_only":True,"rosters_modified":False,
                  "names_modified":False,"non_stat_ps3_bytes_modified":False,"manual_approval_required":True},
        "players":players,"changes":changes,"ignored_changes":ignored,"unmapped_pc_changes":unmapped}

def self_test():
    for v in range(256):
        if rol8(v)!=(((v<<1)&255)|(v>>7)): raise AssertionError("ROL8")
    ps3=bytearray(PS3_SIZE); pc=bytearray(PC_SIZE)
    ps3[4:8]=(PS3_SIZE-0x20).to_bytes(4,"big")
    po=PS3_OFF+2*STRIDE; mo=PS3_OFF+3*STRIDE; so=PC_OFF+STRIDE
    ps3[po:po+4]=(1601).to_bytes(4,"big"); ps3[mo:mo+4]=(67137).to_bytes(4,"big")
    pc[so:so+4]=(67137).to_bytes(4,"little")
    for i in range(26):
        pc[so+STAT_OFF+i]=20+i
        ps3[po+STAT_OFF+i]=rol8(20+i); ps3[mo+STAT_OFF+i]=rol8(20+i)
    ps3[8:12]=crc_ps3(ps3).to_bytes(4,"big"); pc[0x108:0x10c]=crc_pc(pc).to_bytes(4,"little")
    edited=bytearray(pc); edited[so+STAT_OFF]+=1
    edited[0x108:0x10c]=crc_pc(edited).to_bytes(4,"little")
    row={"source_pc_pid":67137,"source_pc_slot":1,"target_ps3_primary_pid":1601,
        "target_ps3_primary_slot":2,"target_ps3_mirror_pid":67137,"target_ps3_mirror_slot":3,
        "mirror_active_in_ps3_roster":True,"mirror_roster_matches_pc_exactly":True}
    out=simulate(bytes(ps3),bytes(pc),bytes(edited),[row])
    assert out["primary_stat_changes"]==1 and out["mirror_preview_stat_changes"]==1
    assert out["binary_files_written"] is False and out["safety"]["mirror_changes_are_preview_only"]
    assert out["simulated_primary_only_ps3_crc32"]!=out["original_ps3_crc32"]
    print("[PASS] ROL8, CRC, offsets, destino primario, espejo preview-only y no escritura")

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ps3",type=Path,default=Path("EDIT01_PS3.bin"))
    ap.add_argument("--pc-baseline",type=Path,default=Path("EDIT01_PC.bin"))
    ap.add_argument("--pc-edited",type=Path,default=Path("EDIT01_PC_EDITADO.bin"))
    ap.add_argument("--crosswalk",type=Path,default=Path("alias_crosswalk_v2_candidate.csv"))
    ap.add_argument("--json-out",type=Path,default=Path("alias_crosswalk_v2_dry_run.json"))
    ap.add_argument("--csv-out",type=Path,default=Path("alias_crosswalk_v2_dry_run.csv"))
    ap.add_argument("--self-test",action="store_true")
    a=ap.parse_args()
    if a.self_test: self_test(); return 0
    for p in (a.ps3,a.pc_baseline,a.pc_edited,a.crosswalk):
        if not p.is_file(): raise FileNotFoundError(f"No se encuentra {p}")
    result=simulate(a.ps3.read_bytes(),a.pc_baseline.read_bytes(),a.pc_edited.read_bytes(),load_crosswalk(a.crosswalk))
    a.json_out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    cols=("source_pc_pid","source_pc_slot","target_ps3_pid","target_ps3_slot","destination",
          "stat_index_0_based","record_offset_hex","file_offset_hex","pc_old","pc_new",
          "ps3_old_hex","ps3_new_hex","validation")
    with a.csv_out.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=cols,extrasaction="ignore"); w.writeheader(); w.writerows(result["changes"])
    print(json.dumps({k:v for k,v in result.items() if k not in ("players","changes","ignored_changes","unmapped_pc_changes")},ensure_ascii=False,indent=2))
    print(f"Informes: {a.json_out} y {a.csv_out}")
    return 0

if __name__=="__main__":
    try: raise SystemExit(main())
    except Exception as e:
        print(f"[BLOQUEO DRY RUN] {e}",file=sys.stderr); raise SystemExit(1)
