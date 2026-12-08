#!/usr/bin/env python3
"""Losslessly apply DDON Supplement (Batches A-H) onto upstream DDON-translation/Traditional Chinese/gmd.csv."""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path
from typing import Dict, Iterator, List, Tuple


DEFAULT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REPO = DEFAULT_ROOT.parent / "DDON-translation"
DEFAULT_SUPP = DEFAULT_ROOT / "tools" / "supplement_data" / "gmd_supplement.csv"
DEFAULT_CHARSET = DEFAULT_ROOT / "tools" / "supplement_data" / "font_charset.json"

EXCLUDED_GMDS = {
    r"ui\00_message\ng_word\ng_word_chat.gmd",
    r"ui\00_message\ng_word\ng_word_charcter.gmd",
    r"ui\00_message\ui\simple_text.gmd",
    r"ui\00_message\ui\ugui_credits.gmd",
    r"ui\00_message\ui\key_name_win.gmd",
}


def iter_raw_csv_records(text: str) -> Iterator[Tuple[str, str]]:
    """Yield (record_without_eol, eol) preserving exact raw bytes/quoting per logical record."""
    n = len(text)
    start = 0
    in_quotes = False
    i = 0
    while i < n:
        ch = text[i]
        if ch == '"':
            if in_quotes and i + 1 < n and text[i + 1] == '"':
                i += 2
                continue
            in_quotes = not in_quotes
        elif not in_quotes:
            if ch == "\r" and i + 1 < n and text[i + 1] == "\n":
                yield text[start:i], "\r\n"
                i += 2
                start = i
                continue
            if ch == "\n":
                yield text[start:i], "\n"
                i += 1
                start = i
                continue
        i += 1
    if start < n:
        yield text[start:], ""


def parse_csv_row(raw_record: str) -> List[str]:
    return next(csv.reader([raw_record]))


def serialize_csv_row(cols: List[str]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, quoting=csv.QUOTE_MINIMAL, lineterminator="")
    writer.writerow(cols)
    return buf.getvalue()


def load_supplement_map(supp_csv: Path) -> Dict[Tuple[str, str, int, str, int], str]:
    mapping: Dict[Tuple[str, str, int, str, int], str] = {}
    with supp_csv.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        if header[:8] != ["#Index", "Key", "MsgJp", "MsgEn", "GmdPath", "ArcPath", "ArcName", "ReadIndex"]:
            raise ValueError(f"Unexpected supplement header: {header}")
        for row in reader:
            if len(row) < 8:
                continue
            idx, key, _jp, msg_en, gmd_path, arc_path, _arc_name, ridx = row[:8]
            ident = (arc_path.lower(), gmd_path.lower(), int(idx), key, int(ridx))
            mapping[ident] = msg_en.replace("\r\n", "\n")
    return mapping


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=DEFAULT_REPO)
    parser.add_argument("--supplement", type=Path, default=DEFAULT_SUPP)
    parser.add_argument("--charset", type=Path, default=DEFAULT_CHARSET)
    args = parser.parse_args()

    target_csv = args.repo / "Traditional Chinese" / "gmd.csv"
    raw_bytes = target_csv.read_bytes()
    has_bom = raw_bytes.startswith(b"\xef\xbb\xbf")
    text = raw_bytes.decode("utf-8-sig")

    supp_map = load_supplement_map(args.supplement)
    charset = set(json.loads(args.charset.read_text(encoding="utf-8"))["codepoints"])

    records = list(iter_raw_csv_records(text))
    if not records:
        raise ValueError("Empty target CSV")

    header_raw, header_eol = records[0]
    header_cols = parse_csv_row(header_raw)
    if len(header_cols) < 8 or header_cols[:4] != ["#Index", "Key", "MsgJp", "MsgEn"]:
        raise ValueError(f"Unexpected target CSV header: {header_cols}")

    out_chunks: List[str] = [header_raw + header_eol]
    total_data_rows = 0
    matched_identities = set()
    updated_rows = 0
    unchanged_rows = 0
    missing_glyph_rows = 0
    unmatched_check_cols = 0

    for raw_rec, eol in records[1:]:
        total_data_rows += 1
        cols = parse_csv_row(raw_rec)
        if len(cols) < 8:
            out_chunks.append(raw_rec + eol)
            unchanged_rows += 1
            continue

        ident = (cols[5].lower(), cols[4].lower(), int(cols[0]), cols[1], int(cols[7]))
        new_val = supp_map.get(ident)
        final_val = cols[3]
        if new_val is not None:
            matched_identities.add(ident)
            if new_val != cols[3].replace("\r\n", "\n"):
                updated_cols = list(cols)
                updated_cols[3] = new_val
                out_chunks.append(serialize_csv_row(updated_cols) + eol)
                updated_rows += 1
                final_val = new_val
            else:
                out_chunks.append(raw_rec + eol)
                unchanged_rows += 1
        else:
            out_chunks.append(raw_rec + eol)
            unchanged_rows += 1

        gmd_lower = cols[4].lower()
        if gmd_lower not in EXCLUDED_GMDS and "ng_word\\" not in gmd_lower:
            if any(ord(ch) >= 0x80 and ord(ch) not in charset for ch in final_val):
                missing_glyph_rows += 1

    out_text = "".join(out_chunks)
    out_bytes = (b"\xef\xbb\xbf" if has_bom else b"") + out_text.encode("utf-8")

    # Verify roundtrip structural integrity
    out_records = list(iter_raw_csv_records(out_text))
    if len(out_records) != len(records):
        raise AssertionError(f"Row count mismatch: {len(out_records)} != {len(records)}")
    for (orig_raw, _), (new_raw, _) in zip(records[1:], out_records[1:]):
        oc = parse_csv_row(orig_raw)
        nc = parse_csv_row(new_raw)
        if len(oc) != len(nc) or [oc[i] for i in range(len(oc)) if i != 3] != [nc[i] for i in range(len(nc)) if i != 3]:
            unmatched_check_cols += 1
    if unmatched_check_cols:
        raise AssertionError(f"Non-MsgEn columns altered in {unmatched_check_cols} rows")
    if missing_glyph_rows:
        raise AssertionError(f"Effective missing-glyph rows after export: {missing_glyph_rows}")

    target_csv.write_bytes(out_bytes)
    unmatched_supp = len(supp_map) - len(matched_identities)

    print(f"Target CSV: {target_csv}")
    print(f"Header columns: {len(header_cols)} ({header_cols}), BOM={has_bom}")
    print(f"Data rows: {total_data_rows} (unchanged={unchanged_rows}, updated={updated_rows})")
    print(f"Supplement entries: {len(supp_map)} (matched_in_upstream={len(matched_identities)}, new_archives_only_in_mod={unmatched_supp})")
    print(f"Non-MsgEn column diffs: {unmatched_check_cols}")
    print(f"Effective missing-glyph rows after export: {missing_glyph_rows}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
