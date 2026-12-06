<#
.SYNOPSIS
    为 Dogma Rising、LegacyDDON 等独立客户端无损注入三套繁中字库（Windows 原生免装 Python）。
#>
[CmdletBinding()]
param(
    [string]$GameDir = "",
    [string]$ZipPath = "",
    [switch]$Download,
    [switch]$DryRun,
    [switch]$Verify,
    [switch]$Restore,
    [switch]$AllowRevivalDir,
    [switch]$Help
)

$ErrorActionPreference = "Stop"

$ZIP_NAME = "DDON_Traditional_Chinese_fonts_mod.zip"
$ZIP_URL = "https://raw.githubusercontent.com/Leiwenz/ddon-zh-hant-workbench/main/dist/$ZIP_NAME"
$GMD_URL = "https://raw.githubusercontent.com/Leiwenz/DDON-translation/refs/heads/zh-hant-s31-font-and-cleanup/Traditional%20Chinese/gmd.csv"

function Show-Usage {
    Write-Host "用法："
    Write-Host "  powershell -NoProfile -ExecutionPolicy Bypass -File tools\apply_fonts_for_rising.ps1 [选项]"
    Write-Host ""
    Write-Host "选项："
    Write-Host "  -GameDir <路径>     独立客户端目录（未指定时交互式提示输入）"
    Write-Host "  -ZipPath <路径>     指定本地字库 ZIP（也支持 zh-hant-pack.zip）"
    Write-Host "  -Download           从 GitHub 自动下载最新发布字库 ZIP"
    Write-Host "  -DryRun             只读预演检查，不改写游戏文件"
    Write-Host "  -Verify             只读逐个校验字体成员 SHA256"
    Write-Host "  -Restore            从首次原版备份还原所有已改归档"
    Write-Host "  -AllowRevivalDir    显式允许向检测到的 Revival 目录写入"
    Write-Host "  -Help               显示本帮助信息"
}

if ($Help) {
    Show-Usage
    exit 0
}

$activeModes = @($DryRun, $Verify, $Restore) | Where-Object { $_ }
if ($activeModes.Count -gt 1) {
    [Console]::Error.WriteLine("错误：-DryRun、-Verify、-Restore 不可同时指定。")
    exit 1
}
if ($ZipPath -and $Download) {
    [Console]::Error.WriteLine("错误：-ZipPath 与 -Download 不可同时指定。")
    exit 1
}

$csharpSource = @'
using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Security.Cryptography;
using System.Text;

namespace DdonRisingFontTool
{
    public sealed class BlowfishCompat
    {
        private const string PiBase64 =
            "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";

        private readonly uint[] _encryptP;
        private readonly uint[] _decryptP;
        private readonly uint[][] _boxes;

        public BlowfishCompat(byte[] key)
        {
            if (key == null || key.Length < 1 || key.Length > 56)
            {
                throw new ArgumentException("Blowfish key must be between 1 and 56 bytes.");
            }
            byte[] piBytes = Convert.FromBase64String(PiBase64);
            uint[] p = new uint[18];
            for (int i = 0; i < 18; i++)
            {
                p[i] = ReadUInt32BE(piBytes, i * 4);
            }
            uint[][] boxes = new uint[4][];
            int wordIdx = 18;
            for (int b = 0; b < 4; b++)
            {
                boxes[b] = new uint[256];
                for (int i = 0; i < 256; i++)
                {
                    boxes[b][i] = ReadUInt32BE(piBytes, wordIdx * 4);
                    wordIdx++;
                }
            }

            byte[] cyclic = new byte[72];
            for (int i = 0; i < 72; i++)
            {
                cyclic[i] = key[i % key.Length];
            }
            for (int i = 0; i < 18; i++)
            {
                p[i] ^= ReadUInt32BE(cyclic, i * 4);
            }

            _boxes = boxes;
            uint left = 0;
            uint right = 0;
            for (int i = 0; i < 18; i += 2)
            {
                Rounds(ref left, ref right, p);
                p[i] = left;
                p[i + 1] = right;
            }
            for (int b = 0; b < 4; b++)
            {
                for (int i = 0; i < 256; i += 2)
                {
                    Rounds(ref left, ref right, p);
                    boxes[b][i] = left;
                    boxes[b][i + 1] = right;
                }
            }

            _encryptP = (uint[])p.Clone();
            _decryptP = new uint[18];
            for (int i = 0; i < 18; i++)
            {
                _decryptP[i] = p[17 - i];
            }
        }

        private void Rounds(ref uint left, ref uint right, uint[] p)
        {
            uint[] s0 = _boxes[0];
            uint[] s1 = _boxes[1];
            uint[] s2 = _boxes[2];
            uint[] s3 = _boxes[3];
            for (int i = 0; i < 16; i++)
            {
                left ^= p[i];
                uint mixed = (uint)((s0[left >> 24] + s1[(left >> 16) & 255]) ^ s2[(left >> 8) & 255]) + s3[left & 255];
                uint nextLeft = right ^ mixed;
                right = left;
                left = nextLeft;
            }
            uint finalLeft = right ^ p[17];
            uint finalRight = left ^ p[16];
            left = finalLeft;
            right = finalRight;
        }

        public byte[] Ecb(byte[] data, bool decrypt)
        {
            if (decrypt && (data.Length % 8) != 0)
            {
                throw new InvalidDataException("ARCC encrypted region must be a multiple of 8 bytes.");
            }
            int paddedLen = (data.Length + 7) & ~7;
            byte[] input = data;
            if (paddedLen != data.Length)
            {
                input = new byte[paddedLen];
                Buffer.BlockCopy(data, 0, input, 0, data.Length);
            }
            byte[] output = new byte[paddedLen];
            uint[] p = decrypt ? _decryptP : _encryptP;
            for (int off = 0; off < paddedLen; off += 8)
            {
                uint left = ReadUInt32LE(input, off);
                uint right = ReadUInt32LE(input, off + 4);
                Rounds(ref left, ref right, p);
                WriteUInt32LE(output, off, left);
                WriteUInt32LE(output, off + 4, right);
            }
            return output;
        }

        internal static uint ReadUInt32BE(byte[] buf, int off)
        {
            return ((uint)buf[off] << 24) | ((uint)buf[off + 1] << 16) | ((uint)buf[off + 2] << 8) | buf[off + 3];
        }

        internal static uint ReadUInt32LE(byte[] buf, int off)
        {
            return (uint)buf[off] | ((uint)buf[off + 1] << 8) | ((uint)buf[off + 2] << 16) | ((uint)buf[off + 3] << 24);
        }

        internal static void WriteUInt32LE(byte[] buf, int off, uint value)
        {
            buf[off] = (byte)(value & 0xFF);
            buf[off + 1] = (byte)((value >> 8) & 0xFF);
            buf[off + 2] = (byte)((value >> 16) & 0xFF);
            buf[off + 3] = (byte)((value >> 24) & 0xFF);
        }
    }

    public sealed class ArcEntry
    {
        public byte[] NameField;
        public string Name;
        public uint ExtHash;
        public uint StoredSize;
        public uint SizeAndFlags;
        public uint Offset;

        public uint RawSize { get { return SizeAndFlags & 0x1FFFFFFFu; } }
        public uint Compression { get { return SizeAndFlags >> 29; } }
        public long End { get { return (long)Offset + (long)StoredSize; } }
    }

    public sealed class ArcArchive
    {
        private const int HeaderSize = 8;
        private const int IndexSize = 80;
        private const uint SizeMask = 0x1FFFFFFFu;
        private static readonly byte[] ArccKeyBytes = Encoding.UTF8.GetBytes("ABB(DF2I8[{Y-oS_CCMy(@<}qR}WYX11M)w[5V.~CbjwM5q<F1Iab+-");
        private static BlowfishCompat _cachedCipher;

        private readonly byte[] _data;
        private readonly string _magic;
        private readonly ushort _version;
        private readonly bool _encrypted;
        private readonly int _indexEnd;
        private readonly ArcEntry[] _entries;
        private readonly int[] _dataOrder;

        public string Magic { get { return _magic; } }
        public ushort Version { get { return _version; } }
        public bool Encrypted { get { return _encrypted; } }
        public int EntryCount { get { return _entries.Length; } }

        private static BlowfishCompat GetCipher()
        {
            if (_cachedCipher == null)
            {
                _cachedCipher = new BlowfishCompat(ArccKeyBytes);
            }
            return _cachedCipher;
        }

        public ArcArchive(byte[] data)
        {
            if (data == null || data.Length < HeaderSize)
            {
                throw new InvalidDataException("ARC 文件头不完整");
            }
            _data = data;
            _magic = Encoding.ASCII.GetString(data, 0, 4);
            _version = (ushort)(data[4] | (data[5] << 8));
            ushort count = (ushort)(data[6] | (data[7] << 8));
            if ((_magic != "ARC\0" && _magic != "ARCC") || _version != 7)
            {
                throw new InvalidDataException(string.Format("不支持的 ARC 格式 {0} v{1}", _magic.Replace("\0", "\\0"), _version));
            }
            _encrypted = (_magic == "ARCC");
            _indexEnd = HeaderSize + count * IndexSize;
            if (_indexEnd > data.Length)
            {
                throw new InvalidDataException("ARC 索引表不完整");
            }

            byte[] records = new byte[count * IndexSize];
            Buffer.BlockCopy(data, HeaderSize, records, 0, records.Length);
            if (_encrypted)
            {
                records = GetCipher().Ecb(records, true);
            }

            _entries = new ArcEntry[count];
            _dataOrder = new int[count];
            for (int i = 0; i < count; i++)
            {
                int off = i * IndexSize;
                byte[] nameField = new byte[64];
                Buffer.BlockCopy(records, off, nameField, 0, 64);
                int nul = Array.IndexOf<byte>(nameField, 0);
                int nameLen = nul >= 0 ? nul : 64;
                string name = Encoding.UTF8.GetString(nameField, 0, nameLen);

                ArcEntry entry = new ArcEntry();
                entry.NameField = nameField;
                entry.Name = name;
                entry.ExtHash = BlowfishCompat.ReadUInt32LE(records, off + 64);
                entry.StoredSize = BlowfishCompat.ReadUInt32LE(records, off + 68);
                entry.SizeAndFlags = BlowfishCompat.ReadUInt32LE(records, off + 72);
                entry.Offset = BlowfishCompat.ReadUInt32LE(records, off + 76);
                _entries[i] = entry;
                _dataOrder[i] = i;
            }

            Array.Sort(_dataOrder, delegate(int a, int b) {
                int cmp = _entries[a].Offset.CompareTo(_entries[b].Offset);
                if (cmp != 0) return cmp;
                return _entries[a].StoredSize.CompareTo(_entries[b].StoredSize);
            });

            long end = _indexEnd;
            for (int k = 0; k < _dataOrder.Length; k++)
            {
                ArcEntry e = _entries[_dataOrder[k]];
                if ((long)e.Offset < end || e.End > data.Length)
                {
                    throw new InvalidDataException(string.Format("ARC 成员范围无效或重叠：{0}", e.Name));
                }
                if (_encrypted && (e.StoredSize == 0 || (e.StoredSize % 8) != 0))
                {
                    throw new InvalidDataException(string.Format("ARCC 成员长度未按 8 字节对齐：{0}", e.Name));
                }
                end = e.End;
            }
        }

        public int Find(string name, uint extHash)
        {
            string lookup = name.Replace('/', '\\').ToLowerInvariant();
            int found = -1;
            int hits = 0;
            for (int i = 0; i < _entries.Length; i++)
            {
                if (_entries[i].ExtHash == extHash && _entries[i].Name.Replace('/', '\\').ToLowerInvariant() == lookup)
                {
                    found = i;
                    hits++;
                }
            }
            if (hits != 1)
            {
                throw new InvalidDataException(string.Format("预期恰好一个字体成员，找到 {0} 个：{1}.{2:X8}", hits, name, extHash));
            }
            return found;
        }

        private byte[] StoredBytes(int number)
        {
            ArcEntry e = _entries[number];
            byte[] slice = new byte[e.StoredSize];
            Buffer.BlockCopy(_data, (int)e.Offset, slice, 0, (int)e.StoredSize);
            return slice;
        }

        public byte[] Read(int number)
        {
            bool wasCompressed;
            return DecodeMember(number, out wasCompressed);
        }

        private byte[] DecodeMember(int number, out bool wasCompressed)
        {
            ArcEntry entry = _entries[number];
            byte[] stored = StoredBytes(number);
            if (_encrypted)
            {
                stored = GetCipher().Ecb(stored, true);
            }

            bool canBeRaw = (!_encrypted && entry.StoredSize == entry.RawSize);
            byte[] raw;
            string err;
            if (TryDecompressZlib(stored, (int)entry.RawSize, _encrypted, out raw, out err))
            {
                wasCompressed = true;
                return raw;
            }
            if (canBeRaw)
            {
                wasCompressed = false;
                return stored;
            }
            throw new InvalidDataException(string.Format("成员 zlib 解压失败：{0}（{1}）", entry.Name, err));
        }

        public byte[] Rebuild(Dictionary<int, byte[]> replacements)
        {
            if (replacements == null || replacements.Count == 0)
            {
                return _data;
            }
            foreach (int idx in replacements.Keys)
            {
                if (idx < 0 || idx >= _entries.Length)
                {
                    throw new ArgumentOutOfRangeException("replacements", "替换成员的索引超出范围");
                }
            }

            MemoryStream output = new MemoryStream(_data.Length + 65536);
            output.Write(_data, 0, _indexEnd);
            byte[] indexCopy = new byte[_indexEnd - HeaderSize];
            Buffer.BlockCopy(_data, HeaderSize, indexCopy, 0, indexCopy.Length);

            int cursor = _indexEnd;
            for (int k = 0; k < _dataOrder.Length; k++)
            {
                int number = _dataOrder[k];
                ArcEntry entry = _entries[number];
                if ((int)entry.Offset > cursor)
                {
                    output.Write(_data, cursor, (int)entry.Offset - cursor);
                }

                long newOffset = output.Position;
                if (newOffset > uint.MaxValue)
                {
                    throw new InvalidDataException(string.Format("成员偏移超出 v7 字段范围：{0}", entry.Name));
                }

                byte[] stored;
                uint newStoredSize = entry.StoredSize;
                uint newSizeAndFlags = entry.SizeAndFlags;
                if (replacements.ContainsKey(number))
                {
                    byte[] raw = replacements[number];
                    if ((uint)raw.Length > SizeMask)
                    {
                        throw new InvalidDataException(string.Format("字体原始大小超出 v7 字段范围：{0}", entry.Name));
                    }
                    bool wasCompressed;
                    bool shouldCompress = _encrypted || entry.StoredSize != entry.RawSize;
                    if (!shouldCompress)
                    {
                        DecodeMember(number, out wasCompressed);
                        shouldCompress = wasCompressed;
                    }
                    if (shouldCompress)
                    {
                        byte[] compressed = CompressZlib(raw);
                        stored = _encrypted ? GetCipher().Ecb(compressed, false) : compressed;
                    }
                    else
                    {
                        stored = raw;
                    }
                    newStoredSize = (uint)stored.Length;
                    newSizeAndFlags = (entry.Compression << 29) | (uint)raw.Length;
                }
                else
                {
                    stored = StoredBytes(number);
                }

                if (newStoredSize != entry.StoredSize || newSizeAndFlags != entry.SizeAndFlags || (uint)newOffset != entry.Offset)
                {
                    byte[] rec = new byte[IndexSize];
                    Buffer.BlockCopy(entry.NameField, 0, rec, 0, 64);
                    BlowfishCompat.WriteUInt32LE(rec, 64, entry.ExtHash);
                    BlowfishCompat.WriteUInt32LE(rec, 68, newStoredSize);
                    BlowfishCompat.WriteUInt32LE(rec, 72, newSizeAndFlags);
                    BlowfishCompat.WriteUInt32LE(rec, 76, (uint)newOffset);
                    if (_encrypted)
                    {
                        rec = GetCipher().Ecb(rec, false);
                    }
                    Buffer.BlockCopy(rec, 0, indexCopy, number * IndexSize, IndexSize);
                }

                output.Write(stored, 0, stored.Length);
                cursor = (int)entry.End;
            }

            if (cursor < _data.Length)
            {
                output.Write(_data, cursor, _data.Length - cursor);
            }

            byte[] result = output.ToArray();
            Buffer.BlockCopy(indexCopy, 0, result, HeaderSize, indexCopy.Length);
            return result;
        }

        private static uint Adler32(byte[] data)
        {
            const uint mod = 65521;
            uint s1 = 1;
            uint s2 = 0;
            for (int i = 0; i < data.Length; i++)
            {
                s1 += data[i];
                if (s1 >= mod) s1 -= mod;
                s2 += s1;
                if (s2 >= mod) s2 -= mod;
            }
            return (s2 << 16) | s1;
        }

        private static byte[] CompressZlib(byte[] raw)
        {
            MemoryStream ms = new MemoryStream();
            ms.WriteByte(0x78);
            ms.WriteByte(0x9C);
            using (DeflateStream ds = new DeflateStream(ms, CompressionLevel.Optimal, true))
            {
                ds.Write(raw, 0, raw.Length);
            }
            uint adler = Adler32(raw);
            ms.WriteByte((byte)((adler >> 24) & 0xFF));
            ms.WriteByte((byte)((adler >> 16) & 0xFF));
            ms.WriteByte((byte)((adler >> 8) & 0xFF));
            ms.WriteByte((byte)(adler & 0xFF));
            return ms.ToArray();
        }

        private static bool TryDecompressZlib(byte[] stored, int expectedRawSize, bool allowTrailingPadding, out byte[] raw, out string error)
        {
            raw = null;
            error = null;
            if (stored == null || stored.Length < 6)
            {
                error = "zlib 流过短";
                return false;
            }
            byte cmf = stored[0];
            byte flg = stored[1];
            if ((cmf & 0x0F) != 8 || (((cmf << 8) | flg) % 31) != 0 || (flg & 0x20) != 0)
            {
                error = "zlib 头无效";
                return false;
            }

            try
            {
                MemoryStream src = new MemoryStream(stored, 2, stored.Length - 2);
                MemoryStream dst = new MemoryStream(expectedRawSize > 0 ? expectedRawSize : 256);
                using (DeflateStream ds = new DeflateStream(src, CompressionMode.Decompress))
                {
                    ds.CopyTo(dst);
                }
                raw = dst.ToArray();
            }
            catch (Exception ex)
            {
                error = ex.Message;
                return false;
            }

            if (raw.Length != expectedRawSize)
            {
                error = string.Format("解压后长度不符：实际 {0}，预期 {1}", raw.Length, expectedRawSize);
                return false;
            }

            uint actualAdler = Adler32(raw);
            bool adlerMatched = false;
            for (int pad = 0; pad <= 7; pad++)
            {
                int adlerOff = stored.Length - 4 - pad;
                if (adlerOff < 2) break;
                if (BlowfishCompat.ReadUInt32BE(stored, adlerOff) == actualAdler)
                {
                    bool validTail = allowTrailingPadding;
                    if (!validTail)
                    {
                        validTail = true;
                        for (int t = stored.Length - pad; t < stored.Length; t++)
                        {
                            if (stored[t] != 0) { validTail = false; break; }
                        }
                    }
                    if (validTail)
                    {
                        adlerMatched = true;
                        break;
                    }
                }
            }
            if (!adlerMatched)
            {
                error = "Adler-32 校验和不符";
                return false;
            }
            return true;
        }
    }
}
'@

Add-Type -TypeDefinition $csharpSource -ReferencedAssemblies @("System.IO.Compression") -Language CSharp
Add-Type -AssemblyName System.IO.Compression.FileSystem

$FONT_HASHES = @{
    ".gfd" = [uint32]0x2D462600
    ".tex" = [uint32]0x241F5DEB
}
$FONT_SIGNATURES = @{
    [uint32]0x2D462600 = "47464400" # "GFD\0"
    [uint32]0x241F5DEB = "54455800" # "TEX\0"
}
$RESERVED_NAMES = [System.Collections.Generic.HashSet[string]]::new(
    [string[]]@("CON","PRN","AUX","NUL","COM1","COM2","COM3","COM4","COM5","COM6","COM7","COM8","COM9","LPT1","LPT2","LPT3","LPT4","LPT5","LPT6","LPT7","LPT8","LPT9"),
    [System.StringComparer]::OrdinalIgnoreCase
)

function Get-Sha256Hex {
    param([byte[]]$Bytes)
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try {
        $hash = $sha.ComputeHash($Bytes)
        return ([System.BitConverter]::ToString($hash)).Replace("-", "").ToLowerInvariant()
    } finally {
        $sha.Dispose()
    }
}

function Get-RelativeParts {
    param([string]$Value)
    if ([string]::IsNullOrEmpty($Value)) {
        throw "不安全的相对路径：空值"
    }
    $parts = $Value.Replace('\', '/').Split('/')
    foreach ($part in $parts) {
        if ([string]::IsNullOrEmpty($part) -or $part -eq "." -or $part -eq ".." -or
            $part.EndsWith(" ") -or $part.EndsWith(".") -or
            $part -match '[<>:"|?*\x00-\x1F]') {
            throw "不安全的相对路径：$Value"
        }
        $baseName = [System.IO.Path]::GetFileNameWithoutExtension($part)
        if ($RESERVED_NAMES.Contains($part) -or $RESERVED_NAMES.Contains($baseName)) {
            throw "不安全的保留文件名：$Value"
        }
    }
    return $parts
}

function Get-ArcRelative {
    param([string]$Value)
    $parts = Get-RelativeParts $Value
    $last = $parts[$parts.Length - 1]
    if ([System.IO.Path]::GetExtension($last).ToLowerInvariant() -ne ".arc") {
        throw "预期 .arc 路径：$Value"
    }
    return ($parts -join "/")
}

function Assert-NoReparsePoint {
    param([string]$Path, [string]$Root)
    $cur = [System.IO.Path]::GetFullPath($Path)
    $rootFull = [System.IO.Path]::GetFullPath($Root)
    while ($true) {
        if ([System.IO.File]::Exists($cur) -or [System.IO.Directory]::Exists($cur)) {
            $attr = [System.IO.File]::GetAttributes($cur)
            if (($attr -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) {
                throw "路径经过符号链接或目录联接：$cur"
            }
        }
        if ([string]::Equals($cur, $rootFull, [System.StringComparison]::OrdinalIgnoreCase)) { break }
        $parent = [System.IO.Path]::GetDirectoryName($cur)
        if ([string]::IsNullOrEmpty($parent) -or $parent -eq $cur) { break }
        $cur = $parent
    }
}

function Resolve-ConfinedPath {
    param([string]$Root, [string]$Relative)
    $parts = Get-RelativeParts $Relative
    $combined = $Root
    foreach ($p in $parts) {
        $combined = [System.IO.Path]::Combine($combined, $p)
    }
    $full = [System.IO.Path]::GetFullPath($combined)
    Assert-NoReparsePoint -Path $full -Root $Root
    return $full
}

function Move-FileAtomic {
    param([string]$SourcePath, [string]$TargetPath)
    if ([System.IO.File]::Exists($TargetPath)) {
        $bak = $TargetPath + "." + [System.Guid]::NewGuid().ToString("N") + ".bak"
        try {
            [System.IO.File]::Replace($SourcePath, $TargetPath, $bak, $true)
        } finally {
            if ([System.IO.File]::Exists($bak)) {
                try { [System.IO.File]::Delete($bak) } catch {}
            }
        }
    } else {
        [System.IO.File]::Move($SourcePath, $TargetPath)
    }
}

function Write-AtomicBytes {
    param([string]$TargetPath, [byte[]]$Bytes)
    $dir = [System.IO.Path]::GetDirectoryName($TargetPath)
    if (-not [System.IO.Directory]::Exists($dir)) {
        [System.IO.Directory]::CreateDirectory($dir) | Out-Null
    }
    $fileName = [System.IO.Path]::GetFileName($TargetPath)
    $tmp = [System.IO.Path]::Combine($dir, (".{0}.{1}.tmp" -f $fileName, [System.Guid]::NewGuid().ToString("N")))
    try {
        [System.IO.File]::WriteAllBytes($tmp, $Bytes)
        Move-FileAtomic -SourcePath $tmp -TargetPath $TargetPath
    } finally {
        if ([System.IO.File]::Exists($tmp)) {
            try { [System.IO.File]::Delete($tmp) } catch {}
        }
    }
}

function Read-ManifestFromZipBytes {
    param([byte[]]$ZipBytes)
    $ms = New-Object System.IO.MemoryStream(, $ZipBytes)
    $zip = New-Object System.IO.Compression.ZipArchive($ms, [System.IO.Compression.ZipArchiveMode]::Read)
    try {
        return Read-ManifestFromArchive $zip
    } finally {
        $zip.Dispose()
        $ms.Dispose()
    }
}

function Read-ManifestFromZipFile {
    param([string]$Path)
    $zip = [System.IO.Compression.ZipFile]::OpenRead($Path)
    try {
        return Read-ManifestFromArchive $zip
    } finally {
        $zip.Dispose()
    }
}

function Read-ManifestFromArchive {
    param([System.IO.Compression.ZipArchive]$Archive)
    $manifestEntry = $Archive.GetEntry("manifest.json")
    if ($null -eq $manifestEntry) {
        throw "ZIP 中找不到 manifest.json"
    }
    $sr = New-Object System.IO.StreamReader($manifestEntry.Open(), [System.Text.Encoding]::UTF8, $true)
    try {
        $manifestText = $sr.ReadToEnd()
    } finally {
        $sr.Dispose()
    }
    $manifest = $manifestText | ConvertFrom-Json

    $packs = New-Object "System.Collections.Generic.Dictionary[string, object]" ([System.StringComparer]::Ordinal)
    $archiveNames = @{}
    $payloadCache = @{}
    $seen = New-Object "System.Collections.Generic.HashSet[string]" ([System.StringComparer]::Ordinal)

    foreach ($group in $manifest.arcs) {
        foreach ($action in $group.actions) {
            if ($action.action -ne "replace") { continue }
            $relative = Get-ArcRelative $group.arc
            $relKey = $relative.ToLowerInvariant()
            if ($archiveNames.ContainsKey($relKey)) {
                $relative = $archiveNames[$relKey]
            } else {
                $archiveNames[$relKey] = $relative
            }

            $src = (Get-RelativeParts $action.src) -join "/"
            $dstParts = Get-RelativeParts $action.dst
            if ($dstParts.Length -lt 3 -or $dstParts[0].ToLowerInvariant() -ne "ui" -or $dstParts[1].ToLowerInvariant() -ne "00_font") {
                throw "替换目标须位于 ui\00_font：$($action.dst)"
            }
            $last = $dstParts[$dstParts.Length - 1]
            $stem = [System.IO.Path]::GetFileNameWithoutExtension($last)
            $dstExt = [System.IO.Path]::GetExtension($last).ToLowerInvariant()
            $srcExt = [System.IO.Path]::GetExtension($src).ToLowerInvariant()

            $srcHash = $null
            if ($FONT_HASHES.ContainsKey($srcExt)) {
                $srcHash = $FONT_HASHES[$srcExt]
            } elseif ($srcExt -match '^\.[0-9a-f]{8}$') {
                $srcHash = [Convert]::ToUInt32($srcExt.Substring(1), 16)
            }

            $dstHash = $null
            if ($dstExt) {
                $dstHash = $FONT_HASHES[$dstExt]
            } else {
                $dstHash = $srcHash
            }

            if ($null -eq $dstHash -or -not $FONT_SIGNATURES.ContainsKey($dstHash) -or ($null -ne $srcHash -and $srcHash -ne $dstHash)) {
                throw "清单字体扩展名或哈希不符：$src -> $($action.dst)"
            }

            $prefixParts = @()
            for ($i = 0; $i -lt $dstParts.Length - 1; $i++) { $prefixParts += $dstParts[$i] }
            $prefixParts += $stem
            $memberName = $prefixParts -join "\"

            $dupKey = "{0}|{1}|{2}" -f $relative, $memberName.ToLowerInvariant(), $dstHash
            if (-not $seen.Add($dupKey)) {
                throw "清单重复替换成员：$relative / $($action.dst)"
            }

            if (-not $payloadCache.ContainsKey($src)) {
                $matches = @($Archive.Entries | Where-Object { $_.FullName -eq $src })
                if ($matches.Count -ne 1) {
                    throw "ZIP 字体文件缺失或重名：$src"
                }
                $ms = New-Object System.IO.MemoryStream
                $entryStream = $matches[0].Open()
                try {
                    $entryStream.CopyTo($ms)
                } finally {
                    $entryStream.Dispose()
                }
                $bytes = $ms.ToArray()
                $ms.Dispose()
                $payloadCache[$src] = @{
                    Data   = $bytes
                    Digest = Get-Sha256Hex $bytes
                }
            }

            $payloadObj = $payloadCache[$src]
            $bytesData = $payloadObj.Data
            if ($bytesData.Length -lt 4) {
                throw "ZIP 字体文件损坏：$src"
            }
            $sigHex = ([System.BitConverter]::ToString($bytesData, 0, 4)).Replace("-", "")
            if ($sigHex -ne $FONT_SIGNATURES[$dstHash]) {
                throw "ZIP 字体文件类型不符：$src"
            }

            if (-not $packs.ContainsKey($relative)) {
                $packs[$relative] = New-Object "System.Collections.Generic.List[object]"
            }
            $packs[$relative].Add(@{
                Name        = $memberName
                ExtHash     = $dstHash
                Data        = $bytesData
                Digest      = $payloadObj.Digest
                Destination = [string]$action.dst
            })
        }
    }

    if ($packs.Count -eq 0) {
        throw "manifest.json 没有可注入的字体替换项"
    }
    return $packs
}

function Load-FontPacks {
    if ($ZipPath) {
        if (-not (Test-Path -LiteralPath $ZipPath -PathType Leaf)) {
            throw "找不到指定的字库 ZIP：$ZipPath"
        }
        $resolvedZip = (Resolve-Path -LiteralPath $ZipPath).Path
        Write-Host "字库 ZIP：$resolvedZip"
        return Read-ManifestFromZipFile $resolvedZip
    }

    $repoRoot = Split-Path -Parent $PSScriptRoot
    $candidates = @(
        (Join-Path (Join-Path $repoRoot "dist") $ZIP_NAME),
        (Join-Path $PSScriptRoot $ZIP_NAME),
        (Join-Path $repoRoot $ZIP_NAME),
        (Join-Path (Join-Path $PSScriptRoot "cache") $ZIP_NAME)
    )

    $foundZip = $null
    if (-not $Download) {
        foreach ($c in $candidates) {
            if ([System.IO.File]::Exists($c)) {
                $foundZip = $c
                break
            }
        }
    }

    if ($null -ne $foundZip) {
        Write-Host "字库 ZIP：$foundZip"
        return Read-ManifestFromZipFile $foundZip
    }

    if (-not $Download) {
        Write-Host "未在本地找到 $ZIP_NAME，正在自动从 GitHub 下载官方繁中字库包..."
    } else {
        Write-Host "正在从 GitHub 下载字库 ZIP：$ZIP_URL"
    }

    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    $wc = New-Object System.Net.WebClient
    $wc.Headers.Add("User-Agent", "ddon-zh-hant-workbench-rising-font-tool/1.0")
    try {
        $zipBytes = $wc.DownloadData($ZIP_URL)
    } finally {
        $wc.Dispose()
    }

    $packs = Read-ManifestFromZipBytes $zipBytes
    if (-not ($DryRun -or $Verify)) {
        $cachePath = Resolve-ConfinedPath $PSScriptRoot "cache/$ZIP_NAME"
        Write-AtomicBytes -TargetPath $cachePath -Bytes $zipBytes
        Write-Host "已缓存字库 ZIP：$cachePath"
    } else {
        Write-Host "已读取远程字库 ZIP：$ZIP_URL"
    }
    return $packs
}

function Test-IsRevivalDir {
    param([string]$GameRoot)
    $launcher = Join-Path $GameRoot "ddo_launcher.exe"
    if ([System.IO.File]::Exists($launcher)) {
        return $true
    }
    $parts = $GameRoot.Split([char[]]@('\', '/'), [System.StringSplitOptions]::RemoveEmptyEntries)
    foreach ($part in $parts) {
        $lower = $part.ToLowerInvariant()
        if ($lower -match '(?<![a-z0-9])revival(?![a-z0-9])') { return $true }
        $stripped = $lower -replace '[^a-z0-9]', ''
        if ($stripped.StartsWith("ddonrevival") -or $stripped.StartsWith("ddorevival")) { return $true }
    }
    return $false
}

function Read-BackupMeta {
    param([string]$MetaPath)
    $records = [ordered]@{}
    if (-not [System.IO.File]::Exists($MetaPath)) {
        return $records
    }
    $raw = [System.IO.File]::ReadAllText($MetaPath, [System.Text.Encoding]::UTF8) | ConvertFrom-Json
    $seen = New-Object "System.Collections.Generic.HashSet[string]" ([System.StringComparer]::OrdinalIgnoreCase)
    if ($null -ne $raw.archives) {
        foreach ($prop in $raw.archives.PSObject.Properties) {
            $rel = $prop.Name
            if ((Get-ArcRelative $rel) -ne $rel -or -not $seen.Add($rel)) {
                throw "备份清单路径非规范或重复：$rel"
            }
            $rec = $prop.Value
            if ([string]$rec.sha256 -notmatch '^[0-9a-f]{64}$') {
                throw "备份清单 SHA256 无效：$rel"
            }
            [void][DateTimeOffset]::Parse([string]$rec.created_at)
            $records[$rel] = @{
                sha256     = [string]$rec.sha256
                created_at = [string]$rec.created_at
            }
        }
    }
    return $records
}

function Write-OriginalBackupIfMissing {
    param([string]$BackupFilePath, [byte[]]$Data, [string]$ExpectedSha256)
    $parentDir = [System.IO.Path]::GetDirectoryName($BackupFilePath)
    if (-not [System.IO.File]::Exists($BackupFilePath)) {
        if ($ExpectedSha256) {
            throw "原版备份文件缺失：$BackupFilePath"
        }
        if (-not [System.IO.Directory]::Exists($parentDir)) {
            [System.IO.Directory]::CreateDirectory($parentDir) | Out-Null
        }
        $fs = [System.IO.File]::Open($BackupFilePath, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
        try {
            $fs.Write($Data, 0, $Data.Length)
            $fs.Flush()
        } finally {
            $fs.Dispose()
        }
    }
    $storedBytes = [System.IO.File]::ReadAllBytes($BackupFilePath)
    $digest = Get-Sha256Hex $storedBytes
    if ($ExpectedSha256 -and $digest -ne $ExpectedSha256) {
        throw "原版备份 SHA256 不符：$BackupFilePath"
    }
    if (-not $ExpectedSha256) {
        [void](New-Object DdonRisingFontTool.ArcArchive(, $storedBytes))
    }
    $created = [System.IO.File]::GetLastWriteTimeUtc($BackupFilePath).ToString("o")
    return @{
        sha256     = $digest
        created_at = $created
    }
}

function Invoke-WithWriteLock {
    param([string]$BackupRoot, [scriptblock]$ScriptBlock)
    if (-not [System.IO.Directory]::Exists($BackupRoot)) {
        [System.IO.Directory]::CreateDirectory($BackupRoot) | Out-Null
    }
    $lockPath = Resolve-ConfinedPath $BackupRoot ".lock"
    $lockStream = $null
    try {
        try {
            $lockStream = [System.IO.File]::Open($lockPath, [System.IO.FileMode]::OpenOrCreate, [System.IO.FileAccess]::ReadWrite, [System.IO.FileShare]::None)
        } catch {
            throw "该客户端已有注入或还原任务：$BackupRoot"
        }
        & $ScriptBlock
    } finally {
        if ($null -ne $lockStream) {
            $lockStream.Dispose()
        }
    }
}

function Invoke-ApplyPlans {
    param([string]$RomRoot, [string]$GameRoot, [System.Collections.Generic.List[object]]$Plans)
    $backupRoot = Resolve-ConfinedPath $GameRoot "_zh_font_backup"
    try {
        Invoke-WithWriteLock $backupRoot {
            $metaPath = Resolve-ConfinedPath $backupRoot "backup_meta.json"
            $records = Read-BackupMeta $metaPath
            $recordedByLower = @{}
            foreach ($k in $records.Keys) {
                $recordedByLower[$k.ToLowerInvariant()] = $k
            }

            $newRecords = [ordered]@{}
            foreach ($k in $records.Keys) { $newRecords[$k] = $records[$k] }
            $changedMeta = $false

            foreach ($plan in $Plans) {
                $livePath = Resolve-ConfinedPath $RomRoot $plan.Relative
                $originalBytes = [System.IO.File]::ReadAllBytes($livePath)
                if ((Get-Sha256Hex $originalBytes) -ne $plan.BeforeSha256) {
                    throw "预演后归档已被其他进程修改，请重试：$livePath"
                }
                $lower = $plan.Relative.ToLowerInvariant()
                $relKey = if ($recordedByLower.ContainsKey($lower)) { $recordedByLower[$lower] } else { $plan.Relative }
                $backupFile = Resolve-ConfinedPath $backupRoot ("rom/" + $relKey)
                $existingRec = if ($records.Contains($relKey)) { $records[$relKey] } else { $null }
                $expectedSha = if ($null -ne $existingRec) { $existingRec.sha256 } else { $null }
                $checkedRec = Write-OriginalBackupIfMissing -BackupFilePath $backupFile -Data $originalBytes -ExpectedSha256 $expectedSha
                if (-not $records.Contains($relKey)) {
                    $newRecords[$relKey] = $checkedRec
                    $changedMeta = $true
                }
            }

            if ($changedMeta) {
                $jsonText = (@{ archives = $newRecords } | ConvertTo-Json -Depth 5) + "`n"
                Write-AtomicBytes -TargetPath $metaPath -Bytes ([System.Text.Encoding]::UTF8.GetBytes($jsonText))
            }

            foreach ($plan in $Plans) {
                $livePath = Resolve-ConfinedPath $RomRoot $plan.Relative
                if ((Get-Sha256Hex ([System.IO.File]::ReadAllBytes($livePath))) -ne $plan.BeforeSha256) {
                    throw "归档已被其他进程修改，请重试：$livePath"
                }
                Move-FileAtomic -SourcePath $plan.StagedPath -TargetPath $livePath
                Write-Host ("[已注入] {0}" -f $plan.Relative)
            }
        }
    } finally {
        foreach ($plan in $Plans) {
            if ($plan.StagedPath -and [System.IO.File]::Exists($plan.StagedPath)) {
                try { [System.IO.File]::Delete($plan.StagedPath) } catch {}
            }
        }
    }
}

function Invoke-RestoreBackups {
    param([string]$GameRoot, [string]$RomRoot)
    $backupRoot = Resolve-ConfinedPath $GameRoot "_zh_font_backup"
    if (-not [System.IO.Directory]::Exists($backupRoot)) {
        throw "找不到原版备份目录：$backupRoot"
    }
    Invoke-WithWriteLock $backupRoot {
        $metaPath = Resolve-ConfinedPath $backupRoot "backup_meta.json"
        $records = Read-BackupMeta $metaPath
        if ($records.Count -eq 0) {
            throw "找不到已记录的原版归档备份"
        }

        $stagedList = New-Object "System.Collections.Generic.List[object]"
        try {
            foreach ($rel in $records.Keys) {
                $rec = $records[$rel]
                $backupFile = Resolve-ConfinedPath $backupRoot ("rom/" + $rel)
                if (-not [System.IO.File]::Exists($backupFile)) {
                    throw "原版备份文件缺失：$backupFile"
                }
                $data = [System.IO.File]::ReadAllBytes($backupFile)
                if ((Get-Sha256Hex $data) -ne $rec.sha256) {
                    throw "原版备份 SHA256 不符：$backupFile"
                }
                $targetPath = Resolve-ConfinedPath $RomRoot $rel
                $targetDir = [System.IO.Path]::GetDirectoryName($targetPath)
                if (-not [System.IO.Directory]::Exists($targetDir)) {
                    [System.IO.Directory]::CreateDirectory($targetDir) | Out-Null
                }
                $tmpPath = [System.IO.Path]::Combine($targetDir, (".{0}.{1}.tmp" -f [System.IO.Path]::GetFileName($targetPath), [System.Guid]::NewGuid().ToString("N")))
                [System.IO.File]::WriteAllBytes($tmpPath, $data)
                $stagedList.Add(@{
                    Relative   = $rel
                    TargetPath = $targetPath
                    StagedPath = $tmpPath
                })
            }

            foreach ($item in $stagedList) {
                [void](Resolve-ConfinedPath $RomRoot $item.Relative)
                Move-FileAtomic -SourcePath $item.StagedPath -TargetPath $item.TargetPath
                Write-Host ("[已还原] {0}" -f $item.Relative)
            }
            Write-Host ("已还原 {0} 个归档。" -f $stagedList.Count)
        } finally {
            foreach ($item in $stagedList) {
                if ($item.StagedPath -and [System.IO.File]::Exists($item.StagedPath)) {
                    try { [System.IO.File]::Delete($item.StagedPath) } catch {}
                }
            }
        }
    }
}

function Invoke-ProcessPack {
    param([string]$GameRoot, [string]$RomRoot, $Packs)
    $checked = 0
    $mismatches = 0
    $members = 0
    $changes = 0
    $missing = New-Object "System.Collections.Generic.List[string]"
    $plans = New-Object "System.Collections.Generic.List[object]"

    try {
        foreach ($kv in $Packs.GetEnumerator()) {
            $relative = $kv.Key
            $fonts = $kv.Value
            $arcPath = Resolve-ConfinedPath $RomRoot $relative
            if (-not [System.IO.File]::Exists($arcPath)) {
                $missing.Add($relative)
                continue
            }

            $beforeBytes = [System.IO.File]::ReadAllBytes($arcPath)
            $checked++
            $members += $fonts.Count

            try {
                $archive = New-Object DdonRisingFontTool.ArcArchive(, $beforeBytes)
                $replacements = New-Object "System.Collections.Generic.Dictionary[int, byte[]]"
                foreach ($font in $fonts) {
                    $num = $archive.Find($font.Name, $font.ExtHash)
                    $currentSha = Get-Sha256Hex ($archive.Read($num))
                    if ($Verify) {
                        $matched = ($currentSha -eq $font.Digest)
                        if (-not $matched) { $mismatches++ }
                        $extra = if ($matched) { "" } else { "，ZIP $($font.Digest)" }
                        $status = if ($matched) { "匹配" } else { "不匹配" }
                        Write-Host ("[{0}] {1} / {2}  {3}{4}" -f $status, $relative, $font.Destination, $currentSha, $extra)
                    } elseif ($currentSha -ne $font.Digest) {
                        $replacements[$num] = [byte[]]$font.Data
                    }
                }

                if ($replacements.Count -gt 0) {
                    $changes += $replacements.Count
                    $rebuilt = $archive.Rebuild($replacements)
                    if ($DryRun) {
                        Write-Host ("[预演] {0}  可替换 {1} 个字体成员" -f $relative, $replacements.Count)
                    } else {
                        $parentDir = [System.IO.Path]::GetDirectoryName($arcPath)
                        $tmpPath = [System.IO.Path]::Combine($parentDir, (".{0}.{1}.tmp" -f [System.IO.Path]::GetFileName($arcPath), [System.Guid]::NewGuid().ToString("N")))
                        [System.IO.File]::WriteAllBytes($tmpPath, $rebuilt)
                        $plans.Add(@{
                            Relative     = $relative
                            Path         = $arcPath
                            BeforeSha256 = (Get-Sha256Hex $beforeBytes)
                            StagedPath   = $tmpPath
                        })
                    }
                } elseif (-not $Verify) {
                    Write-Host ("[已匹配] {0}" -f $relative)
                }
            } catch {
                throw ("{0}：{1}" -f $relative, $_.Exception.Message)
            }
        }

        if ($missing.Count -gt 0) {
            Write-Host ("客户端未包含以下 {0} 个清单归档：" -f $missing.Count)
            foreach ($m in $missing) {
                Write-Host ("  {0}" -f $m)
            }
        }
        if ($checked -eq 0) {
            throw "客户端没有任何清单归档，请检查游戏目录"
        }
        if ($plans.Count -gt 0) {
            Invoke-ApplyPlans -RomRoot $RomRoot -GameRoot $GameRoot -Plans $plans
        }
    } finally {
        foreach ($plan in $plans) {
            if ($plan.StagedPath -and [System.IO.File]::Exists($plan.StagedPath)) {
                try { [System.IO.File]::Delete($plan.StagedPath) } catch {}
            }
        }
    }

    $summary = "{0}/{1} 个清单归档，{2} 个字体成员" -f $checked, $Packs.Count, $members
    if ($Verify) {
        Write-Host ("校验 {0}，匹配 {1} 个，不匹配 {2} 个。" -f $summary, ($members - $mismatches), $mismatches)
    } elseif ($DryRun) {
        Write-Host ("预演 {0}，可替换 {1} 个。" -f $summary, $changes)
    } else {
        Write-Host ("处理 {0}，已替换 {1} 个。" -f $summary, $changes)
    }
    return $(if ($mismatches -gt 0) { 1 } else { 0 })
}

function Show-RisingOrder {
    Write-Host ""
    Write-Host "R 服操作顺序"
    Write-Host "1. 打开 R 服启动器 Settings -> Translation -> Custom link，填入以下链接并应用文本。"
    Write-Host $GMD_URL
    Write-Host "2. 文本应用完成后，运行本工具注入三套繁中字库。"
}

$exitCode = 0
try {
    $rawPath = $GameDir
    if ([string]::IsNullOrWhiteSpace($rawPath)) {
        $rawPath = Read-Host "请拖入或输入 R 服独立客户端目录，然后按回车"
    }
    $rawPath = ([string]$rawPath).Trim().Trim('"').TrimEnd('\', '/')
    if ($rawPath -match '^[A-Za-z]:$') {
        $rawPath += '\'
    }
    if ([string]::IsNullOrWhiteSpace($rawPath) -or -not (Test-Path -LiteralPath $rawPath -PathType Container)) {
        throw "找不到客户端目录：$rawPath"
    }

    $gameRoot = [System.IO.Path]::GetFullPath((Resolve-Path -LiteralPath $rawPath).Path)
    if (-not ($DryRun -or $Verify -or $AllowRevivalDir) -and (Test-IsRevivalDir $gameRoot)) {
        throw "检测到 Revival 目录，已拒绝写入：$gameRoot。请使用独立客户端目录，或明确指定 -AllowRevivalDir。"
    }

    $romRoot = Resolve-ConfinedPath $gameRoot "nativePC/rom"
    if (-not [System.IO.Directory]::Exists($romRoot)) {
        throw "找不到 nativePC\rom：$gameRoot"
    }

    if ($Restore) {
        Invoke-RestoreBackups -GameRoot $gameRoot -RomRoot $romRoot
        $exitCode = 0
    } else {
        $packs = Load-FontPacks
        $exitCode = Invoke-ProcessPack -GameRoot $gameRoot -RomRoot $romRoot -Packs $packs
    }
} catch {
    [Console]::Error.WriteLine("错误：$($_.Exception.Message)")
    $exitCode = 1
} finally {
    Show-RisingOrder
}

exit $exitCode
