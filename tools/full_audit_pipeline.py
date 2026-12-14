#!/usr/bin/env python3
"""DDON Traditional Chinese full-corpus audit pipeline (prepare -> scan-static -> run-dsh)."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import zipfile

TOOLS_DIR = Path(__file__).resolve().parent
ROOT_DIR = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from build_supplement_mod import BATCH_FILES, TOKEN_RE, expand_record  # noqa: E402
from verify_server_localization import BAD_TERMS  # noqa: E402


DATA_DIR = TOOLS_DIR / "supplement_data"
DEFAULT_UPSTREAM = ROOT_DIR.parent / "DDON-translation"
DEFAULT_PACK = ROOT_DIR / "dist" / "DDON_Traditional_Chinese_Revival_launcher_mod.zip"
AUDIT_DIR = ROOT_DIR / ".audit_cache"

P1_MODULES = {
    "skill", "ui", "achievement", "enemy", "named",
    "simple_com", "tutorial_guide", "orb_devote", "cycle_quest", "master",
}
P2_MODULES = {"common"}
P3_MODULES = {
    "quest_info", "quest", "npc", "event", "pawn",
    "examine_message", "pw", "mandragora", "ng_word", "other",
}

LATIN_ALLOW_KEYS = {
    "hud_quest_qo", "hud_quest_qg_time", "hud_quest_qg_point", "hud_quest_qg_sec",
    "hud_enemy_engage", "hud_gauge_xp_next", "hud_quest_qg_chain",
    "shop_title_cycle_contents", "NFB_MSG_TITLE_E", "areamaster_msg_questhint_e",
    "album_msg_title_e", "EFC_SEALED_TITLE", "HISTORY_MSG_TITLE_EVENT_VIEWER_01",
    "HISTRY_MSG_TITLE_01", "OPTION_MSG_TITLE_M_TITLE00", "OPTION_MSG_TITLE_M_TITLE02",
    "TUTORIAL_MSG_TITLE_01", "DELIVER_MSG_CAPTION_EN", "QUEST_MSG_TITLE01",
    "QUEST_MSG_BOARD_TITLE01", "QUEST_MSG_CLAN_QUEST_TITLE_EN",
    "QUEST_MSG_HARD_QUEST_TITLE_EN", "QUEST_MSG_MOB_HUNT_TITLE_EN",
}

KANA_RE = re.compile(r"[\u3041-\u3096\u309d-\u309f\u30a1-\u30fa\u30fd-\u30ff]")
KATA_DASH_RE = re.compile(r"[\u30a1-\u30fa][―—－\-ｰ]")
HAN_OR_LETTER_RE = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbfA-Za-z\u3041-\u309f\u30a1-\u30ff]")
EN_PHRASE_RE = re.compile(r"[A-Za-z][A-Za-z0-9'\",.:;!?/\-\s]{10,}")
ARTIFACT_RE = re.compile(r"\?\?|\ufffd|#(NAME|VALUE|REF|ERROR|N/A)\?|“《|》”|霊槍手|攻\s*機")

CORE_GLOSSARY_COMPACT = """核心固定譯名（僅供判定明顯衝突/誤譯）：
- 11職業：戰士、追蹤者、獵人、牧師、盾之賢者、巫師、鬥士、元素弓手、煉金術士、靈槍手（注：原字形「霊槍手」已統一修正為「靈槍手」）、魔法劍士
- 系統專詞：覺者(Arisen)、隨從(Pawn)、支援隨從、紋章(Crest)、遺物(Relic)、血珠(Blood Orb)、R / R點(リム)、異界(リム語境)、異界石(リムストーン)、異界原石、異界結晶、異界石碑、異界転移(リム転移)、基石(竜の礎)、迷失(ロスト)、覺者的房間(覚者の自室)、區域大師(Area Master)、氏族(Clan)、世界任務、極限任務、大型任務、耐力(Stamina)、體力(HP)
- 怪物/專名：巨型機兵(ギガン・マキナ)、雷電機兵(ボルト・マキナ)、寒霜機兵(フロスト・マキナ)、三位一體(トリニティ)、白龍神殿雷澤、雷斯塔尼亞、魔赤島、黑咒迷宮、阿卡謝蘭、倫滕(Renton)、貝爾克(Berg)
- 属性/對敵：炎/冰/雷/光/闇之力、斬擊/打擊/射擊/無/火炎/冰/雷/聖/暗屬性傷害UP、對敵特效【亞人/骸骨/鬼人/巨人/詛咒/野獸/侵蝕/人類/戰甲/造魔/軟體/腐死/魔族/有翼/龍族/靈體/煉金】"""


def ensure_utf8_stdio():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def normalize_module(gmd_path: str) -> str:
    parts = gmd_path.replace("\\", "/").split("/")
    if len(parts) >= 3 and parts[0] == "ui" and parts[1] == "00_message":
        mod = parts[2].lower()
    elif parts and parts[0]:
        mod = parts[0].lower()
    else:
        mod = "other"
    if mod in P1_MODULES or mod in P2_MODULES or mod in P3_MODULES:
        return mod
    return "other"


def stage_for_module(mod: str) -> str:
    if mod in P1_MODULES:
        return "P1"
    if mod in P2_MODULES:
        return "P2"
    return "P3"


def load_reverted_758() -> set[tuple[str, str, str]]:
    """Return {(GmdPath, ArcName, ReadIndex)} reverted in commit dca32ad."""
    try:
        before_raw = subprocess.check_output(
            ["git", "show", "dca32ad^:tools/supplement_data/gmd_supplement.csv"],
            cwd=ROOT_DIR,
            stderr=subprocess.DEVNULL,
        ).decode("utf-8-sig")
        after_raw = subprocess.check_output(
            ["git", "show", "dca32ad:tools/supplement_data/gmd_supplement.csv"],
            cwd=ROOT_DIR,
            stderr=subprocess.DEVNULL,
        ).decode("utf-8-sig")
    except Exception:
        return set()

    def parse_map(text: str) -> dict[tuple[str, str, str], str]:
        out = {}
        for r in csv.DictReader(io.StringIO(text, newline=""), strict=True):
            out[(r["GmdPath"], r["ArcName"], str(r["ReadIndex"]))] = r["MsgEn"].replace("\r\n", "\n")
        return out

    b = parse_map(before_raw)
    a = parse_map(after_raw)
    return {k for k in b.keys() | a.keys() if b.get(k) != a.get(k)}


def load_batch_ownership() -> dict[tuple[str, str, str], str]:
    """Return {(arc_path.lower(), gmd_path.lower(), str(read_index)): batch_id}."""
    owners: dict[tuple[str, str, str], str] = {}
    for batch, filename in BATCH_FILES.items():
        path = DATA_DIR / filename
        if not path.exists():
            continue
        records = json.loads(path.read_text(encoding="utf-8-sig"))
        for record in records:
            rec_id = str(record.get("id", ""))
            for row in expand_record(batch, record):
                slot = (
                    row["arc_path"].lower(),
                    row["gmd_path"].lower(),
                    str(row["read_index"]),
                )
                owners[slot] = rec_id
    return owners


def load_english_map(upstream_dir: Path) -> dict[tuple[str, str, str], str]:
    en_csv = upstream_dir / "English" / "gmd.csv"
    en_map: dict[tuple[str, str, str], str] = {}
    if not en_csv.exists():
        return en_map
    with en_csv.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        next(reader, None)
        for row in reader:
            if len(row) < 8:
                continue
            slot = (row[5].lower(), row[4].lower(), str(row[7]))
            if slot not in en_map and row[3]:
                en_map[slot] = row[3]
    return en_map


def build_effective_records(upstream_dir: Path, pack_zip: Path) -> tuple[list[dict], dict]:
    tc_csv = upstream_dir / "Traditional Chinese" / "gmd.csv"
    if not tc_csv.exists():
        raise FileNotFoundError(f"Missing upstream TC CSV: {tc_csv}")
    if not pack_zip.exists():
        raise FileNotFoundError(f"Missing Revival pack zip: {pack_zip}")

    with zipfile.ZipFile(pack_zip) as archive:
        sup_text = archive.read("gmd_supplement.csv").decode("utf-8-sig")
    sup_by_slot: dict[tuple[str, str, str], dict] = {}
    for row in csv.DictReader(io.StringIO(sup_text, newline=""), strict=True):
        slot = (row["ArcPath"].lower(), row["GmdPath"].lower(), str(row["ReadIndex"]))
        sup_by_slot[slot] = row

    en_map = load_english_map(upstream_dir)
    owners = load_batch_ownership()
    reverted_758 = load_reverted_758()

    seen_slots: set[tuple[str, str, str]] = set()
    merged_rows: list[dict] = []

    with tc_csv.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        next(reader, None)
        for row in reader:
            if len(row) < 8:
                continue
            arc_path = row[5]
            gmd_path = row[4]
            read_idx = str(row[7])
            slot = (arc_path.lower(), gmd_path.lower(), read_idx)
            if slot in seen_slots:
                continue
            seen_slots.add(slot)
            sup = sup_by_slot.get(slot)
            key = (sup["Key"] if sup and sup["Key"] else row[1]) or ""
            jp = sup["MsgJp"] if sup else row[2]
            zh = sup["MsgEn"] if sup else row[3]
            arc_name = sup["ArcName"] if sup else row[6]
            merged_rows.append({
                "slot": slot,
                "key": key,
                "jp": jp,
                "en": en_map.get(slot, ""),
                "zh": zh,
                "gmd": gmd_path,
                "arc": arc_path,
                "arc_name": arc_name,
                "read_index": read_idx,
                "batch": owners.get(slot, ""),
                "revert758": (gmd_path, arc_name, read_idx) in reverted_758,
            })

    for slot, sup in sup_by_slot.items():
        if slot in seen_slots:
            continue
        seen_slots.add(slot)
        gmd_path = sup["GmdPath"]
        arc_name = sup["ArcName"]
        read_idx = str(sup["ReadIndex"])
        merged_rows.append({
            "slot": slot,
            "key": sup["Key"] or "",
            "jp": sup["MsgJp"],
            "en": en_map.get(slot, ""),
            "zh": sup["MsgEn"],
            "gmd": gmd_path,
            "arc": sup["ArcPath"],
            "arc_name": arc_name,
            "read_index": read_idx,
            "batch": owners.get(slot, ""),
            "revert758": (gmd_path, arc_name, read_idx) in reverted_758,
        })

    # Deduplicate identical logical texts across multiple ARCs while tracking all ARC copies.
    grouped: dict[tuple[str, str, str, str], dict] = {}
    skipped_empty = 0
    for item in merged_rows:
        jp = item["jp"]
        zh = item["zh"]
        if not (jp.strip() or zh.strip()):
            skipped_empty += 1
            continue
        if not (HAN_OR_LETTER_RE.search(jp) or HAN_OR_LETTER_RE.search(zh)):
            skipped_empty += 1
            continue

        logic_key = (item["gmd"].lower(), item["read_index"], jp, zh)
        existing = grouped.get(logic_key)
        if existing is None:
            mod = normalize_module(item["gmd"])
            grouped[logic_key] = {
                "stage": stage_for_module(mod),
                "module": mod,
                "gmd": item["gmd"],
                "read_index": int(item["read_index"]) if item["read_index"].isdigit() else item["read_index"],
                "key": item["key"],
                "jp": jp,
                "en": item["en"],
                "zh": zh,
                "batch": item["batch"],
                "revert758": item["revert758"],
                "arcs": [item["arc"]],
            }
        else:
            existing["arcs"].append(item["arc"])
            if not existing["key"] and item["key"]:
                existing["key"] = item["key"]
            if not existing["en"] and item["en"]:
                existing["en"] = item["en"]
            if not existing["batch"] and item["batch"]:
                existing["batch"] = item["batch"]
            existing["revert758"] = existing["revert758"] or item["revert758"]

    records = sorted(
        grouped.values(),
        key=lambda x: (
            x["stage"],
            x["module"],
            x["gmd"].lower(),
            int(x["read_index"]) if isinstance(x["read_index"], int) else 999999,
        ),
    )

    stats = {
        "total_unique_slots": len(merged_rows),
        "skipped_empty_or_symbols": skipped_empty,
        "audit_unique_records": len(records),
        "reverted_758_loaded": len(reverted_758),
    }
    return records, stats


def cmd_prepare(args):
    records, stats = build_effective_records(args.upstream, args.pack)
    chunks_root = AUDIT_DIR / "chunks"
    if chunks_root.exists():
        shutil.rmtree(chunks_root)
    chunks_root.mkdir(parents=True, exist_ok=True)

    by_mod: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for rec in records:
        by_mod[(rec["stage"], rec["module"])].append(rec)

    chunk_size = max(50, int(args.chunk_size))
    manifest_chunks = []
    module_summary = {}

    for (stage, mod), mod_records in sorted(by_mod.items()):
        mod_dir = chunks_root / stage / mod
        mod_dir.mkdir(parents=True, exist_ok=True)
        num_chunks = 0
        for start in range(0, len(mod_records), chunk_size):
            num_chunks += 1
            chunk_id = f"{mod}_{num_chunks:03d}"
            slice_rows = mod_records[start:start + chunk_size]
            payload = {
                "chunk_id": chunk_id,
                "stage": stage,
                "module": mod,
                "count": len(slice_rows),
                "rows": [
                    {
                        "i": idx,
                        "key": r["key"],
                        "gmd": r["gmd"],
                        "read_index": r["read_index"],
                        "jp": r["jp"],
                        "en": r["en"],
                        "zh": r["zh"],
                        "batch": r["batch"],
                        "revert758": r["revert758"],
                        "arc_count": len(r["arcs"]),
                        "arc0": r["arcs"][0],
                    }
                    for idx, r in enumerate(slice_rows)
                ],
            }
            rel_path = f"chunks/{stage}/{mod}/{chunk_id}.json"
            (AUDIT_DIR / rel_path).write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            manifest_chunks.append({
                "chunk_id": chunk_id,
                "stage": stage,
                "module": mod,
                "count": len(slice_rows),
                "path": rel_path,
            })
        module_summary[f"{stage}/{mod}"] = {
            "records": len(mod_records),
            "chunks": num_chunks,
        }

    manifest = {
        "stats": stats,
        "chunk_size": chunk_size,
        "total_chunks": len(manifest_chunks),
        "modules": module_summary,
        "chunks": manifest_chunks,
    }
    (AUDIT_DIR / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps({
        "status": "prepared",
        "stats": stats,
        "total_chunks": len(manifest_chunks),
        "modules": module_summary,
    }, ensure_ascii=False, indent=2))


def load_font_sets() -> tuple[set[int], set[int]]:
    base_font = set(json.loads((DATA_DIR / "font_charset.json").read_text(encoding="utf-8"))["codepoints"])
    alias_path = DATA_DIR / "fonts" / "simplified_alias_map.json"
    alias_codes: set[int] = set()
    if alias_path.exists():
        raw = json.loads(alias_path.read_text(encoding="utf-8"))
        entries = raw.get("aliases", raw) if isinstance(raw, dict) else raw
        if isinstance(entries, dict):
            for k in entries:
                if len(k) == 1:
                    alias_codes.add(ord(k))
                elif isinstance(k, str) and k.startswith("U+"):
                    alias_codes.add(int(k[2:], 16))
        elif isinstance(entries, list):
            for item in entries:
                if isinstance(item, dict) and "alias" in item and len(str(item["alias"])) == 1:
                    alias_codes.add(ord(str(item["alias"])))
    return base_font, alias_codes


def cmd_scan_static(args):
    manifest_path = AUDIT_DIR / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError("Run `prepare` before `scan-static`.")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    base_font, alias_codes = load_font_sets()

    findings: list[dict] = []
    counts_by_type: Counter = Counter()
    counts_by_module: dict[str, Counter] = defaultdict(Counter)

    for chunk_meta in manifest["chunks"]:
        chunk = json.loads((AUDIT_DIR / chunk_meta["path"]).read_text(encoding="utf-8"))
        mod = chunk["module"]
        stage = chunk["stage"]
        for row in chunk["rows"]:
            jp = row["jp"]
            zh = row["zh"]
            key = row["key"]
            gmd = row["gmd"]
            issues: list[tuple[str, str]] = []

            if not zh.strip() and jp.strip():
                issues.append(("empty_translation", "中文譯文為空"))
            else:
                non_ascii = {ord(ch) for ch in zh if ord(ch) >= 0x80 and ch not in "\r\n"}
                missing_all = non_ascii - base_font - alias_codes
                if missing_all and mod != "ng_word":
                    chars = "".join(chr(c) for c in sorted(missing_all)[:8])
                    issues.append(("font_missing_unmapped", f"超出7269字庫與1512別名: {chars}"))
                elif (non_ascii - base_font) and not row["batch"] and mod != "ng_word":
                    chars = "".join(chr(c) for c in sorted(non_ascii - base_font)[:8])
                    issues.append(("simplified_alias_only", f"含簡體字(僅在別名表): {chars}"))

                if mod != "ng_word":
                    kana = KANA_RE.findall(zh)
                    if kana:
                        issues.append(("kana_leftover", f"殘留假名: {''.join(kana[:8])}"))

                if mod != "ng_word" and jp:
                    jp_tokens = TOKEN_RE.findall(jp)
                    zh_tokens = TOKEN_RE.findall(zh)
                    if jp_tokens != zh_tokens:
                        issues.append(("tag_mismatch", f"標籤不一致: jp={jp_tokens!r} vs zh={zh_tokens!r}"))

                no_ws = re.sub(r"\s+", "", zh)
                if BAD_TERMS.search(no_ws):
                    issues.append(("bad_term", "命中已知錯譯黑名單"))
                if "転戦" in jp and "轉戰" in zh:
                    issues.append(("bad_term_tensan", "転戦誤譯為轉戰"))
                if ARTIFACT_RE.search(zh):
                    issues.append(("artifact", "疑似標點/格式/舊字形瑕疵"))
                if KATA_DASH_RE.search(jp) and ("――" in zh or "──" in zh):
                    issues.append(("dash_split_suspected", "疑似片假名長音斷詞"))

                zh_stripped_tokens = TOKEN_RE.sub("", zh)
                if (
                    mod != "ng_word"
                    and key not in LATIN_ALLOW_KEYS
                    and not re.search(r"[\u4e00-\u9fff]", zh_stripped_tokens)
                    and EN_PHRASE_RE.search(zh_stripped_tokens)
                ):
                    issues.append(("untranslated_en", "純英文未翻譯候選"))

            for kind, detail in issues:
                counts_by_type[kind] += 1
                counts_by_module[f"{stage}/{mod}"][kind] += 1
                findings.append({
                    "stage": stage,
                    "module": mod,
                    "chunk_id": chunk["chunk_id"],
                    "gmd": gmd,
                    "read_index": row["read_index"],
                    "key": key,
                    "batch": row["batch"],
                    "revert758": row["revert758"],
                    "kind": kind,
                    "detail": detail,
                    "jp": jp,
                    "en": row["en"],
                    "zh": zh,
                })

    (AUDIT_DIR / "static_findings.json").write_text(
        json.dumps(findings, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    lines = [
        "# DDON 全庫靜態體檢報告（Zero-Token）",
        "",
        f"- **審查基線**：唯一 slot `{manifest['stats']['total_unique_slots']}`，非空可審 `{manifest['stats']['audit_unique_records']}` 條（共 `{manifest['total_chunks']}` 片）",
        f"- **靜態命中總數**：`{len(findings)}`",
        "",
        "## 按問題類型統計",
        "",
        "| 類型 | 命中數 | 說明 |",
        "| --- | ---: | --- |",
    ]
    desc = {
        "empty_translation": "日文非空但中文為空",
        "font_missing_unmapped": "超出 7,269 字庫與 1,512 簡體別名（遊戲內會顯示方塊）",
        "simplified_alias_only": "僅存在於 1,512 簡體別名表（未在補丁中轉繁）",
        "kana_leftover": "譯文殘留日文平/片假名",
        "tag_mismatch": "控制標籤或佔位符與日文不一致",
        "bad_term": "命中已知機翻黑名單詞彙",
        "bad_term_tensan": "転戦誤譯為轉戰",
        "artifact": "?? /  / #NAME? / 雙引號粘連 / 舊字形",
        "dash_split_suspected": "疑似片假名破折號斷詞",
        "untranslated_en": "純英文未翻長短語（排除白名單）",
    }
    for kind, cnt in counts_by_type.most_common():
        lines.append(f"| `{kind}` | {cnt} | {desc.get(kind, '')} |")

    lines.extend(["", "## 按模組分佈", ""])
    for mod_key in sorted(counts_by_module):
        sub = ", ".join(f"{k}:{v}" for k, v in counts_by_module[mod_key].most_common())
        lines.append(f"- **{mod_key}**: {sub}")

    lines.extend(["", "## 高優先級樣例（除簡體別名與純英文外前 40 條）", ""])
    high_prio = [f for f in findings if f["kind"] not in {"simplified_alias_only", "untranslated_en"}][:40]
    for f_item in high_prio:
        lines.append(
            f"- [{f_item['stage']}/{f_item['module']}] `{f_item['gmd']}#{f_item['read_index']}` "
            f"`{f_item['kind']}` ({f_item['detail']}) | JP: `{f_item['jp'][:40]}` | ZH: `{f_item['zh'][:40]}`"
        )

    (AUDIT_DIR / "static_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": "scanned",
        "total_findings": len(findings),
        "by_type": dict(counts_by_type),
        "report": str(AUDIT_DIR / "static_report.md"),
    }, ensure_ascii=False, indent=2))


def find_dsh_entry() -> Path:
    candidates = []
    if os.environ.get("DSH_BIN_JS"):
        candidates.append(Path(os.environ["DSH_BIN_JS"]))
    if os.name == "nt":
        appdata = os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming"))
        localappdata = os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))
        candidates.append(Path(appdata) / "npm" / "node_modules" / "@deepseek-ai" / "dsh" / "lib" / "bin.js")
        candidates.append(Path(localappdata) / "npm" / "node_modules" / "@deepseek-ai" / "dsh" / "lib" / "bin.js")
    for c in candidates:
        if c.exists() and c.is_file():
            return c
    raise FileNotFoundError("Cannot locate @deepseek-ai/dsh/lib/bin.js")


def resolve_deepseek_api_key() -> str:
    if os.environ.get("DEEPSEEK_API_KEY", "").strip():
        return os.environ["DEEPSEEK_API_KEY"].strip()
    candidates = [
        Path.home() / ".dsh" / ".env",
        Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))) / "hermes" / ".env",
    ]
    for path in candidates:
        if not path.exists():
            continue
        for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            m = re.match(r"^(?:export\s+)?DEEPSEEK_API_KEY\s*=\s*(.+)$", line)
            if m:
                val = m.group(1).strip().strip('"').strip("'")
                if val:
                    return val
    raise RuntimeError("DEEPSEEK_API_KEY not found in env, ~/.dsh/.env, or Hermes .env")


def build_dsh_prompt(chunk: dict) -> str:
    compact_rows = []
    for r in chunk["rows"]:
        entry = {
            "i": r["i"],
            "gmd": r["gmd"].replace("ui\\00_message\\", ""),
            "jp": r["jp"],
            "zh": r["zh"],
        }
        if r["key"]:
            entry["key"] = r["key"]
        if r["en"]:
            entry["en"] = r["en"]
        if r["batch"]:
            entry["b"] = r["batch"]
        if r["revert758"]:
            entry["r758"] = 1
        compact_rows.append(entry)

    return (
        "[SYSTEM DIRECTIVE: Pure DDON Traditional Chinese translation audit mode. "
        "Do NOT invoke any skills or run any tools. Output ONLY a valid JSON array with no surrounding prose.]\n\n"
        "你是《龍族教義 Online (Dragon's Dogma Online)》繁體中文漢化質檢審校員。\n"
        "請逐條核對下面分片中的 `jp`(日文原文)、`en`(英文參考，若有)、`zh`(現行繁體中文譯文)。\n\n"
        f"{CORE_GLOSSARY_COMPACT}\n\n"
        "## 審查紅線（嚴格遵守，寧缺勿濫）\n"
        "1. **只報確鑿問題**，僅限以下 5 類 `issue_type`：\n"
        "   - `mistranslation`：明顯機翻錯譯、詞不達意、主謂錯亂、與日/英文意思嚴重不符\n"
        "   - `term_mismatch`：與核心譯名表衝突或同組前後術語明顯不統一\n"
        "   - `untranslated`：漏翻（殘留不該有的日文假名或整段未翻英文；若 key 屬已知純英文裝飾標題或常見縮寫如 HP/PP/Lv/OK 勿報）\n"
        "   - `tag_or_format`：控制標籤/佔位符 `<...>`、`%s`/`%d` 錯亂、缺失、或殘缺標點亂碼\n"
        "   - `simplified_or_typo`：明顯簡體未轉繁、錯別字、語病\n"
        "2. **禁止無意義潤色**：語意正確、通順自然的繁中譯文絕對不要上報；不要建議把已經精修的常見用語換成同義詞。\n"
        "3. **尊重歷史回退鎖**：若某條帶有 `\"r758\": 1`，除非存在嚴重標籤破壞或亂碼，否則不要報術語改動。\n"
        "4. **輸出格式**：僅輸出 JSON 陣列 `[]`（若整片無確鑿問題，直接輸出 `[]`）。每項結構：\n"
        '   `{"i": <行號整數>, "issue_type": "<5類之一>", "severity": "high|medium", "reason": "<簡明指出錯在哪裡>", "suggested_zh": "<建議改後的完整繁中譯文，必須保留全部標籤與換行>"}`\n\n'
        f"## 待審分片 `{chunk['chunk_id']}` ({chunk['stage']}/{chunk['module']}, 共 {chunk['count']} 條)\n"
        + json.dumps(compact_rows, ensure_ascii=False)
    )


def strip_json_fence(text: str) -> str:
    s = text.strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*\n?", "", s)
        s = re.sub(r"\n?```\s*$", "", s)
    return s.strip()


def invoke_dsh_chunk(chunk_path: Path, dsh_entry: Path, api_key: str, timeout_sec: int) -> dict:
    chunk = json.loads(chunk_path.read_text(encoding="utf-8"))
    prompt = build_dsh_prompt(chunk)
    env = os.environ.copy()
    env["DEEPSEEK_API_KEY"] = api_key
    env["PYTHONUTF8"] = "1"

    last_err = ""
    for attempt in range(2):
        proc = subprocess.run(
            [
                "node",
                str(dsh_entry),
                "--profile", "headless",
                "--json",
                "--permission-mode", "read-only",
                "--approval-policy", "never",
                "-",
            ],
            input=prompt,
            text=True,
            encoding="utf-8",
            capture_output=True,
            cwd=str(ROOT_DIR),
            env=env,
            timeout=timeout_sec,
        )
        session_id = ""
        final_text = ""
        text_parts = []
        usage = {"inputTokens": 0, "cacheReadTokens": 0, "outputTokens": 0}
        turn_err = ""

        for line in proc.stdout.splitlines():
            trimmed = line.strip()
            if not trimmed.startswith("{"):
                continue
            try:
                evt = json.loads(trimmed)
            except json.JSONDecodeError:
                continue
            if not session_id and isinstance(evt.get("sessionId"), str):
                session_id = evt["sessionId"]
            if evt.get("type") == "status" and evt.get("phase") == "step_end" and evt.get("usage"):
                u = evt["usage"]
                usage["inputTokens"] += int(u.get("inputTokens", 0))
                usage["cacheReadTokens"] += int(u.get("cacheReadTokens", 0))
                usage["outputTokens"] += int(u.get("outputTokens", 0))
            if evt.get("type") == "text" and isinstance(evt.get("text"), str):
                text_parts.append(evt["text"])
            if evt.get("type") == "final":
                if isinstance(evt.get("text"), str) and evt["text"]:
                    final_text = evt["text"]
                if (evt.get("reason") or {}).get("kind") == "error":
                    turn_err = ((evt["reason"].get("error") or {}).get("message")) or "final error"

        raw_reply = final_text or "".join(text_parts)
        if proc.returncode != 0 or turn_err:
            last_err = turn_err or proc.stderr.strip() or f"exit={proc.returncode}"
            time.sleep(2)
            continue

        try:
            parsed = json.loads(strip_json_fence(raw_reply))
            if not isinstance(parsed, list):
                raise ValueError("Output JSON is not a list")
            row_by_i = {r["i"]: r for r in chunk["rows"]}
            validated = []
            for item in parsed:
                if not isinstance(item, dict) or item.get("i") not in row_by_i:
                    continue
                src = row_by_i[item["i"]]
                validated.append({
                    "i": item["i"],
                    "key": src["key"],
                    "gmd": src["gmd"],
                    "read_index": src["read_index"],
                    "batch": src["batch"],
                    "revert758": src["revert758"],
                    "arc_count": src["arc_count"],
                    "jp": src["jp"],
                    "en": src["en"],
                    "current_zh": src["zh"],
                    "issue_type": str(item.get("issue_type", "mistranslation")),
                    "severity": str(item.get("severity", "medium")),
                    "reason": str(item.get("reason", "")),
                    "suggested_zh": str(item.get("suggested_zh", "")),
                })
            return {
                "chunk_id": chunk["chunk_id"],
                "stage": chunk["stage"],
                "module": chunk["module"],
                "scanned_rows": chunk["count"],
                "session_id": session_id,
                "usage": usage,
                "findings_count": len(validated),
                "findings": validated,
            }
        except Exception as exc:
            last_err = f"JSON parse error: {exc}; raw={raw_reply[:200]}"
            time.sleep(1)

    raise RuntimeError(f"Chunk {chunk['chunk_id']} failed: {last_err}")


def cmd_run_dsh(args):
    manifest_path = AUDIT_DIR / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError("Run `prepare` before `run-dsh`.")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    dsh_entry = find_dsh_entry()
    api_key = resolve_deepseek_api_key()

    stages = {s.strip().upper() for s in args.stage.split(",") if s.strip()} if args.stage else None
    modules = {m.strip().lower() for m in args.module.split(",") if m.strip()} if args.module else None

    targets = []
    for c in manifest["chunks"]:
        if stages and c["stage"] not in stages:
            continue
        if modules and c["module"] not in modules:
            continue
        out_path = AUDIT_DIR / "dsh_results" / c["stage"] / c["module"] / f"{c['chunk_id']}.json"
        if args.resume and out_path.exists():
            continue
        targets.append((c, AUDIT_DIR / c["path"], out_path))

    if args.limit and args.limit > 0:
        targets = targets[:args.limit]

    if not targets:
        print(json.dumps({"status": "nothing_to_run", "reason": "All matching chunks already processed or empty filter"}, ensure_ascii=False))
        return

    t0 = time.time()
    completed = 0
    failed = []
    total_usage = Counter()

    def worker(item):
        meta, c_path, o_path = item
        o_path.parent.mkdir(parents=True, exist_ok=True)
        res = invoke_dsh_chunk(c_path, dsh_entry, api_key, args.timeout)
        o_path.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        return meta["chunk_id"], res

    with ThreadPoolExecutor(max_workers=max(1, int(args.concurrency))) as pool:
        futs = {pool.submit(worker, t): t[0]["chunk_id"] for t in targets}
        for fut in as_completed(futs):
            cid = futs[fut]
            try:
                _, res = fut.result()
                completed += 1
                for k, v in res["usage"].items():
                    total_usage[k] += v
                print(
                    f"[{completed}/{len(targets)}] {cid}: {res['scanned_rows']} rows -> "
                    f"{res['findings_count']} findings (in={res['usage']['inputTokens']}, cache={res['usage']['cacheReadTokens']}, out={res['usage']['outputTokens']})",
                    flush=True,
                )
            except Exception as exc:
                failed.append({"chunk_id": cid, "error": str(exc)})
                print(f"[FAIL] {cid}: {exc}", file=sys.stderr, flush=True)

    # Aggregate all existing dsh_results into candidate summary files.
    all_findings = []
    total_scanned = 0
    result_files = sorted((AUDIT_DIR / "dsh_results").rglob("*.json")) if (AUDIT_DIR / "dsh_results").exists() else []
    for rf in result_files:
        data = json.loads(rf.read_text(encoding="utf-8"))
        total_scanned += int(data.get("scanned_rows", 0))
        for item in data.get("findings", []):
            item_with_src = {"chunk_id": data["chunk_id"], "stage": data["stage"], "module": data["module"], **item}
            all_findings.append(item_with_src)

    (AUDIT_DIR / "dsh_candidates.json").write_text(
        json.dumps(all_findings, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    by_type = Counter(x["issue_type"] for x in all_findings)
    by_mod = Counter(f"{x['stage']}/{x['module']}" for x in all_findings)
    md_lines = [
        "# DeepSeek Harness 初篩候選彙總（待 Codex 複核）",
        "",
        f"- **已完分片**：`{len(result_files)}`（累計掃描 `{total_scanned}` 條）",
        f"- **篩出候選數**：`{len(all_findings)}`",
        f"- **本次耗時**：`{time.time() - t0:.1f}s` | 本次 Tokens: `{dict(total_usage)}`",
        "",
        "## 分類統計",
        "",
    ]
    for k, v in by_type.most_common():
        md_lines.append(f"- `{k}`: {v}")
    md_lines.extend(["", "## 模組分佈", ""])
    for k, v in by_mod.most_common():
        md_lines.append(f"- `{k}`: {v}")
    md_lines.extend(["", "## 樣例預覽（前 30 條）", ""])
    for x in all_findings[:30]:
        md_lines.append(
            f"- **[{x['module']}:{x['issue_type']}:{x['severity']}]** `{x['gmd']}#{x['read_index']}` "
            f"| JP: `{x['jp']}` | 現譯: `{x['current_zh']}` → 建議: `{x['suggested_zh']}` （{x['reason']}）"
        )
    (AUDIT_DIR / "dsh_summary.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(json.dumps({
        "status": "finished",
        "completed_chunks": completed,
        "failed_chunks": failed,
        "run_tokens": dict(total_usage),
        "total_results_files": len(result_files),
        "total_candidates": len(all_findings),
        "summary_md": str(AUDIT_DIR / "dsh_summary.md"),
    }, ensure_ascii=False, indent=2))
    if failed:
        sys.exit(1)


def main():
    ensure_utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_prep = sub.add_parser("prepare", help="Merge upstream + Revival pack and split into review chunks")
    p_prep.add_argument("--upstream", type=Path, default=DEFAULT_UPSTREAM)
    p_prep.add_argument("--pack", type=Path, default=DEFAULT_PACK)
    p_prep.add_argument("--chunk-size", type=int, default=250)

    sub.add_parser("scan-static", help="Run zero-token deterministic checks across all chunks")

    p_dsh = sub.add_parser("run-dsh", help="Run DeepSeek Harness (official API) chunk screening")
    p_dsh.add_argument("--stage", help="Comma-separated stages, e.g. P1 or P1,P2")
    p_dsh.add_argument("--module", help="Comma-separated modules, e.g. enemy,simple_com")
    p_dsh.add_argument("--limit", type=int, default=0, help="Max chunks to run in this batch")
    p_dsh.add_argument("--concurrency", type=int, default=3)
    p_dsh.add_argument("--timeout", type=int, default=240)
    p_dsh.add_argument("--resume", action="store_true", help="Skip chunks that already have results")

    args = parser.parse_args()
    if args.cmd == "prepare":
        cmd_prepare(args)
    elif args.cmd == "scan-static":
        cmd_scan_static(args)
    elif args.cmd == "run-dsh":
        cmd_run_dsh(args)


if __name__ == "__main__":
    main()
