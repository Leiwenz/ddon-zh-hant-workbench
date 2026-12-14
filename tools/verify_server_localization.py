"""Verify the reviewed server JSON against the full CSV plus the shipped overlay."""

import argparse
import csv
import io
import json
from pathlib import Path
import re
import zipfile


DATA = Path(__file__).resolve().parent / "supplement_data"
REVIEWED = DATA / "server_localization" / "zh-CN.json"
UPSTREAM = DATA.parents[2] / "DDON-translation"
PACK = DATA.parents[1] / "dist" / "DDON_Traditional_Chinese_Revival_launcher_mod.zip"
MAPPING = DATA / "mapping_zh_hant.json"
BAD_TERMS = re.compile(
    r"桑[徳德](?:福斯|部隊|軍)|雷特福斯|戰鬥機|盾式減速器|高音(?:七分音符|七重奏|塞普特)|高七度|"
    r"(?:獸族|靈體|魔族)剋星"
)


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def position(row):
    return row["GmdPath"], row["ArcName"], str(row["ReadIndex"])


def validate_server(doc):
    if (set(doc) != {"locale", "NotFound", "translations"}
            or doc["locale"] != "zh-CH" or doc["NotFound"] != "MISSING"):
        raise ValueError("Unexpected localization header")
    # Compare even the keys that Builder must leave untouched.
    audit = (DATA / "server_localization_audit.md").read_text(encoding="utf-8")
    reviewed = unique(re.findall(r"^\| (?:基础|扩展) \| `(\w+)` \| .* \| ([^|]+) \|$", audit, re.M))
    if len(reviewed) != 273 or reviewed != doc["translations"]:
        raise ValueError("Translations differ from the 273 reviewed values")
    font = set(read_json(DATA / "font_charset.json")["codepoints"])
    if len(font) != 7269:
        raise ValueError("Unexpected base font size")
    for key, value in reviewed.items():
        if not value.strip() or set(map(ord, value)) - font:
            raise ValueError(f"Empty translation or missing glyph: {key}")
        if BAD_TERMS.search(value) or re.search(r"\?\?|�|语言|当前|无效|环境|霊槍手|攻機", value):
            raise ValueError(f"Known mistranslation: {key}")


def apply_pack(rows):
    with zipfile.ZipFile(PACK) as archive:
        text = archive.read("gmd_supplement.csv").decode("utf-8-sig")
    seen = set()
    for row in csv.DictReader(io.StringIO(text, newline=""), strict=True):
        pos = position(row)
        if pos in rows:
            if pos in seen:
                raise ValueError(f"Ambiguous packed Builder location: {pos}")
            seen.add(pos)
            rows[pos] = row["MsgEn"]
    return len(seen)


def builder_value(entry, text):
    # CSV Translation mode only. Exact matches keep even trailing numbers.
    if entry["MatchType"] == "Exact":
        return text
    if entry["MatchType"] != "Normalized":
        raise ValueError(entry["MatchType"])
    text = re.sub(r"\s*(lv|lvl|level)\.?\s*\d+", "", text, flags=re.I)
    text = re.sub(r"\s*\+?\d+$", "", text)
    return re.sub(r"[＋+]+$", "", text).strip()


def reviewed_mapping(mapping, translations, rows):
    """Return only locations that reproduce the separately reviewed value.

    Use the resulting mapping with this exact CSV and the reviewed JSON as
    the Builder source. An omitted key keeps its source translation.
    """
    safe = {}
    held = {}
    for old_key, entry in mapping.items():
        key = old_key.replace("Impact", "Strike") if old_key not in translations else old_key
        if key in safe or key in held:
            raise ValueError(f"Ambiguous mapping for {key}")
        locations = entry["Locations"]
        if key.endswith("Slayer"):
            locations = [p for p in locations if p["GmdPath"] == r"ui\00_message\ui\parameter.gmd"]
        if not locations:
            raise ValueError(f"No appropriate location for {key}")
        # Never leave a fallback to an unrelated skill, title or piece of equipment.
        location = locations[0]
        value = builder_value(entry, rows[position(location)])
        if value != translations[key]:
            held[key] = value
        else:
            safe[key] = {**entry, "Locations": [location]}
    return safe, held


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, default=UPSTREAM)
    parser.add_argument("--csv", type=Path, help="Use this full CSV as-is, without layering dist")
    parser.add_argument("--write-mapping", action="store_true",
                        help="Write a Builder input outside the deployment directory")
    args = parser.parse_args()
    folder = args.upstream / "Server Localization files"
    mapping = read_json(folder / "mapping.json")
    doc = read_json(REVIEWED)
    validate_server(doc)
    translations = doc["translations"]
    if translations.keys() != read_json(folder / "ja-JP.json")["translations"].keys():
        raise ValueError("Japanese key set changed, review the new schema first")
    expected = set(read_json(folder / "en-US.json")["translations"])
    expected -= {"AvailableLocales", "CurrentLocale", "LocaleUpdated", "InvalidLocale"}
    needed = {position(p) for entry in mapping.values() for p in entry["Locations"]}
    rows = {}
    source = args.csv or args.upstream / "Traditional Chinese" / "gmd.csv"
    with source.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle, strict=True):
            pos = position(row)
            if pos in needed:
                if pos in rows and rows[pos] != row["MsgEn"]:
                    raise ValueError(f"Conflicting Builder input: {pos}")
                rows[pos] = row["MsgEn"]
    if needed - rows.keys():
        raise ValueError(f"Missing Builder positions: {sorted(needed - rows.keys())}")
    if not args.csv:
        print(f"Mapped locations overlaid from dist: {apply_pack(rows)}")
    safe, held = reviewed_mapping(mapping, translations, rows)
    if safe.keys() | held.keys() != expected:
        raise ValueError("Mapping and English schema disagree")
    print(f"Locations: {len(rows)} | safe: {len(safe)} | held: {len(held)} | "
          f"unmapped: {len(translations) - len(expected)}")
    if args.write_mapping:
        MAPPING.write_text(json.dumps(safe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    stored = read_json(MAPPING)
    if stored != safe:
        raise ValueError("Stale mapping_zh_hant.json, review the CSV and regenerate with --write-mapping")
    rebuilt = translations.copy()
    for key, entry in stored.items():
        location, = entry["Locations"]
        rebuilt[key] = builder_value(entry, rows[position(location)])
    if rebuilt != translations:
        raise ValueError("Builder round-trip changed the reviewed translations")
    print(f"{MAPPING.name}: {len(stored)} keys, 0 mapping differences")
    print(f"{REVIEWED.name} ({doc['locale']}): {len(rebuilt)} keys, 0 differences, "
          "0 missing glyphs, 0 known mistranslations")


if __name__ == "__main__":
    main()
