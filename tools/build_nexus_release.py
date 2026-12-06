#!/usr/bin/env python3
"""Build Nexus Mods release archives and SHA256SUMS for DDON Traditional Chinese pack."""

from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path
import sys
import zipfile


UTF8_BOM = b"\xef\xbb\xbf"
EXPECTED_FONT_ENTRIES = {
    "manifest.json",
    "files/gui_cmn/ddo_font_jpn_win_00_ID_HQ.241F5DEB",
    "files/gui_cmn/ddo_font_jpn_win.2D462600",
    "files/ddo_font_jpn/ddo_font_jpn.2D462600",
    "files/ddo_font_jpn/ddo_font_jpn_00_ID_HQ.241F5DEB",
    "files/ddo_font_jpn_win_9p/ddo_font_jpn_win.2D462600",
    "files/ddo_font_jpn_win_9p/ddo_font_jpn_win_00_ID_HQ.241F5DEB",
}
EXPECTED_LAUNCHER_ENTRIES = EXPECTED_FONT_ENTRIES | {"gmd_supplement.csv"}

INSTALL_CMD_TEMPLATE = """@echo off
setlocal DisableDelayedExpansion
set "ERRORLEVEL="
set "PS_EXE="
for /f "delims=" %%I in ('where powershell 2^>nul') do (
    if /i "%%~xI"==".exe" if not defined PS_EXE if exist "%%I" set "PS_EXE=%%I"
)
if not defined PS_EXE set "PS_EXE=%SystemRoot%\\System32\\WindowsPowerShell\\v1.0\\powershell.exe"
if not exist "%PS_EXE%" goto missing_ps

set "SCRIPT_PATH=%~dp0tools\\apply_fonts_for_rising.ps1"
if exist "%SCRIPT_PATH%" goto run_ps

set "SCRIPT_PATH=%~dp0apply_fonts_for_rising.ps1"
if exist "%SCRIPT_PATH%" goto run_ps

set "SCRIPT_PATH=%TEMP%\\ddon_rising_font_tool\\apply_fonts_for_rising.ps1"
set "DDON_PS1_URL=https://raw.githubusercontent.com/Leiwenz/ddon-zh-hant-workbench/main/tools/apply_fonts_for_rising.ps1"
set "DDON_PS1_DST=%SCRIPT_PATH%"
"%PS_EXE%" -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; $dst=$env:DDON_PS1_DST; $dir=[IO.Path]::GetDirectoryName($dst); [void][IO.Directory]::CreateDirectory($dir); $tmp=[IO.Path]::Combine($dir,[Guid]::NewGuid().ToString('N')+'.tmp'); $wc=New-Object Net.WebClient; try { $wc.Headers.Add('User-Agent','ddon-rising-cmd/1.0'); $wc.DownloadFile($env:DDON_PS1_URL,$tmp); try { [IO.File]::Move($tmp,$dst) } catch [IO.IOException] { [IO.File]::Replace($tmp,$dst,[NullString]::Value,$true) } } finally { $wc.Dispose(); [IO.File]::Delete($tmp) }" >nul 2>&1
if errorlevel 1 goto download_fail

:run_ps
"%PS_EXE%" -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_PATH%" -Interactive -ReportPath "%~dp0rising_font_compat_report.txt"
exit /b %ERRORLEVEL%

:missing_ps
echo Windows PowerShell was not found. 1>&2
pause
exit /b 1

:download_fail
echo Failed to download the PowerShell script from GitHub. Check your network and try again. 1>&2
pause
exit /b 1
"""

STANDALONE_README = """========================================================================
DDON 繁體中文三套字庫離線安裝包 / Standalone 3-Set Chinese Font Installer
========================================================================

[中文說明]
本壓縮包適用於 Dogma Rising (R服) / LegacyDDON 等獨立客戶端（無需 Python，開箱即用，已內建離線字庫與自動原版備份機制）。

一、搭配繁體中文文本（二選一）：
1. 線上載入（推薦）：
   在 R 服啟動器 Settings -> Translation -> Custom link 填入：
   https://raw.githubusercontent.com/Leiwenz/DDON-translation/refs/heads/zh-hant-s31-font-and-cleanup/Traditional%20Chinese/gmd.csv
   點擊 INSTALL TRANSLATION 等待套用完成。
2. 離線載入：
   在 Nexus Mods 頁面下載 Optional 檔案 "DDON_Traditional_Chinese_Full_GMD" 內的 gmd.csv 自行匯入。

二、注入三套繁體中文字庫：
1. 將本壓縮包完整解壓到任意資料夾（請保持 Install_Chinese_Fonts.cmd 與 tools\\、fonts_pack\\ 同目錄結構）。
2. 雙擊執行 Install_Chinese_Fonts.cmd。
3. 輸入 1 並按 Enter（可選 2 先做唯讀相容性檢查；若需還原原版字庫可選 4）。
4. 將你的遊戲根目錄資料夾（含 nativePC 或 rom 的資料夾）拖進視窗並按 Enter。
5. 首次寫入前會自動備份原版歸檔至遊戲目錄下的 _zh_font_backup\\rom\\。

注意：DDON Revival 玩家請改下載 Main File "DDON_Traditional_Chinese_Revival_Launcher" 放入啟動器 mods 目錄，切勿使用本腳本寫入 Revival 目錄。

------------------------------------------------------------------------

[English Guide]
Offline 3-set Traditional Chinese font installer (32px main, 24px UI/shop, 9-page stage font with 1,486 Simplified Chinese glyph aliases) for Dogma Rising / LegacyDDON standalone clients. No Python required.

1. Apply Chinese Text (choose one):
   - Online (Recommended in Dogma Rising launcher):
     Settings -> Translation -> Custom link:
     https://raw.githubusercontent.com/Leiwenz/DDON-translation/refs/heads/zh-hant-s31-font-and-cleanup/Traditional%20Chinese/gmd.csv
     Then click INSTALL TRANSLATION.
   - Offline: Download the Optional file "DDON_Traditional_Chinese_Full_GMD" on Nexus Mods.

2. Inject 3-Set Chinese Fonts:
   - Extract the entire archive (keep Install_Chinese_Fonts.cmd alongside tools\\ and fonts_pack\\).
   - Double-click Install_Chinese_Fonts.cmd.
   - Choose [1] to inject fonts (or [2] for read-only compatibility check, [4] to restore backups).
   - Drag and drop your DDON game root folder into the console window and press Enter.
   - Original archives are automatically backed up to <GameDir>\\_zh_font_backup\\rom\\ before patching.

Note: DDON Revival launcher users should download the Revival Launcher main package instead.

Project & Source: https://github.com/Leiwenz/ddon-zh-hant-workbench
"""

GMD_README = """========================================================================
DDON 全量繁體中文文本離線包 / Full Traditional Chinese gmd.csv (Offline)
========================================================================

[中文說明]
本壓縮包內含最新的全量繁體中文遊戲文本 gmd.csv，供無法直連 GitHub Raw 的玩家離線使用。

- Dogma Rising / 獨立客戶端：
  搭配主包 "DDON_Traditional_Chinese_Standalone_Font_Installer" 注入三套中文字庫後，將本壓縮包中的 gmd.csv 透過啟動器本地翻譯匯入或放回對應客戶端翻譯目錄。
- 線上訂閱更新連結（Dogma Rising Settings -> Translation -> Custom link）：
  https://raw.githubusercontent.com/Leiwenz/DDON-translation/refs/heads/zh-hant-s31-font-and-cleanup/Traditional%20Chinese/gmd.csv
- DDON Revival 玩家：
  請直接使用主包 "DDON_Traditional_Chinese_Revival_Launcher"，其已包含 S3.1 全量 A-G 補全譯文與三套字庫。

------------------------------------------------------------------------

[English Guide]
This optional archive provides an offline snapshot of Traditional Chinese gmd.csv for players who cannot reach GitHub Raw directly.

- For Dogma Rising / Standalone clients:
  Install the 3-set Chinese fonts first using "DDON_Traditional_Chinese_Standalone_Font_Installer", then import this gmd.csv via your launcher's local translation option.
- For DDON Revival users:
  Use the "DDON_Traditional_Chinese_Revival_Launcher" main file instead (it already bundles the 3-set fonts + S3.1 Batches A-G supplemental gmd).

Source & Workbench: https://github.com/Leiwenz/ddon-zh-hant-workbench
"""


def assert_ascii_path(name: str, context: str) -> None:
    """Ensure ZIP archive entry path contains only printable ASCII characters."""
    if not name.isascii():
        raise ValueError(f"{context}: non-ASCII entry name found: {name!r}")


def validate_source_zip(zip_path: Path, expected_entries: set[str]) -> None:
    """Verify source ZIP integrity, required entries, and pure-ASCII entry names."""
    if not zip_path.is_file():
        raise FileNotFoundError(f"Missing required source archive: {zip_path}")
    with zipfile.ZipFile(zip_path, "r") as zf:
        bad = zf.testzip()
        if bad is not None:
            raise zipfile.BadZipFile(f"Corrupt entry {bad!r} in {zip_path}")
        names = set(zf.namelist())
        for name in names:
            assert_ascii_path(name, str(zip_path))
        missing = sorted(expected_entries - names)
        if missing:
            raise ValueError(f"{zip_path} is missing expected entries: {missing}")


def recompress_zip(src_zip: Path, dst_zip: Path) -> None:
    """Copy a validated ZIP archive into dst_zip using max DEFLATE compression."""
    with zipfile.ZipFile(src_zip, "r") as zin, zipfile.ZipFile(
        dst_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as zout:
        for info in zin.infolist():
            assert_ascii_path(info.filename, str(src_zip))
            data = zin.read(info.filename)
            out_info = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            out_info.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(out_info, data)


def build_standalone_installer_zip(
    dst_zip: Path, ps1_path: Path, fonts_zip_path: Path
) -> None:
    """Build pure-ASCII offline standalone font installer ZIP without nested archives."""
    cmd_bytes = INSTALL_CMD_TEMPLATE.replace("\r\n", "\n").replace("\n", "\r\n").encode("ascii")
    readme_bytes = UTF8_BOM + STANDALONE_README.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")
    ps1_bytes = ps1_path.read_bytes()

    with zipfile.ZipFile(fonts_zip_path, "r") as zfonts, zipfile.ZipFile(
        dst_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as zout:
        zout.writestr("Install_Chinese_Fonts.cmd", cmd_bytes)
        zout.writestr("tools/apply_fonts_for_rising.ps1", ps1_bytes)
        for info in zfonts.infolist():
            assert_ascii_path(info.filename, str(fonts_zip_path))
            out_name = f"fonts_pack/{info.filename}"
            out_info = zipfile.ZipInfo(out_name, date_time=info.date_time)
            out_info.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(out_info, zfonts.read(info.filename))
        zout.writestr("README.txt", readme_bytes)


def build_full_gmd_zip(dst_zip: Path, gmd_path: Path) -> None:
    """Build optional offline full gmd.csv ZIP."""
    readme_bytes = UTF8_BOM + GMD_README.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")
    with zipfile.ZipFile(
        dst_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as zout:
        zout.write(gmd_path, arcname="gmd.csv")
        zout.writestr("README_GMD.txt", readme_bytes)


NESTED_ARCHIVE_EXTS = (".zip", ".7z", ".rar", ".tar", ".gz")


def verify_output_zip(zip_path: Path, require_root_manifest: bool = False) -> tuple[int, str]:
    """Validate produced ZIP integrity, ASCII entries, no nested archives, and compute SHA256."""
    with zipfile.ZipFile(zip_path, "r") as zf:
        bad = zf.testzip()
        if bad is not None:
            raise zipfile.BadZipFile(f"Output archive corrupt at {bad!r}: {zip_path}")
        names = zf.namelist()
        for name in names:
            assert_ascii_path(name, str(zip_path))
            if name.lower().endswith(NESTED_ARCHIVE_EXTS):
                raise ValueError(f"Nested archive entry not allowed in {zip_path}: {name!r}")
        if require_root_manifest and "manifest.json" not in names:
            raise ValueError(f"Root manifest.json missing in {zip_path}")

    digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    return len(names), digest


def build_release(version: str, output_dir: Path, gmd_path: Path, repo_root: Path) -> None:
    launcher_src = repo_root / "dist" / "DDON_Traditional_Chinese_Revival_launcher_mod.zip"
    fonts_src = repo_root / "dist" / "DDON_Traditional_Chinese_fonts_mod.zip"
    ps1_src = repo_root / "tools" / "apply_fonts_for_rising.ps1"

    validate_source_zip(launcher_src, EXPECTED_LAUNCHER_ENTRIES)
    validate_source_zip(fonts_src, EXPECTED_FONT_ENTRIES)

    if not ps1_src.is_file():
        raise FileNotFoundError(f"Missing PowerShell font script: {ps1_src}")
    if not ps1_src.read_bytes().startswith(UTF8_BOM):
        raise ValueError(f"Expected UTF-8 BOM in {ps1_src}")

    if not gmd_path.is_file() or gmd_path.stat().st_size == 0:
        raise FileNotFoundError(f"Missing or empty gmd.csv: {gmd_path}")

    output_dir.mkdir(parents=True, exist_ok=True)

    targets = [
        (
            output_dir / f"DDON_Traditional_Chinese_Revival_Launcher_v{version}.zip",
            "recompress_launcher",
            True,
        ),
        (
            output_dir / f"DDON_Traditional_Chinese_Standalone_Font_Installer_v{version}.zip",
            "standalone",
            False,
        ),
        (
            output_dir / f"DDON_Traditional_Chinese_Full_GMD_v{version}.zip",
            "full_gmd",
            False,
        ),
        (
            output_dir / f"DDON_Traditional_Chinese_Fonts_Only_v{version}.zip",
            "recompress_fonts",
            True,
        ),
    ]

    sha_lines: list[str] = []
    print(f"Building Nexus Mods release v{version} -> {output_dir}")
    for dst_zip, mode, need_root_manifest in targets:
        tmp_zip = dst_zip.with_suffix(".zip.tmp")
        if tmp_zip.exists():
            tmp_zip.unlink()

        if mode == "recompress_launcher":
            recompress_zip(launcher_src, tmp_zip)
        elif mode == "recompress_fonts":
            recompress_zip(fonts_src, tmp_zip)
        elif mode == "standalone":
            build_standalone_installer_zip(tmp_zip, ps1_src, fonts_src)
        elif mode == "full_gmd":
            build_full_gmd_zip(tmp_zip, gmd_path)
        else:
            raise AssertionError(f"Unknown build mode: {mode}")

        os.replace(tmp_zip, dst_zip)
        entry_count, sha256 = verify_output_zip(dst_zip, require_root_manifest=need_root_manifest)
        size_bytes = dst_zip.stat().st_size
        size_mb = size_bytes / (1024 * 1024)
        print(
            f"  [OK] {dst_zip.name} | {size_bytes:,} bytes ({size_mb:.2f} MiB) | "
            f"entries={entry_count} | sha256={sha256}"
        )
        sha_lines.append(f"{sha256}  {dst_zip.name}")

    sums_path = output_dir / "SHA256SUMS.txt"
    sums_path.write_text("\n".join(sha_lines) + "\n", encoding="utf-8")
    print(f"  [OK] {sums_path.name} written.")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    repo_root = Path(__file__).resolve().parent.parent
    default_output = repo_root / "dist" / "nexus"
    default_gmd = repo_root.parent / "DDON-translation" / "Traditional Chinese" / "gmd.csv"

    parser = argparse.ArgumentParser(
        description="Build Nexus Mods release packages for DDON Traditional Chinese pack."
    )
    parser.add_argument("--version", default="1.0.0", help="Release version tag (default: 1.0.0)")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=default_output,
        help=f"Output directory (default: {default_output})",
    )
    parser.add_argument(
        "--gmd-path",
        type=Path,
        default=default_gmd,
        help=f"Path to Traditional Chinese gmd.csv (default: {default_gmd})",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    repo_root = Path(__file__).resolve().parent.parent
    build_release(
        version=args.version.strip(),
        output_dir=args.output_dir.resolve(),
        gmd_path=args.gmd_path.resolve(),
        repo_root=repo_root,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
