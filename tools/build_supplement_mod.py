#!/usr/bin/env python3
"""Validate translation batches and build the DDON Revival supplement mod."""

import argparse
import csv
import io
import json
import os
import re
import shutil
import struct
import sys
import tempfile
import unicodedata
import zipfile
import zlib
from pathlib import Path

from build_jpn24_font import (
    ALIAS_MAP_NAME, FONT_STATS_NAME, Gfd, alias_requirements, ensure_utf8_stdio,
    sha256, validate_tex, verify_alias_gfd,
)


BROKEN_VALUES = {"#NAME?", "#VALUE!", "#REF!", "#ERROR!", "#N/A"}
LEGACY_TOKEN_RE = re.compile(r"<[^>]+>|%[0-9.]*[sdifuxYmd]")
TOKEN_RE = re.compile(
    r"<[^<>\r\n]+>|\\[nr]|\{[A-Za-z_][A-Za-z_0-9]*\}|"
    r"%%|%(?:\d+\$)?[-+#0]*(?:\d+|\*)?(?:\.(?:\d+|\*))?"
    r"(?:hh|ll|[hlLzjt])?[diuoxXfFeEgGaAcspnYmd]"
)
BATCH_FILES = {
    "a": "batch_a_custom_new.json",
    "b": "batch_b_pwtlk_restore.json",
    "c": "batch_c_name_errors.json",
    "d": "batch_d_residual_ui_items.json",
    "e": "batch_e_server_archives.json",
    "f": "batch_f_missing_chars.json",
    "g": "batch_g_mixed_cleanup.json",
    "h": "batch_h_legacy_char_restore.json",
}
ALL_BATCHES = ",".join(BATCH_FILES)
REF_BATCHES = ("d", "f", "g", "h")
OBSOLETE_MODS = ("zh-hant-font", "zh-hant-supplement")
CSV_HEADER = [
    "#Index", "Key", "MsgJp", "MsgEn", "GmdPath", "ArcPath", "ArcName", "ReadIndex"
]
FONT_ENTRIES = {
    r"ui\00_font\ddo_font_jpn_win_00_ID_HQ": {
        "zip_path": "files/gui_cmn/ddo_font_jpn_win_00_ID_HQ.241F5DEB",
        "dst": r"ui\00_font\ddo_font_jpn_win_00_ID_HQ.tex",
        "expected_type": 0x241F5DEB,
    },
    r"ui\00_font\ddo_font_jpn_win": {
        "zip_path": "files/gui_cmn/ddo_font_jpn_win.2D462600",
        "dst": r"ui\00_font\ddo_font_jpn_win.gfd",
        "expected_type": 0x2D462600,
    },
}
# Each font set replaces only its GFD and page 00. The other atlas pages
# stay in the archive and must match the atlas layout used to build the GFD.
FONT_LAYOUTS = {
    "gui_cmn": ("ddo_font_jpn_win", 32, 10),
    "ddo_font_jpn": ("ddo_font_jpn", 24, 5),
    "ddo_font_jpn_win_9p": ("ddo_font_jpn_win", 32, 9),
}
WIN_9P_ARCS = {"stage/st0151/st0151.arc"}
MANIFEST = {
    "name": "Traditional Chinese Pack",
    "author": "DDON-translation community + supplement",
    "group": "zh-hant-pack",
    "shortName": "繁中完整包",
    "shortNames": {
        "en": "ZH-Hant Full",
        "zh-Hans": "繁中完整包",
        "zh-Hant": "繁中完整包",
    },
    "names": {
        "en": "Traditional Chinese Font & Full Supplement",
        "zh-Hans": "繁体中文字库 + 全量补全汉化",
        "zh-Hant": "繁體中文字庫 + 全量補全漢化",
    },
    "groupNames": {
        "en": "Traditional Chinese Pack",
        "zh-Hans": "繁体中文完整汉化包",
        "zh-Hant": "繁體中文完整漢化包",
    },
    "groupDescriptions": {
        "en": "Includes the main 32px font, 24px shop and UI font, 9-page compatible font, and all Season 3.1 supplemental translations (Batches A–H).",
        "zh-Hans": "包含 32px 主字库、商店和界面用 24px 字库、9 页兼容字库，以及 S3.1 的 A–H 全量补全译文。",
        "zh-Hant": "包含 32px 主字庫、商店和介面用 24px 字庫、9 頁相容字庫，以及 S3.1 的 A–H 全量補全譯文。",
    },
    "arcs": [
        {
            "arc": None,
            "actions": [
                {
                    "action": "packGmd",
                    "gmd": "gmd_supplement.csv",
                    "romLang": "English",
                }
            ],
        },
    ],
}


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--batches", default=ALL_BATCHES,
        help=f"comma-separated subset of {ALL_BATCHES} (default: all)",
    )
    parser.add_argument(
        "--validate-only", action="store_true",
        help="validate without writing CSV or ZIP outputs",
    )
    parser.add_argument(
        "--install-appdata", action="store_true",
        help="copy the ZIP to the Revival mods directory and enable it in mods.json",
    )
    parser.add_argument(
        "--appdata-dir", type=Path,
        help="override the DdonRevival application-data directory",
    )
    return parser.parse_args()


def selected_batches(raw):
    values = [value.strip().lower() for value in raw.split(",") if value.strip()]
    invalid = sorted(set(values) - set(BATCH_FILES))
    if invalid or not values:
        detail = ", ".join(invalid) if invalid else "(empty selection)"
        raise ValueError("invalid --batches value: " + detail)
    return list(dict.fromkeys(values))


def load_json(path):
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def source_for(record):
    return record.get("source_text") or record.get("jp_text") or ""


def has_stray_controls(source, target):
    # Treat CRLF as one line break. A bare CR is only valid if it is in the source.
    source_controls = {
        ch for ch in source.replace("\r\n", "\n")
        if unicodedata.category(ch) in {"Cc", "Cf"}
    }
    return any(
        ch != "\n" and unicodedata.category(ch) in {"Cc", "Cf"} and ch not in source_controls
        for ch in target.replace("\r\n", "\n")
    )


def reviewed_tag_sequence(record):
    """Correct five malformed JP sequences only at their audited archive positions."""
    tokens = TOKEN_RE.findall(record["jp_text"])
    refs = list(expand_record("d", record))
    if len(refs) != 1:
        return tokens
    arc, gmd, index, key, read = identity(refs[0])
    if (arc == r"\skill\normal_skill_data_05.arc"
            and gmd == r"ui\00_message\skill\normal_skill_command_05.gmd"
            and index == read and read in (2, 3) and key == f"NORMAL_SKILL_COMMAND_05_{70 + read}"
            and tokens == ["<PADM>", "<KC ATTACK2>", "<KEYM>", "<KC ATTACK2>", "</KEYM>",
                           "<PADM>", "<KC ATTACK2>", "<KEYM>", "<KC ATTACK1>", "<KC ATTACK2>"]):
        return tokens + ["</KEYM>"]
    gold = ["<COL ffdc78>", "</COL>"]
    if (arc, gmd, index, key, read) == (
            r"\tguide\tutorial_guide_238.arc", r"ui\00_message\tutorial_guide\steps\tutorial_guide_step238.gmd",
            0, "TUTORIAL_STEP_379", 0) and tokens == gold * 2 + ["</COL>"] + gold:
        return gold * 3
    if (arc, gmd, index, key, read) == (
            r"\tguide\tutorial_guide_317.arc", r"ui\00_message\tutorial_guide\steps\tutorial_guide_step317.gmd",
            0, "TUTORIAL_STEP_498", 0) and tokens == ["<COL 78f5ff>", "</COL>"] + gold * 2 + [gold[0]] * 2:
        return tokens[:-1] + ["</COL>"]
    if (arc, gmd, index, key, read) == (
            r"\quest\q10320701.arc", r"ui\00_message\quest\q10320701.gmd",
            0, "", 9) and tokens == ["<COL ff2600>", "<COL ff2600>", "</COL>"]:
        return tokens[1:]
    return tokens


def validate_record(batch, record, charset):
    errors = []
    entry_id = str(record.get("id", "<unknown>"))
    gmd_path = str(record.get("gmd_path", "<unknown>"))
    prefix = f"{entry_id} [{gmd_path}]"
    zh_text = record.get("zh_text")
    if not isinstance(zh_text, str) or not zh_text.strip() or zh_text.strip() in BROKEN_VALUES:
        errors.append(f"EMPTY/BROKEN {prefix}: zh_text is empty or invalid")
        return errors

    missing = sorted({ch for ch in zh_text if ord(ch) >= 0x80 and ord(ch) not in charset})
    for ch in missing:
        errors.append(f"FONT {prefix}: {ch} U+{ord(ch):04X}")

    if batch == "d" and record.get("reason") == "tag_mismatch":
        expected = reviewed_tag_sequence(record)
        actual = TOKEN_RE.findall(zh_text)
        if actual != expected:
            errors.append(f"TAG {prefix}: expected {expected!r}, got {actual!r}")
    elif batch not in ("f", "g"):
        source_tokens = sorted(LEGACY_TOKEN_RE.findall(source_for(record)))
        jp_tokens = sorted(LEGACY_TOKEN_RE.findall(record.get("jp_text") or ""))
        translated_tokens = sorted(LEGACY_TOKEN_RE.findall(zh_text))
        matches_source = translated_tokens == source_tokens
        matches_jp = bool(record.get("jp_text")) and translated_tokens == jp_tokens
        if not (matches_source or matches_jp):
            expected_tokens = jp_tokens if len(jp_tokens) > len(source_tokens) else source_tokens
            errors.append(
                f"TAG {prefix}: expected {expected_tokens!r}, got {translated_tokens!r}"
            )

    # Custom quest dialogue uses ％ for literal percentages. Keep printf tokens intact.
    if batch == "e" and "\\quest\\" in gmd_path.lower() and "%" in TOKEN_RE.sub("", zh_text):
        errors.append(f"TAG {prefix}: use full-width ％ for literal percentages in quest text")

    if has_stray_controls(source_for(record), zh_text):
        errors.append(f"CONTROL {prefix}: stray control character in zh_text")
    return errors


def check_format_repair(source, jp, repair, decorations, ref=None):
    start = repair["offset"]
    before, after = repair["before"], repair["after"]
    if before == "" and "left_context" in repair:
        # A wholly missing token has no misspelling to match. Pin its insertion
        # to the preceding text in the source after earlier repairs were applied.
        context = repair["left_context"]
        if (not context or not len(context) <= start <= len(source)
                or source[start - len(context):start] != context
                or TOKEN_RE.findall(source).count(after) >= TOKEN_RE.findall(jp).count(after)):
            raise ValueError(f"Unverified token insertion: {repair!r}")
        return source[:start] + after + source[start:]
    if not before or start < 0 or source[start:start + len(before)] != before:
        raise ValueError(f"Restoration source does not match: {repair!r}")
    jp_tokens = TOKEN_RE.findall(jp)
    # Both the original tutorial and the translation have an orphan end tag.
    # Keep the shared dodge key visible in both keyboard and controller modes.
    if before == "</KEYM>" and after == "":
        if (ref != (r"\tguide\tutorial_guide_169.arc",
                    r"ui\00_message\tutorial_guide\steps\tutorial_guide_step169.gmd",
                    1, "TUTORIAL_STEP_344", 1)
                or jp_tokens != ["<KC AVOID>", "</KEYM>"]
                or TOKEN_RE.findall(source) != jp_tokens):
            raise ValueError(f"Unexpected input-mode tag removal: {repair!r}")
    elif before in decorations:
        japanese, translated = decorations[before]
        if japanese not in jp or after != translated or before in jp_tokens:
            raise ValueError(f"Decorative text lacks Japanese evidence: {repair!r}")
    elif after not in jp_tokens:
        raise ValueError(f"Restored token absent from Japanese source: {repair!r}")
    elif before in jp_tokens:
        raise ValueError(f"Intact source token was changed: {repair!r}")
    return source[:start] + after + source[start + len(before):]


def index_g_repairs(audit):
    repairs = {}
    for item in audit["runtime_and_decorative_repairs"]:
        ref = tuple(item["identity"])
        if ref in repairs or not item["repaired_spellings"]:
            raise ValueError(f"Invalid duplicate or empty restoration log: {ref!r}")
        repairs[ref] = item["repaired_spellings"]
    return repairs


def expand_record(batch, record):
    common = {
        "index": record.get("index", 0),
        "key": record.get("key", ""),
        "msg_jp": record.get("jp_text") or record.get("source_text") or "",
        "msg_en": record.get("zh_text", ""),
        "gmd_path": record.get("gmd_path", ""),
        "read_index": record.get("read_index", 0),
    }
    if batch in ("a", "b", "e"):
        refs = [{"arc_path": record.get("arc_path", ""), "arc_name": record.get("arc_name", "")}]
    elif batch == "c":
        refs = record.get("arcs", [])
    elif batch in REF_BATCHES:
        refs = record.get("refs", [])
    else:
        raise ValueError(f"Unknown batch {batch!r}")

    for ref in refs:
        row = dict(common)
        row["arc_path"] = ref.get("arc_path", "")
        row["arc_name"] = ref.get("arc_name", "")
        if batch in REF_BATCHES:
            row["index"] = ref.get("index", 0)
            row["key"] = ref.get("key", "")
            row["read_index"] = ref.get("read_index", 0)
        yield row


def identity(row):
    return (
        row["arc_path"].lower(), row["gmd_path"].lower(), int(row["index"]),
        row["key"], int(row["read_index"]),
    )


def validate_batches(data_dir, batches, charset):
    loaded = {batch: load_json(data_dir / BATCH_FILES[batch]) for batch in batches}
    repairs = index_g_repairs(load_json(data_dir / "batch_g_audit.json")) if "g" in batches else {}
    decorations = (
        load_json(data_dir.parent / "mixed_cleanup_rules.json")["decorative_labels"]
        if repairs else {}
    )
    used_repairs = set()
    rows = {}
    counts = {batch: 0 for batch in batches}
    errors = []
    for batch, records in loaded.items():
        for record in records:
            problems = validate_record(batch, record, charset)
            errors.extend(problems)
            if problems:
                continue
            expanded = list(expand_record(batch, record))
            if not expanded:
                errors.append(f"EMPTY/BROKEN {record['id']}: no archive references")
            for row in expanded:
                ref = identity(row)
                previous = rows.get(ref)
                if previous is not None:
                    kind = "DUPLICATE" if previous["msg_en"] == row["msg_en"] else "CONFLICT"
                    errors.append(f"{kind} {record['id']}: {ref!r}")
                    continue
                if batch in ("f", "g"):
                    expected = record["source_text"]
                    if batch == "g" and ref in repairs:
                        used_repairs.add(ref)
                        try:
                            for repair in repairs[ref]:
                                expected = check_format_repair(expected, record["jp_text"], repair, decorations, ref)
                            if any("left_context" in repair for repair in repairs[ref]):
                                if TOKEN_RE.findall(expected) != TOKEN_RE.findall(record["jp_text"]):
                                    raise ValueError("Inserted tokens do not reconstruct the Japanese sequence")
                        except ValueError as error:
                            errors.append(f"TAG {record['id']} {ref!r}: {error}")
                            continue
                    expected_tokens = TOKEN_RE.findall(expected)
                    actual_tokens = TOKEN_RE.findall(row["msg_en"])
                    if actual_tokens != expected_tokens:
                        errors.append(f"TAG {record['id']} {ref!r}: expected {expected_tokens!r}, got {actual_tokens!r}")
                rows[ref] = row
                counts[batch] += 1
    for ref in sorted(repairs.keys() - used_repairs):
        errors.append(f"TAG Batch G audit points to a missing reference: {ref!r}")
    ordered = [rows[ref] for ref in sorted(rows, key=lambda ref: tuple(map(str, ref)))]
    return loaded, ordered, counts, errors


def csv_row(row):
    return [
        str(row["index"]), row["key"], row["msg_jp"], row["msg_en"],
        row["gmd_path"], row["arc_path"], row["arc_name"], str(row["read_index"]),
    ]


def normalize_asset_path(path):
    return path.replace("\\", "/").strip("/").lower()


def load_duplicate_key_groups(data_dir):
    """Load the portable list of ARC, GMD and case-sensitive Key groups."""
    return {
        (normalize_asset_path(group["arc_path"]), normalize_asset_path(group["gmd_path"]), group["key"])
        for group in load_json(data_dir / "duplicate_key_groups.json")
    }


def pack_csv_row(row, dup_keys):
    values = csv_row(row)
    group = (normalize_asset_path(row["arc_path"]), normalize_asset_path(row["gmd_path"]), row["key"])
    if group in dup_keys:
        # A blank Key forces GmdActions.Pack to match this row by ReadIndex.
        values[1] = ""
    return values


def pack_csv_rows(rows, dup_keys):
    return [pack_csv_row(row, dup_keys) for row in rows]


def validate_pack_csv_rows(rows, dup_keys):
    seen_indices = set()
    for _, key, _, _, gmd_path, arc_path, _, read_index in rows:
        gmd = (normalize_asset_path(arc_path), normalize_asset_path(gmd_path))
        slot = (*gmd, int(read_index))
        if slot in seen_indices:
            raise ValueError(f"Duplicate pack CSV ReadIndex: {slot!r}")
        if key and (*gmd, key) in dup_keys:
            raise ValueError(f"Duplicate Key leaked into pack CSV: {(*gmd, key)!r}")
        seen_indices.add(slot)


def write_csv(handle, rows):
    writer = csv.writer(handle, quoting=csv.QUOTE_MINIMAL, lineterminator="\n")
    writer.writerow(CSV_HEADER)
    writer.writerows(rows)


def load_main_font(root_dir):
    arc_candidates = [
        root_dir / "tools" / "cache" / "gui_cmn.arc",
        Path.home() / "Downloads" / "gui_cmn.arc",
    ]
    for arc_path in arc_candidates:
        if not arc_path.is_file():
            continue
        data = arc_path.read_bytes()
        if len(data) < 8 or data[:4] != b"ARC\x00":
            continue
        ver, count = struct.unpack_from("<HH", data, 4)
        if ver != 7:
            continue
        found = {}
        off = 8
        for _ in range(count):
            name = data[off : off + 64].split(b"\x00", 1)[0].decode("ascii", errors="replace")
            type_hash, zsize, raw_flags, foff = struct.unpack_from("<IIII", data, off + 64)
            if name in FONT_ENTRIES and type_hash == FONT_ENTRIES[name]["expected_type"]:
                raw = zlib.decompress(data[foff : foff + zsize])
                if len(raw) == (raw_flags & 0x1FFFFFFF):
                    found[FONT_ENTRIES[name]["zip_path"]] = raw
            off += 80
        if len(found) == len(FONT_ENTRIES):
            return found

    old_font_zip = root_dir / "zh-hant-font.zip"
    if old_font_zip.is_file():
        with zipfile.ZipFile(old_font_zip, "r") as zf:
            return {spec["zip_path"]: zf.read(spec["zip_path"]) for spec in FONT_ENTRIES.values()}

    raise FileNotFoundError("Could not locate Traditional Chinese font payloads in gui_cmn.arc or zh-hant-font.zip")


def font_sources(folder):
    name, _, _ = FONT_LAYOUTS[folder]
    return {
        f"{name}.gfd": f"files/{folder}/{name}.2D462600",
        f"{name}_00_ID_HQ.tex": f"files/{folder}/{name}_00_ID_HQ.241F5DEB",
    }


def font_targets(data_dir):
    audit = load_json(data_dir / "rom_font_audit.json")["font_arcs"]
    targets = {"gui_cmn": ["ui/gui_cmn.arc"]}
    for folder in ("ddo_font_jpn", "ddo_font_jpn_win_9p"):
        name, size, pages = FONT_LAYOUTS[folder]
        gfd_path = f"ui\\00_font\\{name}"
        atlas_paths = {f"{gfd_path}_{page:02d}_ID_HQ" for page in range(pages)}
        signatures = set()
        paths = []
        for item in audit:
            arc = item["arc"].replace("\\", "/")
            if folder == "ddo_font_jpn":
                if not arc.startswith("ui/"):
                    continue
            elif arc not in WIN_9P_ARCS:
                continue
            for gfd in item["gfds"]:
                if (gfd["arc_path"], gfd["font_size"], gfd["page_count"]) != (gfd_path, size, pages):
                    continue
                atlases = {
                    tex["arc_path"]: tex["sha256"]
                    for tex in item["font_texs"] if tex["arc_path"] in atlas_paths
                }
                if atlases.keys() != atlas_paths:
                    raise ValueError(f"Incomplete {folder} atlas set in the ROM audit: {arc}")
                signatures.add((gfd["sha256"], tuple(sorted(atlases.items()))))
                paths.append(arc)
        if folder == "ddo_font_jpn" and len({arc.lower() for arc in paths}) != 30:
            raise ValueError("ROM audit must identify all 30 game UI archives for ddo_font_jpn")
        if folder == "ddo_font_jpn_win_9p" and set(paths) != WIN_9P_ARCS:
            raise ValueError("ROM audit is missing a managed 9-page ddo_font_jpn_win archive")
        if len(signatures) != 1 or len(paths) != len({arc.lower() for arc in paths}):
            raise ValueError(f"Unexpected duplicate or incompatible atlas variants for {folder}")
        targets[folder] = sorted(paths, key=str.lower)
    return targets


def make_manifest(targets):
    arcs = list(MANIFEST["arcs"])
    for folder, paths in targets.items():
        actions = [
            {"action": "replace", "src": source, "dst": f"ui\\00_font\\{filename}"}
            for filename, source in font_sources(folder).items()
        ]
        arcs.extend({"arc": path, "actions": actions} for path in paths)
    return {**MANIFEST, "arcs": arcs}


def load_font_payloads(root_dir, data_dir):
    payloads = load_main_font(root_dir)
    font_root = data_dir / "fonts"
    main_gfd = font_sources("gui_cmn")["ddo_font_jpn_win.gfd"]
    report = load_json(font_root / FONT_STATS_NAME)
    if sha256(payloads[main_gfd]) != report["main_source_gfd_sha256"]:
        raise ValueError("Cached gui_cmn.arc GFD changed; rebuild the alias fonts with build_jpn24_font.py")
    payloads[main_gfd] = (font_root / "ddo_font_jpn_win" / "ddo_font_jpn_win.gfd").read_bytes()
    for folder in ("ddo_font_jpn", "ddo_font_jpn_win_9p"):
        for filename, source in font_sources(folder).items():
            payloads[source] = (font_root / folder / filename).read_bytes()
    return payloads


def validate_font_payloads(payloads, charset, data_dir):
    if 0x8C93 not in charset:
        raise ValueError("font_charset.json must include 貓 U+8C93")
    font_root = data_dir / "fonts"
    aliases, required = alias_requirements(load_json(font_root / ALIAS_MAP_NAME), charset)
    stats = load_json(font_root / FONT_STATS_NAME)["fonts"]
    checked = {}
    for folder, (name, size, pages) in FONT_LAYOUTS.items():
        sources = font_sources(folder)
        gfd_data = payloads[sources[f"{name}.gfd"]]
        gfd = Gfd.parse(gfd_data)
        if (gfd.font_size, gfd.page_count) != (size, pages):
            raise ValueError(f"{folder}: expected {size}px and {pages} GFD pages")
        if any(glyph.page >= pages for glyph in gfd.records):
            raise ValueError(f"{folder}: GFD glyph points outside the atlas set")
        tex = payloads[sources[f"{name}_00_ID_HQ.tex"]]
        try:
            coverage = verify_alias_gfd(gfd, aliases, {**required, "base_charset": charset}, stats[folder])
            if sha256(gfd_data) != stats[folder]["sha256_gfd"]:
                raise ValueError("GFD SHA256 differs from the alias build")
            validate_tex(tex)
            if sha256(tex) != stats[folder]["sha256_tex"]:
                raise ValueError("TEX SHA256 differs from the audited atlas")
        except ValueError as error:
            raise ValueError(f"{folder}: {error}") from error
        checked[folder] = (len(gfd.records), coverage)
    return checked


def write_zip(path, packed_rows, manifest, font_payloads):
    csv_buffer = io.StringIO(newline="")
    write_csv(csv_buffer, packed_rows)
    tmp = path.with_suffix(".zip.tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        archive.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        archive.writestr("gmd_supplement.csv", csv_buffer.getvalue())
        for zpath, payload in font_payloads.items():
            archive.writestr(zpath, payload)
    tmp.replace(path)


def install_mod(zip_path, appdata_dir):
    mods_dir = appdata_dir / "mods"
    mods_path = appdata_dir / "mods.json"
    mods = load_json(mods_path) if mods_path.exists() else {}
    if not isinstance(mods, dict):
        raise ValueError(f"{mods_path} must contain a JSON object")
    for obsolete in OBSOLETE_MODS:
        mods.pop(obsolete, None)
    entry = mods.setdefault("zh-hant-pack", {})
    if not isinstance(entry, dict):
        raise ValueError(f"{mods_path}: zh-hant-pack must contain a JSON object")
    entry["Enabled"] = True
    entry.setdefault("Order", 50)
    mods_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="zh-hant-install-", dir=appdata_dir) as tmp:
        staged_zip = Path(tmp) / zip_path.name
        staged_mods = Path(tmp) / mods_path.name
        shutil.copy2(zip_path, staged_zip)
        staged_mods.write_text(json.dumps(mods, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        staged_zip.replace(mods_dir / zip_path.name)
        staged_mods.replace(mods_path)
    for obsolete in OBSOLETE_MODS:
        (mods_dir / f"{obsolete}.zip").unlink(missing_ok=True)


def main():
    ensure_utf8_stdio()
    args = parse_args()
    try:
        batches = selected_batches(args.batches)
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    if args.validate_only and args.install_appdata:
        print("ERROR: --validate-only cannot be combined with --install-appdata", file=sys.stderr)
        return 2

    tools_dir = Path(__file__).resolve().parent
    root_dir = tools_dir.parent
    data_dir = tools_dir / "supplement_data"
    charset = set(load_json(data_dir / "font_charset.json")["codepoints"])
    loaded, rows, row_counts, errors = validate_batches(data_dir, batches, charset)

    total = sum(len(records) for records in loaded.values())
    counts = dict.fromkeys(("FONT", "TAG", "CONTROL", "EMPTY/BROKEN", "CONFLICT", "DUPLICATE"), 0)
    for error in errors:
        counts[error.split(" ", 1)[0]] += 1
    print("Batches: " + ",".join(batches))
    for batch in batches:
        print(f"Batch {batch.upper()}: {len(loaded[batch])} groups / {row_counts[batch]} rows")
    print(f"Total entries: {total}")
    print(
        "Validation: "
        f"{counts['FONT']} font errors, {counts['TAG']} tag errors, "
        f"{counts['CONTROL']} control errors, "
        f"{counts['EMPTY/BROKEN']} empty/broken entries, "
        f"{counts['CONFLICT']} conflicts, {counts['DUPLICATE']} duplicates"
    )
    if errors:
        for error in errors:
            print("ERROR: " + error, file=sys.stderr)
        return 1

    try:
        dup_keys = load_duplicate_key_groups(data_dir)
        packed_rows = pack_csv_rows(rows, dup_keys)
        validate_pack_csv_rows(packed_rows, dup_keys)
    except (OSError, ValueError, KeyError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

    protected = sum(bool(row["key"]) and not packed[1] for row, packed in zip(rows, packed_rows))
    print(f"Expanded CSV rows: {len(rows)}")
    print(f"Pack CSV: {protected:,} duplicate-Key rows protected; 0 Key leaks, 0 duplicate ReadIndex values.")
    targets = font_targets(data_dir)
    font_payloads = load_font_payloads(root_dir, data_dir)
    validate_font_payloads(font_payloads, charset, data_dir)
    print(f"Font payloads: {len(FONT_LAYOUTS)} sets cover {len(charset):,} code points, including 貓 U+8C93.")
    for folder, paths in targets.items():
        print(f"Font targets: {folder} = {len(paths)} ARC(s)")
    if args.validate_only:
        print("Validation successful; no files written (--validate-only).")
        return 0

    csv_path = data_dir / "gmd_supplement.csv"
    zip_path = root_dir / "zh-hant-pack.zip"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        write_csv(handle, map(csv_row, rows))
    write_zip(zip_path, packed_rows, make_manifest(targets), font_payloads)
    print(f"Wrote: {csv_path}")
    print(f"Wrote: {zip_path}")
    for obsolete in OBSOLETE_MODS:
        (root_dir / f"{obsolete}.zip").unlink(missing_ok=True)

    if args.install_appdata:
        appdata_dir = args.appdata_dir
        if appdata_dir is None:
            local_appdata = os.environ.get("LOCALAPPDATA")
            if not local_appdata:
                print("ERROR: LOCALAPPDATA is not set; use --appdata-dir", file=sys.stderr)
                return 2
            appdata_dir = Path(local_appdata) / "DdonRevival"
        try:
            install_mod(zip_path, appdata_dir)
        except (OSError, ValueError) as error:
            print(f"ERROR: Could not install in {appdata_dir}: {error}", file=sys.stderr)
            return 1
        print(f"Installed and enabled in: {appdata_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
