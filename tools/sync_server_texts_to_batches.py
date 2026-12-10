"""Idempotently sync finalized server_texts_zh_hant/server_texts.csv into Batch A / D / E."""
import csv
import json
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
DATA = TOOLS / "supplement_data"
SERVER_CSV = DATA / "server_texts_zh_hant" / "server_texts.csv"
BATCH_A_PATH = DATA / "batch_a_custom_new.json"
BATCH_D_PATH = DATA / "batch_d_residual_ui_items.json"
BATCH_E_PATH = DATA / "batch_e_server_archives.json"

DUP_QUEST_KEYS = {
    "q50901001_00_49",
    "q50901002_00_49",
    "q50902001_00_40",
    "q50902002_00_43",
    "q50902003_00_46",
    "q50902005_00_48",
    "q50902006_00_49",
    "q50902007_00_53",
    "q50902010_00_80",
}


def norm_arc(arc_path: str) -> str:
    value = arc_path.replace("/", "\\")
    if value.lower().startswith("rom\\"):
        value = value[3:]
    if not value.startswith("\\"):
        value = "\\" + value
    return value.lower()


def normalize_newlines(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def write_json(path: Path, data) -> None:
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    path.write_bytes(text.encode("utf-8"))


def index_flat_batch(records):
    by_key = {}
    by_ri = {}
    for idx, rec in enumerate(records):
        ap = norm_arc(rec["arc_path"])
        gp = rec["gmd_path"].lower()
        key = rec.get("key", "")
        ri = rec.get("read_index")
        if key:
            by_key.setdefault((ap, gp, key), []).append(idx)
        by_ri.setdefault((ap, gp, ri), []).append(idx)
    return by_key, by_ri


def index_ref_batch(records):
    by_key = {}
    by_ri = {}
    for rec in records:
        gp = rec["gmd_path"].lower()
        for ref in rec.get("refs", []):
            ap = norm_arc(ref["arc_path"])
            key = ref.get("key", "")
            ri = ref.get("read_index")
            if key:
                by_key.setdefault((ap, gp, key), []).append(rec)
            by_ri.setdefault((ap, gp, ri), []).append(rec)
    return by_key, by_ri


def update_flat_record(rec, jp_text: str, zh_text: str) -> bool:
    changed = False
    if rec.get("zh_text") != zh_text:
        rec["zh_text"] = zh_text
        changed = True
    if jp_text and (not rec.get("jp_text") or rec.get("jp_text") != jp_text):
        rec["jp_text"] = jp_text
        changed = True
    return changed


def next_e_id(records) -> int:
    max_num = 0
    for rec in records:
        rid = str(rec.get("id", ""))
        if rid.startswith("E-") and rid[2:].isdigit():
            max_num = max(max_num, int(rid[2:]))
    return max_num + 1


def main() -> int:
    with SERVER_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        server_rows = list(csv.DictReader(f))
    if len(server_rows) != 465:
        raise ValueError(f"Expected 465 server_texts rows, got {len(server_rows)}")

    batch_a = json.loads(BATCH_A_PATH.read_text(encoding="utf-8"))
    batch_d = json.loads(BATCH_D_PATH.read_text(encoding="utf-8"))
    batch_e = json.loads(BATCH_E_PATH.read_text(encoding="utf-8"))

    a_by_key, a_by_ri = index_flat_batch(batch_a)
    e_by_key, e_by_ri = index_flat_batch(batch_e)
    d_by_key, _ = index_ref_batch(batch_d)

    stats = {
        "single_a_updated": 0,
        "single_a_unchanged": 0,
        "single_e_updated": 0,
        "single_e_unchanged": 0,
        "dup_e_updated": 0,
        "dup_e_unchanged": 0,
        "batch_d_checked": 0,
        "batch_d_updated": 0,
        "added_e": 0,
    }
    touched_e_num = next_e_id(batch_e)

    for row in server_rows:
        arc_raw, gmd_raw, tag = row["id"].split("|")
        ap = norm_arc(arc_raw)
        gp = gmd_raw.lower()
        jp = normalize_newlines(row["japanese"])
        en = normalize_newlines(row["english"])
        zh = normalize_newlines(row["translation"])
        if not zh.strip():
            raise ValueError(f"Empty translation in server_texts.csv: {row['id']}")

        if tag.startswith("#"):
            ri = int(tag[1:])
            a_hits = a_by_ri.get((ap, gp, ri), [])
            e_hits = e_by_ri.get((ap, gp, ri), [])
        else:
            a_hits = a_by_key.get((ap, gp, tag), [])
            e_hits = e_by_key.get((ap, gp, tag), [])

        if a_hits and e_hits:
            raise ValueError(f"Row matched both Batch A and Batch E: {row['id']}")

        if len(a_hits) == 1:
            changed = update_flat_record(batch_a[a_hits[0]], jp, zh)
            stats["single_a_updated" if changed else "single_a_unchanged"] += 1
            continue

        if len(e_hits) == 1:
            changed = update_flat_record(batch_e[e_hits[0]], jp, zh)
            stats["single_e_updated" if changed else "single_e_unchanged"] += 1
            continue

        if len(e_hits) > 1:
            if tag not in DUP_QUEST_KEYS:
                raise ValueError(f"Unexpected multi-hit in Batch E for {row['id']}")
            desc_hits = [idx for idx in e_hits if batch_e[idx].get("read_index") == 1]
            if len(desc_hits) != 1:
                raise ValueError(f"Expected 1 read_index==1 hit for {row['id']}, got {desc_hits}")
            changed = update_flat_record(batch_e[desc_hits[0]], jp, zh)
            stats["dup_e_updated" if changed else "dup_e_unchanged"] += 1
            continue

        if not tag.startswith("#") and (ap, gp, tag) in d_by_key:
            d_hits = d_by_key[(ap, gp, tag)]
            if len(d_hits) != 1:
                raise ValueError(f"Expected 1 Batch D hit for {row['id']}, got {len(d_hits)}")
            rec = d_hits[0]
            stats["batch_d_checked"] += 1
            if rec.get("zh_text") != zh:
                rec["zh_text"] = zh
                stats["batch_d_updated"] += 1
            continue

        if not tag.startswith("#"):
            raise ValueError(f"Unmatched keyed row not in A/D/E: {row['id']}")

        ri = int(tag[1:])
        arc_rel = "\\" + arc_raw.replace("/", "\\").lstrip("\\")
        if arc_rel.lower().startswith("\\rom\\"):
            arc_rel = arc_rel[4:]
        arc_name = Path(arc_rel).name
        new_rec = {
            "arc_path": arc_rel,
            "arc_name": arc_name,
            "gmd_path": gmd_raw,
            "index": ri,
            "key": "",
            "read_index": ri,
            "source_text": en,
            "jp_text": jp,
            "existing_zh": "",
            "zh_text": zh,
            "id": f"E-{touched_e_num:04d}",
        }
        touched_e_num += 1
        batch_e.append(new_rec)
        e_by_ri.setdefault((ap, gp, ri), []).append(len(batch_e) - 1)
        stats["added_e"] += 1

    # Final verification: every one of the 465 rows must now resolve in A, D, or E with matching zh_text.
    a_by_key, a_by_ri = index_flat_batch(batch_a)
    e_by_key, e_by_ri = index_flat_batch(batch_e)
    verified = 0
    for row in server_rows:
        arc_raw, gmd_raw, tag = row["id"].split("|")
        ap, gp = norm_arc(arc_raw), gmd_raw.lower()
        zh = normalize_newlines(row["translation"])
        if tag.startswith("#"):
            ri = int(tag[1:])
            hits = [batch_a[i] for i in a_by_ri.get((ap, gp, ri), [])] + [
                batch_e[i] for i in e_by_ri.get((ap, gp, ri), [])
            ]
        else:
            hits = [batch_a[i] for i in a_by_key.get((ap, gp, tag), [])] + [
                batch_e[i] for i in e_by_key.get((ap, gp, tag), [])
            ] + d_by_key.get((ap, gp, tag), [])
        if tag in DUP_QUEST_KEYS:
            hits = [h for h in hits if h.get("read_index") == 1]
        if len(hits) != 1 or hits[0].get("zh_text") != zh:
            raise ValueError(f"Post-sync verification failed for {row['id']}")
        verified += 1

    write_json(BATCH_A_PATH, batch_a)
    if stats["batch_d_updated"]:
        write_json(BATCH_D_PATH, batch_d)
    write_json(BATCH_E_PATH, batch_e)

    print(
        f"Synced {verified}/{len(server_rows)} server_texts rows | "
        f"Batch A: updated {stats['single_a_updated']}, unchanged {stats['single_a_unchanged']} (total {len(batch_a)}) | "
        f"Batch E: updated {stats['single_e_updated'] + stats['dup_e_updated']} "
        f"(single {stats['single_e_updated']}, dup_desc {stats['dup_e_updated']}), "
        f"unchanged {stats['single_e_unchanged'] + stats['dup_e_unchanged']}, "
        f"added {stats['added_e']} (total {len(batch_e)}) | "
        f"Batch D: checked {stats['batch_d_checked']}, updated {stats['batch_d_updated']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
