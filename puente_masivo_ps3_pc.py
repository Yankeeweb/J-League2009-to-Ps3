import csv
import hashlib
import json
from operator import itemgetter
import os
import re
import shutil
import traceback
import tempfile
import zlib

DRY_RUN = True
INCLUDE_EXPERIMENTAL_PHYSICAL = False
INCLUDE_EXPERIMENTAL_NATIONALITY = False
ALLOW_OVERWRITE = False

DUNDER_FILE = chr(95) * 2 + "file" + chr(95) * 2
DUNDER_NAME = chr(95) * 2 + "name" + chr(95) * 2
DUNDER_MAIN = chr(95) * 2 + "main" + chr(95) * 2

BASE_DIR = os.path.dirname(os.path.abspath(globals().get(DUNDER_FILE, "puente_masivo_ps3_pc.py")))
DIR_ORIG = os.path.join(BASE_DIR, "ORIGINAL")
DIR_REF = os.path.join(BASE_DIR, "REFERENCIA")
DIR_WORK = os.path.join(BASE_DIR, "TRABAJO")
DIR_OUT = os.path.join(BASE_DIR, "SALIDA")
DIR_REP = os.path.join(BASE_DIR, "REPORTES")

PS3_ORIG_PATH = os.path.join(DIR_ORIG, "DATA.BIN")
PC_ORIG_PATH = os.path.join(DIR_ORIG, "PES2009_EDIT01.bin")
PC_BASELINE_PATH = os.path.join(DIR_REF, "EDIT01_BASELINE.bin")
MANIFEST_PATH = os.path.join(DIR_REF, "MANIFIESTO.json")
PC_EDITED_PATH = os.path.join(DIR_WORK, "EDIT01_EDITADO.bin")
PS3_OUT_PATH = os.path.join(DIR_OUT, "DATA_BIN_RECONSTRUIDO.BIN")
REP_EXPORT_TXT = os.path.join(DIR_REP, "exportacion.txt")
REP_DIFF_CSV = os.path.join(DIR_REP, "cambios_detectados.csv")
REP_AUDIT_TXT = os.path.join(DIR_REP, "auditoria_final.txt")

PS3_PLAYERS_OFFSET = 0x20
PC_PLAYERS_OFFSET = 0x120
RECORD_SIZE = 0xD8
TOTAL_SLOTS = 6660
PS3_EXPECTED_SIZE = 3747344
PC_EXPECTED_SIZE = 3747600

VALID_MATCH_RULES = {"unique_id", "duplicate_slot_and_identity", "duplicate_unique_identity"}
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
GET_0 = itemgetter(0)

STATS_PS3_ORDER = [
    "Attack", "Defence", "BodyBalance", "Stamina", "Top Speed", "Acceleration",
    "Response", "Agility", "Dribble Acc", "Dribble Speed", "S Pass Acc", "S Pass Speed",
    "L Pass Acc", "L Pass Speed", "Shot Acc", "Shot Power", "Shot Technique", "FK Acc",
    "Swerve", "Heading", "Jump", "Technique", "Aggression", "Mentality", "GK Skills", "Teamwork",
]


def ror8(val: int, bits: int) -> int:
    bits &= 7
    return ((val >> bits) | ((val << (8 - bits)) & 0xFF)) & 0xFF


def rol8(val: int, bits: int) -> int:
    bits &= 7
    return (((val << bits) & 0xFF) | (val >> (8 - bits))) & 0xFF


def compute_ps3_crc32(buf: bytearray) -> int:
    temp = bytearray(buf)
    temp[0x08:0x0C] = b"\x00\x00\x00\x00"
    return zlib.crc32(temp) & 0xFFFFFFFF


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def compute_pc_crc32(buf: bytes) -> int:
    """CRC del EDIT01 PC: desde 0x100, con 0x108..0x10B a cero."""
    if len(buf) < 0x10C:
        raise ValueError("EDIT01 PC demasiado corto para contener el CRC.")
    temp = bytearray(buf[0x100:])
    temp[0x08:0x0C] = b"\x00\x00\x00\x00"
    return zlib.crc32(temp) & 0xFFFFFFFF


def write_pc_crc32(buf: bytes) -> bytes:
    out = bytearray(buf)
    crc = compute_pc_crc32(out)
    out[0x108:0x10C] = crc.to_bytes(4, "little")
    return bytes(out)


def validate_pc_crc32(buf: bytes, label: str) -> int:
    stored = int.from_bytes(buf[0x108:0x10C], "little")
    calculated = compute_pc_crc32(buf)
    if stored != calculated:
        raise ValueError(
            f"[BLOQUEO CRC PC] {label}: almacenado 0x{stored:08X}, "
            f"calculado 0x{calculated:08X}."
        )
    return calculated


def validate_ps3_integrity(buf: bytes, label: str) -> int:
    if len(buf) != PS3_EXPECTED_SIZE:
        raise ValueError(f"[BLOQUEO ESTRUCTURAL] {label}: tamaño {len(buf)} inesperado.")
    stored_length = int.from_bytes(buf[0x04:0x08], "big")
    expected_length = len(buf) - 0x20
    if stored_length != expected_length:
        raise ValueError(
            f"[BLOQUEO CABECERA PS3] {label}: longitud 0x{stored_length:X}, "
            f"esperada 0x{expected_length:X}."
        )
    stored_crc = int.from_bytes(buf[0x08:0x0C], "big")
    calculated_crc = compute_ps3_crc32(bytearray(buf))
    if stored_crc != calculated_crc:
        raise ValueError(
            f"[BLOQUEO CRC PS3] {label}: almacenado 0x{stored_crc:08X}, "
            f"calculado 0x{calculated_crc:08X}."
        )
    return calculated_crc


def validate_pc_delta_scope(pc_base: bytes, pc_edit: bytes) -> None:
    """Solo admite cambios en la tabla de jugadores y en el campo CRC del EDIT01."""
    if len(pc_base) != len(pc_edit):
        raise ValueError("[BLOQUEO PC] El tamaño del EDIT01 editado cambió.")
    table_start = PC_PLAYERS_OFFSET
    table_end = table_start + TOTAL_SLOTS * RECORD_SIZE
    for off, (old, new) in enumerate(zip(pc_base, pc_edit)):
        if old == new:
            continue
        if table_start <= off < table_end or 0x108 <= off < 0x10C:
            continue
        raise ValueError(
            f"[BLOQUEO ALCANCE PC] Cambio fuera de la tabla de jugadores "
            f"en offset 0x{off:X}: 0x{old:02X}->0x{new:02X}."
        )


def ensure_directories():
    for folder in (DIR_ORIG, DIR_REF, DIR_WORK, DIR_OUT, DIR_REP):
        os.makedirs(folder, exist_ok=True)


def check_overwrite(path: str):
    if not ALLOW_OVERWRITE and os.path.exists(path):
        raise FileExistsError(f"Ya existe y ALLOW_OVERWRITE=False: {path}")


def transactional_write_batch(file_items: list, replace_fn=os.replace):
    seen_targets = set()
    for target_path, _ in file_items:
        norm_t = os.path.normcase(os.path.realpath(os.path.abspath(target_path)))
        if norm_t in seen_targets:
            raise ValueError(f"Destino duplicado en lote transaccional: {target_path}")
        seen_targets.add(norm_t)
        check_overwrite(target_path)
        for ext in (".tmp", ".bak"):
            if os.path.exists(target_path + ext):
                raise FileExistsError(f"Existe archivo residual previo: {target_path + ext}")

    prepared_tmps = []
    completed_backups = []
    partial_bak = None
    promoted = []

    try:
        for target_path, payload in file_items:
            tmp_path = target_path + ".tmp"
            prepared_tmps.append((tmp_path, target_path))
            with open(tmp_path, "wb") as f:
                f.write(payload)
                f.flush()
                os.fsync(f.fileno())

        for _, target_path in prepared_tmps:
            if os.path.exists(target_path):
                bak_path = target_path + ".bak"
                partial_bak = bak_path
                shutil.copy2(target_path, bak_path)
                completed_backups.append((bak_path, target_path))
                partial_bak = None

        for tmp_path, target_path in prepared_tmps:
            replace_fn(tmp_path, target_path)
            promoted.append(target_path)
    except Exception as orig_exc:
        if partial_bak and os.path.exists(partial_bak):
            try:
                os.remove(partial_bak)
            except OSError:
                pass

        bak_map = {t: b for b, t in completed_backups}
        restored_targets = set()
        rollback_errors = []

        for target_path in reversed(promoted):
            if target_path in bak_map and os.path.exists(bak_map[target_path]):
                try:
                    replace_fn(bak_map[target_path], target_path)
                    restored_targets.add(target_path)
                except Exception as rb_exc:
                    rollback_errors.append(
                        f"Respaldo conservado en {bak_map[target_path]} (fallo al restaurar {target_path}: {rb_exc})"
                    )
            elif os.path.exists(target_path):
                try:
                    os.remove(target_path)
                except Exception as rm_exc:
                    rollback_errors.append(f"No se pudo eliminar archivo parcial {target_path}: {rm_exc}")

        for bak_path, target_path in completed_backups:
            if target_path in restored_targets or target_path not in promoted:
                if os.path.exists(bak_path):
                    try:
                        os.remove(bak_path)
                    except OSError:
                        pass

        for tmp_path, _ in prepared_tmps:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

        if rollback_errors:
            raise RuntimeError(
                f"Error en transacción ({orig_exc}) con respaldos preservados: " + "; ".join(rollback_errors)
            ) from orig_exc
        raise

    for bak_path, _ in completed_backups:
        if os.path.exists(bak_path):
            try:
                os.remove(bak_path)
            except OSError:
                pass
def decode_cstr(raw: bytes, encoding: str) -> str:
    return GET_0(raw.split(b"\x00", 1)).decode(encoding, errors="replace").strip()


def index_records_with_duplicates(data: bytes, base_offset: int, endian: str, label: str) -> tuple:
    required_end = base_offset + TOTAL_SLOTS * RECORD_SIZE
    if len(data) < required_end:
        raise ValueError(f"[BLOQUEO ESTRUCTURAL] {label} corto ({len(data)} < {required_end}).")

    slots_list, by_id, empty_slots = [], {}, 0
    for slot in range(TOTAL_SLOTS):
        off = base_offset + slot * RECORD_SIZE
        rec = data[off:off + RECORD_SIZE]
        if len(rec) != RECORD_SIZE:
            raise ValueError(f"[BLOQUEO ESTRUCTURAL] Registro incompleto en {label} slot {slot}")

        pid = int.from_bytes(rec[0x00:0x04], endian)
        name = decode_cstr(rec[0x32:0x60], "utf-8")
        shirt = decode_cstr(rec[0x60:0x70], "ascii")

        if pid == 0:
            empty_slots += 1
            occ_idx = None
        else:
            by_id.setdefault(pid, [])
            occ_idx = len(by_id[pid])
            by_id[pid].append({
                "occ": occ_idx, "slot": slot, "offset": off,
                "pid": pid, "name": name, "shirt": shirt, "rec": rec,
            })

        slots_list.append({
            "slot": slot, "offset": off, "pid": pid, "occ": occ_idx,
            "name": name, "shirt": shirt, "rec": rec,
        })

    dup_groups = {pid: entries for pid, entries in by_id.items() if len(entries) > 1}
    stats = {
        "total_read": len(slots_list),
        "active_records": TOTAL_SLOTS - empty_slots,
        "unique_ids": len(by_id),
        "empty_slots": empty_slots,
        "duplicate_id_count": len(dup_groups),
        "duplicate_total_records": sum(len(v) for v in dup_groups.values()),
    }
    return slots_list, by_id, dup_groups, stats


def identity_matches(p3: dict, p_pc: dict) -> bool:
    n3, np = p3["name"].strip().upper(), p_pc["name"].strip().upper()
    s3, sp = p3["shirt"].strip().upper(), p_pc["shirt"].strip().upper()
    if not n3 or not np or not s3 or not sp:
        return False
    return n3 == np and s3 == sp


def resolve_player_correspondence(ps3_by_id: dict, pc_by_id: dict) -> tuple:
    matched_pairs, ambiguous_list, unmatched_ps3, unmatched_pc = [], [], [], []
    all_pids = sorted(set(ps3_by_id.keys()) | set(pc_by_id.keys()))

    for pid in all_pids:
        ps3_list = ps3_by_id.get(pid, [])
        pc_list = pc_by_id.get(pid, [])
        if not pc_list:
            unmatched_ps3.extend(ps3_list)
            continue
        if not ps3_list:
            unmatched_pc.extend(pc_list)
            continue

        if len(ps3_list) == 1 and len(pc_list) == 1:
            p3, p_pc = GET_0(ps3_list), GET_0(pc_list)
            matched_pairs.append({
                "pid": pid, "ps3_occ": p3["occ"], "pc_occ": p_pc["occ"],
                "ps3_slot": p3["slot"], "pc_slot": p_pc["slot"],
                "ps3_offset": p3["offset"], "pc_offset": p_pc["offset"],
                "ps3_rec": p3["rec"], "pc_rec": p_pc["rec"],
                "ps3_name": p3["name"], "pc_name": p_pc["name"],
                "match_rule": "unique_id",
            })
            continue

        pc_by_slot = {item["slot"]: item for item in pc_list}
        used_ps3, used_pc = set(), set()

        for p3 in ps3_list:
            s = p3["slot"]
            if s in pc_by_slot and identity_matches(p3, pc_by_slot[s]):
                p_pc = pc_by_slot[s]
                used_ps3.add(s)
                used_pc.add(s)
                matched_pairs.append({
                    "pid": pid, "ps3_occ": p3["occ"], "pc_occ": p_pc["occ"],
                    "ps3_slot": p3["slot"], "pc_slot": p_pc["slot"],
                    "ps3_offset": p3["offset"], "pc_offset": p_pc["offset"],
                    "ps3_rec": p3["rec"], "pc_rec": p_pc["rec"],
                    "ps3_name": p3["name"], "pc_name": p_pc["name"],
                    "match_rule": "duplicate_slot_and_identity",
                })

        rem_ps3 = [x for x in ps3_list if x["slot"] not in used_ps3]
        rem_pc = [x for x in pc_list if x["slot"] not in used_pc]

        if rem_ps3 and rem_pc:
            still_ps3 = []
            for p3 in rem_ps3:
                pc_cands = [x for x in rem_pc if x["slot"] not in used_pc and identity_matches(p3, x)]
                ps3_peers = [x for x in rem_ps3 if identity_matches(x, p3)]
                if len(pc_cands) == 1 and len(ps3_peers) == 1:
                    p_pc = GET_0(pc_cands)
                    used_pc.add(p_pc["slot"])
                    matched_pairs.append({
                        "pid": pid, "ps3_occ": p3["occ"], "pc_occ": p_pc["occ"],
                        "ps3_slot": p3["slot"], "pc_slot": p_pc["slot"],
                        "ps3_offset": p3["offset"], "pc_offset": p_pc["offset"],
                        "ps3_rec": p3["rec"], "pc_rec": p_pc["rec"],
                        "ps3_name": p3["name"], "pc_name": p_pc["name"],
                        "match_rule": "duplicate_unique_identity",
                    })
                else:
                    still_ps3.append(p3)
            rem_ps3 = still_ps3
            rem_pc = [x for x in rem_pc if x["slot"] not in used_pc]

        if rem_ps3 or rem_pc:
            ambiguous_list.append({"pid": pid, "ps3_unmatched": rem_ps3, "pc_unmatched": rem_pc})

    return matched_pairs, ambiguous_list, unmatched_ps3, unmatched_pc


def validate_manifest_strict(manifest: dict, ps3_orig: bytes, pc_base: bytes, pc_orig_opt: bytes = None) -> dict:
    if len(ps3_orig) != PS3_EXPECTED_SIZE or len(pc_base) != PC_EXPECTED_SIZE:
        raise ValueError("[BLOQUEO ESTRUCTURAL] Longitud inválida en archivos de validación.")

    req_types = {
        "format": str, "version": int, "ps3_original_sha256": str,
        "pc_template_sha256": str, "baseline_sha256": str, "ps3_size": int,
        "pc_size": int, "player_record_size": int, "player_slots": int,
        "physical_fields_enabled": bool, "nationality_fields_enabled": bool, "slot_map": list,
    }
    for k, exp_t in req_types.items():
        if k not in manifest:
            raise ValueError(f"[BLOQUEO MANIFIESTO] Falta campo: {k}")
        if type(manifest[k]) is not exp_t:
            raise TypeError(f"[BLOQUEO MANIFIESTO] Tipo inválido en {k}: {type(manifest[k])} != {exp_t}")

    if manifest["format"] != "WE2009_PS3_PC_BRIDGE" or manifest["version"] != 1:
        raise ValueError("[BLOQUEO MANIFIESTO] Formato o versión incompatible.")
    if (manifest["ps3_size"] != PS3_EXPECTED_SIZE or manifest["pc_size"] != PC_EXPECTED_SIZE
            or manifest["player_record_size"] != RECORD_SIZE or manifest["player_slots"] != TOTAL_SLOTS):
        raise ValueError("[BLOQUEO MANIFIESTO] Dimensiones alteradas.")

    for hk in ("ps3_original_sha256", "pc_template_sha256", "baseline_sha256"):
        if not HEX64_RE.match(manifest[hk]):
            raise ValueError(f"[BLOQUEO MANIFIESTO] Hash inválido en {hk}")

    if sha256_bytes(ps3_orig) != manifest["ps3_original_sha256"]:
        raise ValueError("[BLOQUEO CRIPTOGRÁFICO] SHA-256 de DATA.BIN no coincide.")
    if sha256_bytes(pc_base) != manifest["baseline_sha256"]:
        raise ValueError("[BLOQUEO CRIPTOGRÁFICO] SHA-256 de EDIT01_BASELINE.bin no coincide.")
    if pc_orig_opt is not None and sha256_bytes(pc_orig_opt) != manifest["pc_template_sha256"]:
        raise ValueError("[BLOQUEO CRIPTOGRÁFICO] SHA-256 de PES2009_EDIT01.bin no coincide.")

    ps3_slots, ps3_by_id, _, _ = index_records_with_duplicates(ps3_orig, PS3_PLAYERS_OFFSET, "big", "DATA.BIN")
    base_slots, base_by_id, _, _ = index_records_with_duplicates(pc_base, PC_PLAYERS_OFFSET, "little", "BASELINE")

    seen_p3, seen_pc = set(), set()
    manifest_keys = set()
    for e in manifest["slot_map"]:
        if not isinstance(e, dict):
            raise TypeError("[BLOQUEO MANIFIESTO] Entrada inválida en slot_map.")
        for f_name in ("pid", "ps3_occ", "pc_occ", "ps3_slot", "pc_slot", "match_rule"):
            if f_name not in e:
                raise ValueError(f"[BLOQUEO MANIFIESTO] Falta {f_name} en slot_map.")
        for int_f in ("pid", "ps3_occ", "pc_occ", "ps3_slot", "pc_slot"):
            if type(e[int_f]) is not int or e[int_f] < 0:
                raise ValueError(f"[BLOQUEO MANIFIESTO] Valor inválido en {int_f}")
        rule = e["match_rule"]
        if rule not in VALID_MATCH_RULES:
            raise ValueError(f"[BLOQUEO MANIFIESTO] match_rule no admitida: {rule}")

        s3, sp, pid = e["ps3_slot"], e["pc_slot"], e["pid"]
        if not (0 <= s3 < TOTAL_SLOTS and 0 <= sp < TOTAL_SLOTS) or s3 in seen_p3 or sp in seen_pc:
            raise ValueError("[BLOQUEO MANIFIESTO] Slot fuera de rango o repetido en slot_map.")
        seen_p3.add(s3)
        seen_pc.add(sp)

        p3_info, pc_info = ps3_slots[s3], base_slots[sp]
        if p3_info["pid"] != pid or p3_info["occ"] != e["ps3_occ"]:
            raise ValueError(f"[BLOQUEO MANIFIESTO] Desajuste PS3 en slot {s3}.")
        if pc_info["pid"] != pid or pc_info["occ"] != e["pc_occ"]:
            raise ValueError(f"[BLOQUEO MANIFIESTO] Desajuste BASELINE en slot {sp}.")

        p3_list, pc_list = ps3_by_id.get(pid, []), base_by_id.get(pid, [])
        if rule == "unique_id":
            if len(p3_list) != 1 or len(pc_list) != 1:
                raise ValueError(f"[BLOQUEO MANIFIESTO] Regla unique_id inválida para ID {pid}.")
        elif rule == "duplicate_slot_and_identity":
            if (len(p3_list) <= 1 and len(pc_list) <= 1) or s3 != sp or not identity_matches(p3_info, pc_info):
                raise ValueError(f"[BLOQUEO MANIFIESTO] Regla duplicate_slot_and_identity incumplida en ID {pid}.")
        elif rule == "duplicate_unique_identity":
            if (len(p3_list) <= 1 and len(pc_list) <= 1) or s3 == sp or not identity_matches(p3_info, pc_info):
                raise ValueError(f"[BLOQUEO MANIFIESTO] Regla duplicate_unique_identity incumplida en ID {pid}.")
            p3_same = [x for x in p3_list if identity_matches(x, pc_info)]
            pc_same = [x for x in pc_list if identity_matches(p3_info, x)]
            if len(p3_same) != 1 or len(pc_same) != 1:
                raise ValueError(f"[BLOQUEO MANIFIESTO] Identidad no única en ID {pid}.")

        manifest_keys.add((pid, e["ps3_occ"], e["pc_occ"], s3, sp, rule))

    expected_pairs, _, _, _ = resolve_player_correspondence(ps3_by_id, base_by_id)
    expected_keys = {
        (p["pid"], p["ps3_occ"], p["pc_occ"], p["ps3_slot"], p["pc_slot"], p["match_rule"])
        for p in expected_pairs
    }
    if manifest_keys != expected_keys:
        raise ValueError(
            f"[BLOQUEO MANIFIESTO] El slot_map no coincide exactamente con las correspondencias esperadas "
            f"(manifiesto={len(manifest_keys)} vs esperado={len(expected_keys)})."
        )
    return {
        "physical_enabled": manifest["physical_fields_enabled"],
        "nationality_enabled": manifest["nationality_fields_enabled"],
        "slot_map": manifest["slot_map"],
    }

def convert_record_ps3_to_pc(ps3_rec: bytes, pc_tpl: bytes, phys_on: bool, nat_on: bool) -> bytes:
    buf = bytearray(pc_tpl)
    pid = int.from_bytes(ps3_rec[0x00:0x04], "big")
    buf[0x00:0x04] = pid.to_bytes(4, "little")
    buf[0x04:0x70] = ps3_rec[0x04:0x70]
    if nat_on:
        raise NotImplementedError("Nacionalidad (+0x70..+0x71) pendiente.")
    for i in range(26):
        buf[0x76 + i] = ror8(ps3_rec[0x76 + i], 1)
    if phys_on:
        buf[0x9C] = ror8(ps3_rec[0x9C], 2)
        buf[0x9D] = ror8(ps3_rec[0x9D], 1)
    pc_new = bytes(buf)
    if len(pc_new) != RECORD_SIZE or pc_new[0x70:0x76] != pc_tpl[0x70:0x76]:
        raise ValueError("Error interno al construir registro PC.")
    if pc_new[0x90:0x9C] != pc_tpl[0x90:0x9C] or pc_new[0x9E:0xD8] != pc_tpl[0x9E:0xD8]:
        raise ValueError("Se alteró un bloque protegido de PC.")
    if not phys_on and pc_new[0x9C:0x9E] != pc_tpl[0x9C:0x9E]:
        raise ValueError("Se alteró bloque físico PC estando desactivado.")
    return pc_new


def verify_pc_protected_blocks(pc_base_rec: bytes, pc_edit_rec: bytes, pc_slot: int, phys_on: bool):
    # En la prueba real ATTACK_74, PRO-EVO Editing Studio 2009 V1.4.0.0
    # cambió +0x70..+0x71 de 00 00 a FF FF al guardar YAMASE.
    # Se tolera exclusivamente ese patrón observado y nunca se propaga a PS3.
    known_side_effect = (
        pc_base_rec[0x70:0x72] == b"\x00\x00"
        and pc_edit_rec[0x70:0x72] == b"\xFF\xFF"
        and pc_edit_rec[0x76] != pc_base_rec[0x76]
    )
    if pc_edit_rec[0x70:0x72] != pc_base_rec[0x70:0x72] and not known_side_effect:
        raise ValueError(f"[BLOQUEO PC] Cambio no reconocido en efecto lateral +0x70..+0x71, slot PC {pc_slot}.")
    if pc_edit_rec[0x72:0x76] != pc_base_rec[0x72:0x76]:
        raise ValueError(f"[BLOQUEO PC] Bloque protegido +0x72..+0x75 alterado en slot PC {pc_slot}.")
    if pc_edit_rec[0x90:0x96] != pc_base_rec[0x90:0x96] or pc_edit_rec[0x97:0x9C] != pc_base_rec[0x97:0x9C]:
        raise ValueError(f"[BLOQUEO PC] Bloque protegido +0x90..+0x9B alterado en slot PC {pc_slot}.")
    if pc_edit_rec[0x9E:0xD8] != pc_base_rec[0x9E:0xD8]:
        raise ValueError(f"[BLOQUEO PC] Bloque protegido +0x9E..+0xD7 alterado en slot PC {pc_slot}.")
    if not phys_on and pc_edit_rec[0x9C:0x9E] != pc_base_rec[0x9C:0x9E]:
        raise ValueError(f"[BLOQUEO PC] Bloque físico +0x9C..+0x9D alterado en slot PC {pc_slot} estando desactivado.")


def apply_delta_pc_to_ps3(
    ps3_orig_rec: bytes, pc_base_rec: bytes, pc_edit_rec: bytes,
    pid: int, ps3_occ: int, ps3_slot: int, pc_slot: int,
    phys_on: bool, nat_on: bool, changes_log: list,
) -> bytes:
    verify_pc_protected_blocks(pc_base_rec, pc_edit_rec, pc_slot, phys_on)
    if nat_on:
        raise NotImplementedError("Nacionalidad (+0x70..+0x71) pendiente.")
    buf = bytearray(ps3_orig_rec)
    pname = decode_cstr(ps3_orig_rec[0x32:0x60], "utf-8")

    for start, end, lbl in ((0x04, 0x32, "JP_Name"), (0x32, 0x60, "Name"), (0x60, 0x70, "ShirtName")):
        if pc_edit_rec[start:end] != pc_base_rec[start:end]:
            buf[start:end] = pc_edit_rec[start:end]
            changes_log.append([pid, ps3_occ, ps3_slot, pc_slot, pname, f"{lbl} (+0x{start:02X})", "Modificado", "Pendiente_Consola"])

    if nat_on:
        raise NotImplementedError("Nacionalidad (+0x70..+0x71) pendiente.")

    for i, stat_name in enumerate(STATS_PS3_ORDER):
        off = 0x76 + i
        if pc_edit_rec[off] != pc_base_rec[off]:
            old_b, new_b = ps3_orig_rec[off], rol8(pc_edit_rec[off], 1)
            buf[off] = new_b
            est = "Validado_Consola" if stat_name == "Attack" else "Pendiente_Consola"
            changes_log.append([pid, ps3_occ, ps3_slot, pc_slot, pname, f"Stat:{stat_name}", f"0x{old_b:02X}({old_b>>1})->0x{new_b:02X}({new_b>>1})", est])

    if phys_on:
        if pc_edit_rec[0x9C] != pc_base_rec[0x9C]:
            old_b, new_b = ps3_orig_rec[0x9C], rol8(pc_edit_rec[0x9C], 2)
            buf[0x9C] = new_b
            changes_log.append([pid, ps3_occ, ps3_slot, pc_slot, pname, "Height (+0x9C)", f"{(old_b>>2)+148}->{(new_b>>2)+148}", "Experimental"])
        if pc_edit_rec[0x9D] != pc_base_rec[0x9D]:
            old_b, new_b = ps3_orig_rec[0x9D], rol8(pc_edit_rec[0x9D], 1)
            buf[0x9D] = new_b
            changes_log.append([pid, ps3_occ, ps3_slot, pc_slot, pname, "Weight (+0x9D)", f"{old_b>>1}->{new_b>>1}", "Experimental"])

    if pc_edit_rec[0x70:0x72] != pc_base_rec[0x70:0x72]:
        changes_log.append([
            pid, ps3_occ, ps3_slot, pc_slot, pname, "Efecto_lateral_PC:+0x70..+0x71",
            f"{pc_base_rec[0x70:0x72].hex().upper()}->{pc_edit_rec[0x70:0x72].hex().upper()}",
            "Ignorado_No_Propagado",
        ])

    if pc_edit_rec[0x96] != pc_base_rec[0x96]:
        changes_log.append([
            pid, ps3_occ, ps3_slot, pc_slot, pname, "Campo_PC:+0x96",
            f"0x{pc_base_rec[0x96]:02X}->0x{pc_edit_rec[0x96]:02X}",
            "Ignorado_No_Propagado",
        ])

    ps3_rebuilt = bytes(buf)
    if (ps3_rebuilt[0x00:0x04] != ps3_orig_rec[0x00:0x04] or ps3_rebuilt[0x70:0x76] != ps3_orig_rec[0x70:0x76]
            or ps3_rebuilt[0x90:0x9C] != ps3_orig_rec[0x90:0x9C] or ps3_rebuilt[0x9E:0xD8] != ps3_orig_rec[0x9E:0xD8]):
        raise ValueError("Error crítico: se alteró un bloque protegido de PS3.")
    if not phys_on and ps3_rebuilt[0x9C:0x9E] != ps3_orig_rec[0x9C:0x9E]:
        raise ValueError("Error crítico: se alteró bloque físico PS3 estando desactivado.")
    return ps3_rebuilt


def export_ps3_to_pc():
    if not (os.path.exists(PS3_ORIG_PATH) and os.path.exists(PC_ORIG_PATH)):
        raise FileNotFoundError(f"Faltan DATA.BIN o PES2009_EDIT01.bin en {DIR_ORIG}")

    with open(PS3_ORIG_PATH, "rb") as f:
        ps3_data = f.read()
    with open(PC_ORIG_PATH, "rb") as f:
        pc_orig_bytes = f.read()

    if len(pc_orig_bytes) != PC_EXPECTED_SIZE:
        raise ValueError("Tamaño de PES2009_EDIT01.bin original inválido.")
    validate_ps3_integrity(ps3_data, "DATA.BIN original")
    validate_pc_crc32(pc_orig_bytes, "PES2009_EDIT01.bin original")

    _, ps3_by_id, _, ps3_stats = index_records_with_duplicates(ps3_data, PS3_PLAYERS_OFFSET, "big", "DATA.BIN")
    _, pc_by_id, _, pc_stats = index_records_with_duplicates(pc_orig_bytes, PC_PLAYERS_OFFSET, "little", "EDIT01")
    matched, ambiguous, unm_ps3, unm_pc = resolve_player_correspondence(ps3_by_id, pc_by_id)

    pc_buf = bytearray(pc_orig_bytes)
    slot_map = []
    changed_bytes = 0
    for p in matched:
        pc_new = convert_record_ps3_to_pc(p["ps3_rec"], p["pc_rec"], INCLUDE_EXPERIMENTAL_PHYSICAL, INCLUDE_EXPERIMENTAL_NATIONALITY)
        if pc_new != p["pc_rec"]:
            changed_bytes += sum(1 for a, b in zip(p["pc_rec"], pc_new) if a != b)
        pc_buf[p["pc_offset"]:p["pc_offset"] + RECORD_SIZE] = pc_new
        slot_map.append({
            "pid": p["pid"], "ps3_occ": p["ps3_occ"], "pc_occ": p["pc_occ"],
            "ps3_slot": p["ps3_slot"], "pc_slot": p["pc_slot"], "match_rule": p["match_rule"],
        })

    by_rule = {}
    for s in slot_map:
        by_rule[s["match_rule"]] = by_rule.get(s["match_rule"], 0) + 1

    ps3_sha, pc_sha = sha256_bytes(ps3_data), sha256_bytes(pc_orig_bytes)
    base_bytes = write_pc_crc32(bytes(pc_buf))
    base_sha = sha256_bytes(base_bytes)

    lines = [
        "=" * 80,
        f"EXPORTACIÓN PS3 -> PC | MODO: {'SOLO LECTURA (DRY_RUN)' if DRY_RUN else 'ESCRITURA TRANSACCIONAL'}",
        "=" * 80,
        f"PS3 -> Leídos: {ps3_stats['total_read']} | Activos: {ps3_stats['active_records']} | Únicos: {ps3_stats['unique_ids']} | Vacíos: {ps3_stats['empty_slots']} | IDs dup: {ps3_stats['duplicate_id_count']}",
        f"PC  -> Leídos: {pc_stats['total_read']} | Activos: {pc_stats['active_records']} | Únicos: {pc_stats['unique_ids']} | Vacíos: {pc_stats['empty_slots']} | IDs dup: {pc_stats['duplicate_id_count']}",
        f"Emparejados confirmados : {len(slot_map)} | Desglose reglas: {by_rule}",
        f"Ambiguos omitidos       : {len(ambiguous)} | Solo PS3: {len(unm_ps3)} | Solo PC: {len(unm_pc)}",
        f"Bytes modificados en PC : {changed_bytes}",
    ]
    if ambiguous:
        lines.append("\nDUPLICADOS AMBIGUOS EXCLUIDOS:")
        for a in ambiguous:
            lines.append(f"  ID {a['pid']}: PS3={[x['slot'] for x in a['ps3_unmatched']]} vs PC={[x['slot'] for x in a['pc_unmatched']]}")

    print("\n".join(lines))

    if not DRY_RUN:
        ensure_directories()
        manifest = {
            "format": "WE2009_PS3_PC_BRIDGE", "version": 1,
            "ps3_original_sha256": ps3_sha, "pc_template_sha256": pc_sha, "baseline_sha256": base_sha,
            "ps3_size": PS3_EXPECTED_SIZE, "pc_size": PC_EXPECTED_SIZE,
            "player_record_size": RECORD_SIZE, "player_slots": TOTAL_SLOTS,
            "physical_fields_enabled": INCLUDE_EXPERIMENTAL_PHYSICAL,
            "nationality_fields_enabled": INCLUDE_EXPERIMENTAL_NATIONALITY,
            "slot_map": slot_map,
        }
        transactional_write_batch([
            (PC_BASELINE_PATH, base_bytes),
            (PC_EDITED_PATH, base_bytes),
            (MANIFEST_PATH, json.dumps(manifest, indent=2, ensure_ascii=False).encode("utf-8")),
            (REP_EXPORT_TXT, "\n".join(lines).encode("utf-8")),
        ])
        print("[OK] Exportación transaccional completada.")


def import_pc_to_ps3():
    required = (PS3_ORIG_PATH, PC_ORIG_PATH, PC_BASELINE_PATH, MANIFEST_PATH, PC_EDITED_PATH)
    for req in required:
        if not os.path.exists(req):
            raise FileNotFoundError(f"Falta archivo requerido: {req}")

    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    with open(PS3_ORIG_PATH, "rb") as f:
        ps3_orig = f.read()
    with open(PC_ORIG_PATH, "rb") as f:
        pc_orig = f.read()
    with open(PC_BASELINE_PATH, "rb") as f:
        pc_base = f.read()
    with open(PC_EDITED_PATH, "rb") as f:
        pc_edit = f.read()

    if len(pc_orig) != PC_EXPECTED_SIZE or len(pc_base) != PC_EXPECTED_SIZE or len(pc_edit) != PC_EXPECTED_SIZE:
        raise ValueError("[BLOQUEO ESTRUCTURAL] Tamaño de archivo PC inválido en importación.")

    validate_ps3_integrity(ps3_orig, "DATA.BIN original")
    validate_pc_crc32(pc_orig, "PES2009_EDIT01.bin original")
    validate_pc_crc32(pc_base, "EDIT01_BASELINE.bin")
    validate_pc_crc32(pc_edit, "EDIT01_EDITADO.bin")
    validate_pc_delta_scope(pc_base, pc_edit)

    auth = validate_manifest_strict(manifest, ps3_orig, pc_base, pc_orig)
    phys_on = auth["physical_enabled"]
    nat_on = auth["nationality_enabled"]
    slot_map = auth["slot_map"]
    if nat_on:
        raise NotImplementedError("El manifiesto habilita nacionalidad, pero su conversión aún no está implementada.")

    ps3_slots, _, _, _ = index_records_with_duplicates(ps3_orig, PS3_PLAYERS_OFFSET, "big", "DATA.BIN")
    base_slots, _, _, _ = index_records_with_duplicates(pc_base, PC_PLAYERS_OFFSET, "little", "BASELINE")
    edit_slots, _, _, _ = index_records_with_duplicates(pc_edit, PC_PLAYERS_OFFSET, "little", "EDITADO")

    mapped_pc_slots = {e["pc_slot"] for e in slot_map}
    for s in range(TOTAL_SLOTS):
        if base_slots[s]["pid"] != edit_slots[s]["pid"]:
            raise ValueError(f"[BLOQUEO] PlayerID alterado en slot PC {s}.")
        verify_pc_protected_blocks(base_slots[s]["rec"], edit_slots[s]["rec"], s, phys_on)
        if s not in mapped_pc_slots and base_slots[s]["rec"] != edit_slots[s]["rec"]:
            raise ValueError(
                f"[BLOQUEO ALCANCE] Se modificó el jugador PC slot {s}, "
                "pero no tiene correspondencia autorizada en el manifiesto."
            )

    ps3_buf = bytearray(ps3_orig)
    changes_log = []
    players_mod = 0
    for e in slot_map:
        p3 = ps3_slots[e["ps3_slot"]]
        b_pc = base_slots[e["pc_slot"]]
        e_pc = edit_slots[e["pc_slot"]]
        if b_pc["rec"] != e_pc["rec"]:
            rebuilt = apply_delta_pc_to_ps3(
                p3["rec"], b_pc["rec"], e_pc["rec"], e["pid"], e["ps3_occ"],
                e["ps3_slot"], e["pc_slot"], phys_on, nat_on, changes_log
            )
            if rebuilt != p3["rec"]:
                ps3_buf[p3["offset"]:p3["offset"] + RECORD_SIZE] = rebuilt
                players_mod += 1

    new_crc = compute_ps3_crc32(ps3_buf)
    ps3_buf[0x08:0x0C] = new_crc.to_bytes(4, "big")
    validate_ps3_integrity(bytes(ps3_buf), "DATA_BIN_RECONSTRUIDO.BIN")

    applied_count = sum(1 for row in changes_log if row[-1] != "Ignorado_No_Propagado")
    ignored_count = len(changes_log) - applied_count
    lines = [
        "=" * 80,
        f"IMPORTACIÓN PC -> PS3 | MODO: {'SOLO LECTURA (DRY_RUN)' if DRY_RUN else 'ESCRITURA TRANSACCIONAL'}",
        "=" * 80,
        f"CRC-32 PS3: 0x{int.from_bytes(ps3_orig[0x08:0x0C], 'big'):08X} -> 0x{new_crc:08X} (Verificado: OK)",
        f"Registros PS3 modificados: {players_mod}",
        f"Cambios aplicables: {applied_count} | Cambios ignorados (campos auxiliares): {ignored_count}",
    ]
    print("\n".join(lines))

    if not DRY_RUN:
        ensure_directories()
        csv_rows = ["PlayerID;Occ_PS3;Slot_PS3;Slot_PC;Jugador;Campo;Detalle;Estado"] + [
            ";".join(map(str, row)) for row in changes_log
        ]
        transactional_write_batch([
            (PS3_OUT_PATH, bytes(ps3_buf)),
            (REP_DIFF_CSV, ("\ufeff" + "\n".join(csv_rows) + "\n").encode("utf-8")),
            (REP_AUDIT_TXT, "\n".join(lines).encode("utf-8")),
        ])
        print("[OK] Reconstrucción transaccional completada.")


def run_self_tests():
    global ALLOW_OVERWRITE
    print("\n--- BATERÍA DE PRUEBAS AUTOMATIZADAS ---")

    for value in range(256):
        if rol8(ror8(value, 1), 1) != value:
            raise AssertionError("Fallo de simetría ROR1/ROL1.")
    print("[PASS] 1. Simetría de rotaciones ROR1/ROL1.")

    # Regresión de los 26 offsets: verifica orden, transformación y etiquetas.
    expected_stats_order = [
        "Attack", "Defence", "BodyBalance", "Stamina", "Top Speed", "Acceleration",
        "Response", "Agility", "Dribble Acc", "Dribble Speed", "S Pass Acc", "S Pass Speed",
        "L Pass Acc", "L Pass Speed", "Shot Acc", "Shot Power", "Shot Technique", "FK Acc",
        "Swerve", "Heading", "Jump", "Technique", "Aggression", "Mentality", "GK Skills", "Teamwork",
    ]
    if STATS_PS3_ORDER != expected_stats_order or len(STATS_PS3_ORDER) != 26:
        raise AssertionError("El orden de etiquetas no coincide con los 26 offsets PS3 auditados.")

    stat_base = bytearray(RECORD_SIZE)
    stat_ps3 = bytearray(RECORD_SIZE)
    for i in range(26):
        pc_value = 20 + i
        stat_base[0x76 + i] = pc_value
        stat_ps3[0x76 + i] = rol8(pc_value, 1)
    stat_edit = bytearray(stat_base)
    for i in range(26):
        stat_edit[0x76 + i] += 1
    stat_log = []
    stat_result = apply_delta_pc_to_ps3(
        bytes(stat_ps3), bytes(stat_base), bytes(stat_edit),
        123456, 0, 100, 100, False, False, stat_log
    )
    for i, stat_name in enumerate(expected_stats_order):
        off = 0x76 + i
        expected_byte = rol8(stat_edit[off], 1)
        if stat_result[off] != expected_byte:
            raise AssertionError(f"Conversión incorrecta en {stat_name}, offset 0x{off:02X}.")
        rows = [row for row in stat_log if row[5] == f"Stat:{stat_name}"]
        if len(rows) != 1:
            raise AssertionError(f"Etiqueta ausente o duplicada para {stat_name}.")
        expected_state = "Validado_Consola" if stat_name == "Attack" else "Pendiente_Consola"
        if rows[0][-1] != expected_state:
            raise AssertionError(f"Estado de validación incorrecto para {stat_name}.")
    if len(stat_log) != 26:
        raise AssertionError(f"Se esperaban 26 cambios de atributos, se registraron {len(stat_log)}.")
    print("[PASS] 1b. Mapeo individual de 26 offsets, etiquetas y estados de validación.")

    ps3_test = bytearray(PS3_PLAYERS_OFFSET + TOTAL_SLOTS * RECORD_SIZE)
    pc_test = bytearray(PC_PLAYERS_OFFSET + TOTAL_SLOTS * RECORD_SIZE)

    def put_record(table, base, endian, slot, pid, name, shirt):
        off = base + slot * RECORD_SIZE
        table[off:off + 4] = pid.to_bytes(4, endian)
        table[off + 0x32:off + 0x32 + len(name)] = name
        table[off + 0x60:off + 0x60 + len(shirt)] = shirt

    put_record(ps3_test, PS3_PLAYERS_OFFSET, "big", 10, 500, b"PlayerA", b"PLAYERA")
    put_record(pc_test, PC_PLAYERS_OFFSET, "little", 10, 500, b"PlayerA", b"PLAYERA")
    put_record(ps3_test, PS3_PLAYERS_OFFSET, "big", 20, 500, b"PlayerB", b"PLAYERB")
    put_record(pc_test, PC_PLAYERS_OFFSET, "little", 20, 500, b"PlayerB", b"PLAYERB")
    put_record(ps3_test, PS3_PLAYERS_OFFSET, "big", 30, 600, b"Alpha", b"ALPHA")
    put_record(pc_test, PC_PLAYERS_OFFSET, "little", 35, 600, b"Alpha", b"ALPHA")
    put_record(ps3_test, PS3_PLAYERS_OFFSET, "big", 31, 600, b"Beta", b"BETA")
    put_record(pc_test, PC_PLAYERS_OFFSET, "little", 36, 600, b"Beta", b"BETA")
    put_record(ps3_test, PS3_PLAYERS_OFFSET, "big", 40, 700, b"Clone", b"CLONE")
    put_record(ps3_test, PS3_PLAYERS_OFFSET, "big", 41, 700, b"Clone", b"CLONE")
    put_record(pc_test, PC_PLAYERS_OFFSET, "little", 45, 700, b"Clone", b"CLONE")
    put_record(pc_test, PC_PLAYERS_OFFSET, "little", 46, 700, b"Clone", b"")

    _, ps3_by_id, _, _ = index_records_with_duplicates(bytes(ps3_test), PS3_PLAYERS_OFFSET, "big", "TEST_PS3")
    _, pc_by_id, _, _ = index_records_with_duplicates(bytes(pc_test), PC_PLAYERS_OFFSET, "little", "TEST_PC")
    matched, ambiguous, _, _ = resolve_player_correspondence(ps3_by_id, pc_by_id)
    rules_by_pid = {}
    for pair in matched:
        rules_by_pid.setdefault(pair["pid"], set()).add(pair["match_rule"])
    if len(matched) != 4 or rules_by_pid.get(500) != {"duplicate_slot_and_identity"}:
        raise AssertionError("Fallo en los escenarios de duplicados por slot.")
    if rules_by_pid.get(600) != {"duplicate_unique_identity"}:
        raise AssertionError("Fallo en los duplicados desplazados.")
    if len(ambiguous) != 1 or ambiguous[0]["pid"] != 700:
        raise AssertionError("Fallo al bloquear clones ambiguos.")
    print("[PASS] 2. Duplicados: mismo slot, identidad desplazada y clones ambiguos.")

    f_ps3 = bytearray(PS3_EXPECTED_SIZE)
    f_pc = bytearray(PC_EXPECTED_SIZE)
    put_record(f_ps3, PS3_PLAYERS_OFFSET, "big", 10, 500, b"PlayerA", b"PLAYERA")
    put_record(f_pc, PC_PLAYERS_OFFSET, "little", 10, 500, b"PlayerA", b"PLAYERA")
    put_record(f_ps3, PS3_PLAYERS_OFFSET, "big", 20, 500, b"PlayerB", b"PLAYERB")
    put_record(f_pc, PC_PLAYERS_OFFSET, "little", 20, 500, b"PlayerB", b"PLAYERB")
    f_ps3[0x04:0x08] = (len(f_ps3) - 0x20).to_bytes(4, "big")
    f_ps3[0x08:0x0C] = compute_ps3_crc32(f_ps3).to_bytes(4, "big")
    f_pc = bytearray(write_pc_crc32(bytes(f_pc)))
    validate_ps3_integrity(bytes(f_ps3), "TEST_PS3")
    validate_pc_crc32(bytes(f_pc), "TEST_PC")
    print("[PASS] 3. Cabecera y CRC-32 de PS3; CRC-32 PC.")

    full_map = [
        {"pid": 500, "ps3_occ": 0, "pc_occ": 0, "ps3_slot": 10, "pc_slot": 10,
         "match_rule": "duplicate_slot_and_identity"},
        {"pid": 500, "ps3_occ": 1, "pc_occ": 1, "ps3_slot": 20, "pc_slot": 20,
         "match_rule": "duplicate_slot_and_identity"},
    ]
    manifest = {
        "format": "WE2009_PS3_PC_BRIDGE", "version": 1,
        "ps3_original_sha256": sha256_bytes(bytes(f_ps3)),
        "pc_template_sha256": sha256_bytes(bytes(f_pc)),
        "baseline_sha256": sha256_bytes(bytes(f_pc)),
        "ps3_size": PS3_EXPECTED_SIZE, "pc_size": PC_EXPECTED_SIZE,
        "player_record_size": RECORD_SIZE, "player_slots": TOTAL_SLOTS,
        "physical_fields_enabled": False, "nationality_fields_enabled": False,
        "slot_map": full_map,
    }
    auth = validate_manifest_strict(manifest, bytes(f_ps3), bytes(f_pc), bytes(f_pc))
    if auth["physical_enabled"] is not False:
        raise AssertionError("Fallo en manifiesto válido.")

    # Caso asimétrico: el ID está duplicado solo en uno de los dos archivos.
    asym_ps3 = bytearray(PS3_EXPECTED_SIZE)
    asym_pc = bytearray(PC_EXPECTED_SIZE)
    put_record(asym_ps3, PS3_PLAYERS_OFFSET, "big", 10, 800, b"Alpha", b"ALPHA")
    put_record(asym_ps3, PS3_PLAYERS_OFFSET, "big", 11, 800, b"Beta", b"BETA")
    put_record(asym_pc, PC_PLAYERS_OFFSET, "little", 10, 800, b"Alpha", b"ALPHA")
    put_record(asym_ps3, PS3_PLAYERS_OFFSET, "big", 20, 900, b"Gamma", b"GAMMA")
    put_record(asym_pc, PC_PLAYERS_OFFSET, "little", 20, 900, b"Gamma", b"GAMMA")
    put_record(asym_pc, PC_PLAYERS_OFFSET, "little", 21, 900, b"Delta", b"DELTA")
    put_record(asym_ps3, PS3_PLAYERS_OFFSET, "big", 30, 1000, b"Epsilon", b"EPSILON")
    put_record(asym_pc, PC_PLAYERS_OFFSET, "little", 35, 1000, b"Epsilon", b"EPSILON")
    put_record(asym_pc, PC_PLAYERS_OFFSET, "little", 36, 1000, b"Zeta", b"ZETA")
    asym_ps3[0x04:0x08] = (len(asym_ps3) - 0x20).to_bytes(4, "big")
    asym_ps3[0x08:0x0C] = compute_ps3_crc32(asym_ps3).to_bytes(4, "big")
    asym_pc = bytearray(write_pc_crc32(bytes(asym_pc)))
    _, asym_ps3_by_id, _, _ = index_records_with_duplicates(bytes(asym_ps3), PS3_PLAYERS_OFFSET, "big", "ASYM_PS3")
    _, asym_pc_by_id, _, _ = index_records_with_duplicates(bytes(asym_pc), PC_PLAYERS_OFFSET, "little", "ASYM_PC")
    asym_pairs, _, _, _ = resolve_player_correspondence(asym_ps3_by_id, asym_pc_by_id)
    asym_slot_map = [{
        "pid": p["pid"], "ps3_occ": p["ps3_occ"], "pc_occ": p["pc_occ"],
        "ps3_slot": p["ps3_slot"], "pc_slot": p["pc_slot"], "match_rule": p["match_rule"],
    } for p in asym_pairs]
    asym_manifest = dict(
        manifest,
        ps3_original_sha256=sha256_bytes(bytes(asym_ps3)),
        pc_template_sha256=sha256_bytes(bytes(asym_pc)),
        baseline_sha256=sha256_bytes(bytes(asym_pc)),
        slot_map=asym_slot_map,
    )
    validate_manifest_strict(asym_manifest, bytes(asym_ps3), bytes(asym_pc), bytes(asym_pc))
    asym_rules = {p["pid"]: p["match_rule"] for p in asym_pairs}
    if (len(asym_pairs) != 3
            or asym_rules.get(800) != "duplicate_slot_and_identity"
            or asym_rules.get(900) != "duplicate_slot_and_identity"
            or asym_rules.get(1000) != "duplicate_unique_identity"):
        raise AssertionError("Fallo en duplicados asimétricos.")
    bad_manifest = dict(manifest, version=True)
    try:
        validate_manifest_strict(bad_manifest, bytes(f_ps3), bytes(f_pc), bytes(f_pc))
    except TypeError as exc:
        if "Tipo inválido en version" not in str(exc):
            raise AssertionError("El manifiesto fue rechazado por un TypeError inesperado.") from exc
    else:
        raise AssertionError("El manifiesto con version=True debió rechazarse por tipo inválido.")
    print("[PASS] 4. Validación estricta del manifiesto.")

    validate_pc_delta_scope(bytes(f_pc), bytes(f_pc))
    changed_outside = bytearray(f_pc)
    changed_outside[0x200000] ^= 1
    try:
        validate_pc_delta_scope(bytes(f_pc), bytes(changed_outside))
    except ValueError:
        pass
    else:
        raise AssertionError("Se aceptó un cambio fuera de la tabla de jugadores.")
    print("[PASS] 5. Bloqueo de cambios fuera de la tabla de jugadores PC.")

    # Firewall exhaustivo: cada byte protegido debe bloquearse individualmente.
    protected_offsets = (
        list(range(0x70, 0x76))
        + list(range(0x90, 0x96))
        + list(range(0x97, 0x9C))
        + list(range(0x9E, 0xD8))
    )
    for protected_off in protected_offsets:
        guard_base = bytearray(RECORD_SIZE)
        guard_edit = bytearray(guard_base)
        guard_edit[protected_off] = 0x01
        try:
            verify_pc_protected_blocks(bytes(guard_base), bytes(guard_edit), 77, False)
        except ValueError:
            pass
        else:
            raise AssertionError(
                f"El firewall aceptó un cambio protegido en +0x{protected_off:02X}."
            )
    for physical_off in (0x9C, 0x9D):
        guard_base = bytearray(RECORD_SIZE)
        guard_edit = bytearray(guard_base)
        guard_edit[physical_off] = 0x01
        try:
            verify_pc_protected_blocks(bytes(guard_base), bytes(guard_edit), 77, False)
        except ValueError:
            pass
        else:
            raise AssertionError(
                f"El firewall aceptó un cambio físico deshabilitado en +0x{physical_off:02X}."
            )
    print("[PASS] 5b. Firewall byte a byte de bloques protegidos y físicos deshabilitados.")

    # Efecto lateral observado al guardar ATTACK_74: solo se admite 00 00 -> FF FF
    # en +0x70..+0x71; el dato se registra, pero no se copia a PS3.
    side_base = bytearray(RECORD_SIZE)
    side_base[0x76] = 73
    side_base[0x96] = 0x44
    side_edit = bytearray(side_base)
    side_edit[0x76] = 74
    side_edit[0x70:0x72] = b"\xFF\xFF"
    side_edit[0x96] = 0x33
    side_log = []
    side_ps3_buf = bytearray(RECORD_SIZE)
    side_ps3_buf[0x76] = rol8(side_base[0x76], 1)
    side_ps3 = bytes(side_ps3_buf)
    side_result = apply_delta_pc_to_ps3(
        side_ps3, bytes(side_base), bytes(side_edit), 999, 0, 10, 10,
        False, False, side_log
    )
    expected_side_result = bytearray(side_ps3)
    expected_side_result[0x76] = rol8(74, 1)
    if side_result != bytes(expected_side_result) or not any(
        row[5] == "Efecto_lateral_PC:+0x70..+0x71" and row[-1] == "Ignorado_No_Propagado"
        for row in side_log
    ) or not any(
        row[5] == "Campo_PC:+0x96" and row[-1] == "Ignorado_No_Propagado"
        for row in side_log
    ):
        raise AssertionError("Attack no se propagó o los efectos laterales +0x70/+0x71 y +0x96 no se ignoraron.")

    side_without_attack = bytearray(side_base)
    side_without_attack[0x70:0x72] = b"\xFF\xFF"
    try:
        verify_pc_protected_blocks(bytes(side_base), bytes(side_without_attack), 10, False)
    except ValueError:
        pass
    else:
        raise AssertionError("Se aceptó el efecto lateral sin un cambio de Attack.")

    unexpected_side = bytearray(side_edit)
    unexpected_side[0x70] = 0x01
    try:
        verify_pc_protected_blocks(bytes(side_base), bytes(unexpected_side), 10, False)
    except ValueError:
        pass
    else:
        raise AssertionError("Se aceptó un patrón no reconocido en +0x70..+0x71.")
    print("[PASS] 6. Efecto lateral FF FF condicionado a cambio de Attack; se ignora y Attack se propaga.")

    previous_overwrite = ALLOW_OVERWRITE
    try:
        with tempfile.TemporaryDirectory(prefix="we2009_bridge_test_") as tmp_dir:
            file_a = os.path.join(tmp_dir, "a.bin")
            file_b = os.path.join(tmp_dir, "b.bin")
            with open(file_a, "wb") as f:
                f.write(b"ORIGINAL_A")
            with open(file_b, "wb") as f:
                f.write(b"ORIGINAL_B")
            ALLOW_OVERWRITE = True

            def fail_second_promotion(src_path, dst_path):
                if dst_path == file_b and not src_path.endswith(".bak"):
                    raise OSError("Fallo simulado en segunda promoción.")
                os.replace(src_path, dst_path)

            try:
                transactional_write_batch(
                    [(file_a, b"NEW_A"), (file_b, b"NEW_B")],
                    replace_fn=fail_second_promotion,
                )
            except OSError:
                pass
            else:
                raise AssertionError("La transacción debía fallar en la segunda promoción.")

            with open(file_a, "rb") as f:
                if f.read() != b"ORIGINAL_A":
                    raise AssertionError("Rollback no restauró a.bin.")
            with open(file_b, "rb") as f:
                if f.read() != b"ORIGINAL_B":
                    raise AssertionError("Rollback alteró b.bin.")
            for name in ("a.bin.tmp", "b.bin.tmp", "a.bin.bak", "b.bin.bak"):
                if os.path.exists(os.path.join(tmp_dir, name)):
                    raise AssertionError(f"Quedó un archivo temporal: {name}")
    finally:
        ALLOW_OVERWRITE = previous_overwrite
    print("[PASS] 7. Rollback transaccional y limpieza de temporales.")
    print("[OK] TODAS LAS PRUEBAS SUPERADAS.")


def main():
    global DRY_RUN
    ensure_directories()
    while True:
        print(f"\n=== PUENTE WE2009 (PS3<->PC) | DRY_RUN={DRY_RUN} ===")
        print("1. Exportar PS3 -> PC | 2. Importar PC -> PS3 | 3. Alternar DRY_RUN | 4. Pruebas | 0. Salir")
        op = input("Opción: ").strip()
        try:
            if op == "1":
                export_ps3_to_pc()
            elif op == "2":
                import_pc_to_ps3()
            elif op == "3":
                DRY_RUN = not DRY_RUN
            elif op == "4":
                run_self_tests()
            elif op == "0":
                break
        except Exception:
            traceback.print_exc()


if globals().get(DUNDER_NAME) == DUNDER_MAIN:
    main()
