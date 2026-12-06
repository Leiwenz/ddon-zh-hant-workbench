#!/usr/bin/env python3
"""Extract missing/untranslated entries and build font charset + glossary for DDON.

Outputs into <repo_root>/tools/supplement_data/:
  - font_charset.json
  - glossary.md
  - batch_a_custom_new.json
  - batch_b_pwtlk_restore.json
  - batch_c_name_errors.json
  - batch_d_residual_ui_items.json
"""

from __future__ import annotations

import csv
import json
import os
import re
import struct
import subprocess
import tempfile
import zipfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
FONT_ZIP = ROOT / "zh-hant-font.zip"
CACHE_CSV = ROOT / "tools" / "cache" / "gmd.csv"
CLI_EXE = ROOT / "nativePC" / "Server" / "Arrowgene.Ddon.Cli.exe"
ROM_ROOT = ROOT / "nativePC"
APPDATA_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "DdonRevival"
CUSTOM_TEXTS_JSON = APPDATA_DIR / "custom-texts.json"
OUT_DIR = ROOT / "tools" / "supplement_data"

EXCLUDED_GMDS = {
    r"ui\00_message\ng_word\ng_word_chat.gmd",
    r"ui\00_message\ng_word\ng_word_charcter.gmd",
    r"ui\00_message\ui\simple_text.gmd",
    r"ui\00_message\ui\uGUI_Credits.gmd",
    r"ui\00_message\ui\key_name_win.gmd",
}

def is_same_letter_ng(gmd_path: str) -> bool:
    return "ng_word\\" in gmd_path.lower()


def extract_font_charset() -> Dict:
    with zipfile.ZipFile(FONT_ZIP, "r") as zf:
        gfd = zf.read("files/gui_cmn/ddo_font_jpn_win.2D462600")
    cnt = struct.unpack_from("<I", gfd, 28)[0]
    start = len(gfd) - cnt * 16
    codepoints = sorted({struct.unpack_from("<I", gfd, start + i * 16)[0] for i in range(cnt)})
    chars_non_ascii = "".join(chr(cp) for cp in codepoints if cp >= 0x80 and 0 <= cp <= 0x10FFFF)
    return {
        "glyph_count": cnt,
        "unique_codepoints": len(codepoints),
        "codepoints": codepoints,
        "non_ascii_chars": chars_non_ascii,
    }


def read_gmd_entries(gmd_file: Path) -> Tuple[Dict[str, Tuple[int, str]], List[str]]:
    b = gmd_file.read_bytes()
    if len(b) < 40 or b[:4] != b"GMD\x00":
        return {}, []
    ver, lang, u1, u2, key_cnt, msg_cnt, key_sz, msg_sz, name_sz = struct.unpack_from("<9I", b, 4)
    msg_start = len(b) - msg_sz
    key_str_start = msg_start - key_sz
    msgs = [s.decode("utf-8", errors="replace") for s in b[msg_start:].split(b"\x00")[:-1]]
    info_start = 40 + name_sz + 1
    key_map: Dict[str, Tuple[int, str]] = {}
    if key_cnt > 0 and info_start + key_cnt * 20 + 1024 == key_str_start:
        for i in range(key_cnt):
            s_idx, _h1, _h2, k_off, _link = struct.unpack_from("<IiiII", b, info_start + i * 20)
            if s_idx < len(msgs):
                k_end = b.find(b"\x00", key_str_start + k_off, msg_start)
                k_str = b[key_str_start + k_off : k_end].decode("utf-8", errors="replace")
                key_map[k_str] = (s_idx, msgs[s_idx])
    return key_map, msgs


def load_cache_csv():
    rows = []
    by_key = {}
    by_idx = {}
    with CACHE_CSV.open("r", encoding="utf-8-sig", errors="replace", newline="") as f:
        r = csv.reader(f)
        next(r)
        for row in r:
            if len(row) < 8:
                continue
            idx, key, jp, tr, gmd, arc_p, arc_n, ridx = row[:8]
            rows.append((idx, key, jp, tr, gmd, arc_p, arc_n, ridx))
            arc_norm = ("rom" + arc_p).lower() if arc_p.startswith("\\") else arc_p.lower()
            gmd_norm = gmd.lower()
            if key:
                by_key[(arc_norm, gmd_norm, key)] = (idx, key, jp, tr, gmd, arc_p, arc_n, ridx)
            by_idx[(arc_norm, gmd_norm, "#" + ridx)] = (idx, key, jp, tr, gmd, arc_p, arc_n, ridx)
            by_idx[(arc_norm, gmd_norm, "#" + idx)] = (idx, key, jp, tr, gmd, arc_p, arc_n, ridx)
    return rows, by_key, by_idx


def has_kana(s: str) -> bool:
    return any("\u3040" <= c <= "\u30ff" for c in s)


def has_cjk(s: str) -> bool:
    return any("\u4e00" <= c <= "\u9fff" for c in s)


def is_pure_english_meaningful(s: str) -> bool:
    if not s or has_cjk(s) or has_kana(s):
        return False
    clean = re.sub(r"<[^>]+>|\[[^\]]+\]|%[0-9.]*[sdifuxYmd]|\\n|\\r", " ", s).strip()
    if len(clean) < 3 or not any("A" <= c <= "z" for c in clean):
        return False
    # Exclude short UI codes/abbreviations/commands like OK, LV., 30fps, /d additem, EX3.5-SP1
    if clean.startswith("/d "):
        return False
    if re.fullmatch(r"[A-Z0-9_./:%+\-\s]{1,7}", clean):
        return False
    if re.fullmatch(r"(?:EX\d+(?:\.\d+)?-SP\d+|\d+fps|LV\.?|OK|HP|SP|JP|BO|HO|XP|PS4|PS3)", clean, re.I):
        return False
    return True


def write_glossary(font_set: set) -> None:
    sample_check = {c: (ord(c) in font_set) for c in "黒黑霊靈徳德状態狀態撃擊鏽裏裡門階寶珠覺隨從紋章遺幻化"}
    lines = [
        "# DDON 繁體中文補全術語與字庫風格指南",
        "",
        "## 1. 核心專詞與固定譯名（與原漢化一致）",
        "- **11 職業**：`戰士`(Fighter)、`追蹤者`(Seeker)、`獵人`(Hunter)、`牧師`(Priest)、`盾之賢者`(Shield Sage)、`巫師`(Sorcerer)、`鬥士`(Warrior)、`元素弓手`(Element Archer)、`煉金術士`(Alchemist)、`霊槍手`(Spirit Lancer)、`魔法劍士`(High Scepter)",
        "- **系統專詞**：`覺者`(Arisen)、`隨從`(Pawn)、`紋章`(Crest)、`遺物`(Relic)、`血珠`(Blood Orb)、`高階寶珠`(High Orb)、`黃金石`(Golden Gemstones)、`利姆`(Rim)、`紅職/藍職/綠職`",
        "- **重要地點與副本**：`白龍神殿雷澤`(White Dragon Temple)、`雷斯塔尼亞`(Lestania)、`黒咒迷宮`(Bitterblack Maze)、`區域大師`(Area Master)、`世界任務`(World Quest)、`極限任務`(Extreme Mission)、`氏族`(Clan)",
        "- **Season 3.1 新增機制**：`外觀幻化`(Transmog)、`戰技強化`(War Skill Augmentation)、`硬核模式`(Hardcore Mode)、`聖誕`(Christmas/Xmas)、`雪人`(Snowman)、`九頭蛇`(Hydra)",
        "- **裝飾/染色/武器後綴**：`【染】`((Dyed))、`（冰霜）`((Frost))、`（常青）`((Evergreen))",
        "",
        "## 2. 格式與字庫硬性要求",
        "- **100% 保留標籤與佔位符**：`<COL ...>`、`</COL>`、`<VAL ...>`、`<UNIT ...>`、`<AREA ...>`、`%s`、`%d`、`\\n` 等禁止改動或刪除。",
        "- **字庫異體字校驗結果**（`ddo_font_jpn_win.gfd` 共 7,271 字形）：",
    ]
    for ch, ok in sample_check.items():
        lines.append(f"  - `{ch}` (U+{ord(ch):04X}): {'OK' if ok else 'MISSING!'}")
    lines.append("")
    (OUT_DIR / "glossary.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    font_info = extract_font_charset()
    font_set = set(font_info["codepoints"])
    (OUT_DIR / "font_charset.json").write_text(
        json.dumps(font_info, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    write_glossary(font_set)
    print(f"[ok] font_charset: {font_info['glyph_count']} glyphs ({font_info['unique_codepoints']} unique)")

    csv_rows, by_key, by_idx = load_cache_csv()
    ct = json.loads(CUSTOM_TEXTS_JSON.read_text(encoding="utf-8"))
    ct_entries = ct["Entries"]

    # Extract all arcs referenced in custom-texts.json to inspect exact live texts & indices
    by_arc_gmd: Dict[str, Dict[str, List[str]]] = {}
    for e in ct_entries:
        arc, gmd, ref = e.split("|", 2)
        by_arc_gmd.setdefault(arc, {}).setdefault(gmd, []).append(ref)

    batch_a = []
    batch_b = []
    with tempfile.TemporaryDirectory(prefix="ddon_ext_ct_") as td:
        tdp = Path(td)
        for arc, gmds in sorted(by_arc_gmd.items()):
            arc_file = ROM_ROOT / arc
            out = tdp / arc.replace("\\", "_")
            out.mkdir(parents=True, exist_ok=True)
            subprocess.run(
                [str(CLI_EXE), "client", str(arc_file), f"extract={out}"],
                cwd=str(CLI_EXE.parent),
                capture_output=True,
                timeout=60,
                check=True,
            )
            ext_root = out / arc_file.name
            arc_rel = "\\" + arc[4:] if arc.lower().startswith("rom\\") else "\\" + arc
            arc_name = arc_file.name

            for gmd, refs in sorted(gmds.items()):
                if is_same_letter_ng(gmd) or gmd.lower() == r"ui\00_message\ui\simple_text.gmd":
                    continue
                gp = ext_root / gmd
                kmap, msgs = read_gmd_entries(gp)
                an, gn = arc.lower(), gmd.lower()

                for ref in refs:
                    is_idx_ref = ref.startswith("#")
                    if is_idx_ref:
                        ridx = int(ref[1:])
                        val = msgs[ridx] if ridx < len(msgs) else ""
                        idx_val = 0
                        key_val = ""
                        hit = by_idx.get((an, gn, ref))
                    else:
                        if ref not in kmap:
                            continue
                        ridx, val = kmap[ref]
                        idx_val = ridx
                        key_val = ref
                        hit = by_key.get((an, gn, ref))

                    if not val.strip():
                        continue
                    # Skip pure technical symbols/numbers (like ":", "<", "—", "Channel"?)
                    if len(val.strip()) <= 2 and not has_kana(val) and not has_cjk(val) and not any("A" <= c <= "z" for c in val):
                        continue

                    jp_text = hit[2] if hit else ""
                    existing_zh = ""
                    if hit and has_cjk(hit[3]) and not has_kana(hit[3]):
                        existing_zh = hit[3]

                    rec = {
                        "arc_path": arc_rel,
                        "arc_name": arc_name,
                        "gmd_path": gmd,
                        "index": idx_val,
                        "key": key_val,
                        "read_index": ridx,
                        "source_text": val,
                        "jp_text": jp_text,
                        "existing_zh": existing_zh,
                        "zh_text": existing_zh,
                    }
                    if "pwtlk" in gn:
                        batch_b.append(rec)
                    else:
                        batch_a.append(rec)

    for i, rec in enumerate(batch_a):
        rec["id"] = f"A-{i+1:04d}"
    for i, rec in enumerate(batch_b):
        rec["id"] = f"B-{i+1:04d}"

    (OUT_DIR / "batch_a_custom_new.json").write_text(
        json.dumps(batch_a, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (OUT_DIR / "batch_b_pwtlk_restore.json").write_text(
        json.dumps(batch_b, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    b_missing = sum(1 for x in batch_b if not x["zh_text"])
    a_missing = sum(1 for x in batch_a if not x["zh_text"])
    print(f"[ok] batch_a: {len(batch_a)} entries (needs translation: {a_missing}, has existing_zh: {len(batch_a)-a_missing})")
    print(f"[ok] batch_b: {len(batch_b)} entries (needs translation: {b_missing}, has existing_zh: {len(batch_b)-b_missing})")

    # Batch C: Excel #NAME? / formula errors in cache gmd.csv, grouped by (gmd, index, key, read_index, jp)
    c_groups = {}
    for idx, key, jp, tr, gmd, arc_p, arc_n, ridx in csv_rows:
        if tr.strip() in ("#NAME?", "#VALUE!", "#REF!", "#ERROR!", "#N/A"):
            gk = (gmd, int(idx), key, int(ridx), jp, tr)
            c_groups.setdefault(gk, []).append({"arc_path": arc_p, "arc_name": arc_n})
    batch_c = []
    for i, ((gmd, idx_i, key, ridx_i, jp, tr), refs) in enumerate(sorted(c_groups.items()), 1):
        batch_c.append(
            {
                "id": f"C-{i:04d}",
                "gmd_path": gmd,
                "index": idx_i,
                "key": key,
                "read_index": ridx_i,
                "jp_text": jp,
                "broken_text": tr,
                "zh_text": "",
                "arcs": refs,
            }
        )
    (OUT_DIR / "batch_c_name_errors.json").write_text(
        json.dumps(batch_c, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"[ok] batch_c: {len(batch_c)} unique #NAME? lines (expanding to {sum(len(x['arcs']) for x in batch_c)} rows)")

    # Track already covered (arc_path_lower, gmd_lower, read_index, key) in batches A/B/C
    covered = set()
    for rec in batch_a + batch_b:
        covered.add((rec["arc_path"].lower(), rec["gmd_path"].lower(), int(rec["read_index"]), rec["key"]))
    for rec in batch_c:
        for a in rec["arcs"]:
            covered.add((a["arc_path"].lower(), rec["gmd_path"].lower(), int(rec["read_index"]), rec["key"]))

    # Batch D: Residual untranslated (kana or pure English) in cache gmd.csv
    d_groups = {}
    for idx, key, jp, tr, gmd, arc_p, arc_n, ridx in csv_rows:
        if gmd in EXCLUDED_GMDS or is_same_letter_ng(gmd):
            continue
        if (arc_p.lower(), gmd.lower(), int(ridx), key) in covered:
            continue
        if not tr.strip() or tr.strip() in ("#NAME?", "#VALUE!", "#REF!", "#ERROR!", "#N/A"):
            continue
        reason = ""
        if has_kana(tr):
            reason = "kana"
        elif is_pure_english_meaningful(tr):
            reason = "english"
        else:
            continue
        # Group identical (gmd_path, jp, tr) to keep translation compact while expanding all refs
        gk = (gmd, jp, tr, reason)
        d_groups.setdefault(gk, []).append(
            {
                "arc_path": arc_p,
                "arc_name": arc_n,
                "index": int(idx),
                "key": key,
                "read_index": int(ridx),
            }
        )

    batch_d = []
    for i, ((gmd, jp, tr, reason), refs) in enumerate(
        sorted(d_groups.items(), key=lambda kv: (kv[0][0] != r"ui\00_message\common\item_name.gmd", kv[0][0], -len(kv[1]), kv[0][2])),
        1,
    ):
        batch_d.append(
            {
                "id": f"D-{i:04d}",
                "gmd_path": gmd,
                "reason": reason,
                "jp_text": jp,
                "source_text": tr,
                "zh_text": "",
                "refs": refs,
            }
        )
    (OUT_DIR / "batch_d_residual_ui_items.json").write_text(
        json.dumps(batch_d, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"[ok] batch_d: {len(batch_d)} unique residual entries (expanding to {sum(len(x['refs']) for x in batch_d)} rows)")


if __name__ == "__main__":
    main()
