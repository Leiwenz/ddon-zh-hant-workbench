#!/usr/bin/env python3
"""Sync the upstream Traditional Chinese table and install the unified Revival mod."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
import zlib
from pathlib import Path
from typing import Dict, Iterable, Tuple

from build_jpn24_font import ensure_utf8_stdio
from build_supplement_mod import (
    ALL_BATCHES, BATCH_FILES, CSV_HEADER, FONT_ENTRIES, OBSOLETE_MODS,
    font_sources, font_targets, load_duplicate_key_groups, load_json, make_manifest,
    pack_csv_rows, validate_batches, validate_font_payloads, validate_pack_csv_rows,
)

DEFAULT_ROOT = Path(__file__).resolve().parent.parent
GMD_URL = (
    "https://raw.githubusercontent.com/Sapphiratelaemara/DDON-translation/"
    "refs/heads/main/Traditional%20Chinese/gmd.csv"
)
GUI_ARC_URL = (
    "https://github.com/Sapphiratelaemara/DDON-translation/"
    "raw/refs/heads/main/Traditional%20Chinese/gui_cmn.arc"
)

SEASON31_CORE_FILES = [
    r"param\stage_map.smp",
    r"scr\st0100\etc\st0100.sta",
    r"ui\00_common\pspskill\pspskill.pssl",
    r"ui\00_param\achievement.acv",
    r"ui\01_hud\emTargetCursorOfs.tco",
    r"ui\03_warp\warpLocationList.wal",
]

SAMPLE_GMD_FILES = [
    r"ui\00_message\common\item_name.gmd",
    r"ui\00_message\enemy\enemy_name.gmd",
    r"ui\00_message\common\spot_name.gmd",
]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def validate_gmd_csv(path: Path) -> Tuple[bool, str]:
    if not path.is_file() or path.stat().st_size < 1_000_000:
        return False, f"missing or too small: {path}"
    try:
        with path.open("r", encoding="utf-8-sig", errors="replace", newline="") as f:
            reader = csv.reader(f)
            header = next(reader, None)
            if not header or len(header) < 4 or "Key" not in header or "MsgEn" not in header:
                return False, f"unexpected CSV header in {path}: {header}"
            zh_rows = 0
            en_rows = 0
            for idx, row in enumerate(reader):
                if idx >= 2000:
                    break
                if len(row) > 3:
                    val = row[3]
                    if any("\u4e00" <= c <= "\u9fff" for c in val):
                        zh_rows += 1
                    elif any("A" <= c <= "z" for c in val):
                        en_rows += 1
            if zh_rows < 200:
                return False, f"insufficient Chinese rows in first 2000 ({zh_rows} zh, {en_rows} en): {path}"
            return True, f"header ok, sample2000 zh={zh_rows}, en={en_rows}, size={path.stat().st_size:,}"
    except OSError as exc:
        return False, f"read error {path}: {exc}"


def parse_plain_arc_entries(arc_path: Path) -> Dict[str, Tuple[int, bytes]]:
    """Parse uncompressed/zlib entries from an unencrypted MT Framework ARC\\x00 v7 file."""
    data = arc_path.read_bytes()
    if len(data) < 8 or data[:4] != b"ARC\x00":
        raise ValueError(f"{arc_path} is not plain ARC\\x00 (magic={data[:4]!r})")
    ver, count = struct.unpack_from("<HH", data, 4)
    if ver != 7:
        raise ValueError(f"Unsupported ARC version {ver} in {arc_path}")
    entries: Dict[str, Tuple[int, bytes]] = {}
    off = 8
    for _ in range(count):
        if off + 80 > len(data):
            raise ValueError(f"Truncated ARC table in {arc_path}")
        name = data[off : off + 64].split(b"\x00", 1)[0].decode("ascii", errors="replace")
        type_hash, zsize, raw_flags, foff = struct.unpack_from("<IIII", data, off + 64)
        raw_size = raw_flags & 0x1FFFFFFF
        if name in FONT_ENTRIES:
            raw = zlib.decompress(data[foff : foff + zsize])
            if len(raw) != raw_size:
                raise ValueError(f"Size mismatch for {name}: got {len(raw)}, expected {raw_size}")
            entries[name] = (type_hash, raw)
        off += 80
    return entries


def validate_gui_arc_fonts(arc_path: Path) -> Tuple[bool, str, Dict[str, bytes]]:
    try:
        entries = parse_plain_arc_entries(arc_path)
    except Exception as exc:
        return False, str(exc), {}
    extracted: Dict[str, bytes] = {}
    for name, spec in FONT_ENTRIES.items():
        if name not in entries:
            return False, f"missing font entry {name} in {arc_path}", {}
        thash, raw = entries[name]
        if thash != spec["expected_type"]:
            return False, f"type mismatch for {name}: {hex(thash)}", {}
        if len(raw) < 1024:
            return False, f"suspicious font payload size {len(raw)} for {name}", {}
        extracted[name] = raw
    summary = ", ".join(
        f"{Path(k).name}={len(v):,}B({sha256_bytes(v)[:12]})" for k, v in extracted.items()
    )
    return True, summary, extracted


def download_to_file(url: str, dest: Path, timeout: int) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".tmp")
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "ddon-zh-sync/1.0 (+https://github.com/Sapphiratelaemara/DDON-translation)"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp, tmp.open("wb") as out:
        shutil.copyfileobj(resp, out, length=256 * 1024)
    tmp.replace(dest)


def acquire_asset(
    label: str,
    url: str,
    cache_path: Path,
    fallbacks: Iterable[Path],
    validator,
    offline: bool,
    timeout: int,
) -> Tuple[Path, str]:
    if not offline:
        try:
            print(f"[fetch] {label} <- {url}")
            download_to_file(url, cache_path, timeout=timeout)
            ok, msg = validator(cache_path)[:2]
            if ok:
                return cache_path, f"github ({msg})"
            print(f"[warn] downloaded {label} failed validation ({msg}), trying fallbacks...")
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            print(f"[warn] failed to fetch {label} from GitHub ({exc}), trying local fallbacks...")

    for cand in [cache_path, *fallbacks]:
        if cand.is_file():
            ok, msg = validator(cand)[:2]
            if ok:
                if cand != cache_path:
                    cache_path.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(cand, cache_path)
                return cache_path, f"fallback:{cand} ({msg})"
    raise RuntimeError(f"Could not acquire valid {label} from GitHub or local fallbacks.")


def ensure_settings_language(appdata_dir: Path) -> None:
    settings_json = appdata_dir / "settings.json"
    if settings_json.is_file():
        settings = json.loads(settings_json.read_text(encoding="utf-8-sig"))
        changed = False
        if settings.get("gameLanguage") != "Traditional Chinese":
            settings["gameLanguage"] = "Traditional Chinese"
            changed = True
        if settings.get("autoUpdateTranslation") is not True:
            settings["autoUpdateTranslation"] = True
            changed = True
        if changed:
            settings_json.write_text(
                json.dumps(settings, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )


def extract_arc_with_cli(cli_exe: Path, arc_path: Path, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    # Arrowgene CLI writes relative Logs/ next to its working directory, so run from Server/.
    proc = subprocess.run(
        [str(cli_exe), "client", str(arc_path), f"extract={out_dir}"],
        cwd=str(cli_exe.parent),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    extracted = out_dir / arc_path.name
    if proc.returncode != 0 or not extracted.is_dir():
        raise RuntimeError(
            f"CLI extract failed (rc={proc.returncode}): {proc.stdout}\n{proc.stderr}"
        )
    return extracted


def extract_arc_with_dll(dll_path: Path, arc_path: Path, out_dir: Path, members) -> Path:
    """Use a read-only stream and write requested members only into the temporary directory."""
    out_dir.mkdir(parents=True, exist_ok=True)
    ps1 = out_dir / "extract_readonly.ps1"
    ps1.write_text(r"""
param([string]$DllPath, [string]$ArcPath, [string]$OutRoot, [string]$Members)
$ErrorActionPreference = 'Stop'
[System.Reflection.Assembly]::LoadFrom($DllPath) | Out-Null
$paths = $Members.Split(';')
$search = [Arrowgene.Ddon.Client.ArcArchive+FileIndexSearch]::new()
$fs = [System.IO.File]::OpenRead($ArcPath)
try {
    $indices = [Arrowgene.Ddon.Client.ArcArchive]::IndexProbeStream($fs, $search)
    $wanted = New-Object System.Collections.Generic.List[Arrowgene.Ddon.Client.ArcArchive+FileIndex]
    foreach ($idx in $indices) {
        if ($paths -contains ($idx.ArcPath + '.' + $idx.Extension)) { $wanted.Add($idx) }
    }
    $fs.Position = 0
    foreach ($af in [Arrowgene.Ddon.Client.ArcArchive]::ReadFileStream($fs, $wanted)) {
        $target = Join-Path $OutRoot ($af.Index.ArcPath + '.' + $af.Index.Extension)
        [System.IO.Directory]::CreateDirectory((Split-Path -Parent $target)) | Out-Null
        [System.IO.File]::WriteAllBytes($target, $af.Data)
    }
} finally { $fs.Dispose() }
""", encoding="utf-8")
    subprocess.run(
        [
            shutil.which("pwsh.exe") or "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
            "-File", str(ps1), str(dll_path), str(arc_path), str(out_dir), ";".join(members),
        ],
        cwd=dll_path.parent,
        capture_output=True, encoding="utf-8", errors="replace", timeout=60, check=True,
    )
    return out_dir


def count_gmd_languages(gmd_path: Path) -> Tuple[int, int, int]:
    b = gmd_path.read_bytes()
    if len(b) < 40 or b[:4] != b"GMD\x00":
        return 0, 0, 0
    msg_sz = struct.unpack_from("<I", b, 32)[0]
    msgs = [s.decode("utf-8", errors="replace") for s in b[-msg_sz:].split(b"\x00")[:-1]]
    zh = sum(1 for s in msgs if any("\u4e00" <= c <= "\u9fff" for c in s))
    en = sum(
        1
        for s in msgs
        if s and not any("\u3040" <= c <= "\u9fff" for c in s) and any("A" <= c <= "z" for c in s)
    )
    return len(msgs), zh, en


def verify_pack(root, pack_zip):
    data_dir = root / "tools" / "supplement_data"
    charset = set(load_json(data_dir / "font_charset.json")["codepoints"])
    _, expected_rows, _, errors = validate_batches(data_dir, BATCH_FILES, charset)
    if errors:
        raise ValueError(f"Supplement source failed validation: {errors[0]}")
    dup_keys = load_duplicate_key_groups(data_dir)
    expected_packed_rows = pack_csv_rows(expected_rows, dup_keys)
    targets = font_targets(data_dir)
    expected_manifest = make_manifest(targets)
    payloads = {}
    with zipfile.ZipFile(pack_zip) as archive:
        expected_files = {"manifest.json", "gmd_supplement.csv"}
        expected_files.update(source for folder in targets for source in font_sources(folder).values())
        names = archive.namelist()
        if len(names) != len(expected_files) or set(names) != expected_files:
            raise ValueError(f"Unexpected ZIP inventory: {names!r}")
        manifest = json.loads(archive.read("manifest.json"))
        if manifest != expected_manifest:
            raise ValueError("Manifest differs from the audited ARC targets, actions or mod metadata")
        for folder in targets:
            for source in font_sources(folder).values():
                payloads[source] = archive.read(source)
        coverage_by_font = validate_font_payloads(payloads, charset, data_dir)
        with archive.open("gmd_supplement.csv") as stream:
            with io.TextIOWrapper(stream, encoding="utf-8", newline="") as decoded:
                rows = csv.reader(decoded)
                if next(rows, None) != CSV_HEADER:
                    raise ValueError("Unexpected supplement CSV header")
                packed_rows = list(rows)
        validate_pack_csv_rows(packed_rows, dup_keys)
        if packed_rows != expected_packed_rows:
            raise ValueError(f"Supplement CSV differs from the {len(expected_rows)} expanded A-H pack rows")

    protected = sum(bool(row["key"]) and not packed[1] for row, packed in zip(expected_rows, packed_rows))
    direct = {path.lower() for paths in targets.values() for path in paths}
    supplemental = {row["arc_path"].replace("\\", "/").strip("/").lower() for row in expected_rows}
    print(f"[OK] {pack_zip} ({pack_zip.stat().st_size:,} bytes) | {len(expected_rows):,} A-H CSV rows")
    print(f"[OK] Pack CSV: {protected:,} duplicate-Key rows protected; 0 Key leaks, 0 duplicate ReadIndex values.")
    print(f"[OK] Manifest: {len(direct)} direct font ARCs (1 main, 30 UI, 1 stage); "
          f"{len(supplemental):,} GMD ARCs; {len(direct | supplemental):,} unique ARCs total")
    for folder in targets:
        tex = next(source for filename, source in font_sources(folder).items() if filename.endswith(".tex"))
        count, coverage = coverage_by_font[folder]
        print(f"[OK] {folder}: {count:,} strictly increasing GFD records, TEX {len(payloads[tex]):,} bytes")
        print("     " + ", ".join(f"{name} {stat['covered']:,}/{stat['required']:,}"
                                   for name, stat in coverage.items()))
    return {spec["dst"]: sha256_bytes(payloads[spec["zip_path"]]) for spec in FONT_ENTRIES.values()}


def verify_current_main_arc(root, appdata_dir, font_hashes):
    server = root / "nativePC" / "Server"
    cli_exe = server / "Arrowgene.Ddon.Cli.exe"
    dll_path = server / "Arrowgene.Ddon.Client.dll"
    current = root / "nativePC" / "rom" / "ui" / "gui_cmn.arc"
    base = appdata_dir / "base" / "rom" / "ui" / "gui_cmn.arc"
    if not current.is_file():
        print(f"[WARN] Current ROM archive is unavailable: {current}")
        return True
    with tempfile.TemporaryDirectory(prefix="ddon_zh_verify_") as tmpdir:
        tmp = Path(tmpdir)
        try:
            # Keep CLI calls sequential, including the base comparison.
            cur_dir = extract_arc_with_cli(cli_exe, current, tmp / "cli_cur")
            base_dir = extract_arc_with_cli(cli_exe, base, tmp / "cli_base") if base.is_file() else None
            print("[OK] Current/base gui_cmn.arc read using Arrowgene.Ddon.Cli.exe")
        except (OSError, RuntimeError, subprocess.SubprocessError) as error:
            print(f"[INFO] Arrowgene CLI unavailable ({str(error).splitlines()[0]}); using read-only Client DLL")
            cur_dir = extract_arc_with_dll(
                dll_path, current, tmp / "dll_cur", [*SEASON31_CORE_FILES, *SAMPLE_GMD_FILES, *font_hashes],
            )
            base_dir = (
                extract_arc_with_dll(dll_path, base, tmp / "dll_base", SEASON31_CORE_FILES)
                if base.is_file() else None
            )
            print("[OK] Current/base gui_cmn.arc read using Arrowgene.Ddon.Client.dll")

        mismatched = []
        if base_dir is not None:
            for rel in SEASON31_CORE_FILES:
                local, original = cur_dir / rel, base_dir / rel
                if not local.is_file() or not original.is_file() or sha256_file(local) != sha256_file(original):
                    mismatched.append(rel)
            if mismatched:
                for rel in mismatched:
                    print(f"[FAIL] Season 3.1 data mismatch: {rel}")
            else:
                print(f"[OK] All {len(SEASON31_CORE_FILES)} Season 3.1 core data files in gui_cmn.arc match base intact.")
        else:
            print(f"[WARN] Base comparison unavailable: {base}")

        for rel in SAMPLE_GMD_FILES:
            total, zh, en = count_gmd_languages(cur_dir / rel)
            pct = 100.0 * zh / total if total else 0.0
            print(f"[INFO] {rel}: total={total}, zh={zh} ({pct:.1f}%), pure_en={en}")

        for rel, expected in font_hashes.items():
            current_file = cur_dir / rel
            actual = sha256_file(current_file) if current_file.is_file() else "MISSING"
            if actual == expected:
                print(f"[OK] Active gui_cmn.arc: {rel} matches the pack ({actual[:12]})")
            else:
                print(f"[PENDING] Active gui_cmn.arc: {rel} differs ({actual[:12]} != {expected[:12]})")
    return not mismatched


def run_verify(root: Path, appdata_dir: Path, skip_appdata: bool, *, pack_only: bool = False) -> int:
    print("=== DDON Traditional Chinese Verification ===")
    ok_all = True

    pack_zip = root / "zh-hant-pack.zip"
    if not pack_zip.is_file():
        print(f"[FAIL] Missing unified mod zip: {pack_zip}")
        return 1

    try:
        zip_font_hashes = verify_pack(root, pack_zip)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        print(f"[FAIL] {pack_zip}: {exc}")
        return 1
    if pack_only:
        return 0

    obsolete_zips = [f"{name}.zip" for name in OBSOLETE_MODS]
    leftovers = [root / name for name in obsolete_zips if (root / name).is_file()]
    if not skip_appdata:
        mods_dir = appdata_dir / "mods"
        leftovers.extend(mods_dir / name for name in obsolete_zips if (mods_dir / name).is_file())
    if leftovers:
        for path in leftovers:
            print(f"[FAIL] Obsolete conflicting zip: {path}")
        ok_all = False
    else:
        print("[OK] No obsolete conflicting zips in the checked directories")

    for gmd_rel in [Path("nativePC/Server/Files/Client/gmd.csv"), Path("nativePC/gmd.csv")]:
        gmd_path = root / gmd_rel
        ok, msg = validate_gmd_csv(gmd_path)
        print(f"[{'OK' if ok else 'FAIL'}] {gmd_path}: {msg}")
        if not ok:
            ok_all = False

    if not skip_appdata:
        app_zip = appdata_dir / "mods" / "zh-hant-pack.zip"
        mods_json = appdata_dir / "mods.json"
        settings_json = appdata_dir / "settings.json"
        if app_zip.is_file() and sha256_file(app_zip) == sha256_file(pack_zip):
            print(f"[OK] AppData unified pack matches ({app_zip})")
        else:
            print(f"[FAIL] AppData unified pack missing or mismatched: {app_zip}")
            ok_all = False

        if mods_json.is_file():
            mj = json.loads(mods_json.read_text(encoding="utf-8-sig"))
            entry = mj.get("zh-hant-pack", {})
            enabled = entry.get("Enabled") is True
            has_old = any(k in mj for k in OBSOLETE_MODS)
            print(f"[{'OK' if (enabled and not has_old) else 'FAIL'}] mods.json zh-hant-pack={entry}, obsolete_keys={has_old}")
            if not enabled or has_old:
                ok_all = False
        else:
            print(f"[FAIL] Missing {mods_json}")
            ok_all = False

        if settings_json.is_file():
            sj = json.loads(settings_json.read_text(encoding="utf-8-sig"))
            lang_ok = sj.get("gameLanguage") == "Traditional Chinese" and sj.get("autoUpdateTranslation") is True
            print(
                f"[{'OK' if lang_ok else 'WARN'}] settings.json gameLanguage={sj.get('gameLanguage')!r}, "
                f"autoUpdateTranslation={sj.get('autoUpdateTranslation')!r}"
            )

    try:
        ok_all = verify_current_main_arc(root, appdata_dir, zip_font_hashes) and ok_all
    except subprocess.CalledProcessError as exc:
        print(f"[FAIL] Read-only archive inspection failed: {exc.stderr or exc.stdout or exc}")
        ok_all = False
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"[FAIL] Read-only archive inspection failed: {exc}")
        ok_all = False

    return 0 if ok_all else 1


def handle_patch_now(root: Path) -> int:
    cur_arc = root / "nativePC" / "rom" / "ui" / "gui_cmn.arc"
    magic = cur_arc.read_bytes()[:4] if cur_arc.is_file() else b""
    print(
        "[REFUSED] --patch-now refused to modify nativePC\\rom\\ui\\gui_cmn.arc directly.\n"
        f"Reason: active archive uses encrypted format ({magic!r}), and Arrowgene.Ddon.Cli.exe exposes only\n"
        "`extract`, `gmd2Csv`, and `packGmd` (no lossless ARCC directory repack command). Direct overwrite\n"
        "would destroy Season 3.1 data files or conflict with ddo_launcher.exe state.json.\n"
        "Use zh-hant-pack.zip and the launcher's Apply & Rebuild option."
    )
    return 2


def default_appdata_dir() -> Path:
    local = os.environ.get("LOCALAPPDATA")
    if local:
        return Path(local) / "DdonRevival"
    return Path.home() / "AppData" / "Local" / "DdonRevival"


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Sync DDON Traditional Chinese translation and font mod.")
    p.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="Game root directory (default: repository/game root)")
    p.add_argument("--appdata-dir", type=Path, default=default_appdata_dir(), help="DdonRevival AppData folder")
    p.add_argument("--offline", action="store_true", help="Skip GitHub download and use local cached/backup files")
    p.add_argument("--skip-appdata", action="store_true", help="Do not write to DdonRevival AppData directory")
    p.add_argument("--skip-game-sync", action="store_true", help="Do not copy gmd.csv into nativePC")
    p.add_argument("--patch-now", action="store_true", help="Refuse unsafe direct ARCC overwrite and explain launcher layer")
    p.add_argument("--verify", action="store_true", help="Run verification report only (unless combined with sync)")
    p.add_argument("--pack-only", action="store_true",
                   help="with --verify, check just the local ZIP, including all three GFDs")
    p.add_argument("--timeout", type=int, default=30, help="HTTP timeout in seconds (default: 30)")
    args = p.parse_args()
    if args.pack_only and not args.verify:
        p.error("--pack-only requires --verify")
    return args


def main() -> int:
    ensure_utf8_stdio()
    args = parse_args()
    root: Path = args.root.resolve()
    if args.pack_only:
        return run_verify(root, args.appdata_dir, args.skip_appdata, pack_only=True)
    appdata_dir: Path = args.appdata_dir.resolve()

    if args.patch_now:
        return handle_patch_now(root)

    if args.verify and "--offline" not in sys.argv and "--skip-appdata" not in sys.argv:
        # Pure verify invocation unless caller explicitly combined verify with sync flags
        return run_verify(root, appdata_dir, args.skip_appdata)

    cache_dir = root / "tools" / "cache"
    downloads_dir = Path.home() / "Downloads"

    gmd_path, gmd_src = acquire_asset(
        label="Traditional Chinese/gmd.csv",
        url=GMD_URL,
        cache_path=cache_dir / "gmd.csv",
        fallbacks=[
            appdata_dir / "cache" / "translation" / "Traditional Chinese.csv",
            downloads_dir / "gmd.csv",
        ],
        validator=validate_gmd_csv,
        offline=args.offline,
        timeout=args.timeout,
    )
    print(f"[ok] gmd.csv ready via {gmd_src}")

    gui_arc_path, arc_src = acquire_asset(
        label="Traditional Chinese/gui_cmn.arc",
        url=GUI_ARC_URL,
        cache_path=cache_dir / "gui_cmn.arc",
        fallbacks=[downloads_dir / "gui_cmn.arc"],
        validator=validate_gui_arc_fonts,
        offline=args.offline,
        timeout=args.timeout,
    )
    print(f"[ok] gui_cmn.arc ready via {arc_src}")

    ok_arc, arc_msg, _fonts = validate_gui_arc_fonts(gui_arc_path)
    if not ok_arc:
        raise RuntimeError(f"Font validation failed: {arc_msg}")

    if not args.skip_game_sync:
        targets = [
            root / "nativePC" / "Server" / "Files" / "Client" / "gmd.csv",
            root / "nativePC" / "gmd.csv",
        ]
        for dst in targets:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(gmd_path, dst)
            print(f"[ok] synced gmd.csv -> {dst}")

    if not args.skip_appdata:
        ensure_settings_language(appdata_dir)

    supp_builder = root / "tools" / "build_supplement_mod.py"
    supp_data = root / "tools" / "supplement_data"
    if supp_builder.is_file() and supp_data.is_dir():
        cmd = [sys.executable, str(supp_builder), "--batches", ALL_BATCHES]
        if not args.skip_appdata:
            cmd.extend(["--install-appdata", "--appdata-dir", str(appdata_dir)])
        subprocess.run(cmd, check=True)

    return run_verify(root, appdata_dir, args.skip_appdata)


if __name__ == "__main__":
    sys.exit(main())
