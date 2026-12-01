import csv, json, re, zlib
from pathlib import Path
from collections import Counter

ROOT=Path(__file__).resolve().parent
PS3_OFF=0x20
PC_OFF=0x120
RS=216
RESERVED=range(1048576,1048736)

def wesys_blocks(path, count, expected):
    raw=path.read_bytes()
    if len(raw)<16 or raw[3:8]!=b"WESYS":
        raise ValueError(f"{path.name}: firma WESYS incorrecta")
    cs=int.from_bytes(raw[8:12],"big"); ds=int.from_bytes(raw[12:16],"big")
    if 16+cs>len(raw) or any(raw[16+cs:]):
        raise ValueError(f"{path.name}: longitud/padding incorrectos")
    dec=zlib.decompress(raw[16:16+cs])
    if len(dec)!=ds or int.from_bytes(dec[:4],"big")!=count:
        raise ValueError(f"{path.name}: cabecera/directorio incorrecto")
    blocks=[]
    for i in range(count):
        p=8+i*12
        off=int.from_bytes(dec[p:p+4],"big")
        size=int.from_bytes(dec[p+4:p+8],"big")
        mark=int.from_bytes(dec[p+8:p+12],"big")
        if mark!=0xFFFFFFF0 or off+size>len(dec) or size!=expected[i]:
            raise ValueError(f"{path.name}: bloque {i} inválido")
        blocks.append(dec[off:off+size])
    return raw,dec,blocks

def ror8(v):
    return ((v>>1)|((v<<7)&255))&255

def main():
    cross_path=ROOT/"audit-output"/"ps3_only_303_crosswalk.csv"
    with cross_path.open("r",encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    ps3=(ROOT/"EDIT01_PS3.bin").read_bytes()
    pc=(ROOT/"EDIT01_PC.bin").read_bytes()
    _,_,b1160=wesys_blocks(ROOT/"unnamed_1160.bin",4,[6309*216,281*128,281*32,6309*12])
    _,_,b1163=wesys_blocks(ROOT/"unnamed_1163.bin",13,[116,44,648,644,564,296,296,296,1664,144,1176,132,2372])
    block_ids=[{int.from_bytes(b[i:i+4],"big") for i in range(0,len(b),4)
                if int.from_bytes(b[i:i+4],"big")} for b in b1163]
    fake_text=(ROOT/"Fake_Players.txt").read_text(encoding="utf-8-sig",errors="replace")
    fake_ids={int(m.group(1)) for line in fake_text.splitlines()
              if (m:=re.match(r"\s*(\d+)\s+",line))}
    outrows=[]
    diff_freq=Counter()
    alt_total=alt_stats=alt_fake=0
    same_total=same_stats=same_shirt=0
    bcounts=Counter()
    rosterless_1163=0
    for row in rows:
        pid=int(row["pid"])
        pslot=int(row["ps3_slot"])
        prec=ps3[PS3_OFF+pslot*RS:PS3_OFF+(pslot+1)*RS]
        slot_text=row["slot_1160"]
        rec1160=None
        if slot_text:
            sl=int(slot_text)
            rec1160=b1160[0][sl*RS:(sl+1)*RS]
        diffs=[i for i,(a,b) in enumerate(zip(prec,rec1160)) if a!=b] if rec1160 else []
        for i in diffs: diff_freq[i]+=1
        stat_same=bool(rec1160 and prec[0x76:0x90]==rec1160[0x76:0x90])
        blocks=[f"B{i:02d}" for i,ids in enumerate(block_ids) if pid in ids]
        for b in blocks: bcounts[b]+=1
        if int(row["roster_reference_count"])==0 and blocks: rosterless_1163+=1

        alt=json.loads(row["alternate_pc_candidates"])
        for c in alt:
            slot=int(c["pc_slot"])
            crec=pc[PC_OFF+slot*RS:PC_OFF+(slot+1)*RS]
            match=all(crec[0x76+i]==ror8(prec[0x76+i]) for i in range(26))
            c["stats_match_26_of_26_rechecked"]=match
            c["listed_in_Fake_Players_txt_rechecked"]=int(c["pc_pid"]) in fake_ids
            alt_total+=1; alt_stats+=match; alt_fake+=c["listed_in_Fake_Players_txt_rechecked"]

        same=json.loads(row["same_name_pc_other_ids"])
        for c in same:
            slot=int(c["pc_slot"])
            crec=pc[PC_OFF+slot*RS:PC_OFF+(slot+1)*RS]
            match=all(crec[0x76+i]==ror8(prec[0x76+i]) for i in range(26))
            shirt=prec[0x60:0x70].split(b"\0",1)[0].decode("ascii","replace").strip().casefold()==c["pc_shirt"].strip().casefold()
            c["stats_match_26_of_26_rechecked"]=match
            c["shirt_exact_rechecked"]=shirt
            same_total+=1; same_stats+=match; same_shirt+=shirt

        row.update({
            "diff_offsets_vs_1160":json.dumps([f"0x{x:02X}" for x in diffs]),
            "diff_count_vs_1160":len(diffs),
            "stats_26_bytes_identical_to_1160":stat_same,
            "unnamed_1163_blocks":json.dumps(blocks),
            "alt_candidates_rechecked":json.dumps(alt,ensure_ascii=False),
            "same_name_candidates_rechecked":json.dumps(same,ensure_ascii=False)
        })
        outrows.append(row)

    fields=list(outrows[0].keys())
    with (ROOT/"audit-output"/"ps3_only_303_deep.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(outrows)
    player_ids={int.from_bytes(b1160[0][i:i+4],"big") for i in range(0,len(b1160[0]),RS)
                if int.from_bytes(b1160[0][i:i+4],"big")}
    roster_ids=[int.from_bytes(b1160[1][t*128+j*4:t*128+j*4+4],"big")
                for t in range(281) for j in range(32)]
    unknown={x for x in roster_ids if x and x not in player_ids}
    summary={
      "crosswalk_rows":len(rows),
      "record_vs_1160":{"identical_records":sum(not json.loads(r["diff_offsets_vs_1160"]) for r in outrows),
          "different_records":sum(bool(json.loads(r["diff_offsets_vs_1160"])) for r in outrows),
          "stats_block_identical":sum(r["stats_26_bytes_identical_to_1160"] for r in outrows),
          "most_frequent_differing_offsets":[{"offset":f"0x{k:02X}","records":v} for k,v in diff_freq.most_common(30)]},
      "alternate_ID_candidates":{"records":alt_total,"stats_26_of_26":alt_stats,
          "listed_in_Fake_Players_txt":alt_fake},
      "same_name_candidates":{"records":same_total,"stats_26_of_26":same_stats,"shirt_exact":same_shirt},
      "unnamed_1163":{"unique_reference_counts_by_block":dict(bcounts),
          "rosterless_of_303_also_in_1163":rosterless_1163,
          "total_distinct_303_with_any_1163_reference":sum(bool(json.loads(r["unnamed_1163_blocks"])) for r in outrows)},
      "1160_roster_integrity":{"unique_nonzero_roster_IDs_without_player_record":len(unknown),
          "unknown_IDs_that_are_reserved_markers":sum(x in RESERVED for x in unknown),
          "unknown_nonreserved_IDs":sorted(x for x in unknown if x not in RESERVED),
          "reserved_markers_present_in_rosters":sum(x in RESERVED for x in roster_ids)}
    }
    (ROOT/"audit-output"/"deep_summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
