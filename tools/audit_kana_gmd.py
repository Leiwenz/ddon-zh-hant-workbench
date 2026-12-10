#!/usr/bin/env python3
"""Compare read-only ARC snapshots with the upstream translation and local overlay."""

import argparse
import base64
import csv
import json
import os
import re
import struct
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from build_jpn24_font import Gfd
from build_supplement_mod import (
    CSV_HEADER, TOKEN_RE, load_duplicate_key_groups, normalize_asset_path as norm,
)
from job2_translation import CACHE, DATA, missing_chars

ROOT = DATA.parent.parent
KANA = re.compile(r"[\u3041-\u309f\u30a1-\u30fa\u30fc-\u30ff\uff66-\uff9f]")
JAPANESE_FORMS = str.maketrans(dict(zip(
    "仮処効勲単厳収営団圧実専広応恵抜択拠撃昼桜楽様権沢済渋渓満発県稲経継絶続総緒縁縄聴脳観覚触訳証読軽遅鉱鋭闘関隠雑静駆験騒竜齢戦剣険弾気円会売変対帯廃恋悪払数旧検歴焼獣献画盗礼穏蔵薬装覧輝辞随斬聖砕乱癒宝巻参国損",
    "假處效勳單嚴收營團壓實專廣應惠拔擇據擊晝櫻樂樣權澤濟澀溪滿發縣稻經繼絕續總緒緣繩聽腦觀覺觸譯證讀輕遲礦銳鬥關隱雜靜驅驗騷龍齡戰劍險彈氣圓會賣變對帶廢戀惡拂數舊檢歷燒獸獻畫盜禮穩藏藥裝覽輝辭隨斬聖碎亂癒寶卷參國損",
    strict=True,
)))
JAPANESE_FORMS = {code: text for code, text in JAPANESE_FORMS.items() if chr(code) != text}
LINE_BREAK = re.compile(r"\r\n|\r|\n")
FORMULA = {"#NAME?", "#VALUE!", "#REF!", "#ERROR!", "#N/A"}


def rom_path(path):
    return norm(path).removeprefix("nativepc/").removeprefix("rom/")


def source_csv(handle):
    reader = csv.reader(handle)
    if next(reader)[:8] != CSV_HEADER:
        raise ValueError("Unexpected GMD CSV header")
    for row in reader:
        if not row:
            continue
        index, key, jp, zh, gmd, arc, name, read_index = row[:8]
        yield (rom_path(arc), norm(gmd), int(read_index)), (
            int(index), key, jp, zh, arc, gmd, name,
        )


def parse_gmd(data):
    if data[:4] != b"GMD\0":
        raise ValueError("Invalid GMD header")
    _, _, _, _, keys, messages, key_size, msg_size, name_size = struct.unpack_from("<9I", data, 4)
    message_start = len(data) - msg_size
    key_start = message_start - key_size
    table_start = 41 + name_size
    if key_start != table_start + (keys * 20 + 1024 if keys else 0):
        raise ValueError("Unexpected GMD key table layout")
    text = [s.decode("utf-8") for s in data[message_start:].split(b"\0")[:-1]]
    if len(text) != messages:
        raise ValueError("Unexpected GMD message count")
    names = defaultdict(list)
    for i in range(keys):
        index, _, _, offset, _ = struct.unpack_from("<5I", data, table_start + i * 20)
        start = key_start + offset
        stop = data.index(0, start, message_start)
        if index >= messages:
            raise ValueError("GMD key points outside message table")
        names[index].append(data[start:stop].decode("utf-8"))
    return [(tuple(names[index]), value) for index, value in enumerate(text)]


def read_snapshot(path):
    rows = {}
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            arc, gmd, encoded = line.rstrip("\n").split("\t")
            pair = (rom_path(arc), norm(gmd))
            for index, (keys, value) in enumerate(parse_gmd(base64.b64decode(encoded))):
                slot = (*pair, index)
                if slot in rows:
                    raise ValueError(f"Duplicate GMD slot in {path}: {slot}")
                rows[slot] = (arc, gmd, keys, value)
    return rows


def risk(text, font):
    visible = TOKEN_RE.sub("", text)
    return (
        "".join(sorted(set(KANA.findall(visible)))),
        "".join(sorted(missing_chars(visible, font))),
        "".join(sorted(set(visible) & set("□�"))),
    )


def category(arc, gmd):
    if arc.startswith("launcher/"):
        return "launcher"
    if "/ng_word/" in gmd:
        return "word_filter"
    if gmd.endswith("/caplink_res.gmd"):
        return "caplink"
    if gmd.endswith("/ugui_credits.gmd"):
        return "credits"
    if arc.startswith("quest/"):
        return "quest"
    return "game"


def quest_title_twin(slot, row, snapshot, community):
    """A blank CSV slot contains a Japanese copy of the translated quest title."""
    if slot[2] == 0 or not slot[0].startswith("quest/") or "/quest_info/" not in slot[1]:
        return None
    _, _, keys, text = row
    first_slot = (*slot[:2], 0)
    first = snapshot.get(first_slot)
    original = community.get(first_slot)
    current = community.get(slot)
    if (first and original and current and not current[3] and keys and keys == first[2]
            and first[3] and text != first[3] and text == original[2]):
        return first[3]
    return None


def write_csv(path, rows, fields):
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def classify(asset_type, slot, live, actual, reviewed, after_font):
    if asset_type in {"word_filter", "launcher"}:
        return asset_type
    if slot in reviewed:
        return "roundtrip_verified" if actual else "patch_prepared"
    current = live.get(slot)
    if not current:
        return "base_without_live_slot"
    if actual:
        current = actual
    value = current[3]
    if any(risk(value, after_font)) or value in FORMULA:
        return "remaining_visible_candidate"
    return "already_localized_in_live"


def packed_font(pack_path):
    with zipfile.ZipFile(pack_path) as pack:
        gfds = [Gfd.parse(pack.read(name)) for name in pack.namelist() if name.endswith(".2D462600")]
    if len(gfds) != 3:
        raise ValueError(f"Expected three GFD payloads in {pack_path}")
    return set.intersection(*({glyph.cp for glyph in gfd.records} for gfd in gfds))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scan-dir", type=Path, default=ROOT / "temp" / "kana-audit")
    parser.add_argument("--pack", type=Path, default=ROOT / "zh-hant-pack.zip")
    parser.add_argument("--roundtrip", type=Path, help="Raw GMD dump from launcher Pack on ARC copies")
    parser.add_argument("--output", type=Path, help="Save all classified rows as CSV")
    args = parser.parse_args()
    scan = args.scan_dir
    appdata = Path(os.environ["LOCALAPPDATA"]) / "DdonRevival"
    rendered_font = packed_font(args.pack)
    after_font = packed_font(ROOT / "zh-hant-pack.zip")
    with CACHE.open(encoding="utf-8-sig", newline="") as f:
        community = dict(source_csv(f))
    with (appdata / "cache/translation/Traditional Chinese.csv").open(encoding="utf-8-sig", newline="") as f:
        launcher = dict(source_csv(f))
    with zipfile.ZipFile(args.pack) as zf:
        overlay = dict(source_csv(iter(zf.read("gmd_supplement.csv").decode("utf-8-sig").splitlines(keepends=True))))
    custom = json.loads((appdata / "custom-texts.json").read_text(encoding="utf-8-sig"))
    skip_arcs = {rom_path(arc) for arc in custom["Archives"]}
    skip_entries = {
        (rom_path(arc), norm(gmd), key)
        for arc, gmd, key in (entry.split("|", 2) for entry in custom["Entries"])
    }
    snapshots = {name: read_snapshot(scan / f"{name}.tsv") for name in ("live", "base")}
    checked = read_snapshot(args.roundtrip) if args.roundtrip else {}
    reviewed = {}
    reviewed_path = DATA / "kana_audit_fix_entries.csv"
    if reviewed_path.is_file():
        with reviewed_path.open(encoding="utf-8-sig", newline="") as f:
            reviewed = {
                (rom_path(row["arc_path"]), norm(row["gmd_path"]), int(row["read_index"])): row
                for row in csv.DictReader(f)
            }
    if checked:
        live = snapshots["live"]
        for slot, row in reviewed.items():
            if checked.get(slot, ("", "", (), ""))[3] != row["zh_text"]:
                raise ValueError(f"Round-trip text mismatch: {slot}")
            if checked[slot][2] != live[slot][2]:
                raise ValueError(f"Round-trip changed key: {slot}")
        for slot, row in checked.items():
            if slot not in reviewed and row[2:] != live[slot][2:]:
                raise ValueError(f"Round-trip changed unselected slot: {slot}")
        checked_arcs = {slot[0] for slot in checked}
        expected_slots = {slot for slot in live if slot[0] in checked_arcs}
        if checked.keys() != expected_slots:
            raise ValueError("Round-trip added or removed GMD slots")
        print(f"Launcher round-trip: {len(reviewed)} intended / {len(checked) - len(reviewed)} other slots unchanged.")
    registered = json.loads((appdata / "client-state.json").read_text(encoding="utf-8-sig"))["files"]
    registered_arcs = {rom_path(arc) for arc in registered if arc.lower().endswith(".arc")}
    duplicates = load_duplicate_key_groups(DATA)
    stats = Counter()
    risks = []
    found_duplicates = defaultdict(set)
    for name, rows in snapshots.items():
        for slot, (arc, gmd, keys, value) in rows.items():
            for key in keys:
                found_duplicates[(name, *slot[:2], key)].add(slot[2])
            stats[(name, "rows")] += 1
            kana, missing, literal_box = risk(value, rendered_font)
            community_row = community.get(slot, (0, "", "", "", "", "", ""))
            _, csv_key, jp, zh, *_ = community_row
            expected = launcher.get(slot, community_row)
            captured_in_base = snapshots["base"].get(slot)
            base_value = captured_in_base[3] if captured_in_base else ""
            visible = TOKEN_RE.sub("", value)
            unchanged_jp = bool(value and value == jp and visible.translate(JAPANESE_FORMS) != visible)
            title_twin = quest_title_twin(slot, rows[slot], snapshots["live"], community)
            if not (kana or missing or literal_box or unchanged_jp or title_twin or value in FORMULA):
                continue
            skipped = slot[0] in skip_arcs or any(
                (*slot[:2], ref) in skip_entries for ref in (*keys, f"#{slot[2]}")
            )
            effective = overlay.get(slot, expected if not skipped and expected[3] else (0, "", "", value))
            asset_type = category(*slot[:2])
            after = checked.get(slot)
            state = classify(asset_type, slot, snapshots["live"], after, reviewed, after_font)
            risks.append({
                "snapshot": name, "category": asset_type, "disposition": state, "arc": arc, "gmd": gmd,
                "read_index": slot[2], "key": "|".join(keys), "kana": kana,
                "missing": missing, "literal_box": literal_box, "japanese_form_candidate": int(unchanged_jp),
                "text": value, "community_key": csv_key, "community_jp": jp, "community_zh": zh,
                "title_twin_zh": title_twin or "", "base_text": base_value,
                "launcher_zh": expected[3], "custom_skip": int(skipped),
                "overlay_zh": overlay.get(slot, (0, "", "", ""))[3], "expected_zh": effective[3],
                "local_after": (after or snapshots["live"].get(slot, ("", "", (), "")))[3],
                "registered": int(slot[0] in registered_arcs), "also_in_live": int(slot in snapshots["live"]),
            })
    if risks:
        write_csv(args.output or scan / "risks.csv", risks, list(risks[0]))
    new = [
        {"snapshot": name, "arc_path": arc, "gmd_path": gmd, "key": key, "indices": sorted(indices)}
        for (name, arc, gmd, key), indices in sorted(found_duplicates.items())
        if len(indices) > 1 and (arc, gmd, key) not in duplicates
    ]
    (scan / "new_duplicates.json").write_text(json.dumps(new, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Message counts:", dict(stats))
    print("Risk counts:", dict(Counter((r["snapshot"], r["category"]) for r in risks)))
    print("Disposition:", dict(Counter((r["snapshot"], r["disposition"]) for r in risks)))
    print("New duplicate key groups:", dict(Counter(row["snapshot"] for row in new)))


if __name__ == "__main__":
    main()
