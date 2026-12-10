#!/usr/bin/env python3
"""Apply the reviewed kana-audit CSV to Batch D, or verify its existing entries."""

import argparse
import csv
import re
from collections import defaultdict
from pathlib import PureWindowsPath

from audit_kana_gmd import risk
from build_supplement_mod import (
    BATCH_FILES, TOKEN_RE, expand_record, load_duplicate_key_groups, load_json,
    normalize_asset_path, validate_record,
)
from job2_translation import DATA, charset, write_json

FORMAT = re.compile(TOKEN_RE.pattern + r"|\r\n|\r|\n")


def slot(row):
    return (
        normalize_asset_path(row["arc_path"]), normalize_asset_path(row["gmd_path"]),
        int(row["read_index"]),
    )


def load_reviewed_entries(font):
    groups = defaultdict(list)
    seen = set()
    dup_keys = load_duplicate_key_groups(DATA)
    with (DATA / "kana_audit_fix_entries.csv").open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            path = slot(row)
            if path in seen:
                raise ValueError(f"Duplicate CSV slot: {path!r}")
            seen.add(path)
            key = row["key"]
            if row["duplicate_key"] == "1" and (*path[:2], key) not in dup_keys:
                raise ValueError(f"Missing duplicate key group: {(*path[:2], key)!r}")
            source, target = row["source_text"], row["zh_text"]
            if not target.strip() or source == target or any(risk(target, font)):
                raise ValueError(f"Unusable translation: {path!r}")
            if FORMAT.findall(source) != FORMAT.findall(target):
                raise ValueError(f"Source and translation format differ: {path!r}")
            groups[(row["gmd_path"], row["jp_text"], source, target)].append({
                "arc_path": row["arc_path"], "arc_name": PureWindowsPath(row["arc_path"]).name,
                "index": path[2] if key else 0, "key": key, "read_index": path[2],
            })
    if not groups:
        raise ValueError("No reviewed entries")
    return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="require every audited entry already present")
    args = parser.parse_args()
    font = charset()
    data = {batch: load_json(DATA / filename) for batch, filename in BATCH_FILES.items()}
    known = {}
    for batch, records in data.items():
        for record in records:
            for row in expand_record(batch, record):
                known[slot(row)] = (batch, record, row)

    groups = load_reviewed_entries(font)
    number = max(int(record["id"].removeprefix("D-")) for record in data["d"])
    additions = []
    already = 0
    for (gmd, jp, source, target), refs in groups.items():
        missing = []
        for ref in refs:
            path = slot({**ref, "gmd_path": gmd})
            hit = known.get(path)
            if not hit:
                missing.append(ref)
                continue
            batch, record, row = hit
            if (batch, row["key"], record.get("jp_text"), record.get("source_text"), row["msg_en"]) != (
                "d", ref["key"], jp, source, target,
            ):
                raise ValueError(f"Conflicting overlay at {path!r}: {record['id']}")
            already += 1
        if missing:
            number += 1
            record = {
                "id": f"D-{number:04d}", "gmd_path": gmd, "jp_text": jp,
                "source_text": source, "zh_text": target, "refs": missing,
            }
            if errors := validate_record("d", record, font):
                raise ValueError(errors)
            additions.append(record)

    added = sum(len(record["refs"]) for record in additions)
    if additions and args.verify:
        raise ValueError(f"{added} audited rows are missing from Batch D")
    if additions:
        path = DATA / BATCH_FILES["d"]
        temporary = path.with_suffix(".json.tmp")
        write_json(temporary, [*data["d"], *additions])
        temporary.replace(path)
    print(f"Batch D kana audit: {len(additions)} groups / {added} rows added, {already} already present.")


if __name__ == "__main__":
    main()
