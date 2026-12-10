#!/usr/bin/env python3
"""Build the three DDON Traditional Chinese GFDs with simplified aliases.

The script uses Arrowgene.Ddon.Client.dll to read font assets from uGUIShop.arc
without writing to nativePC/rom.

Reproduce the 24px and 9-page base layouts and check their existing TEX files.
The alias build writes GFDs and reports only, using the existing atlas pixels.
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import math
import shutil
import struct
import subprocess
import sys
import tempfile
import unicodedata
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Tuple


ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
DATA = TOOLS / "supplement_data"
FONT_ROOT = DATA / "fonts"
SERVER = ROOT / "nativePC" / "Server"
CLIENT_DLL = SERVER / "Arrowgene.Ddon.Client.dll"
SHOP_ARC = ROOT / "nativePC" / "rom" / "ui" / "uGUIShop.arc"
COMMUNITY_ARC = TOOLS / "cache" / "gui_cmn.arc"
CHARSET_JSON = DATA / "font_charset.json"
CHAR_RULES_JSON = TOOLS / "char_mapping_rules.json"
ALIAS_MAP_NAME = "simplified_alias_map.json"
FONT_STATS_NAME = "build_jpn24_font_stats.json"
LCMAP_TRADITIONAL_CHINESE = 0x04000000
# The other rules-only substitutions are contextual rewrites or change the word.
REVIEWED_VARIANTS = {"伙": "夥", "喔": "哦", "妳": "你", "彆": "別", "揹": "背", "柺": "拐", "硃": "朱"}
EXTRA_SYMBOL_ALIASES = {"・": "·", "‖": "∥", "〜": "～", "‑": "‐", "−": "－"}
EXTRA_HAN_ALIASES = {
    "么": "麼", "净": "淨", "刨": "鉋", "勋": "勳", "勖": "勗",
    "叁": "參", "啮": "齧", "圣": "聖", "柜": "櫃", "棂": "櫺",
    "洼": "窪", "涂": "塗", "腌": "醃", "荧": "螢", "钻": "鑽",
    "铲": "剷", "霉": "黴", "鳖": "鼈", "钵": "鉢", "枱": "檯", "瀨": "瀬",
}
LANG_CN_LINES = (
    "当前讯息语言: cn。用法: /lang <代码>。",
    "当前讯息语言已设为: cn (此账号的所有角色)。",
    "游戏代码文本在登录时读取——请登出后重新登录以看到变化。",
)
PREVIEW_CONTROL = "貓耳【白】 繁簡並存測試"

JPN_GFD = r"ui\00_font\ddo_font_jpn.gfd"
JPN_TEX = r"ui\00_font\ddo_font_jpn_{:02d}_ID_HQ.tex"
WIN_GFD_ARC = r"ui\00_font\ddo_font_jpn_win"
WIN_TEX_ARC = r"ui\00_font\ddo_font_jpn_win_{:02d}_ID_HQ"

TEX_SIZE = 1_048_596
TEX_HEADER_SIZE = 20
ATLAS_SIZE = 1024
BC3_FORMAT = 0x2B
L8_FORMAT = 0x18


@dataclass(frozen=True)
class Glyph:
    cp: int
    w1: int
    w2: int
    w3: int

    @property
    def page(self) -> int:
        return self.w1 & 0xFF

    @property
    def x(self) -> int:
        return (self.w1 >> 8) & 0xFFF

    @property
    def y(self) -> int:
        return (self.w1 >> 20) & 0xFFF

    @property
    def width(self) -> int:
        return (self.w2 >> 8) & 0xFFF

    @property
    def height(self) -> int:
        return (self.w2 >> 20) & 0xFFF

    @property
    def flags(self) -> int:
        return self.w2 & 0xFF


@dataclass
class Gfd:
    prefix: bytearray
    records: List[Glyph]
    font_size: int
    page_count: int

    @classmethod
    def parse(cls, data: bytes) -> "Gfd":
        if len(data) < 84 or data[:4] != b"GFD\x00":
            raise ValueError("not a GFD file")
        font_size, page_count, count = struct.unpack_from("<III", data, 20)
        start = len(data) - count * 16
        if start < 60:
            raise ValueError("invalid GFD record table")
        records = [Glyph(*struct.unpack_from("<4I", data, start + i * 16)) for i in range(count)]
        return cls(bytearray(data[:start]), records, font_size, page_count)

    def build(self, records: Sequence[Glyph], *, page_count: int | None = None) -> bytes:
        prefix = bytearray(self.prefix)
        struct.pack_into("<I", prefix, 20, self.font_size)
        struct.pack_into("<I", prefix, 24, self.page_count if page_count is None else page_count)
        struct.pack_into("<I", prefix, 28, len(records))
        body = b"".join(struct.pack("<4I", g.cp, g.w1, g.w2, g.w3) for g in records)
        return bytes(prefix) + body


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def generate_alias_map(charset: set[int], locale_path: Path) -> dict:
    """Use Windows NLS first, then reviewed one-character project variants."""
    convert = ctypes.WinDLL("kernel32", use_last_error=True).LCMapStringEx
    convert.argtypes = [
        ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_wchar_p, ctypes.c_int,
        ctypes.c_wchar_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ssize_t,
    ]
    convert.restype = ctypes.c_int
    buffer = ctypes.create_unicode_buffer(8)
    rules = json.loads(CHAR_RULES_JSON.read_text(encoding="utf-8-sig"))["characters"]
    aliases = []
    for char, mapped in sorted(EXTRA_SYMBOL_ALIASES.items(), key=lambda item: ord(item[0])):
        cp = ord(char)
        if cp not in charset and ord(mapped) in charset:
            aliases.append({
                "alias_cp": cp, "alias": char,
                "target_cp": ord(mapped), "target": mapped, "sources": ["manual_supplement"],
            })
    for cp in range(0x4E00, 0xA000):
        if cp in charset:
            continue
        char = chr(cp)
        length = convert(None, LCMAP_TRADITIONAL_CHINESE, char, 1, buffer, len(buffer), None, None, 0)
        if not length:
            raise ctypes.WinError(ctypes.get_last_error())
        mapped = buffer[:length]
        sources = []
        if length == 1 and ord(mapped) in charset:
            sources.append("LCMapStringEx")
            if rules.get(char) == mapped:
                sources.append("char_mapping_rules.json:characters")
        elif char in REVIEWED_VARIANTS and rules.get(char) == REVIEWED_VARIANTS[char]:
            mapped = rules[char]
            if ord(mapped) in charset:
                sources.append("char_mapping_rules.json:characters")
        elif char in EXTRA_HAN_ALIASES:
            mapped = EXTRA_HAN_ALIASES[char]
            if ord(mapped) in charset:
                sources.append("manual_supplement")
        if sources:
            aliases.append({
                "alias_cp": cp, "alias": char,
                "target_cp": ord(mapped), "target": mapped, "sources": sources,
            })
    aliases.sort(key=lambda row: row["alias_cp"])

    raw = locale_path.read_bytes()
    locale = json.loads(raw.decode("utf-8-sig"))
    translations = locale["translations"]
    localized_text = [locale["NotFound"], *translations.values()]
    han = {c for line in localized_text for c in line if unicodedata.name(c, "").startswith((
        "CJK UNIFIED IDEOGRAPH", "CJK COMPATIBILITY IDEOGRAPH",
    ))}
    return {
        "source_priority": [
            "LCMapStringEx (0x04000000)",
            "char_mapping_rules.json:characters",
            "manual_supplement",
        ],
        "server_locale": {
            "source": "DDON-translation/Server Localization files/zh-CN.json",
            "sha256": sha256(raw),
            "translation_count": len(translations),
            "han_characters": "".join(sorted(han)),
        },
        "aliases": aliases,
    }


def alias_requirements(document: dict, charset: set[int]) -> tuple[dict[int, int], dict[str, set[int]]]:
    aliases: dict[int, int] = {}
    last_cp = 0
    for row in document["aliases"]:
        cp, target = row["alias_cp"], row["target_cp"]
        if (
            not (0x4E00 <= cp <= 0x9FFF or chr(cp) in EXTRA_SYMBOL_ALIASES)
            or cp <= last_cp or cp in charset or target not in charset
            or row["alias"] != chr(cp) or row["target"] != chr(target) or not row["sources"]
        ):
            raise ValueError(f"Invalid simplified alias U+{cp:04X} -> U+{target:04X}")
        aliases[cp] = target
        last_cp = cp
    required = {
        "lang_cn": set(map(ord, "".join(LANG_CN_LINES))),
        "server_locale_han": set(map(ord, document["server_locale"]["han_characters"])),
    }
    if not aliases or not required["server_locale_han"]:
        raise ValueError("Empty simplified alias map or server locale coverage list")
    check_font_coverage(charset | aliases.keys(), required)
    return aliases, required


def check_font_coverage(cps: set[int], required: dict[str, set[int]]) -> dict:
    coverage = {}
    for name, needed in required.items():
        missing = needed - cps
        if missing:
            sample = " ".join(f"{chr(cp)} U+{cp:04X}" for cp in sorted(missing)[:12])
            raise ValueError(f"{name}: {len(missing)} required code points missing ({sample})")
        coverage[name] = {"covered": len(needed), "required": len(needed), "complete": True}
    return coverage


def add_aliases(base: Gfd, aliases: dict[int, int]) -> tuple[bytes, dict]:
    # Keep the first upstream 丟 (page 0) and 你 (the original upper cell).
    groups = glyph_map(base.records)
    records = {cp: variants[0] for cp, variants in groups.items()}
    base_gfd = base.build([records[cp] for cp in sorted(records)])
    existing_aliases = sorted(records.keys() & aliases.keys())
    new_aliases = aliases.keys() - records.keys()
    for cp in new_aliases:
        target = records[aliases[cp]]
        records[cp] = Glyph(cp, target.w1, target.w2, target.w3)
    return base.build([records[cp] for cp in sorted(records)]), {
        "original_records": len(base.records),
        "duplicates_removed": len(base.records) - len(groups),
        "duplicate_codepoints": [f"U+{cp:04X}" for cp, group in sorted(groups.items()) if len(group) > 1],
        "preexisting_alias_codepoints": existing_aliases,
        "aliases_added": len(new_aliases),
        "sha256_sorted_base_gfd": sha256(base_gfd),
    }


def verify_alias_gfd(gfd: Gfd, aliases: dict[int, int], required: dict[str, set[int]], stats: dict) -> dict:
    if any(left.cp >= right.cp for left, right in zip(gfd.records, gfd.records[1:])):
        raise ValueError("GFD code points must be strictly increasing and unique")
    records = {g.cp: g for g in gfd.records}
    coverage = check_font_coverage(records.keys(), {**required, "simplified_alias_map": set(aliases)})
    added = aliases.keys() - set(stats["preexisting_alias_codepoints"])
    if len(added) != stats["aliases_added"]:
        raise ValueError("GFD alias count differs from build statistics")
    for cp in sorted(added):
        target = records[aliases[cp]]
        if records[cp] != Glyph(cp, target.w1, target.w2, target.w3):
            raise ValueError(f"GFD alias U+{cp:04X} differs from target U+{target.cp:04X}")
    base = gfd.build([g for g in gfd.records if g.cp not in added])
    if sha256(base) != stats["sha256_sorted_base_gfd"]:
        raise ValueError("GFD header or base glyphs differ from the audited baseline")
    return coverage


def ensure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def parse_plain_arc(path: Path) -> Dict[str, bytes]:
    data = path.read_bytes()
    if data[:4] != b"ARC\x00":
        raise ValueError(f"{path} is not plain ARC v7")
    version, count = struct.unpack_from("<HH", data, 4)
    if version != 7:
        raise ValueError(f"unsupported ARC version {version}")
    result: Dict[str, bytes] = {}
    for i in range(count):
        off = 8 + i * 80
        name = data[off : off + 64].split(b"\0", 1)[0].decode("ascii")
        _type_hash, zsize, raw_flags, payload_off = struct.unpack_from("<IIII", data, off + 64)
        if not name.startswith(r"ui\00_font\ddo_font_jpn_win"):
            continue
        raw_size = raw_flags & 0x1FFFFFFF
        packed = data[payload_off : payload_off + zsize]
        try:
            raw = zlib.decompress(packed)
        except zlib.error:
            raw = packed
        if len(raw) != raw_size:
            raise ValueError(f"ARC size mismatch for {name}: {len(raw)} != {raw_size}")
        result[name] = raw
    return result


def _extract_shop_with_dll(out_dir: Path) -> Path:
    """Extract font assets using a read-only archive stream."""
    out_dir.mkdir(parents=True, exist_ok=True)
    ps1 = out_dir / "extract_shop_readonly.ps1"
    script = r'''
param([string]$DllPath,[string]$ArcPath,[string]$OutRoot)
$ErrorActionPreference='Stop'
[System.Reflection.Assembly]::LoadFrom($DllPath) | Out-Null
$search=[Arrowgene.Ddon.Client.ArcArchive+FileIndexSearch]::new()
$fs=[System.IO.File]::OpenRead($ArcPath)
try {
  $indices=[Arrowgene.Ddon.Client.ArcArchive]::IndexProbeStream($fs,$search)
  $wanted=New-Object System.Collections.Generic.List[Arrowgene.Ddon.Client.ArcArchive+FileIndex]
  foreach($idx in $indices) {
    if($idx.ArcPath -like 'ui\00_font\ddo_font_jpn*') { $wanted.Add($idx) }
  }
  $fs.Position=0
  $files=[Arrowgene.Ddon.Client.ArcArchive]::ReadFileStream($fs,$wanted)
  foreach($af in $files) {
    $rel=$af.Index.ArcPath+'.'+$af.Index.Extension
    $target=Join-Path $OutRoot $rel
    $parent=Split-Path -Parent $target
    New-Item -ItemType Directory -Force -Path $parent | Out-Null
    [System.IO.File]::WriteAllBytes($target,$af.Data)
  }
} finally { $fs.Dispose() }
'''
    ps1.write_text(script, encoding="utf-8")
    extracted = out_dir / SHOP_ARC.name
    extracted.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [
            shutil.which("pwsh.exe") or shutil.which("pwsh") or "powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(ps1),
            "-DllPath",
            str(CLIENT_DLL),
            "-ArcPath",
            str(SHOP_ARC),
            "-OutRoot",
            str(extracted),
        ],
        cwd=str(SERVER),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"ArcArchive extraction failed: {proc.stdout}\n{proc.stderr}")
    return extracted


def validate_tex(data: bytes, expected_format: int = BC3_FORMAT) -> None:
    if len(data) != TEX_SIZE or data[:4] != b"TEX\x00":
        raise ValueError(f"invalid TEX: size={len(data)} magic={data[:4]!r}")
    if data[13] != expected_format:
        raise ValueError(f"unexpected TEX format 0x{data[13]:02X}, expected 0x{expected_format:02X}")


def _expand5(v: int) -> int:
    return (v << 3) | (v >> 2)


def _expand6(v: int) -> int:
    return (v << 2) | (v >> 4)


def decode_bc3_green(tex: bytes) -> bytearray:
    validate_tex(tex, BC3_FORMAT)
    src = memoryview(tex)[TEX_HEADER_SIZE:]
    out = bytearray(ATLAS_SIZE * ATLAS_SIZE)
    blocks_x = ATLAS_SIZE // 4
    for by in range(blocks_x):
        for bx in range(blocks_x):
            off = (by * blocks_x + bx) * 16 + 8
            c0, c1, bits = struct.unpack_from("<HHI", src, off)
            g0 = _expand6((c0 >> 5) & 0x3F)
            g1 = _expand6((c1 >> 5) & 0x3F)
            palette = (g0, g1, (2 * g0 + g1 + 1) // 3, (g0 + 2 * g1 + 1) // 3)
            for py in range(4):
                row = (by * 4 + py) * ATLAS_SIZE + bx * 4
                for px in range(4):
                    out[row + px] = palette[(bits >> (2 * (py * 4 + px))) & 3]
    return out


def decode_l8(tex: bytes) -> bytearray:
    validate_tex(tex, L8_FORMAT)
    return bytearray(tex[TEX_HEADER_SIZE:])


def _encode_bc3_green_block(values: Sequence[int]) -> bytes:
    """Encode opaque green coverage with fixed RGB565 R=B=15 and local SSE search."""
    darkest = min(values)
    qmin = max(0, darkest * 63 // 255 - 3)
    qmax = min(63, (max(values) * 63 + 254) // 255 + 3)
    # Reserve an exact zero for empty glyph pixels in blocks with visible ink.
    last_e1 = 0 if darkest == 0 else qmin + 6
    best: Tuple[int, int, int, int] | None = None
    for e0 in range(max(1, qmax - 6), min(63, qmax + 2) + 1):
        for e1 in range(max(0, qmin - 2), min(e0 - 1, last_e1) + 1):
            g0, g1 = _expand6(e0), _expand6(e1)
            pal = (g0, g1, (2 * g0 + g1 + 1) // 3, (g0 + 2 * g1 + 1) // 3)
            error = 0
            bits = 0
            for i, value in enumerate(values):
                idx = min(range(4), key=lambda j: abs(pal[j] - value))
                error += (pal[idx] - value) ** 2
                bits |= idx << (2 * i)
            candidate = (error, e0, e1, bits)
            if best is None or candidate < best:
                best = candidate
    assert best is not None
    _, e0, e1, bits = best
    c0 = (15 << 11) | (e0 << 5) | 15
    c1 = (15 << 11) | (e1 << 5) | 15
    return b"\xFF\xFF\x00\x00\x00\x00\x00\x00" + struct.pack("<HHI", c0, c1, bits)


def patch_bc3_texture(tex: bytes, green: bytearray, touched: Iterable[Tuple[int, int]]) -> Tuple[bytes, int]:
    validate_tex(tex, BC3_FORMAT)
    result = bytearray(tex)
    unique = sorted(set(touched))
    blocks_x = ATLAS_SIZE // 4
    for bx, by in unique:
        values = [
            green[(by * 4 + py) * ATLAS_SIZE + bx * 4 + px]
            for py in range(4)
            for px in range(4)
        ]
        off = TEX_HEADER_SIZE + (by * blocks_x + bx) * 16
        result[off : off + 16] = _encode_bc3_green_block(values)
    return bytes(result), len(unique)


def glyph_pixels(atlas: Sequence[int], glyph: Glyph) -> List[List[int]]:
    return [
        list(atlas[(glyph.y + y) * ATLAS_SIZE + glyph.x : (glyph.y + y) * ATLAS_SIZE + glyph.x + glyph.width])
        for y in range(glyph.height)
    ]


def _sinc(x: float) -> float:
    if abs(x) < 1e-9:
        return 1.0
    return math.sin(math.pi * x) / (math.pi * x)


def resize_lanczos(src: Sequence[Sequence[int]], dst_w: int, dst_h: int, radius: int = 3) -> List[List[int]]:
    src_h, src_w = len(src), len(src[0])

    def weights(src_len: int, dst_len: int, pos: int) -> List[Tuple[int, float]]:
        center = (pos + 0.5) * src_len / dst_len - 0.5
        left = math.floor(center - radius + 1)
        pairs: List[Tuple[int, float]] = []
        for raw_i in range(left, left + radius * 2):
            dist = center - raw_i
            if abs(dist) >= radius:
                continue
            weight = _sinc(dist) * _sinc(dist / radius)
            pairs.append((min(src_len - 1, max(0, raw_i)), weight))
        total = sum(w for _, w in pairs)
        return [(i, w / total) for i, w in pairs]

    xw = [weights(src_w, dst_w, x) for x in range(dst_w)]
    yw = [weights(src_h, dst_h, y) for y in range(dst_h)]
    tmp = [[sum(src[y][sx] * w for sx, w in xw[x]) for x in range(dst_w)] for y in range(src_h)]
    return [
        [max(0, min(255, int(sum(tmp[sy][x] * w for sy, w in yw[y]) + 0.5))) for x in range(dst_w)]
        for y in range(dst_h)
    ]


def bbox(pixels: Sequence[Sequence[int]], threshold: int = 12) -> Tuple[int, int, int, int] | None:
    points = [(x, y) for y, row in enumerate(pixels) for x, v in enumerate(row) if v > threshold]
    if not points:
        return None
    xs, ys = zip(*points)
    return min(xs), min(ys), max(xs) + 1, max(ys) + 1


def trim_trailing_blank(pixels: List[List[int]], threshold: int = 12) -> List[List[int]]:
    box = bbox(pixels, threshold)
    if box is None:
        return [row[:1] for row in pixels]
    # Keep all visible ink; omit only the transparent trailing padding.  Advance
    # remains unchanged in w3, so this does not squeeze the rendered glyph.
    width = min(len(pixels[0]), box[2])
    return [row[:width] for row in pixels]


def free_intervals(records: Sequence[Glyph], protected: set[int], row_h: int) -> List[List[int]]:
    occupied = [0] * ATLAS_SIZE
    for g in records:
        if g.page != 0 or g.cp not in protected or not g.width or not g.height:
            continue
        mask = ((1 << g.width) - 1) << g.x
        for y in range(g.y, min(ATLAS_SIZE, g.y + g.height)):
            occupied[y] |= mask
    intervals: List[List[int]] = []
    for y in range(0, ATLAS_SIZE - row_h + 1, row_h):
        used = 0
        for yy in range(y, y + row_h):
            used |= occupied[yy]
        x = 0
        while x < ATLAS_SIZE:
            while x < ATLAS_SIZE and ((used >> x) & 1):
                x += 1
            start = x
            while x < ATLAS_SIZE and not ((used >> x) & 1):
                x += 1
            if x > start:
                intervals.append([x - start, start, y])
    return intervals


def pack_rows(items: Dict[int, List[List[int]]], intervals: List[List[int]]) -> Dict[int, Tuple[int, int]]:
    placed: Dict[int, Tuple[int, int]] = {}
    for cp in sorted(items, key=lambda c: (len(items[c][0]), len(items[c])), reverse=True):
        width = len(items[cp][0])
        choices = [(interval[0] - width, i) for i, interval in enumerate(intervals) if interval[0] >= width]
        if not choices:
            raise RuntimeError(f"page 0 has no safe interval for U+{cp:04X} ({width}px)")
        _, i = min(choices)
        length, x, y = intervals[i]
        placed[cp] = (x, y)
        intervals[i] = [length - width, x + width, y]
    return placed


def write_pixels(atlas: bytearray, x: int, y: int, pixels: Sequence[Sequence[int]], touched: set[Tuple[int, int]]) -> None:
    for py, row in enumerate(pixels):
        start = (y + py) * ATLAS_SIZE + x
        atlas[start : start + len(row)] = bytes(row)
        for px in range(len(row)):
            touched.add(((x + px) // 4, (y + py) // 4))


def glyph_map(records: Sequence[Glyph]) -> Dict[int, List[Glyph]]:
    result: Dict[int, List[Glyph]] = {}
    for g in records:
        result.setdefault(g.cp, []).append(g)
    return result


def make_w1(page: int, x: int, y: int) -> int:
    return page | (x << 8) | (y << 20)


def make_w2(width: int, height: int, flags: int) -> int:
    return (height << 20) | (width << 8) | flags


def scaled_metric_w3(value: int, scale: float) -> int:
    advance = value & 0xFF
    scaled = int(advance * scale + 0.5) if advance else 0
    return (value & ~0xFF) | min(255, scaled)


def select_source_glyph(candidates: Sequence[Glyph], pages: Dict[int, bytearray]) -> Glyph:
    usable = [g for g in candidates if g.width and g.height and g.page in pages]
    if not usable:
        raise ValueError(f"no usable source glyph U+{candidates[0].cp:04X}")
    return max(usable, key=lambda g: sum(sum(row) for row in glyph_pixels(pages[g.page], g)))


def build_jpn24(
    original_gfd_data: bytes,
    original_tex: bytes,
    original_green: bytearray,
    win_gfd: Gfd,
    win_pages: Dict[int, bytearray],
    target: set[int],
) -> Tuple[bytes, bytes, Dict[str, object]]:
    original_gfd = Gfd.parse(original_gfd_data)
    if (original_gfd.font_size, original_gfd.page_count, len(original_gfd.records)) != (24, 5, 7325):
        raise ValueError("unexpected original ddo_font_jpn.gfd dimensions/count")
    patched_green = bytearray(original_green)
    original_cps = {g.cp for g in original_gfd.records}
    missing = sorted(target - original_cps)
    extras = [g for g in original_gfd.records if g.cp not in target]
    if len(missing) != 343 or len(extras) != 399:
        raise ValueError(f"unexpected set delta: missing={len(missing)} extras={len(extras)}")

    win_by_cp = glyph_map(win_gfd.records)
    images: Dict[int, List[List[int]]] = {}
    source_records: Dict[int, Glyph] = {}
    for cp in missing:
        source = select_source_glyph(win_by_cp[cp], win_pages)
        source_records[cp] = source
        width = max(1, int(source.width * 0.75 + 0.5))
        height = max(1, int(source.height * 0.75 + 0.5))
        pixels = resize_lanczos(glyph_pixels(win_pages[source.page], source), width, height)
        images[cp] = trim_trailing_blank(pixels)

    # Keep the smallest extra glyphs to preserve the original record count.
    # Reserve their rectangles along with all target glyphs before packing.
    extras.sort(key=lambda g: g.width * g.height)
    retained_cps = target | {g.cp for g in extras[:len(extras) - len(missing)]}
    intervals = free_intervals(original_gfd.records, retained_cps, 30)
    placements = pack_rows(images, intervals)
    touched: set[Tuple[int, int]] = set()
    new_glyphs: List[Glyph] = []
    for cp in missing:
        source = source_records[cp]
        pixels = images[cp]
        x, y = placements[cp]
        write_pixels(patched_green, x, y, pixels, touched)
        new_glyphs.append(
            Glyph(
                cp,
                make_w1(0, x, y),
                make_w2(len(pixels[0]), len(pixels), source.flags),
                scaled_metric_w3(source.w3, 0.75),
            )
        )

    kept = [g for g in original_gfd.records if g.cp in retained_cps]
    records = sorted(kept + new_glyphs, key=lambda g: g.cp)
    out_gfd = original_gfd.build(records)
    out_tex, touched_blocks = patch_bc3_texture(original_tex, patched_green, touched)

    out_parsed = Gfd.parse(out_gfd)
    out_cps = {g.cp for g in out_parsed.records}
    if len(out_parsed.records) != 7325 or not target.issubset(out_cps):
        raise AssertionError("24px GFD coverage/count validation failed")
    if max(g.page for g in out_parsed.records) >= 5:
        raise AssertionError("24px GFD page overflow")
    if len(out_tex) != TEX_SIZE:
        raise AssertionError("24px TEX size changed")

    stats: Dict[str, object] = {
        "font_size": 24,
        "page_count": 5,
        "glyph_records": len(records),
        "unique_codepoints": len(out_cps),
        "target_codepoints": len(target),
        "target_coverage": len(target & out_cps),
        "transplanted": len(missing),
        "modified_pages": [0],
        "modified_bc3_blocks": touched_blocks,
        "tex_size": len(out_tex),
        "gfd_size": len(out_gfd),
        "sha256_gfd": sha256(out_gfd),
        "sha256_tex": sha256(out_tex),
    }
    return out_gfd, out_tex, stats


def build_win9p(
    win_gfd: Gfd,
    win_tex0: bytes,
    win_pages: Dict[int, bytearray],
    target: set[int],
) -> Tuple[bytes, bytes, Dict[str, object]]:
    page9 = [g for g in win_gfd.records if g.page == 9]
    expected = {0x2611, 0x2612, 0x4E1F, 0xF00D}
    if {g.cp for g in page9} != expected:
        raise ValueError(f"unexpected page 9 glyphs: {[hex(g.cp) for g in page9]}")
    page0 = bytearray(win_pages[0])
    movable = [g for g in page9 if g.cp != 0x4E1F]
    # Page 9 cells overlap their right-hand neighbour by 4/4/6 pixels.  The
    # actual glyph bodies occupy the first standard 32 columns, so copy those
    # columns verbatim instead of importing neighbour pixels.
    images = {g.cp: [row[:32] for row in glyph_pixels(win_pages[9], g)] for g in movable}

    # Two safe 32x40 page-0 slots already exist: the lower duplicate U+4F60
    # record and the intentionally blank U+3000 cell.  A third trailing slot is
    # unreferenced.  Keep the first (higher-ink) U+4F60 and represent U+3000 as
    # a zero-area glyph with its original advance.
    seen_you = False
    layout_records: List[Glyph] = []
    for g in win_gfd.records:
        if g.page != 0:
            continue
        if g.cp == 0x4F60:
            if seen_you:
                continue
            seen_you = True
        if g.cp == 0x3000:
            continue
        layout_records.append(g)
    protected = {g.cp for g in layout_records}
    placements = pack_rows(images, free_intervals(layout_records, protected, 40))
    touched: set[Tuple[int, int]] = set()
    replacements: Dict[int, Glyph] = {}
    for g in movable:
        x, y = placements[g.cp]
        pixels = images[g.cp]
        write_pixels(page0, x, y, pixels, touched)
        replacements[g.cp] = Glyph(
            g.cp,
            make_w1(0, x, y),
            make_w2(len(pixels[0]), len(pixels), g.flags),
            g.w3,
        )

    records: List[Glyph] = []
    seen_you = False
    for g in win_gfd.records:
        if g.page == 9 and g.cp == 0x4E1F:
            continue
        if g.page == 0 and g.cp == 0x4F60:
            if seen_you:
                continue
            seen_you = True
        if g.page == 0 and g.cp == 0x3000:
            records.append(Glyph(g.cp, 0, g.flags, g.w3))
            continue
        records.append(replacements.get(g.cp, g) if g.page == 9 else g)
    records = sorted(enumerate(records), key=lambda pair: (pair[1].cp, pair[0]))
    records = [g for _, g in records]
    out_gfd = win_gfd.build(records, page_count=9)
    out_tex, touched_blocks = patch_bc3_texture(win_tex0, page0, touched)

    parsed = Gfd.parse(out_gfd)
    cps = {g.cp for g in parsed.records}
    if parsed.page_count != 9 or max(g.page for g in parsed.records) >= 9:
        raise AssertionError("9-page GFD page validation failed")
    if not target.issubset(cps) or len(cps) != 7269:
        raise AssertionError("9-page GFD coverage validation failed")
    stats: Dict[str, object] = {
        "font_size": parsed.font_size,
        "page_count": parsed.page_count,
        "glyph_records": len(parsed.records),
        "unique_codepoints": len(cps),
        "target_codepoints": len(target),
        "target_coverage": len(target & cps),
        "moved_from_page9": [f"U+{g.cp:04X}" for g in movable],
        "removed_page9_duplicate": "U+4E1F",
        "removed_page0_duplicate": "U+4F60",
        "reused_blank_page0_slot": "U+3000 (kept as zero-area blank glyph)",
        "modified_pages": [0],
        "modified_bc3_blocks": touched_blocks,
        "tex_size": len(out_tex),
        "gfd_size": len(out_gfd),
        "sha256_gfd": sha256(out_gfd),
        "sha256_tex": sha256(out_tex),
    }
    return out_gfd, out_tex, stats


def png_rgb(path: Path, width: int, height: int, rgb: bytes) -> None:
    def chunk(kind: bytes, payload: bytes) -> bytes:
        return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)

    raw = b"".join(b"\0" + rgb[y * width * 3 : (y + 1) * width * 3] for y in range(height))
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    path.write_bytes(png)


def render_preview(
    path: Path,
    fonts: Sequence[tuple[str, bytes, dict[int, bytes]]],
) -> dict:
    rows = []
    checks = {}
    for label, gfd_data, atlases in fonts:
        gfd = Gfd.parse(gfd_data)
        by_cp = {g.cp: g for g in gfd.records}
        lines = (*LANG_CN_LINES, PREVIEW_CONTROL)
        chars = set("".join((label, *lines))) | {"□"}
        pages = {}
        for page in sorted({by_cp[ord(char)].page for char in chars}):
            tex = atlases[page]
            pages[page] = decode_l8(tex) if tex[13] == L8_FORMAT else decode_bc3_green(tex)
        masks = {}
        for char in sorted(chars):
            glyph = by_cp[ord(char)]
            if (
                glyph.page >= gfd.page_count or glyph.x + glyph.width > ATLAS_SIZE
                or glyph.y + glyph.height > ATLAS_SIZE or not glyph.w3 & 0xFFF
            ):
                raise ValueError(f"{label}: invalid atlas rectangle or advance for {char!r}")
            mask = glyph_pixels(pages[glyph.page], glyph)
            if not char.isspace() and bbox(mask) is None:
                raise ValueError(f"{label}: missing visible pixels for {char!r}")
            masks[char] = mask
        for text in (label, *lines):
            x = 0
            row = []
            for char in text:
                glyph = by_cp[ord(char)]
                if masks[char] == masks["□"]:
                    raise ValueError(f"{label}: {char!r} renders as a missing-glyph box")
                row.append((x, glyph, masks[char]))
                x += glyph.w3 & 0xFFF
            rows.append((row, text == label))
        checks[label] = {"visible_characters": len(set("".join(lines)) - {" "}), "valid_pixels": True}

    margin, gap = 24, 7
    width = max(x + glyph.width for row, _ in rows for x, glyph, _ in row) + 2 * margin
    row_heights = [max(glyph.height for _, glyph, _ in row) for row, _ in rows]
    height = sum(row_heights) + gap * (len(rows) - 1) + 2 * margin + margin * (len(fonts) - 1)
    background = (17, 22, 31)
    canvas = bytearray(background * (width * height))
    y_base = margin
    for index, ((row, heading), row_height) in enumerate(zip(rows, row_heights)):
        if heading and index:
            y_base += margin
        ink = (116, 210, 239) if heading else (236, 241, 249)
        colors = [bytes(bg + (fg - bg) * value // 255 for bg, fg in zip(background, ink)) for value in range(256)]
        for x_base, _, mask in row:
            for py, values in enumerate(mask):
                for px, value in enumerate(values):
                    if value:
                        pos = ((y_base + py) * width + margin + x_base + px) * 3
                        if colors[value] > canvas[pos:pos + 3]:
                            canvas[pos:pos + 3] = colors[value]
        y_base += row_height + gap
    png_rgb(path, width, height, bytes(canvas))
    return checks


def reference_bboxes(
    original_gfd: Gfd,
    original_pages: Dict[int, bytearray],
    win_gfd: Gfd,
    win_pages: Dict[int, bytearray],
) -> Dict[str, object]:
    result: Dict[str, object] = {}
    old_map, win_map = glyph_map(original_gfd.records), glyph_map(win_gfd.records)
    for char in "猫耳白【】":
        cp = ord(char)
        if cp not in old_map or cp not in win_map:
            continue
        old = select_source_glyph(old_map[cp], original_pages)
        win = select_source_glyph(win_map[cp], win_pages)
        old_box = bbox(glyph_pixels(original_pages[old.page], old))
        win_box = bbox(glyph_pixels(win_pages[win.page], win))
        result[char] = {"jpn24_bbox": old_box, "win32_bbox": win_box, "expected_scale": 0.75}
    return result


def read_saved_jpn24_base(
    gfd_data: bytes, tex: bytes, report: dict, map_path: Path, charset: set[int],
) -> tuple[bytes, dict]:
    previous = report.get("fonts", {}).get("ddo_font_jpn") or report["jpn24"]
    base_hash = previous.get("sha256_sorted_base_gfd", previous["sha256_gfd"])
    if sha256(tex) != previous["sha256_tex"]:
        raise ValueError("The installed 24px shop TEX differs from the audited baseline")
    if sha256(gfd_data) == base_hash:
        return gfd_data, previous
    if sha256(gfd_data) != previous["sha256_gfd"]:
        raise ValueError("The saved 24px GFD differs from the audited baseline and alias build")
    document = json.loads(map_path.read_text(encoding="utf-8"))
    prior_aliases, required = alias_requirements(document, charset)
    gfd = Gfd.parse(gfd_data)
    verify_alias_gfd(gfd, prior_aliases, required, previous)
    added = prior_aliases.keys() - set(previous["preexisting_alias_codepoints"])
    return gfd.build([g for g in gfd.records if g.cp not in added]), previous


def main() -> int:
    ensure_utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-locale", type=Path,
                        help="regenerate the alias map and coverage snapshot from upstream zh-CN.json")
    args = parser.parse_args()
    required = [CLIENT_DLL, SHOP_ARC, COMMUNITY_ARC, CHARSET_JSON]
    missing_files = [str(p) for p in required if not p.is_file()]
    if missing_files:
        raise FileNotFoundError(f"missing required files: {missing_files}")
    target_data = json.loads(CHARSET_JSON.read_text(encoding="utf-8-sig"))
    target = set(target_data["codepoints"])
    if len(target) != 7269:
        raise ValueError(f"unexpected font charset size {len(target)}")
    map_path = FONT_ROOT / ALIAS_MAP_NAME
    stats_path = FONT_ROOT / FONT_STATS_NAME
    out24_dir = FONT_ROOT / "ddo_font_jpn"
    out9_dir = FONT_ROOT / "ddo_font_jpn_win_9p"
    if args.server_locale:
        alias_document = generate_alias_map(target, args.server_locale)
    else:
        alias_document = json.loads(map_path.read_text(encoding="utf-8"))
    aliases, required_coverage = alias_requirements(alias_document, target)

    community = parse_plain_arc(COMMUNITY_ARC)
    win_gfd_data = community[WIN_GFD_ARC]
    win_gfd = Gfd.parse(win_gfd_data)
    if (win_gfd.font_size, win_gfd.page_count, len(win_gfd.records)) != (32, 10, 7271):
        raise ValueError("unexpected community win GFD")
    win_tex_bytes = {page: community[WIN_TEX_ARC.format(page)] for page in range(10)}
    for page in range(9):
        validate_tex(win_tex_bytes[page], BC3_FORMAT)
    validate_tex(win_tex_bytes[9], L8_FORMAT)
    win_pages: Dict[int, bytearray] = {0: decode_bc3_green(win_tex_bytes[0]), 9: decode_l8(win_tex_bytes[9])}

    FONT_ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="job1_font_", dir=str(DATA)) as tmp:
        extracted = _extract_shop_with_dll(Path(tmp))
        original_gfd_data = (extracted / JPN_GFD).read_bytes()
        original_gfd = Gfd.parse(original_gfd_data)
        original_tex_bytes = {
            page: (extracted / JPN_TEX.format(page)).read_bytes()
            for page in range(original_gfd.page_count)
        }
        if target.issubset(g.cp for g in original_gfd.records):
            previous = json.loads(stats_path.read_text(encoding="utf-8"))
            out_tex = original_tex_bytes[0]
            saved_gfd = (out24_dir / "ddo_font_jpn.gfd").read_bytes()
            out_gfd, stats24 = read_saved_jpn24_base(saved_gfd, out_tex, previous, map_path, target)
            bbox_stats = previous["reference_bbox_comparison"]
        else:
            original_pages = {page: decode_bc3_green(tex) for page, tex in original_tex_bytes.items()}
            win_needed_pages = {g.page for g in win_gfd.records if g.cp in {ord(c) for c in "猫耳白【】"}}
            for page in win_needed_pages - win_pages.keys():
                win_pages[page] = decode_bc3_green(win_tex_bytes[page])
            bbox_stats = reference_bboxes(original_gfd, original_pages, win_gfd, win_pages)
            out_gfd, out_tex, stats24 = build_jpn24(
                original_gfd_data, original_tex_bytes[0], original_pages[0], win_gfd, win_pages, target
            )
        out9_gfd, out9_tex, stats9 = build_win9p(win_gfd, win_tex_bytes[0], win_pages, target)

    # Use the actual on-disk page 00 TEX for the preview and preserve its bytes.
    tex24 = (out24_dir / "ddo_font_jpn_00_ID_HQ.tex").read_bytes()
    tex9 = (out9_dir / "ddo_font_jpn_win_00_ID_HQ.tex").read_bytes()
    if (tex24, tex9) != (out_tex, out9_tex):
        raise ValueError("Existing 24px or 9-page TEX differs from the base layout; GFDs were not written")
    tex_sets = {
        "gui_cmn": win_tex_bytes,
        "ddo_font_jpn": {**original_tex_bytes, 0: tex24},
        "ddo_font_jpn_win_9p": {**{p: win_tex_bytes[p] for p in range(9)}, 0: tex9},
    }

    fonts = {}
    outputs = {}
    for folder, path, base, base_stats in (
        ("gui_cmn", FONT_ROOT / "ddo_font_jpn_win" / "ddo_font_jpn_win.gfd", win_gfd, {}),
        ("ddo_font_jpn", out24_dir / "ddo_font_jpn.gfd", Gfd.parse(out_gfd), stats24),
        ("ddo_font_jpn_win_9p", out9_dir / "ddo_font_jpn_win.gfd", Gfd.parse(out9_gfd), stats9),
    ):
        data, alias_stats = add_aliases(base, aliases)
        gfd = Gfd.parse(data)
        if gfd.prefix[:28] != base.prefix[:28] or gfd.prefix[32:] != base.prefix[32:]:
            raise ValueError(f"{folder}: unexpected GFD header change")
        coverage = verify_alias_gfd(gfd, aliases, {**required_coverage, "base_charset": target}, alias_stats)
        base_layout = base_stats.get("base_layout", {
            key: base_stats[key] for key in (
                "transplanted", "moved_from_page9", "reused_blank_page0_slot",
                "modified_pages", "modified_bc3_blocks",
            ) if key in base_stats
        })
        fonts[folder] = {
            **alias_stats,
            "base_layout": base_layout,
            "font_size": gfd.font_size,
            "page_count": gfd.page_count,
            "glyph_records": len(gfd.records),
            "unique_codepoints": len({g.cp for g in gfd.records}),
            "strictly_increasing": True,
            "unique": True,
            "gfd_size": len(data),
            "sha256_gfd": sha256(data),
            "sha256_tex": sha256(tex_sets[folder][0]),
            "tex_sha256_unchanged": True,
            "atlas_sha256": {f"{page:02d}": sha256(tex) for page, tex in tex_sets[folder].items()},
            "coverage": coverage,
        }
        outputs[folder] = (path, data)

    preview = FONT_ROOT / "preview_simplified_alias.png"
    preview_stats = render_preview(preview, [
        ("32px / 10 pages", outputs["gui_cmn"][1], tex_sets["gui_cmn"]),
        ("24px / 5 pages", outputs["ddo_font_jpn"][1], tex_sets["ddo_font_jpn"]),
    ])
    for path, data in outputs.values():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    if args.server_locale:
        map_path.write_text(json.dumps(alias_document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    report = {
        "extraction_method": "Arrowgene.Ddon.Client.dll (read-only)",
        "source_shop_arc": str(SHOP_ARC),
        "source_community_arc": str(COMMUNITY_ARC),
        "reference_bbox_comparison": bbox_stats,
        "main_source_gfd_sha256": sha256(win_gfd_data),
        "alias_map": ALIAS_MAP_NAME,
        "server_locale": alias_document["server_locale"],
        "fonts": fonts,
        "preview": str(preview),
        "preview_pixel_checks": preview_stats,
    }
    stats_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for folder, stats in fonts.items():
        print(f"[OK] {folder}: {stats['original_records']} original, {stats['duplicates_removed']} duplicates, "
              f"{stats['aliases_added']} aliases added, {stats['glyph_records']} final")
    print(f"[OK] All three atlas sets unchanged. Preview: {preview}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"[FAIL] {type(exc).__name__}: {exc}", file=sys.stderr)
        raise
