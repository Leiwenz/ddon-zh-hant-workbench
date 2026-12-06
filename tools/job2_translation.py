"""Shared CSV, identity and formatting rules for the Job 2 translation batches."""

import csv
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

from build_supplement_mod import BATCH_FILES, CSV_HEADER, TOKEN_RE as TOKEN, expand_record, identity, load_json
from extract_missing_texts import EXCLUDED_GMDS, is_same_letter_ng


TOOLS = Path(__file__).resolve().parent
DATA = TOOLS / "supplement_data"
CACHE = TOOLS / "cache" / "gmd.csv"
F_BATCH = DATA / "batch_f_missing_chars.json"
G_BATCH = DATA / "batch_g_mixed_cleanup.json"
G_AUDIT = DATA / "batch_g_audit.json"
EXCLUDED = {path.lower() for path in EXCLUDED_GMDS}
HAN = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")
LATIN = re.compile(r"[A-Za-z\uFF21-\uFF3A\uFF41-\uFF5A]+")


def read_rows():
    with CACHE.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        if next(reader)[:8] != CSV_HEADER:
            raise ValueError("Unexpected cache CSV header")
        for raw in reader:
            idx, key, jp, source, gmd, arc, name, ridx = raw[:8]
            if gmd.lower() not in EXCLUDED and not is_same_letter_ng(gmd):
                yield {
                    "index": int(idx), "key": key, "msg_jp": jp, "msg_en": source,
                    "gmd_path": gmd, "arc_path": arc, "arc_name": name, "read_index": int(ridx),
                }


def expanded(paths):
    for batch, path in paths.items():
        for record in load_json(path):
            for row in expand_record(batch, record):
                yield batch, record, row


def existing():
    return {batch: DATA / name for batch, name in BATCH_FILES.items() if batch in "abcde"}


def charset():
    return set(load_json(DATA / "font_charset.json")["codepoints"])


def missing_chars(value, font):
    return {ch for ch in value if ord(ch) >= 0x80 and ord(ch) not in font}


def visible(value):
    return TOKEN.sub(" ", value)


def translation_errors(source, target, font):
    if not target.strip():
        return ["empty translation"]
    errors = []
    if missing := missing_chars(target, font):
        errors.append("missing glyphs " + "".join(sorted(missing)))
    if any(unicodedata.category(ch) in {"Cc", "Cf"} for ch in target):
        errors.append("control character")
    if TOKEN.findall(source) != TOKEN.findall(target):
        errors.append("format tokens differ")
    return errors


def records_for(batch, changes):
    groups = defaultdict(list)
    seen = set()
    for row, target in changes:
        ref_id = identity(row)
        if ref_id in seen:
            raise ValueError(f"Duplicate {batch} identity: {ref_id!r}")
        seen.add(ref_id)
        group = (row["gmd_path"], row["msg_jp"], row["msg_en"], target)
        groups[group].append({key: row[key] for key in (
            "arc_path", "arc_name", "index", "key", "read_index"
        )})
    return [
        {
            "id": f"{batch}-{number:04d}", "gmd_path": gmd, "jp_text": jp,
            "source_text": source, "zh_text": target, "refs": refs,
        }
        for number, ((gmd, jp, source, target), refs) in enumerate(sorted(groups.items()), 1)
    ]


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
