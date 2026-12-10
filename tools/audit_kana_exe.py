#!/usr/bin/env python3
"""List readable Japanese CP932 strings in the PE's read-only data section."""

import argparse
import re
import struct
import unicodedata
from collections import Counter
from pathlib import Path

from audit_kana_gmd import KANA, ROOT, risk, write_csv
from job2_translation import charset

WIDE_JAPANESE = re.compile(r"[\u3041-\u309f\u30a1-\u30ff\u3400-\u9fff]")
UI_HINT = re.compile(
    "します|しました|ません|ください|ですか|よろしい|確認|設定|選択|"
    "表示|報酬|入力|保存|所持|登録|開始|終了|受け取|メニュー|アイテム|"
    "エラー|接続|ログイン|ダウンロード|取得"
)
TECHNICAL = re.compile(r"Debug|Warning|\.cpp\b|\.h\b|assert|バイト|メモリ|シェーダ", re.I)
OBSERVED = {
    "以下の内容を破棄します。よろしいですか？",
    "取得済みの報酬は明るく表示されます",
}


def read_rdata(image):
    signature = struct.unpack_from("<I", image, 0x3C)[0]
    if image[signature:signature + 4] != b"PE\0\0":
        raise ValueError("Invalid PE header")
    _, count, _, _, _, options_size = struct.unpack_from("<HHIIIH", image, signature + 4)
    options = signature + 24
    if struct.unpack_from("<H", image, options)[0] != 0x10B:
        raise ValueError("Expected PE32")
    image_base = struct.unpack_from("<I", image, options + 28)[0]
    section_table = options + options_size
    for i in range(count):
        name, _, rva, size, offset = struct.unpack_from("<8s4I", image, section_table + 40 * i)
        if name.rstrip(b"\0") == b".rdata":
            return offset, image_base + rva, image[offset:offset + size]
    raise ValueError("No .rdata section")


def strings(data):
    offset = 0
    for raw in data.split(b"\0"):
        start = offset
        offset += len(raw) + 1
        if len(raw) < 4 or not any(0x81 <= b <= 0xFC for b in raw):
            continue
        try:
            text = raw.decode("cp932")
        except UnicodeDecodeError:
            continue
        if len(WIDE_JAPANESE.findall(text)) < 2 or not KANA.search(text):
            continue
        if any(c not in "\t\n\r" and unicodedata.category(c).startswith("C") for c in text):
            continue
        yield start, text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, default=ROOT / "DDO.exe")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    base_offset, base_address, data = read_rdata(args.exe.read_bytes())
    font = charset()
    rows = []
    for start, text in strings(data):
        if text in OBSERVED:
            category = "screenshot"
        elif TECHNICAL.search(text):
            category = "technical_candidate"
        elif UI_HINT.search(text):
            category = "ui_candidate"
        else:
            category = "unconfirmed"
        kana, missing, _ = risk(text, font)
        rows.append({
            "file_offset": f"0x{base_offset + start:08X}",
            "virtual_address": f"0x{base_address + start:08X}",
            "classification": category, "missing": missing, "kana": kana, "text": text,
        })
    if {row["text"] for row in rows if row["classification"] == "screenshot"} != OBSERVED:
        raise ValueError("One or more screenshot strings were not found")
    write_csv(args.output, rows, list(rows[0]))
    print(f"Read-only .rdata: {len(data)} bytes, {len(rows)} CP932 candidates.")
    print(dict(Counter(row["classification"] for row in rows)))


if __name__ == "__main__":
    main()
