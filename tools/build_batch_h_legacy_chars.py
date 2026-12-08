#!/usr/bin/env python3
"""Fix 3 community-reported mistranslations and safely restore legacy font homophones (Batch H)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Tuple

from build_supplement_mod import BATCH_FILES, expand_record, identity, load_json
from job2_translation import read_rows


TOOLS_DIR = Path(__file__).resolve().parent
DATA_DIR = TOOLS_DIR / "supplement_data"
BATCH_D_PATH = DATA_DIR / BATCH_FILES["d"]
BATCH_H_PATH = DATA_DIR / BATCH_FILES["h"]

BA_PUNCT_RE = re.compile(r'巴(?=[，,。！？!?―…\.」』）】\)"” \t]|</COL>|\r?\n(?![\u3400-\u9fff])|$)')
BA_EXCLUDE_PREV2 = (
    "尾巴", "嘴巴", "泥巴", "啞巴", "鍋巴", "鹽巴",
    "乾巴", "皺巴", "淋巴", "巴巴", "歐巴", "茨巴", "塞巴",
)
MA_QUESTION_RE = re.compile(r"(?<![幹干])嘛(?=[？?]|！？|\?!|</COL>[？?])")
A_END_RE = re.compile(r'阿+(?=[，,。！？!?―…\.」』）】\)"” \t]|</COL>|\r?\n(?![\u3400-\u9fff])|$)')
A_LAUGH_RE = re.compile(r"阿(?=哈(?:[哈阿啊]|[，,。！？!?\r\n―…\s]|$))")
A_YA_RE = re.compile(r"阿(\r?\n?)呀")
HALF_FULL_ANGLE_RE = re.compile(r"<([^<>]+?)＞")
FULL_HALF_ANGLE_RE = re.compile(r"＜([^＜＞<>]+?)>")

MANUAL_D_FIXES = [
    {
        "gmd_path": r"ui\00_message\npc\base\n0001.gmd",
        "reason": "manual_n0001_dragon_carry_soul",
        "jp_text": "覚者よ、風となり大地を駆けよ――我が魂を運べ",
        "source_text": "覺者阿，化作風，馳騁大地巴――攜帶我\n的靈魂",
        "zh_text": "覺者啊，化作風，馳騁大地吧――承載我\n的靈魂",
        "refs": [
            {
                "arc_path": r"\npc\n0001.arc",
                "arc_name": "n0001.arc",
                "index": 0,
                "key": "",
                "read_index": 17,
            }
        ],
    },
    {
        "gmd_path": r"ui\00_message\npc\base\n0501.gmd",
        "reason": "manual_n0501_joseph_old_man_turmoil",
        "jp_text": "ジョゼフのジジイは世の中がざわついている時の方が\r\nいきいきして見えねえか？",
        "source_text": "約瑟夫的爺爺，祢不覺得他在世界沸騰的時\n候看起來更有活力嘛？",
        "zh_text": "約瑟夫那老頭，你不覺得他在世道動盪的時\n候看起來更有活力嗎？",
        "refs": [
            {
                "arc_path": r"\npc\n0501.arc",
                "arc_name": "n0501.arc",
                "index": 0,
                "key": "",
                "read_index": 15,
            }
        ],
    },
    {
        "gmd_path": r"ui\00_message\npc\base\n4912.gmd",
        "reason": "manual_n4912_joseph_old_man",
        "jp_text": "――はぁ？\u3000誰が好きでこんなことするか\r\nジョゼフのジジイとの\r\nちょっとした賭けに負けちまって\r\nこの役割を押しつけられたのよ",
        "source_text": "阿？誰會喜歡做這種事阿？我和約瑟夫的老\n頭打了個小賭，結果輸了，就被強迫扮演這\n個角色了。",
        "zh_text": "啊？誰會喜歡做這種事啊？我和約瑟夫那老\n頭打了個小賭，結果輸了，就被強迫扮演這\n個角色了。",
        "refs": [
            {
                "arc_path": r"\npc\n4912.arc",
                "arc_name": "n4912.arc",
                "index": 0,
                "key": "",
                "read_index": 4,
            }
        ],
    },
]


def restore_legacy_chars(text: str) -> str:
    """Safely restore legacy JIS-substituted characters (祢/巴/阿/嘛) to proper Chinese."""
    out = text.replace("祢", "你")
    out = MA_QUESTION_RE.sub("嗎", out)

    def _replace_ba(match: re.Match[str]) -> str:
        idx = match.start()
        src = match.string
        prefix = src[:idx]
        for exc in BA_EXCLUDE_PREV2:
            if prefix.endswith(exc[:-1]):
                # Keep "·塞巴" (proper noun Saber); allow "要塞吧" etc.
                if exc == "塞巴" and not prefix.endswith("·塞"):
                    continue
                return "巴"
        # Keep anatomical chin "的下巴" while restoring "一下吧/收下吧/殿下吧/閣下吧"
        if prefix.endswith("的下"):
            return "巴"
        # Keep untranslated Orcish phrase "，雷巴，" while restoring "冰或雷吧！"
        if prefix.endswith("，雷") and idx + 1 < len(src) and src[idx + 1] == "，":
            return "巴"
        return "吧"

    out = BA_PUNCT_RE.sub(_replace_ba, out)
    out = A_END_RE.sub(lambda m: "啊" * len(m.group(0)), out)
    out = A_YA_RE.sub(r"啊\1呀", out)
    out = A_LAUGH_RE.sub("啊", out)
    out = HALF_FULL_ANGLE_RE.sub(r"＜\1＞", out)
    out = FULL_HALF_ANGLE_RE.sub(r"＜\1＞", out)
    out = out.replace("<KC TOUCH>>", "<KC TOUCH>")
    return out


def _record_identities(batch: str, record: dict) -> List[Tuple[str, str, int, str, int]]:
    return [identity(row) for row in expand_record(batch, record)]


def apply_manual_batch_d_fixes(d_records: List[dict]) -> int:
    by_ident: Dict[Tuple[str, str, int, str, int], dict] = {}
    for rec in d_records:
        for ident in _record_identities("d", rec):
            by_ident[ident] = rec

    max_num = max(int(rec["id"].split("-")[1]) for rec in d_records)
    updated_or_added = 0
    for item in MANUAL_D_FIXES:
        ref = item["refs"][0]
        ident = (
            ref["arc_path"].lower(),
            item["gmd_path"].lower(),
            int(ref["index"]),
            ref["key"],
            int(ref["read_index"]),
        )
        if ident in by_ident:
            target_rec = by_ident[ident]
            if target_rec.get("zh_text") != item["zh_text"]:
                target_rec["zh_text"] = item["zh_text"]
                target_rec["reason"] = item["reason"]
                updated_or_added += 1
        else:
            max_num += 1
            d_records.append(
                {
                    "id": f"D-{max_num:04d}",
                    "gmd_path": item["gmd_path"],
                    "reason": item["reason"],
                    "jp_text": item["jp_text"],
                    "source_text": item["source_text"],
                    "zh_text": item["zh_text"],
                    "refs": item["refs"],
                }
            )
            updated_or_added += 1
    return updated_or_added


def count_char_diffs(before: str, after: str) -> Dict[str, int]:
    return {
        "祢->你": max(0, before.count("祢") - after.count("祢")),
        "巴->吧": max(0, before.count("巴") - after.count("巴")),
        "阿->啊": max(0, before.count("阿") - after.count("阿")),
        "嘛->嗎": max(0, before.count("嘛") - after.count("嘛")),
    }


def write_pretty_json(path: Path, data: list) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_compact_json_lines(path: Path, records: List[dict]) -> None:
    lines = ["["]
    total = len(records)
    for idx, rec in enumerate(records):
        comma = "," if idx + 1 < total else ""
        lines.append("  " + json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + comma)
    lines.append("]")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    # 1. Update Batch D with the 3 manual fixes first
    d_records = load_json(BATCH_D_PATH)
    manual_changes = apply_manual_batch_d_fixes(d_records)
    if manual_changes:
        write_pretty_json(BATCH_D_PATH, d_records)

    # 2. Apply restore_legacy_chars in-place across Batches A-G (zh_text only!)
    ag_batches = ("a", "b", "c", "d", "e", "f", "g")
    ag_updated_counts: Dict[str, int] = {}
    ag_identities = set()
    char_totals = {"祢->你": 0, "巴->吧": 0, "阿->啊": 0, "嘛->嗎": 0}

    for batch in ag_batches:
        path = DATA_DIR / BATCH_FILES[batch]
        records = load_json(path)
        changed = 0
        for rec in records:
            for ident in _record_identities(batch, rec):
                ag_identities.add(ident)
            old = rec.get("zh_text", "")
            new = restore_legacy_chars(old)
            if new != old:
                rec["zh_text"] = new
                changed += 1
                for k, v in count_char_diffs(old, new).items():
                    char_totals[k] += v
        ag_updated_counts[batch] = changed
        if changed:
            write_pretty_json(path, records)

    # 3. Build Batch H for all remaining cache rows outside Batches A-G
    groups: Dict[Tuple[str, str, str, str], List[dict]] = {}
    seen_h = set()
    h_ref_count = 0
    for row in read_rows():
        ident = identity(row)
        if ident in ag_identities or ident in seen_h:
            continue
        seen_h.add(ident)
        old = row["msg_en"]
        new = restore_legacy_chars(old)
        if new == old:
            continue
        h_ref_count += 1
        for k, v in count_char_diffs(old, new).items():
            char_totals[k] += v
        group_key = (row["gmd_path"], row["msg_jp"], row["msg_en"], new)
        groups.setdefault(group_key, []).append(
            {key: row[key] for key in ("arc_path", "arc_name", "index", "key", "read_index")}
        )

    h_records = [
        {
            "id": f"H-{num:05d}",
            "gmd_path": gmd,
            "jp_text": jp,
            "source_text": source,
            "zh_text": target,
            "refs": refs,
        }
        for num, ((gmd, jp, source, target), refs) in enumerate(sorted(groups.items()), 1)
    ]
    write_compact_json_lines(BATCH_H_PATH, h_records)

    print(f"Manual Batch D fixes applied: {manual_changes}")
    print(f"Batches A-G in-place zh_text updates: {ag_updated_counts}")
    print(f"Batch H created: {len(h_records)} groups / {h_ref_count} refs ({BATCH_H_PATH.stat().st_size:,} bytes)")
    print(f"Total restored character instances (A-H): {char_totals}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
