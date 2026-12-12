"""Build the Revival server CSV without reserializing the upstream fields."""
import argparse
import codecs
import csv
import io
import json
import os
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile
import unicodedata

TOOLS = Path(__file__).resolve().parent
DATA = TOOLS / "supplement_data"
DESTINATION = DATA / "server_texts_zh_hant"
UPSTREAM = Path(
    os.environ.get("DDON_DIXDROS_CSV")
    or (TOOLS.parents[1] / "DDON_Translation_Dixdros" / "Traditional Chinese" / "server_texts.csv")
)
EXPECTED_ROWS = 465
HEADER = ["id", "japanese", "english", "translation"]

# Keep spans in bytes: quoted upstream fields can contain commas, doubled quotes and CRLF.
CSV_FIELD = rb'(?:"(?:[^"]|"")*"|[^,"\r\n]*)'
CSV_RECORD = re.compile(
    rb"(?P<fixed>(?:" + CSV_FIELD + rb",){3})"
    rb"(?P<translation>" + CSV_FIELD + rb")(?P<ending>\r\n|\n|\r|\Z)"
)
PRINTF_TOKEN = r"%(?:\d+\$)?[-+ #0]*(?:\d+|\*)?(?:\.(?:\d+|\*))?[hlLzjt]{0,2}[diouxXeEfFgGcrsaApn%]"
ENGINE_TOKEN = r"<[^<>\r\n]+>|\{[^{}\r\n]+\}|" + PRINTF_TOKEN + r"|\\[nrt]"
SEMANTIC_MARKS = "「」【】《》『』（）［］〈〉〔〕＜＞"
FORMAT_TOKEN = re.compile(ENGINE_TOKEN + "|[" + SEMANTIC_MARKS + "]")
ENGINE_TOKEN_RE = re.compile(ENGINE_TOKEN)


def parse_csv(data):
    decoded = data.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(decoded, newline=""), strict=True))
    if not rows or rows[0] != HEADER:
        raise ValueError("CSV header must be id,japanese,english,translation")
    if any(len(row) != len(HEADER) for row in rows):
        raise ValueError("CSV records must each have four fields")

    bom = codecs.BOM_UTF8 if data.startswith(codecs.BOM_UTF8) else b""
    position = len(bom)
    records = []
    for _ in rows:
        record = CSV_RECORD.match(data, position)
        if record is None or record.end() == position:
            raise ValueError(f"Cannot identify the CSV record at byte {position}")
        records.append(record)
        position = record.end()
    if position != len(data):
        raise ValueError(f"Unparsed CSV bytes at offset {position}")
    return bom, rows, records


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate key in translations JSON: {key}")
        result[key] = value
    return result


def format_sequence(value):
    positioned = [(match.start(), match.group()) for match in FORMAT_TOKEN.finditer(value)]
    positioned.extend(
        (offset, ch) for offset, ch in enumerate(value)
        if ch not in "\r\n" and unicodedata.category(ch) in {"Cc", "Cf"}
    )
    return [token for _, token in sorted(positioned)]


def line_width(line):
    visible = ENGINE_TOKEN_RE.sub("", line)
    return sum(2 if unicodedata.east_asian_width(ch) in {"W", "F", "A"} else 1 for ch in visible)


def item_info_width_limit():
    # Upstream gmd.csv has a repeated MsgJp header. MsgEn at index 3 is the community Chinese.
    with (TOOLS / "cache" / "gmd.csv").open(encoding="utf-8-sig", newline="") as handle:
        return max(
            line_width(line)
            for row in csv.reader(handle)
            if len(row) >= 8 and row[4].lower().endswith(r"\item_info.gmd")
            for line in row[3].splitlines()
        )


def validate(rows, translations):
    ids = [row[0] for row in rows]
    if len(ids) != EXPECTED_ROWS or len(set(ids)) != EXPECTED_ROWS:
        raise ValueError(f"Expected {EXPECTED_ROWS} unique IDs, found {len(set(ids))}/{len(ids)}")
    if set(ids) != set(translations):
        missing = sorted(set(ids) - translations.keys())
        extra = sorted(translations.keys() - set(ids))
        raise ValueError(f"Translation IDs differ: missing {missing!r}, extra {extra!r}")

    codepoints = set(json.loads((DATA / "font_charset.json").read_text(encoding="utf-8-sig"))["codepoints"])
    if len(codepoints) != 7269:
        raise ValueError(f"Expected 7269 font codepoints, found {len(codepoints)}")
    limit = item_info_width_limit()
    problems = []
    differences = 0
    runtime_differences = 0
    for index, (ident, japanese, english, original) in enumerate(rows, 1):
        if original:
            problems.append(f"Row {index}: upstream translation is no longer empty")
        value = translations[ident]
        if not isinstance(value, str) or not value.strip():
            problems.append(f"Row {index}: empty translation ({ident})")
            continue
        source = japanese or english
        missing_glyphs = {
            ch for ch in value
            if ord(ch) not in codepoints
            and ch not in "\r\n"
            and not (unicodedata.category(ch) in {"Cc", "Cf"} and ch in source)
        }
        if missing_glyphs:
            missing = ", ".join(f"{ch!r} U+{ord(ch):04X}" for ch in sorted(missing_glyphs))
            problems.append(f"Row {index}: missing glyphs {missing}")
        # The two references sometimes move placeholders or use different delimiters.
        # Keep the exact Japanese sequence, including the case of color tokens.
        expected = format_sequence(source)
        if expected != format_sequence(english):
            differences += 1
        if ENGINE_TOKEN_RE.findall(source) != ENGINE_TOKEN_RE.findall(english):
            runtime_differences += 1
        actual = format_sequence(value)
        if actual != expected:
            problems.append(f"Row {index}: expected format sequence {expected!r}, got {actual!r}")
        if "\\00_message\\quest\\" in ident.lower() and "%" in ENGINE_TOKEN_RE.sub("", value):
            problems.append(f"Row {index}: use full-width ％ for literal percentages in quest text")
        if r"\item_info.gmd|" in ident.lower():
            width = max(map(line_width, value.splitlines()))
            if width > limit:
                problems.append(f"Row {index}: item_info line width {width} exceeds {limit}")
    if problems:
        raise ValueError("\n".join(problems))
    return limit, differences, runtime_differences


def csv_cell(value):
    stream = io.StringIO(newline="")
    csv.writer(stream, lineterminator="\r\n").writerow([value])
    return stream.getvalue()[:-2].encode("utf-8")


def build(upstream, translation_file, output):
    bom, rows, records = parse_csv(upstream.read_bytes())
    translations = json.loads(
        translation_file.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object
    )
    if not isinstance(translations, dict):
        raise ValueError("translations.json must be an object keyed by upstream ID")
    limit, differences, runtime_differences = validate(rows[1:], translations)

    parts = [bom, records[0].group()]
    for row, record in zip(rows[1:], records[1:], strict=True):
        parts.extend((record["fixed"], csv_cell(translations[row[0]]), record["ending"]))
    result = b"".join(parts)
    out_bom, out_rows, out_records = parse_csv(result)
    if (
        out_bom != bom
        or out_records[0].group() != records[0].group()
        or [(r["fixed"], r["ending"]) for r in out_records]
        != [(r["fixed"], r["ending"]) for r in records]
        or out_rows[1:] != [[*r[:3], translations[r[0]]] for r in rows[1:]]
    ):
        raise ValueError("CSV round trip changed upstream bytes or translated values")

    output.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=output.parent, prefix=output.name + ".", delete=False) as handle:
        temp_path = Path(handle.name)
    try:
        temp_path.write_bytes(result)
        os.replace(temp_path, output)
    finally:
        temp_path.unlink(missing_ok=True)
    print("465/465 | 0 越界 | 0 标签不一致 | 0 空译文")
    print("BOM、表头、ID/JP/EN 原始字节及记录换行全部一致")
    print(f"item_info 原汉化最大行宽 {limit}（半角单位），0 超宽")
    print(f"日英格式序列不同 {differences} 行（其中运行时标签 {runtime_differences} 行），按日文校验")
    print(f"输出 {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, default=UPSTREAM)
    parser.add_argument("--translations", type=Path, default=DESTINATION / "translations.json")
    parser.add_argument("--output", type=Path, default=DESTINATION / "server_texts.csv")
    args = parser.parse_args()
    try:
        if args.output.resolve() in {args.upstream.resolve(), args.translations.resolve()}:
            raise ValueError("Output must differ from both inputs")
        build(args.upstream, args.translations, args.output)
    except (ValueError, OSError, csv.Error) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
