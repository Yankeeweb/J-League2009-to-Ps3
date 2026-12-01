#!/usr/bin/env python3
"""Read-only validation of the 30 alternate PS3/PC player-ID pairs.

This does not modify EDIT01 files or the bridge importer.
"""
import csv
import json
import re
import zlib
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PS3_PATH = ROOT / "EDIT01_PS3.bin"
PC_PATH = ROOT / "EDIT01_PC.bin"
IDS1163_PATH = ROOT / "unnamed_1163.bin"
IDS1160_PATH = ROOT / "unnamed_1160.bin"
FAKE_PATH = ROOT / "Fake_Players.txt"
CSV_PATH = ROOT / "auditoria_alias_ids_30_confirmados.csv"
CROSSWALK_V2_PATH = ROOT / "alias_crosswalk_v2_candidate.csv"
OUT_PATH = ROOT / "alias_crosswalk_validation.json"

PS3_OFF = 0x20
PC_OFF = 0x120
RECORD_SIZE = 216
TOTAL_SLOTS = 6660
RESERVED = set(range(1048576, 1048736))
EXPECTED_1163 = [116, 44, 648, 644, 564, 296, 296, 296, 1664, 144, 1176, 132, 2372]
PS3_ROSTER_OFFSET = 0x15F380
PS3_SHIRT_OFFSET = 0x168000
PC_ROSTER_OFFSET = 0x15F480
PC_SHIRT_OFFSET = 0x168100
TEAM_COUNT = 281
SQUAD_SIZE = 32


def ror8(value):
    return ((value >> 1) | ((value << 7) & 0xFF)) & 0xFF


def decode_name(record):
    return record[0x32:0x60].split(bytes((0,)), 1)[0].decode("utf-8", errors="replace")


def decode_shirt(record):
    return record[0x60:0x70].split(bytes((0,)), 1)[0].decode("ascii", errors="replace")


def stats_match_pc_to_ps3(pc_record, ps3_record):
    return all(
        pc_record[0x76 + i] == ror8(ps3_record[0x76 + i])
        for i in range(26)
    )


def parse_records(data, offset, endian):
    by_id = defaultdict(list)
    for slot in range(TOTAL_SLOTS):
        start = offset + slot * RECORD_SIZE
        rec = data[start:start + RECORD_SIZE]
        if len(rec) != RECORD_SIZE:
            raise ValueError(f"Registro truncado en slot {slot}")
        pid = int.from_bytes(rec[:4], endian)
        if pid and pid not in RESERVED:
            by_id[pid].append({
                "slot": slot, "record": rec,
                "name": decode_name(rec), "shirt": decode_shirt(rec),
            })
    return by_id


def parse_1163_blocks(path):
    raw = path.read_bytes()
    if len(raw) < 16 or raw[3:8] != b"WESYS":
        raise ValueError("unnamed_1163: firma WESYS inválida")
    compressed_size = int.from_bytes(raw[8:12], "big")
    decompressed_size = int.from_bytes(raw[12:16], "big")
    dec = zlib.decompress(raw[16:16 + compressed_size])
    if len(dec) != decompressed_size or int.from_bytes(dec[:4], "big") != 13:
        raise ValueError("unnamed_1163: cabecera o tamaño descomprimido inválido")
    blocks = []
    for index, expected_size in enumerate(EXPECTED_1163):
        pos = 8 + index * 12
        offset = int.from_bytes(dec[pos:pos + 4], "big")
        size = int.from_bytes(dec[pos + 4:pos + 8], "big")
        marker = int.from_bytes(dec[pos + 8:pos + 12], "big")
        if marker != 0xFFFFFFF0 or size != expected_size or offset + size > len(dec):
            raise ValueError(f"unnamed_1163: bloque {index} inválido")
        block = dec[offset:offset + size]
        ids = {
            int.from_bytes(block[i:i + 4], "big")
            for i in range(0, len(block), 4)
            if int.from_bytes(block[i:i + 4], "big")
        }
        blocks.append(ids)
    return blocks



def parse_1160(path):
    raw = path.read_bytes()
    if len(raw) < 16 or raw[3:8] != b"WESYS":
        raise ValueError("unnamed_1160: firma WESYS inválida")
    compressed_size = int.from_bytes(raw[8:12], "big")
    decompressed_size = int.from_bytes(raw[12:16], "big")
    dec = zlib.decompress(raw[16:16 + compressed_size])
    if len(dec) != decompressed_size or int.from_bytes(dec[:4], "big") != 4:
        raise ValueError("unnamed_1160: cabecera o tamaño descomprimido inválido")
    expected_sizes = [6309 * 216, 281 * 128, 281 * 32, 6309 * 12]
    blocks = []
    for index, expected_size in enumerate(expected_sizes):
        pos = 8 + index * 12
        offset = int.from_bytes(dec[pos:pos + 4], "big")
        size = int.from_bytes(dec[pos + 4:pos + 8], "big")
        marker = int.from_bytes(dec[pos + 8:pos + 12], "big")
        if marker != 0xFFFFFFF0 or size != expected_size or offset + size > len(dec):
            raise ValueError(f"unnamed_1160: bloque {index} inválido")
        blocks.append(dec[offset:offset + size])
    # Block 0 starts at absolute decompressed offset 0x40.
    # Each 216-byte record begins with its big-endian player PID.
    player_records = {}
    for slot in range(len(blocks[0]) // RECORD_SIZE):
        rec = blocks[0][slot * RECORD_SIZE:(slot + 1) * RECORD_SIZE]
        pid = int.from_bytes(rec[:4], "big")
        if pid:
            if pid in player_records:
                raise ValueError(f"unnamed_1160: PID duplicado {pid}")
            player_records[pid] = {"slot": slot, "record": rec}
    roster_refs = defaultdict(list)
    for team in range(281):
        for position in range(32):
            off = team * 128 + position * 4
            pid = int.from_bytes(blocks[1][off:off + 4], "big")
            if pid:
                roster_refs[pid].append({
                    "team_index": team,
                    "position_zero_based": position,
                    "shirt_number": blocks[2][team * 32 + position],
                })
    return player_records, roster_refs

def parse_edit01_rosters(data, roster_offset, shirt_offset, endian):
    if roster_offset + TEAM_COUNT * SQUAD_SIZE * 4 > len(data):
        raise ValueError("EDIT01: roster table outside file")
    if shirt_offset + TEAM_COUNT * SQUAD_SIZE > len(data):
        raise ValueError("EDIT01: shirt table outside file")
    refs = defaultdict(list)
    for team in range(TEAM_COUNT):
        for position in range(SQUAD_SIZE):
            pid_off = roster_offset + team * SQUAD_SIZE * 4 + position * 4
            pid = int.from_bytes(data[pid_off:pid_off + 4], endian)
            if pid:
                shirt = data[shirt_offset + team * SQUAD_SIZE + position]
                refs[pid].append({
                    "team_index": team,
                    "position_zero_based": position,
                    "shirt_number": shirt,
                })
    return refs


def stats_equal_ps3_records(left, right):
    return left[0x76:0x90] == right[0x76:0x90]


def read_fake_ids(path):
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    ids = set()
    for line in text.splitlines():
        match = re.match(r"\s*(\d+)\s+", line)
        if match:
            ids.add(int(match.group(1)))
    return ids


def main():
    ps3 = PS3_PATH.read_bytes()
    pc = PC_PATH.read_bytes()
    if len(ps3) != 3747344:
        raise ValueError(f"EDIT01_PS3 tamaño inesperado: {len(ps3)}")
    if len(pc) != 3747600:
        raise ValueError(f"EDIT01_PC tamaño inesperado: {len(pc)}")

    ps3_by_id = parse_records(ps3, PS3_OFF, "big")
    pc_by_id = parse_records(pc, PC_OFF, "little")
    ps3_edit_rosters = parse_edit01_rosters(ps3, PS3_ROSTER_OFFSET, PS3_SHIRT_OFFSET, "big")
    pc_edit_rosters = parse_edit01_rosters(pc, PC_ROSTER_OFFSET, PC_SHIRT_OFFSET, "little")
    ps3_roster_ids_without_player = sorted(set(ps3_edit_rosters) - set(ps3_by_id) - RESERVED)
    pc_roster_ids_without_player = sorted(set(pc_edit_rosters) - set(pc_by_id) - RESERVED)
    fake_ids = read_fake_ids(FAKE_PATH)
    blocks = parse_1163_blocks(IDS1163_PATH)
    player_records_1160, roster_refs_1160 = parse_1160(IDS1160_PATH)
    player_ids_1160 = set(player_records_1160)
    roster_ids_1160 = set(roster_refs_1160)
    roster_ids_without_player_record = sorted(roster_ids_1160 - player_ids_1160 - RESERVED)
    reserved_ids_in_rosters = sorted(roster_ids_1160 & RESERVED)

    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 30:
        raise ValueError(f"Se esperaban 30 filas; se encontraron {len(rows)}")

    ps3_seen = set()
    pc_seen = set()
    results = []
    failures = []
    if roster_ids_without_player_record:
        failures.append(
            f"unnamed_1160: {len(roster_ids_without_player_record)} IDs de plantilla no reservados sin registro"
        )
    # IDs PC and PS3 are separate namespaces. A numeric overlap across editions
    # is diagnostic only; the future alias importer must use an explicit
    # (PC PID -> PS3 PID, PC slot -> PS3 slot) mapping, never a shared-PID lookup.
    pc_id_collisions_in_ps3 = []
    ps3_id_collisions_in_pc = []

    for row in rows:
        ps3_pid = int(row["ps3_pid"])
        pc_pid = int(row["pc_pid"])
        expected_delta = int(row["pc_minus_ps3"])
        ps3_entries = ps3_by_id.get(ps3_pid, [])
        pc_entries = pc_by_id.get(pc_pid, [])
        primary_1160 = player_records_1160.get(ps3_pid)
        alias_1160 = player_records_1160.get(pc_pid)
        alias_ps3_entries = ps3_by_id.get(pc_pid, [])
        ps3_primary_refs_edit = ps3_edit_rosters.get(ps3_pid, [])
        ps3_alias_refs_edit = ps3_edit_rosters.get(pc_pid, [])
        pc_alias_refs_edit = pc_edit_rosters.get(pc_pid, [])
        pair_stats_match_ps3 = (
            len(ps3_entries) == 1 and len(alias_ps3_entries) == 1
            and stats_equal_ps3_records(ps3_entries[0]["record"], alias_ps3_entries[0]["record"])
        )

        if ps3_pid in ps3_seen:
            failures.append(f"PS3 PID duplicado en manifiesto: {ps3_pid}")
        if pc_pid in pc_seen:
            failures.append(f"PC PID duplicado en manifiesto: {pc_pid}")
        ps3_seen.add(ps3_pid)
        pc_seen.add(pc_pid)

        if len(ps3_entries) != 1:
            failures.append(f"PS3 PID {ps3_pid}: ocurrencias esperadas=1, reales={len(ps3_entries)}")
        if len(pc_entries) != 1:
            failures.append(f"PC PID {pc_pid}: ocurrencias esperadas=1, reales={len(pc_entries)}")

        if pc_pid in ps3_by_id:
            collided = []
            for item in ps3_by_id[pc_pid]:
                collided.append({
                    "slot": item["slot"],
                    "name": item["name"],
                    "shirt": item["shirt"],
                    "same_26_stats_as_alias_pc_record": (
                        len(pc_entries) == 1
                        and stats_match_pc_to_ps3(pc_entries[0]["record"], item["record"])
                    ),
                })
            pc_id_collisions_in_ps3.append({
                "candidate_pc_pid": pc_pid,
                "candidate_pc_name": row["pc_name"],
                "candidate_pc_pid_in_1160_player_base": pc_pid in player_ids_1160,
                "candidate_ps3_pid": ps3_pid,
                "candidate_ps3_name": row["ps3_name"],
                "candidate_ps3_pid_in_1160_player_base": ps3_pid in player_ids_1160,
                "candidate_ps3_roster_references_1160": roster_refs_1160.get(ps3_pid, []),
                "ps3_records_with_same_numeric_id": [{**item, "present_in_1160_player_base": pc_pid in player_ids_1160, "roster_references_1160": roster_refs_1160.get(pc_pid, [])} for item in collided],
            })
        if ps3_pid in pc_by_id:
            collided = []
            for item in pc_by_id[ps3_pid]:
                collided.append({
                    "slot": item["slot"],
                    "name": item["name"],
                    "shirt": item["shirt"],
                    "same_26_stats_as_alias_ps3_record": (
                        len(ps3_entries) == 1
                        and stats_match_pc_to_ps3(item["record"], ps3_entries[0]["record"])
                    ),
                })
            ps3_id_collisions_in_pc.append({
                "candidate_ps3_pid": ps3_pid,
                "candidate_ps3_name": row["ps3_name"],
                "candidate_pc_pid": pc_pid,
                "candidate_pc_name": row["pc_name"],
                "pc_records_with_same_numeric_id": collided,
            })

        delta_ok = (pc_pid - ps3_pid) == expected_delta and abs(expected_delta) == 65536
        if not delta_ok:
            failures.append(f"PID {ps3_pid}->{pc_pid}: delta declarado/real inválido")

        stats_match = False
        ps3_slot = ps3_entries[0]["slot"] if len(ps3_entries) == 1 else None
        pc_slot = pc_entries[0]["slot"] if len(pc_entries) == 1 else None
        if ps3_slot is not None and pc_slot is not None:
            ps3_rec = ps3_entries[0]["record"]
            pc_rec = pc_entries[0]["record"]
            stats_match = stats_match_pc_to_ps3(pc_rec, ps3_rec)
        if not stats_match:
            failures.append(f"PID {ps3_pid}->{pc_pid}: atributos PC/PS3 no coinciden 26/26")

        pair_stats_match_1160 = (
            primary_1160 is not None
            and alias_1160 is not None
            and stats_equal_ps3_records(primary_1160["record"], alias_1160["record"])
        )
        primary_1160_vs_edit01 = (
            primary_1160["record"] if primary_1160 is not None else None
        )
        primary_edit01 = ps3_entries[0]["record"] if len(ps3_entries) == 1 else None
        alias_1160_vs_edit01 = (
            alias_1160["record"] if alias_1160 is not None else None
        )
        alias_edit01 = (
            ps3_by_id[pc_pid][0]["record"]
            if len(ps3_by_id.get(pc_pid, [])) == 1 else None
        )
        primary_diff_offsets = (
            [i for i, (a, b) in enumerate(zip(primary_1160_vs_edit01, primary_edit01)) if a != b]
            if primary_1160_vs_edit01 is not None and primary_edit01 is not None else []
        )
        alias_diff_offsets = (
            [i for i, (a, b) in enumerate(zip(alias_1160_vs_edit01, alias_edit01)) if a != b]
            if alias_1160_vs_edit01 is not None and alias_edit01 is not None else []
        )
        primary_stats_equal_edit01 = (
            primary_1160_vs_edit01 is not None and primary_edit01 is not None
            and stats_equal_ps3_records(primary_1160_vs_edit01, primary_edit01)
        )
        alias_stats_equal_edit01 = (
            alias_1160_vs_edit01 is not None and alias_edit01 is not None
            and stats_equal_ps3_records(alias_1160_vs_edit01, alias_edit01)
        )
        if primary_1160 is None:
            failures.append(f"PID PS3 {ps3_pid}: no aparece en bloque 0 de unnamed_1160")
        if alias_1160 is None:
            failures.append(f"PID alternativo {pc_pid}: no aparece en bloque 0 de unnamed_1160")
        if primary_1160 is not None and alias_1160 is not None and not pair_stats_match_1160:
            failures.append(f"PID {ps3_pid}->{pc_pid}: stats PS3/PS3 de unnamed_1160 no coinciden")

        fake_actual = pc_pid in fake_ids
        fake_expected = row["pc_fake_list"].strip().lower() == "true"
        if fake_actual != fake_expected:
            failures.append(f"PC PID {pc_pid}: estado Fake_Players no coincide con el manifiesto")

        actual_blocks = [
            f"B{index:02d}" for index, ids in enumerate(blocks)
            if ps3_pid in ids
        ]
        expected_blocks = [x for x in row["block_1163"].split(";") if x]
        if sorted(actual_blocks) != sorted(expected_blocks):
            failures.append(
                f"PS3 PID {ps3_pid}: bloques 1163 esperados={expected_blocks}, reales={actual_blocks}"
            )

        results.append({
            "ps3_pid": ps3_pid,
            "ps3_name": row["ps3_name"],
            "pc_pid": pc_pid,
            "pc_name": row["pc_name"],
            "ps3_slot": ps3_slot,
            "pc_slot": pc_slot,
            "id_delta": pc_pid - ps3_pid,
            "stats_match_26_of_26": stats_match,
            "pc_in_fake_players": fake_actual,
            "blocks_1163": actual_blocks,
            "primary_in_1160": primary_1160 is not None,
            "alias_in_1160": alias_1160 is not None,
            "primary_alias_stats_match_1160": pair_stats_match_1160,
            "primary_alias_stats_match_edit01_ps3": pair_stats_match_ps3,
            "ps3_primary_roster_refs_edit01": ps3_primary_refs_edit,
            "ps3_alias_roster_refs_edit01": ps3_alias_refs_edit,
            "pc_alias_roster_refs_edit01": pc_alias_refs_edit,
            "primary_1160_record_matches_edit01_ps3": (
                primary_1160 is not None and len(ps3_entries) == 1
                and primary_1160["record"] == ps3_entries[0]["record"]
            ),
            "alias_1160_record_matches_edit01_ps3": (
                alias_1160 is not None and pc_pid in ps3_by_id
                and len(ps3_by_id[pc_pid]) == 1
                and alias_1160["record"] == ps3_by_id[pc_pid][0]["record"]
            ),
            "primary_1160_vs_edit01_diff_byte_count": len(primary_diff_offsets),
            "primary_1160_vs_edit01_diff_offsets": primary_diff_offsets,
            "alias_1160_vs_edit01_diff_byte_count": len(alias_diff_offsets),
            "alias_1160_vs_edit01_diff_offsets": alias_diff_offsets,
            "primary_stats_equal_1160_vs_edit01": primary_stats_equal_edit01,
            "alias_stats_equal_1160_vs_edit01": alias_stats_equal_edit01,
            "pc_candidate_id_already_in_ps3": pc_pid in ps3_by_id,
            "ps3_candidate_id_already_in_pc": ps3_pid in pc_by_id,
        })

    with CROSSWALK_V2_PATH.open("r", encoding="utf-8-sig", newline="") as handle:
        v2_rows = list(csv.DictReader(handle))
    if len(v2_rows) != 30:
        failures.append(f"Manifiesto v2: se esperaban 30 filas, se encontraron {len(v2_rows)}")
    v2_source_pids = set()
    v2_source_slots = set()
    v2_primary_pids = set()
    v2_primary_slots = set()
    v2_mirror_pids = set()
    v2_mirror_slots = set()
    v2_mirror_active = 0
    v2_mirror_exact = 0
    v2_write_enabled = 0
    for v2 in v2_rows:
        source_pid = int(v2["source_pc_pid"])
        source_slot = int(v2["source_pc_slot"])
        primary_pid = int(v2["target_ps3_primary_pid"])
        primary_slot = int(v2["target_ps3_primary_slot"])
        mirror_pid = int(v2["target_ps3_mirror_pid"])
        mirror_slot = int(v2["target_ps3_mirror_slot"])
        source_entries = pc_by_id.get(source_pid, [])
        primary_entries = ps3_by_id.get(primary_pid, [])
        mirror_entries = ps3_by_id.get(mirror_pid, [])
        if source_pid in v2_source_pids or source_slot in v2_source_slots:
            failures.append(f"Manifiesto v2: origen PC duplicado PID/slot {source_pid}/{source_slot}")
        if primary_pid in v2_primary_pids or primary_slot in v2_primary_slots:
            failures.append(f"Manifiesto v2: destino primario PS3 duplicado PID/slot {primary_pid}/{primary_slot}")
        if mirror_pid in v2_mirror_pids or mirror_slot in v2_mirror_slots:
            failures.append(f"Manifiesto v2: destino espejo PS3 duplicado PID/slot {mirror_pid}/{mirror_slot}")
        v2_source_pids.add(source_pid)
        v2_source_slots.add(source_slot)
        v2_primary_pids.add(primary_pid)
        v2_primary_slots.add(primary_slot)
        v2_mirror_pids.add(mirror_pid)
        v2_mirror_slots.add(mirror_slot)
        if len(source_entries) != 1 or source_entries[0]["slot"] != source_slot:
            failures.append(f"Manifiesto v2: origen PC {source_pid}/{source_slot} no coincide con EDIT01")
        if len(primary_entries) != 1 or primary_entries[0]["slot"] != primary_slot:
            failures.append(f"Manifiesto v2: destino primario PS3 {primary_pid}/{primary_slot} no coincide con EDIT01")
        if mirror_pid != source_pid or len(mirror_entries) != 1 or mirror_entries[0]["slot"] != mirror_slot:
            failures.append(f"Manifiesto v2: candidato espejo PS3 {mirror_pid}/{mirror_slot} no coincide con EDIT01")
        expected_active = bool(ps3_edit_rosters.get(mirror_pid))
        expected_exact = (
            expected_active
            and pc_edit_rosters.get(source_pid, []) == ps3_edit_rosters.get(mirror_pid, [])
        )
        declared_active = v2["mirror_active_in_ps3_roster"].strip().lower() == "true"
        declared_exact = v2["mirror_roster_matches_pc_exactly"].strip().lower() == "true"
        if declared_active != expected_active:
            failures.append(f"Manifiesto v2: estado mirror_active incorrecto para {source_pid}")
        if declared_exact != expected_exact:
            failures.append(f"Manifiesto v2: estado mirror_roster_matches incorrecto para {source_pid}")
        if v2["status"].strip() != "candidate_review":
            failures.append(f"Manifiesto v2: status no permitido para {source_pid}")
        if v2["write_enabled"].strip().lower() != "false":
            failures.append(f"Manifiesto v2: escritura debe seguir deshabilitada para {source_pid}")
        v2_mirror_active += int(expected_active)
        v2_mirror_exact += int(expected_exact)
        v2_write_enabled += int(v2["write_enabled"].strip().lower() == "true")

    # Cross-namespace numeric overlaps are recorded, not failed: they are
    # expected to be resolvable only by an explicit edition-aware crosswalk.
    summary = {
        "validation_scope": "candidate alias integrity only; does not authorize importer integration",
        "cross_namespace_collision_policy": "informational; PC PID and PS3 PID are distinct namespaces",
        "manifest_rows": len(rows),
        "unique_ps3_candidate_ids": len(ps3_seen),
        "unique_pc_candidate_ids": len(pc_seen),
        "pairs_with_stats_26_of_26": sum(x["stats_match_26_of_26"] for x in results),
        "pc_candidates_listed_in_fake_players": sum(x["pc_in_fake_players"] for x in results),
        "pc_candidate_ids_already_in_ps3": len(pc_id_collisions_in_ps3),
        "ps3_candidate_ids_already_in_pc": len(ps3_id_collisions_in_pc),
        "candidate_ps3_ids_with_roster_refs_1160": sum(bool(roster_refs_1160.get(int(row["ps3_pid"]))) for row in rows),
        "pc_id_collision_records_with_roster_refs_1160": sum(bool(roster_refs_1160.get(int(row["pc_pid"]))) for row in rows),
        "pc_id_collision_records_in_1160_player_base": sum(int(row["pc_pid"]) in player_ids_1160 for row in rows),
        "ps3_candidate_ids_in_1160_player_base": sum(int(row["ps3_pid"]) in player_ids_1160 for row in rows),
        "unnamed_1160_player_ids_nonzero": len(player_ids_1160),
        "unnamed_1160_roster_ids_without_player_record": len(roster_ids_without_player_record),
        "reserved_create_player_ids_referenced_by_rosters": len(reserved_ids_in_rosters),
        "primary_stats_equal_1160_vs_edit01": sum(x["primary_stats_equal_1160_vs_edit01"] for x in results),
        "alias_stats_equal_1160_vs_edit01": sum(x["alias_stats_equal_1160_vs_edit01"] for x in results),
        "pairs_present_both_ids_in_1160": sum(x["primary_in_1160"] and x["alias_in_1160"] for x in results),
        "pairs_with_1160_stats_match_26_of_26": sum(x["primary_alias_stats_match_1160"] for x in results),
        "pairs_with_edit01_ps3_stats_match_26_of_26": sum(x["primary_alias_stats_match_edit01_ps3"] for x in results),
        "pc_alias_ids_with_edit01_roster_refs": sum(bool(x["pc_alias_roster_refs_edit01"]) for x in results),
        "ps3_primary_ids_with_edit01_roster_refs": sum(bool(x["ps3_primary_roster_refs_edit01"]) for x in results),
        "ps3_alias_ids_with_edit01_roster_refs": sum(bool(x["ps3_alias_roster_refs_edit01"]) for x in results),
        "ps3_edit01_roster_ids_without_player_record_nonreserved": len(ps3_roster_ids_without_player),
        "pc_edit01_roster_ids_without_player_record_nonreserved": len(pc_roster_ids_without_player),
        "v2_candidate_rows": len(v2_rows),
        "v2_mirror_active": v2_mirror_active,
        "v2_mirror_exact_roster_match": v2_mirror_exact,
        "v2_write_enabled_rows": v2_write_enabled,
        "primary_1160_records_byte_identical_to_edit01_ps3": sum(x["primary_1160_record_matches_edit01_ps3"] for x in results),
        "alias_1160_records_byte_identical_to_edit01_ps3": sum(x["alias_1160_record_matches_edit01_ps3"] for x in results),
        "internal_manifest_collisions": len(ps3_seen) != len(rows) or len(pc_seen) != len(rows),
        "failures": failures,
        "collision_details": {
            "pc_candidate_ids_found_in_ps3": pc_id_collisions_in_ps3,
            "ps3_candidate_ids_found_in_pc": ps3_id_collisions_in_pc,
            "warning": "These overlaps must never be resolved by treating PC and PS3 IDs as one shared namespace.",
            "unnamed_1160_roster_ids_without_player_record_sample": roster_ids_without_player_record[:100],
            "ps3_edit01_roster_ids_without_player_record_sample": ps3_roster_ids_without_player[:100],
            "pc_edit01_roster_ids_without_player_record_sample": pc_roster_ids_without_player[:100],
        },
        "pairs": results,
        "source_hashes": {
            "EDIT01_PS3_sha256": __import__("hashlib").sha256(ps3).hexdigest(),
            "EDIT01_PC_sha256": __import__("hashlib").sha256(pc).hexdigest(),
            "unnamed_1160_sha256": __import__("hashlib").sha256(IDS1160_PATH.read_bytes()).hexdigest(),
            "alias_crosswalk_v2_candidate_sha256": __import__("hashlib").sha256(CROSSWALK_V2_PATH.read_bytes()).hexdigest(),
        },
    }
    OUT_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "pairs"}, ensure_ascii=False, indent=2))
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
