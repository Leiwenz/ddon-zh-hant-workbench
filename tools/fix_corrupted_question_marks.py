#!/usr/bin/env python3
"""Fix 151 corrupted half-width question marks (・/≪/≫/■/♪/garbled ??) across DDON batches."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Tuple

from build_supplement_mod import BATCH_FILES, expand_record, identity, load_json
from job2_translation import read_rows


TOOLS_DIR = Path(__file__).resolve().parent
DATA_DIR = TOOLS_DIR / "supplement_data"
BATCH_H_PATH = DATA_DIR / BATCH_FILES["h"]

# 1. common_message.gmd exact replacements
COMMON_MESSAGE_EXACT: Dict[int, str] = {
    27: "≪",
    28: "≫",
    105: "·輕度",
    106: "·重度",
    117: "·",
    138: "·輕裝",
    139: "·重裝",
    140: "·神裝",
    193: "·分身",
    194: "·分身Ⅰ",
    195: "·分身Ⅱ",
}

# 2. All verified (gmd_path_lower, read_index) whose Japanese text had '・' corrupted to '?'
DOT_ITEM_INDICES = {
    1559, 1560, 3809, 3810, 3811, 3812, 3813, 3814, 3815, 3817, 3818, 3819,
    3820, 3821, 3824, 3825, 3826, 3827, 3828, 3829, 3831, 3832, 3833, 3834,
    3835, 3837, 3839, 3841, 3843, 3869, 3870, 3871, 3872, 3876, 3877, 3878,
    3879, 3917, 3918, 3919, 9680, 9681, 12671,
    # Also transliteration middle dots corrupted to '?' in item_name.gmd:
    8142, 8143, 8144, 8145, 8146, 10029, 17054, 17055, 17056, 17057, 17058,
}

DOT_NAMED_INDICES = {
    161, 212, 213, 322, 561, 563, 796, 820, 1900, 2035, 2045, 2060, 2070, 2084,
}

DOT_EXACT_KEYS: set[Tuple[str, int]] = {
    *(("ui\\00_message\\common\\item_name.gmd", i) for i in DOT_ITEM_INDICES),
    *(("ui\\00_message\\named\\named_param.gmd", i) for i in DOT_NAMED_INDICES),
    ("ui\\00_message\\npc\\base\\n0685.gmd", 3),
    *(("ui\\00_message\\npc\\base\\n3000.gmd", i) for i in (1, 2, 3)),
    *(("ui\\00_message\\npc\\base\\n3001.gmd", i) for i in (1, 2, 3)),
    *(("ui\\00_message\\npc\\base\\n3002.gmd", i) for i in (1, 2, 3)),
    *(("ui\\00_message\\npc\\base\\n3003.gmd", i) for i in (1, 2, 3)),
    *(("ui\\00_message\\npc\\base\\n3150.gmd", i) for i in (1, 2, 3)),
    *(("ui\\00_message\\npc\\base\\n3151.gmd", i) for i in (1, 2, 3)),
    *(("ui\\00_message\\npc\\base\\n3152.gmd", i) for i in (1, 2, 3)),
    ("ui\\00_message\\quest\\q10320300.gmd", 71),
    ("ui\\00_message\\quest\\q60070002.gmd", 13),
    ("ui\\00_message\\quest\\q60200019.gmd", 7),
    ("ui\\00_message\\quest\\q60200019.gmd", 10),
    ("ui\\00_message\\quest\\q60300032.gmd", 1),
    ("ui\\00_message\\quest\\q60300032.gmd", 3),
    ("ui\\00_message\\quest_info\\q40000007_00.gmd", 1),
    ("ui\\00_message\\quest_info\\q60200019_00.gmd", 3),
    ("ui\\00_message\\tutorial_guide\\steps\\tutorial_guide_step110.gmd", 3),
    ("ui\\00_message\\tutorial_guide\\steps\\tutorial_guide_step208.gmd", 2),
    ("ui\\00_message\\tutorial_guide\\steps\\tutorial_guide_step338.gmd", 0),
    ("ui\\00_message\\tutorial_guide\\steps\\tutorial_guide_step345.gmd", 0),
    ("ui\\00_message\\tutorial_guide\\steps\\tutorial_guide_step346.gmd", 0),
    ("ui\\00_message\\tutorial_guide\\steps\\tutorial_guide_step427.gmd", 0),
    ("ui\\00_message\\ui\\btlcontentreset_res.gmd", 16),
    *(("ui\\00_message\\ui\\emote_text.gmd", i) for i in (0, 13, 48, 49)),
    ("ui\\00_message\\ui\\emote_text_pawn.gmd", 0),
    ("ui\\00_message\\ui\\emote_text_pawn.gmd", 38),
    ("ui\\00_message\\examine_message\\quest\\quest_examine_q60000017.gmd", 22),
    ("ui\\00_message\\quest_info\\q60000017_00.gmd", 3),
    ("ui\\00_message\\quest\\q60301053.gmd", 28),
}

# 3. Remaining exact non-dot corrupted '?' fixes
EXACT_PAIR_FIXES: Dict[Tuple[str, int], List[Tuple[str, str]]] = {
    ("ui\\00_message\\quest\\q80301000.gmd", 1): [("阿卡?謝蘭", "阿卡謝蘭")],
    ("ui\\00_message\\quest\\q80301000.gmd", 3): [("阿卡?謝蘭", "阿卡謝蘭")],
    ("ui\\00_message\\quest\\q80301000.gmd", 6): [("阿卡?謝蘭", "阿卡謝蘭")],
    ("ui\\00_message\\quest\\q80301000.gmd", 7): [("阿卡?謝蘭", "阿卡謝蘭")],
    ("ui\\00_message\\tutorial_guide\\steps\\tutorial_guide_step261.gmd", 0): [("＜鑑定寶石?", "＜鑑定寶石＞")],
    ("ui\\00_message\\ui\\option_res_win.gmd", 140): [("?顏色8", "■ 顏色8")],
    ("ui\\00_message\\quest\\q10300300.gmd", 37): [("收下了?", "收下了♪")],
    ("ui\\00_message\\quest\\q00000001.gmd", 18): [("?過來這邊！", "過來這邊！")],
    ("ui\\00_message\\event\\st0472\\ev005.gmd", 274): [("納維徳侯爵?", "納維徳侯爵")],
    ("ui\\00_message\\npc\\base\\n0613.gmd", 4): [("對吧？??？", "對吧？……")],
    ("ui\\00_message\\pawn\\talk\\stage\\feature0006\\persona05.gmd", 3): [
        ("嗯……..??？", "嗯……"),
        ("遺跡群？？是否", "遺跡群，是否"),
    ],
    ("ui\\00_message\\pawn\\talk\\stage\\feature2009\\persona07.gmd", 2): [
        ("覺者大人?", "覺者大人，"),
        ("人們！??", "人們！"),
    ],
    ("ui\\00_message\\pawn\\talk\\stage\\feature3021\\persona04.gmd", 2): [
        ("精靈龍的遺物?????？", "精靈龍的遺物……？"),
    ],
    ("ui\\00_message\\quest\\q10320501.gmd", 76): [("原來如此。??？", "原來如此。……")],
    ("ui\\00_message\\quest\\q10320601.gmd", 267): [
        ("沒錯?？", "沒錯……"),
        ("<NPC 3270>?？", "<NPC 3270>……"),
    ],
    ("ui\\00_message\\quest\\q60000015.gmd", 9): [
        ("秘訣嗎？??？", "秘訣嗎？……"),
        ("穿搭搭配?？", "穿搭搭配，"),
        ("之類的吧?？", "之類的吧。"),
    ],
}


def fix_question_marks(gmd_path: str, read_index: int, text: str) -> str:
    """Fix corrupted half-width '?' for verified (gmd_path, read_index) targets only."""
    gl = gmd_path.lower()
    idx = int(read_index)
    if gl == "ui\\00_message\\ui\\common_message.gmd" and idx in COMMON_MESSAGE_EXACT:
        return COMMON_MESSAGE_EXACT[idx]
    if (gl, idx) in DOT_EXACT_KEYS:
        return text.replace("?", "·")
    if (gl, idx) in EXACT_PAIR_FIXES:
        out = text
        for old, new in EXACT_PAIR_FIXES[(gl, idx)]:
            out = out.replace(old, new)
        return out
    return text


def write_pretty_json(path: Path, data: list) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_compact_json_lines(path: Path, records: List[dict]) -> None:
    lines = ["["]
    total = len(records)
    for i, rec in enumerate(records):
        comma = "," if i + 1 < total else ""
        lines.append("  " + json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + comma)
    lines.append("]")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    # 1. Update matching entries in existing Batches A-H in-place (zh_text only)
    known_identities = set()
    batch_updates: Dict[str, int] = {}
    batch_h_records: List[dict] = []

    for batch, filename in BATCH_FILES.items():
        path = DATA_DIR / filename
        records = load_json(path)
        changed = 0
        for rec in records:
            gmd_path = rec.get("gmd_path", "")
            # Gather all read_index values (D/F/G/H store per ref; A/B/C/E store on record)
            refs = list(expand_record(batch, rec))
            for row in refs:
                known_identities.add(identity(row))
            read_indices = {int(row["read_index"]) for row in refs}
            if len(read_indices) == 1:
                ridx = next(iter(read_indices))
                old = rec.get("zh_text", "")
                new = fix_question_marks(gmd_path, ridx, old)
                if new != old:
                    rec["zh_text"] = new
                    changed += 1
        batch_updates[batch] = changed
        if batch == "h":
            batch_h_records = records
        elif changed:
            write_pretty_json(path, records)

    # 2. Scan cache/gmd.csv rows not yet covered by A-H and append fixes to Batch H
    groups: Dict[Tuple[str, str, str, str], List[dict]] = {}
    seen_new = set()
    new_ref_count = 0
    for row in read_rows():
        ident = identity(row)
        if ident in known_identities or ident in seen_new:
            continue
        seen_new.add(ident)
        old = row["msg_en"]
        new = fix_question_marks(row["gmd_path"], row["read_index"], old)
        if new == old:
            continue
        new_ref_count += 1
        key = (row["gmd_path"], row["msg_jp"], row["msg_en"], new)
        groups.setdefault(key, []).append(
            {k: row[k] for k in ("arc_path", "arc_name", "index", "key", "read_index")}
        )

    max_h = max((int(rec["id"].split("-")[1]) for rec in batch_h_records), default=0)
    added_groups = 0
    for (gmd, jp, source, target), refs in sorted(groups.items()):
        max_h += 1
        added_groups += 1
        batch_h_records.append(
            {
                "id": f"H-{max_h:05d}",
                "gmd_path": gmd,
                "jp_text": jp,
                "source_text": source,
                "zh_text": target,
                "refs": refs,
            }
        )

    if batch_updates.get("h", 0) or added_groups:
        write_compact_json_lines(BATCH_H_PATH, batch_h_records)

    print(f"Existing batch in-place updates (A-H): {batch_updates}")
    print(f"Batch H appended groups/refs: {added_groups} groups / {new_ref_count} refs (total H={len(batch_h_records)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
