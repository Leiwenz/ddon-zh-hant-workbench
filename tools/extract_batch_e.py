#!/usr/bin/env python3
"""Extract untranslated GMD entries from Revival's custom/patched server archives (Batch E)."""

from __future__ import annotations

import csv
import json
import re
import struct
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Set, Tuple

ROOT = Path(__file__).resolve().parent.parent
CLI_EXE = ROOT / "nativePC" / "Server" / "Arrowgene.Ddon.Cli.exe"
ROM_ROOT = ROOT / "nativePC"
DATA_DIR = ROOT / "tools" / "supplement_data"
CACHE_CSV = ROOT / "tools" / "cache" / "gmd.csv"
CLIENT_STATE = Path.home() / "AppData" / "Local" / "DdonRevival" / "client-state.json"

EXTRA_ARCS = [
    r"rom\quest\q50301001.arc",
    r"rom\quest\q50901001.arc",
    r"rom\quest\q50901002.arc",
    r"rom\quest\q50902001.arc",
    r"rom\quest\q50902002.arc",
    r"rom\quest\q50902003.arc",
    r"rom\quest\q50902005.arc",
    r"rom\quest\q50902006.arc",
    r"rom\quest\q50902007.arc",
    r"rom\quest\q50902010.arc",
    r"rom\quest\q60301057.arc",
    r"rom\quest\q60301058.arc",
    r"rom\quest\q60301059.arc",
    r"rom\quest\q60399001.arc",
    r"rom\quest\q60399003.arc",
    r"rom\quest\q60399004.arc",
    r"rom\quest\q60399005.arc",
    r"rom\quest\q60399006.arc",
    r"rom\quest\q79000004.arc",
    r"rom\tguide\tutorial_guide_447.arc",
    r"rom\tguide\tutorial_guide_448.arc",
    r"rom\tguide\tutorial_guide_449.arc",
    r"rom\tguide\tutorial_guide_450.arc",
    r"rom\ui\uGUIJobEmblem.arc",
]


def read_gmd_full(gmd_file: Path) -> Tuple[List[Tuple[int, str, str]], int]:
    """Return list of (index_for_csv, key, text) along with real read_index."""
    b = gmd_file.read_bytes()
    if len(b) < 40 or b[:4] != b"GMD\x00":
        return [], 0
    _ver, _lang, _u1, _u2, key_cnt, msg_cnt, key_sz, msg_sz, name_sz = struct.unpack_from("<9I", b, 4)
    msg_start = len(b) - msg_sz
    key_str_start = msg_start - key_sz
    msgs = [s.decode("utf-8", errors="replace") for s in b[msg_start:].split(b"\x00")[:-1]]
    info_start = 40 + name_sz + 1

    msg_to_key: Dict[int, str] = {}
    if key_cnt > 0 and info_start + key_cnt * 20 + 1024 == key_str_start:
        for i in range(key_cnt):
            s_idx, _h1, _h2, k_off, _link = struct.unpack_from("<IiiII", b, info_start + i * 20)
            k_end = b.find(b"\x00", key_str_start + k_off, msg_start)
            k_str = b[key_str_start + k_off : k_end].decode("utf-8", errors="replace")
            if s_idx not in msg_to_key:
                msg_to_key[s_idx] = k_str

    rows = []
    for ridx, text in enumerate(msgs):
        key = msg_to_key.get(ridx, "")
        idx_val = ridx if key else 0
        rows.append((idx_val, key, ridx, text))
    return rows, key_cnt


def is_needs_translation(s: str) -> bool:
    if not s or not s.strip():
        return False
    if any("\u3040" <= c <= "\u9fff" for c in s):
        return False
    clean = re.sub(r"<[^>]+>|\[[^\]]+\]|%[0-9.]*[sdifuxYmd]|\\r|\\n", " ", s).strip()
    if not clean or not any("A" <= c <= "z" for c in clean):
        return False
    if re.fullmatch(r"[A-Z0-9_./:%+\-\s]{1,5}", clean):
        return False
    return True


def load_cache_lookup() -> Tuple[Dict, Dict]:
    by_key, by_idx = {}, {}
    if not CACHE_CSV.is_file():
        return by_key, by_idx
    with CACHE_CSV.open("r", encoding="utf-8-sig", errors="replace", newline="") as f:
        r = csv.reader(f)
        next(r, None)
        for row in r:
            if len(row) < 8:
                continue
            idx, key, jp, tr, gmd, arc_p, _arc_n, ridx = row[:8]
            an = arc_p.lower()
            gn = gmd.lower()
            if key:
                by_key[(an, gn, key)] = (jp, tr)
            by_idx[(an, gn, int(ridx))] = (jp, tr)
    return by_key, by_idx


def main() -> None:
    # Include any patched quest/tguide arcs in client-state.json too
    arcs = set(EXTRA_ARCS)
    if CLIENT_STATE.is_file():
        cs = json.loads(CLIENT_STATE.read_text(encoding="utf-8"))
        for k, v in cs.get("files", {}).items():
            if v.get("patch") and k.endswith(".arc") and (
                "/quest/" in k.lower() or "/tguide/" in k.lower()
            ):
                arcs.add(k.replace("nativePC/", "").replace("/", "\\"))

    # Collect already-covered identities from Batches A, B, C, D
    covered: Set[Tuple[str, str, int, str, int]] = set()
    for fn in ["batch_a_custom_new.json", "batch_b_pwtlk_restore.json"]:
        for rec in json.loads((DATA_DIR / fn).read_text(encoding="utf-8")):
            covered.add((rec["arc_path"].lower(), rec["gmd_path"].lower(), int(rec["index"]), rec["key"], int(rec["read_index"])))

    by_key, by_idx = load_cache_lookup()
    batch_e: List[Dict] = []

    with tempfile.TemporaryDirectory(prefix="ddon_ext_e_") as td:
        tdp = Path(td)
        for arc in sorted(arcs):
            arc_file = ROM_ROOT / arc
            if not arc_file.is_file() or arc_file.stat().st_size == 0:
                continue
            out = tdp / arc.replace("\\", "_")
            out.mkdir(parents=True, exist_ok=True)
            subprocess.run(
                [str(CLI_EXE), "client", str(arc_file), f"extract={out}"],
                cwd=str(CLI_EXE.parent),
                capture_output=True,
                timeout=60,
                check=True,
            )
            ext = out / arc_file.name
            arc_path = "\\" + arc[4:] if arc.lower().startswith("rom\\") else "\\" + arc
            arc_name = arc_file.name

            for gp in sorted(ext.rglob("*.gmd")):
                gmd_rel = str(gp.relative_to(ext))
                rows, _ = read_gmd_full(gp)
                for idx_val, key, ridx, text in rows:
                    ident = (arc_path.lower(), gmd_rel.lower(), idx_val, key, ridx)
                    if ident in covered:
                        continue
                    if not is_needs_translation(text):
                        continue
                    hit = by_key.get((arc_path.lower(), gmd_rel.lower(), key)) if key else None
                    if not hit:
                        hit = by_idx.get((arc_path.lower(), gmd_rel.lower(), ridx))
                    jp_text = hit[0] if hit else ""
                    existing_zh = hit[1] if (hit and any("\u4e00" <= c <= "\u9fff" for c in hit[1])) else ""
                    batch_e.append(
                        {
                            "arc_path": arc_path,
                            "arc_name": arc_name,
                            "gmd_path": gmd_rel,
                            "index": idx_val,
                            "key": key,
                            "read_index": ridx,
                            "source_text": text,
                            "jp_text": jp_text,
                            "existing_zh": existing_zh,
                            "zh_text": "",
                        }
                    )

    for i, rec in enumerate(batch_e, 1):
        rec["id"] = f"E-{i:04d}"

    out_path = DATA_DIR / "batch_e_server_archives.json"
    out_path.write_text(json.dumps(batch_e, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[ok] Extracted {len(batch_e)} entries into {out_path}")
    from collections import Counter
    for (ap, gp), cnt in Counter((r["arc_path"], r["gmd_path"]) for r in batch_e).most_common():
        print(f"  {cnt:4d}  {ap} | {gp}")


if __name__ == "__main__":
    main()
