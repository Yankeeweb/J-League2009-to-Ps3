import csv
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("bridge", ROOT / "puente_masivo_ps3_pc.py")
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)

ps3 = (ROOT / "EDIT01_PS3.bin").read_bytes()
pc = (ROOT / "EDIT01_PC.bin").read_bytes()
bridge.validate_ps3_integrity(ps3, "EDIT01_PS3.bin")
bridge.validate_pc_crc32(pc, "EDIT01_PC.bin")

ps3_slots, ps3_by_id, ps3_dups, ps3_stats = bridge.index_records_with_duplicates(
    ps3, bridge.PS3_PLAYERS_OFFSET, "big", "PS3"
)
pc_slots, pc_by_id, pc_dups, pc_stats = bridge.index_records_with_duplicates(
    pc, bridge.PC_PLAYERS_OFFSET, "little", "PC"
)
matched, ambiguous, only_ps3, only_pc = bridge.resolve_player_correspondence(ps3_by_id, pc_by_id)

out = ROOT / "audit-output"
out.mkdir(exist_ok=True)
fields = ["pid", "slot", "offset_hex", "occurrence", "name", "shirt", "duplicate_count",
          "duplicate_slots", "stats_hex", "alt_plus_65536_pc", "alt_minus_65536_pc",
          "same_name_pc_other_id"]
with (out / "ps3_only_records.csv").open("w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for item in sorted(only_ps3, key=lambda x: (x["pid"], x["slot"])):
        pid = item["pid"]
        name_norm = item["name"].strip().casefold()
        same_name = [
            {"pid": p["pid"], "slot": p["slot"], "name": p["name"], "shirt": p["shirt"]}
            for p in pc_slots if p["pid"] and p["name"].strip().casefold() == name_norm
        ] if name_norm else []
        w.writerow({
            "pid": pid, "slot": item["slot"], "offset_hex": f'0x{item["offset"]:X}',
            "occurrence": item["occ"], "name": item["name"], "shirt": item["shirt"],
            "duplicate_count": len(ps3_by_id.get(pid, [])),
            "duplicate_slots": ";".join(str(x["slot"]) for x in ps3_by_id.get(pid, [])),
            "stats_hex": item["rec"][0x76:0x90].hex().upper(),
            "alt_plus_65536_pc": int(pid + 65536 in pc_by_id),
            "alt_minus_65536_pc": int(pid >= 65536 and pid - 65536 in pc_by_id),
            "same_name_pc_other_id": json.dumps(same_name, ensure_ascii=False),
        })

with (out / "ambiguous_ids.json").open("w", encoding="utf-8") as f:
    json.dump([
        {"pid": a["pid"],
         "ps3": [{"slot": x["slot"], "name": x["name"], "shirt": x["shirt"],
                  "stats_hex": x["rec"][0x76:0x90].hex().upper()} for x in a["ps3_unmatched"]],
         "pc": [{"slot": x["slot"], "name": x["name"], "shirt": x["shirt"],
                 "stats_hex": x["rec"][0x76:0x90].hex().upper()} for x in a["pc_unmatched"]]}
        for a in ambiguous
    ], f, ensure_ascii=False, indent=2)

summary = {
    "ps3_file_size": len(ps3), "pc_file_size": len(pc),
    "ps3_sha256": bridge.sha256_bytes(ps3), "pc_sha256": bridge.sha256_bytes(pc),
    "ps3_crc32": f'0x{int.from_bytes(ps3[8:12], "big"):08X}',
    "pc_crc32": f'0x{int.from_bytes(pc[0x108:0x10C], "little"):08X}',
    "ps3_inventory": ps3_stats, "pc_inventory": pc_stats,
    "matched_pairs": len(matched), "ambiguous_ids": len(ambiguous),
    "ps3_only_records": len(only_ps3), "pc_only_records": len(only_pc),
    "ps3_only_unique_ids": len({x["pid"] for x in only_ps3}),
    "pc_duplicate_id_groups": len(pc_dups), "ps3_duplicate_id_groups": len(ps3_dups),
    "note": "Read-only inventory. Name matches and +/-65536 candidates are leads only, not automatic identity matches."
}
(out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
(out / "summary.txt").write_text(
    "\n".join(f"{k}: {v}" for k, v in summary.items()), encoding="utf-8"
)
print(json.dumps(summary, ensure_ascii=False, indent=2))
