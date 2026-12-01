import csv
import importlib.util
import json
import re
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("bridge", ROOT / "puente_masivo_ps3_pc.py")
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)


def is_reserved(pid):
    return 1048576 <= pid <= 1048735


def read_scsv(path):
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def norm(value):
    import unicodedata
    value = unicodedata.normalize("NFKD", (value or "").strip().casefold())
    value = "".join(c for c in value if not unicodedata.combining(c))
    value = value.replace("ø", "o").replace("æ", "ae").replace("œ", "oe").replace("ß", "ss")
    return re.sub(r"[^a-z0-9]+", "", value)


def parse_1160(path):
    raw = path.read_bytes()
    if len(raw) < 16 or raw[4:8] != b"WESYS":
        raise ValueError("unnamed_1160.bin: firma WESYS incorrecta.")
    csize, dsize = int.from_bytes(raw[8:12], "big"), int.from_bytes(raw[12:16], "big")
    if 16 + csize > len(raw) or any(raw[16 + csize:]):
        raise ValueError("unnamed_1160.bin: longitud/padding incorrectos.")
    dec = zlib.decompress(raw[16:16 + csize])
    if len(dec) != dsize or int.from_bytes(dec[:4], "big") != 4:
        raise ValueError("unnamed_1160.bin: descompresión o directorio inválido.")
    blocks = []
    for i in range(4):
        p = 8 + i * 12
        off = int.from_bytes(dec[p:p+4], "big")
        size = int.from_bytes(dec[p+4:p+8], "big")
        marker = int.from_bytes(dec[p+8:p+12], "big")
        if marker != 0xFFFFFFF0 or off + size > len(dec):
            raise ValueError(f"Directorio 1160 inválido en bloque {i}.")
        blocks.append(dec[off:off+size])
    if [len(b) for b in blocks] != [6309*216, 281*128, 281*32, 6309*12]:
        raise ValueError("Dimensiones de bloques 1160 inesperadas.")

    players = {}
    for slot in range(6309):
        rec = blocks[0][slot*216:(slot+1)*216]
        pid = int.from_bytes(rec[:4], "big")
        if pid:
            players[pid] = {"slot":slot, "name":bridge.decode_cstr(rec[0x32:0x60],"utf-8"),
                            "shirt":bridge.decode_cstr(rec[0x60:0x70],"ascii"), "rec":rec}
    rosters, numbers, lookup, unknown = [], [], {}, []
    for team in range(281):
        roster = [int.from_bytes(blocks[1][team*128+j*4:team*128+j*4+4],"big") for j in range(32)]
        nums = list(blocks[2][team*32:(team+1)*32])
        rosters.append(roster); numbers.append(nums)
        for pos,pid in enumerate(roster):
            if pid:
                lookup.setdefault(pid,[]).append({"team_index":team,"position":pos,"shirt_number":nums[pos]})
                if pid not in players:
                    unknown.append(pid)
    return raw,dec,blocks,players,rosters,numbers,lookup,unknown


def main():
    ps3=(ROOT/"EDIT01_PS3.bin").read_bytes()
    pc=(ROOT/"EDIT01_PC.bin").read_bytes()
    bridge.validate_ps3_integrity(ps3,"EDIT01_PS3.bin")
    bridge.validate_pc_crc32(pc,"EDIT01_PC.bin")
    ps3_slots,ps3_all,_,ps3_raw=bridge.index_records_with_duplicates(ps3,bridge.PS3_PLAYERS_OFFSET,"big","PS3")
    pc_slots,pc_all,_,pc_raw=bridge.index_records_with_duplicates(pc,bridge.PC_PLAYERS_OFFSET,"little","PC")

    ps3_reserved={k:v for k,v in ps3_all.items() if is_reserved(k)}
    pc_reserved={k:v for k,v in pc_all.items() if is_reserved(k)}
    ps3_players={k:v for k,v in ps3_all.items() if not is_reserved(k)}
    pc_players={k:v for k,v in pc_all.items() if not is_reserved(k)}
    matched,ambiguous,only_ps3,only_pc=bridge.resolve_player_correspondence(ps3_players,pc_players)

    raw1160,dec1160,blocks,p1160,rosters,numbers,roster_lookup,unknown=parse_1160(ROOT/"unnamed_1160.bin")
    team_rows=read_scsv(ROOT/"Teams.csv")
    team_names=[r.get("TEAMNAME","").strip() for r in team_rows]
    historical=read_scsv(ROOT/"fase2_ausentes.csv")
    hist_inventory=read_scsv(ROOT/"26_AUSENTES_EDIT01_PS3.csv")
    hist_team={int(r["ID"]):r.get("Equipo(s)","").strip() for r in hist_inventory if r.get("ID","").isdigit()}
    hist_ids={int(r["ID"]) for r in historical if r.get("ID","").isdigit()}

    # Validación del índice de plantilla y de Teams.csv usando los 359 casos históricos.
    hist_roster_ok=hist_team_ok=hist_checked=0
    hist_mismatches=[]
    for h in historical:
        if not h.get("ID","").isdigit(): continue
        pid=int(h["ID"]); value=(h.get("Plantillas_indice_posicion") or "").strip()
        if ":" not in value: continue
        a,b=value.split(":",1)
        if not (a.isdigit() and b.isdigit()): continue
        ti,pos=int(a),int(b); hist_checked+=1
        zmatch=ti<len(rosters) and 0<=pos<32 and rosters[ti][pos]==pid
        omatch=ti<len(rosters) and 1<=pos<=32 and rosters[ti][pos-1]==pid
        if zmatch or omatch: hist_roster_ok+=1
        tname=team_names[ti] if ti<len(team_names) else ""
        expected=hist_team.get(pid,"")
        tmatch=bool(tname and expected and norm(tname)==norm(expected))
        if tmatch: hist_team_ok+=1
        if not (zmatch or omatch) or not tmatch:
            hist_mismatches.append({"pid":pid,"team_index":ti,"position_csv":pos,
                                    "roster_match":bool(zmatch or omatch),"Teams_csv":tname,
                                    "historical_team":expected,"team_name_match":tmatch})

    out=ROOT/"audit-output"; out.mkdir(exist_ok=True)
    fields=["pid","ps3_slot","ps3_offset_hex","ps3_name","ps3_shirt","in_1160_player_base",
            "slot_1160","name_1160","shirt_1160","record_216_bytes_identical_1160",
            "roster_reference_count","roster_references","historical_359_overlap",
            "alternate_pc_candidates","same_name_pc_other_ids","ps3_stats_hex"]
    rows=[]
    for item in sorted(only_ps3,key=lambda x:(x["pid"],x["slot"])):
        pid=item["pid"]; base=p1160.get(pid); refs=roster_lookup.get(pid,[])
        refout=[]
        for r in refs:
            ti,pos,num=r["team_index"],r["position"],r["shirt_number"]
            refout.append({"team_index":ti,"team_name":team_names[ti] if ti<len(team_names) else None,
                           "position_zero_based":pos,"position_one_based":pos+1,
                           "shirt_number":None if num==255 else num})
        alternatives=[]
        for alt in (pid+65536,pid-65536):
            if alt<0: continue
            for c in pc_players.get(alt,[]):
                stat_match=all(c["rec"][0x76+i]==bridge.ror8(item["rec"][0x76+i],1) for i in range(26))
                alternatives.append({"pc_pid":alt,"pc_slot":c["slot"],"pc_name":c["name"],
                    "pc_shirt":c["shirt"],"name_exact":norm(item["name"])==norm(c["name"]),
                    "shirt_exact":norm(item["shirt"])==norm(c["shirt"]),
                    "stats_match_after_ps3_to_pc_transform_26_of_26":stat_match})
        n=norm(item["name"])
        same=[{"pc_pid":c["pid"],"pc_slot":c["slot"],"pc_name":c["name"],"pc_shirt":c["shirt"]}
              for c in pc_slots if c["pid"] and not is_reserved(c["pid"]) and c["pid"]!=pid and n and norm(c["name"])==n]
        rows.append({"pid":pid,"ps3_slot":item["slot"],"ps3_offset_hex":f'0x{item["offset"]:X}',
            "ps3_name":item["name"],"ps3_shirt":item["shirt"],"in_1160_player_base":bool(base),
            "slot_1160":base["slot"] if base else "","name_1160":base["name"] if base else "",
            "shirt_1160":base["shirt"] if base else "",
            "record_216_bytes_identical_1160":bool(base and base["rec"]==item["rec"]),
            "roster_reference_count":len(refs),"roster_references":json.dumps(refout,ensure_ascii=False),
            "historical_359_overlap":pid in hist_ids,"alternate_pc_candidates":json.dumps(alternatives,ensure_ascii=False),
            "same_name_pc_other_ids":json.dumps(same,ensure_ascii=False),
            "ps3_stats_hex":item["rec"][0x76:0x90].hex().upper()})

    with (out/"ps3_only_303_crosswalk.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
    with (out/"historical_359_team_validation.json").open("w",encoding="utf-8") as f:
        json.dump({"checked":hist_checked,"roster_position_matches":hist_roster_ok,
                   "team_name_matches":hist_team_ok,"mismatches":hist_mismatches},f,ensure_ascii=False,indent=2)
    with (out/"ambiguous_ids.json").open("w",encoding="utf-8") as f:
        json.dump([{"pid":a["pid"],"ps3":[{"slot":x["slot"],"name":x["name"],"shirt":x["shirt"],
            "stats_hex":x["rec"][0x76:0x90].hex().upper()} for x in a["ps3_unmatched"]],
            "pc":[{"slot":x["slot"],"name":x["name"],"shirt":x["shirt"],
            "stats_hex":x["rec"][0x76:0x90].hex().upper()} for x in a["pc_unmatched"]]} for a in ambiguous],
            f,ensure_ascii=False,indent=2)

    summary={
      "file_sha256":{"EDIT01_PS3":bridge.sha256_bytes(ps3),"EDIT01_PC":bridge.sha256_bytes(pc),
                     "unnamed_1160":bridge.sha256_bytes(raw1160)},
      "slots":{"total":6660,"PS3_empty":ps3_raw["empty_slots"],"PC_empty":pc_raw["empty_slots"]},
      "reserved_create_player_markers":{"range":[1048576,1048735],"PS3_unique":len(ps3_reserved),
          "PS3_records":sum(map(len,ps3_reserved.values())),"PC_unique":len(pc_reserved),
          "PC_records":sum(map(len,pc_reserved.values())),"common":len(set(ps3_reserved)&set(pc_reserved))},
      "real_players_excluding_markers":{"PS3_records":sum(map(len,ps3_players.values())),
          "PS3_unique":len(ps3_players),"PC_records":sum(map(len,pc_players.values())),
          "PC_unique":len(pc_players),"PC_duplicate_ID_groups":sum(len(v)>1 for v in pc_players.values())},
      "correspondence_excluding_markers":{"matched":len(matched),"ambiguous_IDs":len(ambiguous),
          "PS3_only":len(only_ps3),"PC_only":len(only_pc)},
      "unnamed_1160":{"decompressed_bytes":len(dec1160),"player_records_including_dummy":len(blocks[0])//216,
          "player_IDs":len(p1160),"roster_teams":len(rosters),"unique_rostered_IDs":len(roster_lookup),
          "nonzero_roster_references":sum(pid!=0 for team in rosters for pid in team),
          "roster_IDs_without_player_record":len(unknown),"Teams_csv_rows":len(team_names),
          "unmapped_team_indices":[i for i in range(len(rosters)) if i>=len(team_names)]},
      "PS3_only_303":{"found_in_1160":sum(r["in_1160_player_base"] for r in rows),
          "referenced_by_rosters":sum(r["roster_reference_count"]>0 for r in rows),
          "not_referenced_by_rosters":sum(r["roster_reference_count"]==0 for r in rows),
          "total_roster_references":sum(r["roster_reference_count"] for r in rows),
          "overlap_with_historical_359":sum(r["historical_359_overlap"] for r in rows),
          "alternate_PC_candidate_records":sum(len(json.loads(r["alternate_pc_candidates"])) for r in rows),
          "same_name_PC_candidates":sum(bool(json.loads(r["same_name_pc_other_ids"])) for r in rows)},
      "historical_359_validation":{"checked":hist_checked,"roster_position_matches":hist_roster_ok,
          "team_name_matches":hist_team_ok,"mismatches":len(hist_mismatches)},
      "notes":["Los 160 IDs reservados para Crear Jugador se excluyen de los conteos de futbolistas.",
          "Las coincidencias +/-65536 y por nombre son pistas, no emparejamientos automáticos.",
          "Los nombres de equipo solo se asignan cuando hay fila correspondiente en Teams.csv.",
          "Auditoría de solo lectura; no modifica los binarios."]}
    (out/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    (out/"summary.txt").write_text("\n".join(f"{k}: {v}" for k,v in summary.items()),encoding="utf-8")
    print(json.dumps(summary,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
