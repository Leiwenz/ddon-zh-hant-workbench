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
    [switch]$AllowMissingArchives,
    [switch]$ForceIncompatible,
    [string]$ReportPath = "",
    [switch]$Help,
    [switch]$Interactive
)

$ErrorActionPreference = "Stop"

$ZIP_NAME = "DDON_Traditional_Chinese_fonts_mod.zip"
$ZIP_URL = "https://raw.githubusercontent.com/Leiwenz/ddon-zh-hant-workbench/main/dist/$ZIP_NAME"
$GMD_URL = "https://raw.githubusercontent.com/Leiwenz/DDON-translation/refs/heads/zh-hant-s31-font-and-cleanup/Traditional%20Chinese/gmd.csv"
$script:ResolvedZipSource = ""

function Show-Usage {
    Write-Host "用法："
    Write-Host "  powershell -NoProfile -ExecutionPolicy Bypass -File tools\apply_fonts_for_rising.ps1 [选项]"
    Write-Host ""
    Write-Host "选项："
    Write-Host "  -GameDir <路径>       独立客户端目录（未指定时交互式提示输入）"
    Write-Host "  -ZipPath <路径>       指定本地字库 ZIP 或解压后的字库目录（支持 fonts_pack 或 zh-hant-pack.zip）"
    Write-Host "  -Download             从 GitHub 自动下载最新发布字库 ZIP"
    Write-Host "  -DryRun               只读兼容性检测与预演，不改写游戏文件并生成诊断报告"
    Write-Host "  -Verify               只读逐个校验字体成员 SHA256"
    Write-Host "  -Restore              从首次原版备份还原所有已改归档"
    Write-Host "  -AllowRevivalDir      显式允许向检测到的 Revival 目录写入"
    Write-Host "  -AllowMissingArchives 允许客户端缺少部分清单归档（默认严格拦截）"
    Write-Host "  -ForceIncompatible    忽略兼容性报错强行写入（危险，仅限排查）"
    Write-Host "  -ReportPath <路径>    指定兼容性诊断报告输出文件"
    Write-Host "  -Interactive          打开中文菜单选择操作"
    Write-Host "  -Help                 显示本帮助信息"
}

if ($Help) {
    Show-Usage
    exit 0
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
        public bool IsEncrypted { get { return _encrypted; } }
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

        public int TryFind(string name, uint extHash)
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
            if (hits == 0)
            {
                return -1;
            }
            if (hits > 1)
            {
                return -2;
            }
            return found;
        }

        public string[] ListFontEntries()
        {
            List<string> items = new List<string>();
            for (int i = 0; i < _entries.Length; i++)
            {
                ArcEntry e = _entries[i];
                if (!string.IsNullOrEmpty(e.Name) && e.Name.ToLowerInvariant().Contains("font"))
                {
                    items.Add(string.Format("{0} (0x{1:X8}, {2}B)", e.Name, e.ExtHash, e.RawSize));
                }
            }
            return items.ToArray();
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

$FONT_HASHES = @{
    ".gfd" = [uint32]0x2D462600
    ".tex" = [uint32]0x241F5DEB
}
$FONT_SIGNATURES = @{
    [uint32]0x2D462600 = "47464400" # "GFD\0"
    [uint32]0x241F5DEB = "54455800" # "TEX\0"
}
$COMPANION_TEX_SHA256 = @{
    "ui\00_font\ddo_font_jpn_win_01_id_hq" = "50b3a4d5e849f1782b77910cce240d85a4a50ba7a66d1d8caaac26960e8237e6"
    "ui\00_font\ddo_font_jpn_win_02_id_hq" = "73bc8a85de990b989b8220e01276f529c922dda55139c438d72383d990c95edb"
    "ui\00_font\ddo_font_jpn_win_03_id_hq" = "cb372930fd0fd6addfe39658517b51d9922616cc3b8a5f1a4b0feb6871de848f"
    "ui\00_font\ddo_font_jpn_win_04_id_hq" = "9ea978faf56a36fdb06d4df153a9662f4fd8d003dcc078d7b139147df1e50d66"
    "ui\00_font\ddo_font_jpn_win_05_id_hq" = "5243aa11483c5a2806bdf125259ee986de3f512bd800e41283af2cf8e9b8e900"
    "ui\00_font\ddo_font_jpn_win_06_id_hq" = "374cab90b74df3b8140d761273795c43d59c7eb15b53816986c176b96fd31299"
    "ui\00_font\ddo_font_jpn_win_07_id_hq" = "d2e5f3c862130984e425352215d33474e10d00f001fa0bb012752f0f2b293c9f"
    "ui\00_font\ddo_font_jpn_win_08_id_hq" = "6de0eeb95b494e8bda35826aa6aefe004a1bd6780537b016037967f842e671ac"
    "ui\00_font\ddo_font_jpn_win_09_id_hq" = "ea300f8170e5420612a87cc85ebf8b07b3ec75867d11c1a1d78aed2a4dd84bb8"
    "ui\00_font\ddo_font_jpn_01_id_hq"     = "1df4ef8446d11afab7f85fc511ac580d0b1da9fbe1c9c4883dba23fa4af39cb0"
    "ui\00_font\ddo_font_jpn_02_id_hq"     = "8677e298ea1ab1b26da047c4f52d3ae305a73b1105ab84d0b4465335e0235af4"
    "ui\00_font\ddo_font_jpn_03_id_hq"     = "df6259a96302c430dd9128ce5a61cb311dba0f51f1d5f60c1147db19d8bf5bc2"
    "ui\00_font\ddo_font_jpn_04_id_hq"     = "5e799b3e1b39007a5006171e33a29bb5961d3e715b0a0aa25258d30c967b0315"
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
    $parts = @(Get-RelativeParts $Value)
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

function Parse-FontManifest {
    param(
        [string]$ManifestText,
        [scriptblock]$ReadPayload,
        [string]$SourceLabel = "ZIP"
    )
    $manifest = $ManifestText | ConvertFrom-Json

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
                $bytes = & $ReadPayload $src
                $payloadCache[$src] = @{
                    Data   = $bytes
                    Digest = Get-Sha256Hex $bytes
                }
            }

            $payloadObj = $payloadCache[$src]
            $bytesData = $payloadObj.Data
            if ($bytesData.Length -lt 4) {
                throw "$SourceLabel 字体文件损坏：$src"
            }
            $sigHex = ([System.BitConverter]::ToString($bytesData, 0, 4)).Replace("-", "")
            if ($sigHex -ne $FONT_SIGNATURES[$dstHash]) {
                throw "$SourceLabel 字体文件类型不符：$src"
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
    return Parse-FontManifest -ManifestText $manifestText -SourceLabel "ZIP" -ReadPayload {
        param([string]$src)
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
        return ,$bytes
    }
}

function Read-ManifestFromDirectory {
    param([string]$DirPath)
    $resolvedDir = (Resolve-Path -LiteralPath $DirPath).Path
    $manifestPath = Resolve-ConfinedPath $resolvedDir "manifest.json"
    if (-not [System.IO.File]::Exists($manifestPath)) {
        throw "字库目录中找不到 manifest.json：$resolvedDir"
    }
    $manifestText = [System.IO.File]::ReadAllText($manifestPath, [System.Text.Encoding]::UTF8)
    return Parse-FontManifest -ManifestText $manifestText -SourceLabel "目录" -ReadPayload {
        param([string]$src)
        $payloadPath = Resolve-ConfinedPath $resolvedDir $src
        if (-not [System.IO.File]::Exists($payloadPath)) {
            throw "字库目录中缺少字体文件：$src ($payloadPath)"
        }
        return ,([System.IO.File]::ReadAllBytes($payloadPath))
    }
}

function Load-FontPacks {
    if ($ZipPath) {
        if (Test-Path -LiteralPath $ZipPath -PathType Container) {
            $resolvedDir = (Resolve-Path -LiteralPath $ZipPath).Path
            $manifestInDir = Join-Path $resolvedDir "manifest.json"
            if (-not [System.IO.File]::Exists($manifestInDir)) {
                throw "指定的字库目录缺少 manifest.json：$resolvedDir"
            }
            $script:ResolvedZipSource = $resolvedDir
            Write-Host "字库目录：$resolvedDir"
            return Read-ManifestFromDirectory $resolvedDir
        }
        if (-not (Test-Path -LiteralPath $ZipPath -PathType Leaf)) {
            throw "找不到指定的字库 ZIP 或目录：$ZipPath"
        }
        $resolvedZip = (Resolve-Path -LiteralPath $ZipPath).Path
        $script:ResolvedZipSource = $resolvedZip
        Write-Host "字库 ZIP：$resolvedZip"
        return Read-ManifestFromZipFile $resolvedZip
    }

    $repoRoot = Split-Path -Parent $PSScriptRoot
    $dirCandidates = @(
        (Join-Path $repoRoot "fonts_pack"),
        (Join-Path $PSScriptRoot "fonts_pack")
    )
    if (-not $Download) {
        foreach ($dc in $dirCandidates) {
            $manifestFile = Join-Path $dc "manifest.json"
            if ([System.IO.File]::Exists($manifestFile)) {
                $resolvedDir = (Resolve-Path -LiteralPath $dc).Path
                $script:ResolvedZipSource = $resolvedDir
                Write-Host "字库目录：$resolvedDir"
                return Read-ManifestFromDirectory $resolvedDir
            }
        }
    }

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
        $script:ResolvedZipSource = $foundZip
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
    $script:ResolvedZipSource = $ZIP_URL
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

function Parse-GfdHeader {
    param([byte[]]$Data)
    if ($null -eq $Data -or $Data.Length -lt 84) {
        return @{ Ok = $false; Error = ("GFD 文件长度不足（{0} 字节）" -f $(if ($null -eq $Data) { 0 } else { $Data.Length })) }
    }
    $magic = [System.Text.Encoding]::ASCII.GetString($Data, 0, 4)
    if ($magic -ne "GFD`0") {
        return @{ Ok = $false; Error = ("GFD 魔数无效：{0}" -f (([System.BitConverter]::ToString($Data, 0, 4)).Replace("-", "").ToLowerInvariant())) }
    }
    $ver = [System.BitConverter]::ToUInt32($Data, 4)
    $unk1 = [System.BitConverter]::ToUInt32($Data, 8)
    $typ = [System.BitConverter]::ToUInt32($Data, 12)
    $unk2 = [System.BitConverter]::ToUInt32($Data, 16)
    $fontSize = [System.BitConverter]::ToUInt32($Data, 20)
    $pageCount = [System.BitConverter]::ToUInt32($Data, 24)
    $glyphCount = [System.BitConverter]::ToUInt32($Data, 28)
    [int64]$prefixLen = [int64]$Data.Length - ([int64]$glyphCount * 16)
    if ($glyphCount -eq 0 -or $prefixLen -lt 60 -or $prefixLen -gt $Data.Length) {
        return @{ Ok = $false; Error = ("GFD 字形表范围无效：GlyphCount={0}, Len={1}" -f $glyphCount, $Data.Length) }
    }

    $texPrefix = ""
    $pathLen = [System.BitConverter]::ToUInt32($Data, 56)
    if ($pathLen -gt 0 -and $pathLen -le 260 -and (60 + [int64]$pathLen) -lt $prefixLen -and $Data[60 + [int]$pathLen] -eq 0) {
        $validAscii = $true
        for ($i = 0; $i -lt [int]$pathLen; $i++) {
            $b = $Data[60 + $i]
            if ($b -lt 0x20 -or $b -gt 0x7E) {
                $validAscii = $false
                break
            }
        }
        if ($validAscii) {
            $texPrefix = [System.Text.Encoding]::ASCII.GetString($Data, 60, [int]$pathLen)
        }
    }
    if (-not $texPrefix) {
        $tailText = [System.Text.Encoding]::ASCII.GetString($Data, 32, [int]($prefixLen - 32))
        $m = [regex]::Matches($tailText, '(?i)ui\\00_font\\[^\x00]+')
        if ($m.Count -gt 0) {
            $texPrefix = $m[$m.Count - 1].Value
        }
    }

    return @{
        Ok            = $true
        Ver           = $ver
        Unk1          = $unk1
        Type          = $typ
        Unk2          = $unk2
        FontSize      = $fontSize
        PageCount     = $pageCount
        GlyphCount    = $glyphCount
        TexturePrefix = $texPrefix
    }
}

function Parse-TexHeader {
    param([byte[]]$Data)
    if ($null -eq $Data -or $Data.Length -lt 20) {
        return @{ Ok = $false; Error = ("TEX 文件长度不足（{0} 字节）" -f $(if ($null -eq $Data) { 0 } else { $Data.Length })) }
    }
    $magic = [System.Text.Encoding]::ASCII.GetString($Data, 0, 4)
    if ($magic -ne "TEX`0") {
        return @{ Ok = $false; Error = ("TEX 魔数无效：{0}" -f (([System.BitConverter]::ToString($Data, 0, 4)).Replace("-", "").ToLowerInvariant())) }
    }
    $hdrHex = ([System.BitConverter]::ToString($Data, 0, 20)).Replace("-", "").ToLowerInvariant()
    return @{
        Ok       = $true
        Length   = $Data.Length
        Hdr20Hex = $hdrHex
    }
}

function Get-ClientFingerprint {
    param([string]$GameRoot)
    $ddoExe = Join-Path $GameRoot "DDO.exe"
    $ddoInfo = "未找到"
    if ([System.IO.File]::Exists($ddoExe)) {
        $fs = $null
        $sha = $null
        try {
            $fs = [System.IO.File]::OpenRead($ddoExe)
            $sha = [System.Security.Cryptography.SHA256]::Create()
            $hash = ([System.BitConverter]::ToString($sha.ComputeHash($fs))).Replace("-", "").ToLowerInvariant()
            $ddoInfo = ("存在 ({0} 字节, SHA256={1})" -f $fs.Length, $hash)
        } catch {
            $ddoInfo = ("存在 (读取失败: {0})" -f $_.Exception.Message)
        } finally {
            if ($null -ne $sha) { $sha.Dispose() }
            if ($null -ne $fs) { $fs.Dispose() }
        }
    }

    $markers = New-Object "System.Collections.Generic.List[string]"
    foreach ($name in @("DogmaRIsing_Launcher.exe", "DogmaRising_Launcher.exe", "ddo_launcher.exe")) {
        $p = Join-Path $GameRoot $name
        if ([System.IO.File]::Exists($p)) { $markers.Add($name) }
    }
    foreach ($dirName in @("DogmaRising-TextBackup", "_zh_font_backup")) {
        $dp = Join-Path $GameRoot $dirName
        if ([System.IO.Directory]::Exists($dp)) { $markers.Add(($dirName + "/")) }
    }
    $markerSummary = if ($markers.Count -gt 0) { $markers -join ", " } else { "无" }

    return @{
        DdoExe  = $ddoInfo
        Markers = $markerSummary
    }
}

function Write-CompatReport {
    param(
        [string]$PreferredPath,
        [string]$GameRoot,
        [string]$ModeLabel,
        [int]$TotalManifestArcs,
        [int]$CheckedArcs,
        [int]$MissingArcs,
        [int]$ArccCount,
        [int]$PlainArcCount,
        [string[]]$CompatIssues,
        [object[]]$ArchiveSummaries,
        [bool]$Blocked
    )

    $candidates = New-Object "System.Collections.Generic.List[string]"
    if (-not [string]::IsNullOrWhiteSpace($PreferredPath)) {
        $candidates.Add($PreferredPath)
    } else {
        $repoRoot = Split-Path -Parent $PSScriptRoot
        $candidates.Add((Join-Path $repoRoot "rising_font_compat_report.txt"))
    }
    $candidates.Add([System.IO.Path]::Combine([System.IO.Path]::GetTempPath(), "rising_font_compat_report.txt"))

    $fp = Get-ClientFingerprint $GameRoot
    $sb = New-Object System.Text.StringBuilder
    [void]$sb.AppendLine("============================================================")
    [void]$sb.AppendLine("DDON 跨服繁中字库兼容性诊断报告")
    [void]$sb.AppendLine("============================================================")
    [void]$sb.AppendLine(("检测时间：{0}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss")))
    [void]$sb.AppendLine(("运行模式：{0}" -f $ModeLabel))
    [void]$sb.AppendLine(("客户端目录：{0}" -f $GameRoot))
    [void]$sb.AppendLine(("字库 ZIP 来源：{0}" -f $script:ResolvedZipSource))
    [void]$sb.AppendLine(("DDO.exe 指纹：{0}" -f $fp.DdoExe))
    [void]$sb.AppendLine(("启动器/目录特征：{0}" -f $fp.Markers))
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("--- 检查汇总 ---")
    [void]$sb.AppendLine(("清单归档总数：{0}" -f $TotalManifestArcs))
    [void]$sb.AppendLine(("客户端实际存在：{0}" -f $CheckedArcs))
    [void]$sb.AppendLine(("客户端缺失：{0}" -f $MissingArcs))
    [void]$sb.AppendLine(("加密 ARCC 归档数：{0}" -f $ArccCount))
    [void]$sb.AppendLine(("未加密 ARC\0 归档数：{0}" -f $PlainArcCount))
    [void]$sb.AppendLine(("发现兼容问题数：{0}" -f $CompatIssues.Count))
    $conclusion = if ($CompatIssues.Count -eq 0) {
        "PASS 兼容（客户端字体结构与繁中字库包完全一致）"
    } elseif ($Blocked) {
        "FAIL 不兼容（已拦截写入，未修改任何游戏文件）"
    } else {
        "WARN 不兼容（已使用 -ForceIncompatible 强行继续）"
    }
    [void]$sb.AppendLine(("最终结论：{0}" -f $conclusion))
    [void]$sb.AppendLine("")

    if ($CompatIssues.Count -gt 0) {
        [void]$sb.AppendLine("--- 不兼容详情 ---")
        for ($i = 0; $i -lt $CompatIssues.Count; $i++) {
            [void]$sb.AppendLine(("[{0}] {1}" -f ($i + 1), $CompatIssues[$i]))
        }
        [void]$sb.AppendLine("")
    }

    [void]$sb.AppendLine("--- 逐归档检查明细 ---")
    foreach ($item in $ArchiveSummaries) {
        [void]$sb.AppendLine(("- {0} | 状态={1} | 容器={2} | 成员={3} | 详情={4}" -f $item.Relative, $item.Status, $item.Container, $item.EntryCount, $item.Detail))
    }

    $utf8Bom = New-Object System.Text.UTF8Encoding($true)
    [byte[]]$bytes = $utf8Bom.GetPreamble() + $utf8Bom.GetBytes($sb.ToString())
    foreach ($candidate in $candidates) {
        try {
            $full = [System.IO.Path]::GetFullPath($candidate)
            Write-AtomicBytes -TargetPath $full -Bytes $bytes
            return $full
        } catch {
            continue
        }
    }
    return $null
}

function Invoke-ProcessPack {
    param([string]$GameRoot, [string]$RomRoot, $Packs)
    $checked = 0
    $mismatches = 0
    $members = 0
    $changes = 0
    $arccCount = 0
    $plainArcCount = 0
    $missing = New-Object "System.Collections.Generic.List[string]"
    $plans = New-Object "System.Collections.Generic.List[object]"
    $compatIssues = New-Object "System.Collections.Generic.List[string]"
    $archiveSummaries = New-Object "System.Collections.Generic.List[object]"

    try {
        foreach ($kv in $Packs.GetEnumerator()) {
            $relative = $kv.Key
            $fonts = $kv.Value
            $arcPath = Resolve-ConfinedPath $RomRoot $relative
            if (-not [System.IO.File]::Exists($arcPath)) {
                $missing.Add($relative)
                $archiveSummaries.Add(@{
                    Relative   = $relative
                    Status     = "MISSING"
                    Container  = "-"
                    EntryCount = "-"
                    Detail     = "客户端不存在此归档"
                })
                continue
            }

            $beforeBytes = [System.IO.File]::ReadAllBytes($arcPath)
            $checked++
            $members += $fonts.Count

            if ($Verify) {
                try {
                    $archive = New-Object DdonRisingFontTool.ArcArchive(, $beforeBytes)
                    foreach ($font in $fonts) {
                        $num = $archive.Find($font.Name, $font.ExtHash)
                        $currentSha = Get-Sha256Hex ($archive.Read($num))
                        $matched = ($currentSha -eq $font.Digest)
                        if (-not $matched) { $mismatches++ }
                        $extra = if ($matched) { "" } else { "，ZIP $($font.Digest)" }
                        $status = if ($matched) { "匹配" } else { "不匹配" }
                        Write-Host ("[{0}] {1} / {2}  {3}{4}" -f $status, $relative, $font.Destination, $currentSha, $extra)
                    }
                } catch {
                    throw ("{0}：{1}" -f $relative, $_.Exception.Message)
                }
                continue
            }

            $archive = $null
            try {
                $archive = New-Object DdonRisingFontTool.ArcArchive(, $beforeBytes)
            } catch {
                $msg = "{0}：归档解包失败：{1}" -f $relative, $_.Exception.Message
                $compatIssues.Add($msg)
                $archiveSummaries.Add(@{
                    Relative   = $relative
                    Status     = "FAIL"
                    Container  = "INVALID"
                    EntryCount = "-"
                    Detail     = $_.Exception.Message
                })
                continue
            }

            $containerLabel = if ($archive.IsEncrypted) { "ARCC v{0}" -f $archive.Version } else { "ARC\0 v{0}" -f $archive.Version }
            if ($archive.IsEncrypted) { $arccCount++ } else { $plainArcCount++ }

            $arcIssues = New-Object "System.Collections.Generic.List[string]"
            $arcDetails = New-Object "System.Collections.Generic.List[string]"
            $replacements = New-Object "System.Collections.Generic.Dictionary[int, byte[]]"
            $listedFontEntries = $false

            foreach ($font in $fonts) {
                $num = $archive.TryFind($font.Name, $font.ExtHash)
                if ($num -lt 0) {
                    $reason = if ($num -eq -2) { "存在重名成员" } else { "缺失目标字体成员" }
                    $issue = "{0}：{1} {2}.{3:X8}" -f $relative, $reason, $font.Name, $font.ExtHash
                    if (-not $listedFontEntries) {
                        $fontList = $archive.ListFontEntries()
                        $listText = if ($fontList.Length -gt 0) { $fontList -join "; " } else { "(无含 font 成员)" }
                        $issue = "{0}；归档内含 font 成员：{1}" -f $issue, $listText
                        $listedFontEntries = $true
                    }
                    $arcIssues.Add($issue)
                    continue
                }

                $currentBytes = $null
                try {
                    $currentBytes = $archive.Read($num)
                } catch {
                    $arcIssues.Add(("{0}：读取成员失败 {1}：{2}" -f $relative, $font.Destination, $_.Exception.Message))
                    continue
                }

                $currentSha = Get-Sha256Hex $currentBytes
                if ($font.ExtHash -eq [uint32]0x2D462600) {
                    $patchGfd = Parse-GfdHeader $font.Data
                    $curGfd = Parse-GfdHeader $currentBytes
                    if (-not $patchGfd.Ok) {
                        $arcIssues.Add(("{0}：补丁自身 GFD 头异常 ({1})：{2}" -f $relative, $font.Destination, $patchGfd.Error))
                    } elseif (-not $curGfd.Ok) {
                        $arcIssues.Add(("{0}：客户端 GFD 解析失败 ({1})：{2}" -f $relative, $font.Destination, $curGfd.Error))
                    } else {
                        $diffs = New-Object "System.Collections.Generic.List[string]"
                        if ($curGfd.Ver -ne $patchGfd.Ver) { $diffs.Add(("ver=0x{0:X8}(预期0x{1:X8})" -f $curGfd.Ver, $patchGfd.Ver)) }
                        if ($curGfd.Unk1 -ne $patchGfd.Unk1) { $diffs.Add(("unk1={0}(预期{1})" -f $curGfd.Unk1, $patchGfd.Unk1)) }
                        if ($curGfd.Type -ne $patchGfd.Type) { $diffs.Add(("type={0}(预期{1})" -f $curGfd.Type, $patchGfd.Type)) }
                        if ($curGfd.Unk2 -ne $patchGfd.Unk2) { $diffs.Add(("unk2={0}(预期{1})" -f $curGfd.Unk2, $patchGfd.Unk2)) }
                        if ($curGfd.FontSize -ne $patchGfd.FontSize) { $diffs.Add(("font_size={0}(预期{1})" -f $curGfd.FontSize, $patchGfd.FontSize)) }
                        if ($curGfd.PageCount -ne $patchGfd.PageCount) { $diffs.Add(("page_count={0}(预期{1})" -f $curGfd.PageCount, $patchGfd.PageCount)) }
                        if ($curGfd.TexturePrefix.ToLowerInvariant() -ne $patchGfd.TexturePrefix.ToLowerInvariant()) {
                            $diffs.Add(("tex_prefix={0}(预期{1})" -f $curGfd.TexturePrefix, $patchGfd.TexturePrefix))
                        }
                        if ($diffs.Count -gt 0) {
                            $arcIssues.Add(("{0}：GFD 头参数不兼容 ({1})：{2}" -f $relative, $font.Destination, ($diffs -join ", ")))
                        }
                        $arcDetails.Add(("GFD(size={0},pages={1},glyphs={2})" -f $curGfd.FontSize, $curGfd.PageCount, $curGfd.GlyphCount))

                        # Check companion texture pages 01 .. PageCount-1
                        for ($pg = 1; $pg -lt [int]$patchGfd.PageCount; $pg++) {
                            $compName = "{0}_{1:D2}_ID_HQ" -f $font.Name, $pg
                            $compIdx = $archive.TryFind($compName, [uint32]0x241F5DEB)
                            if ($compIdx -lt 0) {
                                $compReason = if ($compIdx -eq -2) { "重名" } else { "缺失" }
                                $arcIssues.Add(("{0}：伴随字库贴图页 {1} {2}" -f $relative, $compName, $compReason))
                                continue
                            }
                            try {
                                $compBytes = $archive.Read($compIdx)
                                $compSha = Get-Sha256Hex $compBytes
                                $expectedCompSha = $COMPANION_TEX_SHA256[$compName.ToLowerInvariant()]
                                if (-not $expectedCompSha) {
                                    $arcIssues.Add(("{0}：缺少伴随贴图基线记录 {1}" -f $relative, $compName))
                                } elseif ($compSha -ne $expectedCompSha) {
                                    $compTex = Parse-TexHeader $compBytes
                                    $compHdr = if ($compTex.Ok) { "len=$($compTex.Length),hdr20=$($compTex.Hdr20Hex)" } else { "err=$($compTex.Error)" }
                                    $arcIssues.Add(("{0}：伴随贴图 {1} 与基线不一致（实际 SHA256={2} [{3}]，预期={4}）" -f $relative, $compName, $compSha, $compHdr, $expectedCompSha))
                                }
                            } catch {
                                $arcIssues.Add(("{0}：读取伴随贴图 {1} 失败：{2}" -f $relative, $compName, $_.Exception.Message))
                            }
                        }
                    }
                } elseif ($font.ExtHash -eq [uint32]0x241F5DEB) {
                    $patchTex = Parse-TexHeader $font.Data
                    $curTex = Parse-TexHeader $currentBytes
                    if (-not $patchTex.Ok) {
                        $arcIssues.Add(("{0}：补丁自身 TEX 头异常 ({1})：{2}" -f $relative, $font.Destination, $patchTex.Error))
                    } elseif (-not $curTex.Ok) {
                        $arcIssues.Add(("{0}：客户端 TEX 解析失败 ({1})：{2}" -f $relative, $font.Destination, $curTex.Error))
                    } else {
                        $texDiffs = New-Object "System.Collections.Generic.List[string]"
                        if ($curTex.Hdr20Hex -ne $patchTex.Hdr20Hex) {
                            $texDiffs.Add(("hdr20={0}(预期{1})" -f $curTex.Hdr20Hex, $patchTex.Hdr20Hex))
                        }
                        if ($curTex.Length -ne $patchTex.Length) {
                            $texDiffs.Add(("len={0}(预期{1})" -f $curTex.Length, $patchTex.Length))
                        }
                        if ($texDiffs.Count -gt 0) {
                            $arcIssues.Add(("{0}：TEX 头或长度不兼容 ({1})：{2}" -f $relative, $font.Destination, ($texDiffs -join ", ")))
                        }
                        $arcDetails.Add(("TEX(len={0})" -f $curTex.Length))
                    }
                }

                if ($currentSha -ne $font.Digest) {
                    $replacements[$num] = [byte[]]$font.Data
                }
            }

            foreach ($iss in $arcIssues) {
                $compatIssues.Add($iss)
            }
            $arcStatus = if ($arcIssues.Count -gt 0) { "FAIL" } else { "PASS" }
            $detailStr = if ($arcIssues.Count -gt 0) {
                ("{0} 项异常：{1}" -f $arcIssues.Count, ($arcIssues -join " | "))
            } else {
                if ($replacements.Count -gt 0) { "{0}; 待替换 {1} 项" -f ($arcDetails -join ", "), $replacements.Count } else { "{0}; 已是最新字库" -f ($arcDetails -join ", ") }
            }
            $archiveSummaries.Add(@{
                Relative   = $relative
                Status     = $arcStatus
                Container  = $containerLabel
                EntryCount = $archive.EntryCount
                Detail     = $detailStr
            })

            if ($replacements.Count -gt 0 -and ($arcIssues.Count -eq 0 -or $ForceIncompatible)) {
                $changes += $replacements.Count
                if ($DryRun) {
                    [void]$archive.Rebuild($replacements)
                    Write-Host ("[预演] {0}  可替换 {1} 个字体成员" -f $relative, $replacements.Count)
                } else {
                    $plans.Add(@{
                        Relative     = $relative
                        Path         = $arcPath
                        BeforeSha256 = (Get-Sha256Hex $beforeBytes)
                        Replacements = $replacements
                        StagedPath   = $null
                    })
                }
            } elseif ($arcIssues.Count -eq 0) {
                Write-Host ("[已匹配] {0}" -f $relative)
            }
        }

        if ($Verify) {
            $summary = "{0}/{1} 个清单归档，{2} 个字体成员" -f $checked, $Packs.Count, $members
            Write-Host ("校验 {0}，匹配 {1} 个，不匹配 {2} 个。" -f $summary, ($members - $mismatches), $mismatches)
            return $(if ($mismatches -gt 0) { 1 } else { 0 })
        }

        if ($missing.Count -gt 0) {
            Write-Host ("客户端未包含以下 {0} 个清单归档：" -f $missing.Count)
            foreach ($m in $missing) {
                Write-Host ("  {0}" -f $m)
            }
            if (-not $AllowMissingArchives) {
                $compatIssues.Add(("客户端缺失 {0}/{1} 个清单归档（{2}）；请确认完整客户端或传入 -AllowMissingArchives" -f $missing.Count, $Packs.Count, ($missing -join ", ")))
            }
        }

        if ($checked -eq 0) {
            $compatIssues.Add("客户端没有任何清单归档，请检查游戏目录")
        }

        $blockedByCompat = ($compatIssues.Count -gt 0 -and -not $ForceIncompatible)
        $modeLabel = if ($DryRun) { "仅检测预演 (-DryRun)" } else { "兼容性检查 + 注入" }
        $writtenReport = $null
        if ($DryRun -or $compatIssues.Count -gt 0) {
            $writtenReport = Write-CompatReport `
                -PreferredPath $ReportPath `
                -GameRoot $GameRoot `
                -ModeLabel $modeLabel `
                -TotalManifestArcs $Packs.Count `
                -CheckedArcs $checked `
                -MissingArcs $missing.Count `
                -ArccCount $arccCount `
                -PlainArcCount $plainArcCount `
                -CompatIssues ($compatIssues.ToArray()) `
                -ArchiveSummaries ($archiveSummaries.ToArray()) `
                -Blocked $blockedByCompat
            if (-not $writtenReport) {
                [Console]::Error.WriteLine("无法写入兼容性诊断报告，请检查输出目录权限。")
            }
        }

        if ($blockedByCompat) {
            Write-Host ""
            Write-Host ("兼容性检查未通过：已检查 {0}/{1} 个归档，发现 {2} 项不兼容问题，已拦截写入，未修改任何游戏文件！" -f $checked, $Packs.Count, $compatIssues.Count)
            $limit = [Math]::Min(15, $compatIssues.Count)
            for ($i = 0; $i -lt $limit; $i++) {
                Write-Host ("  [不兼容 {0}] {1}" -f ($i + 1), $compatIssues[$i])
            }
            if ($compatIssues.Count -gt $limit) {
                Write-Host ("  ... 其余 {0} 项请查看诊断报告" -f ($compatIssues.Count - $limit))
            }
            if ($writtenReport) {
                Write-Host ("诊断报告：{0}" -f $writtenReport)
            }
            return 2
        }

        if ($checked -eq 0) {
            throw "客户端没有任何清单归档，请检查游戏目录"
        }

        if ($compatIssues.Count -gt 0 -and $ForceIncompatible) {
            Write-Host ("警告：已指定 -ForceIncompatible，忽略 {0} 项兼容性报错继续处理可安全写入的归档。" -f $compatIssues.Count)
            if ($writtenReport) {
                Write-Host ("诊断报告：{0}" -f $writtenReport)
            }
        } elseif ($DryRun -and $writtenReport) {
            Write-Host ("兼容性检查通过，诊断报告已生成：{0}" -f $writtenReport)
        }
        if ($DryRun -and -not $writtenReport) {
            return 1
        }

        if ($plans.Count -gt 0) {
            foreach ($plan in $plans) {
                $arcPath = Resolve-ConfinedPath $RomRoot $plan.Relative
                $beforeBytes = [System.IO.File]::ReadAllBytes($arcPath)
                if ((Get-Sha256Hex $beforeBytes) -ne $plan.BeforeSha256) {
                    throw "预演后归档已被其他进程修改，请重试：$arcPath"
                }
                $archive = New-Object DdonRisingFontTool.ArcArchive(, $beforeBytes)
                $rebuilt = $archive.Rebuild($plan.Replacements)
                $parentDir = [System.IO.Path]::GetDirectoryName($arcPath)
                $plan.StagedPath = [System.IO.Path]::Combine($parentDir, (".{0}.{1}.tmp" -f [System.IO.Path]::GetFileName($arcPath), [System.Guid]::NewGuid().ToString("N")))
                [System.IO.File]::WriteAllBytes($plan.StagedPath, $rebuilt)
            }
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
    if ($DryRun) {
        Write-Host ("预演 {0}，可替换 {1} 个。" -f $summary, $changes)
    } else {
        Write-Host ("处理 {0}，已替换 {1} 个。" -f $summary, $changes)
    }
    return 0
}

function Show-RisingOrder {
    Write-Host ""
    Write-Host "R 服操作顺序"
    Write-Host "1. 打开 R 服启动器 Settings -> Translation -> Custom link，填入以下链接并应用文本。"
    Write-Host $GMD_URL
    Write-Host "2. 文本应用完成后，运行本工具注入三套繁中字库。"
}

function Read-InteractiveMode {
    Write-Host ""
    Write-Host "Dogma Rising / LegacyDDON 繁中字库（免装 Python）"
    Write-Host "[1] 兼容性检查 + 注入三套繁中字库（不兼容自动拦截，不改文件）"
    Write-Host "[2] 仅做 R 服字库兼容性检测（只读预演，不改文件，生成诊断报告）"
    Write-Host "[3] 校验当前字库 (-Verify)"
    Write-Host "[4] 一键还原原版 (-Restore)"
    Write-Host "[Q] 退出"
    do {
        $selection = Read-Host "请选择 [1-4/Q]"
        if ([string]::IsNullOrWhiteSpace($selection)) { return "Q" }
        $selection = $selection.Trim().ToUpperInvariant()
        if ($selection -in @("1", "2", "3", "4", "Q")) { return $selection }
        Write-Host "无效选项，请输入 1、2、3、4 或 Q。"
    } while ($true)
}

function Show-InteractiveOutcome {
    param([int]$ExitCode, [string]$Mode)
    Write-Host ""
    if ($ExitCode -eq 0 -and $Mode -eq "2") {
        Write-Host "兼容性检测通过！请将 rising_font_compat_report.txt 发给汉化作者，或重新运行并选择 [1] 注入。"
    } elseif ($ExitCode -eq 0) {
        Write-Host "操作完成。"
    } elseif ($ExitCode -eq 2) {
        Write-Host "============================================================================"
        Write-Host "检测到字库不兼容，已拦截注入，未修改任何游戏文件！"
        Write-Host "请将生成的 rising_font_compat_report.txt 发给汉化作者排查。"
        Write-Host "============================================================================"
    } else {
        Write-Host ("操作未完成，退出码 {0}。" -f $ExitCode)
    }
}

$exitCode = 0
$mode = ""
if ($Interactive) {
    try { [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false) } catch {}
    try {
        if (-not [Console]::IsInputRedirected) {
            [Console]::InputEncoding = New-Object System.Text.UTF8Encoding($false)
        }
    } catch {}
}

try {
    $activeModes = @($DryRun, $Verify, $Restore) | Where-Object { $_ }
    if ($activeModes.Count -gt 1) {
        throw "-DryRun、-Verify、-Restore 不可同时指定。"
    }
    if ($ZipPath -and $Download) {
        throw "-ZipPath 与 -Download 不可同时指定。"
    }
    if ($Interactive) {
        if ($activeModes.Count -gt 0 -or $ForceIncompatible) {
            throw "-Interactive 不可与 -DryRun、-Verify、-Restore 或 -ForceIncompatible 同时指定。"
        }
        $mode = Read-InteractiveMode
        if ($mode -eq "Q") { exit 0 }
        $DryRun = $mode -eq "2"
        $Verify = $mode -eq "3"
        $Restore = $mode -eq "4"
    }

    $rawPath = $GameDir
    if ([string]::IsNullOrWhiteSpace($rawPath)) {
        $rawPath = Read-Host "请拖入或输入 R 服独立客户端游戏文件夹（不要精确到 .exe 文件），然后按回车"
    }
    if ([string]::IsNullOrWhiteSpace($rawPath)) {
        throw "未输入客户端目录。"
    }
    $rawPath = $rawPath.Trim().Trim('"').TrimEnd('\', '/')
    if ($rawPath -match '^[A-Za-z]:$') {
        $rawPath += '\'
    }
    if ([string]::IsNullOrWhiteSpace($rawPath)) {
        throw "未输入客户端目录。"
    }
    if (Test-Path -LiteralPath $rawPath -PathType Leaf) {
        $resolvedFile = Resolve-Path -LiteralPath $rawPath
        if ($resolvedFile.Provider.Name -ne "FileSystem") {
            throw "客户端路径必须是文件系统路径：$rawPath"
        }
        $parentDir = [System.IO.Path]::GetDirectoryName($resolvedFile.ProviderPath)
        if ($parentDir -and [System.IO.Directory]::Exists((Join-Path (Join-Path $parentDir "nativePC") "rom"))) {
            Write-Host "提示：检测到输入的是文件，已自动定位到所在游戏文件夹：$parentDir"
            $rawPath = $parentDir
        } else {
            throw "输入的是文件而不是游戏文件夹，请拖入整个游戏根目录（不要精确到 .exe 文件）：$rawPath"
        }
    }
    if (-not (Test-Path -LiteralPath $rawPath -PathType Container)) {
        throw "找不到客户端目录：$rawPath"
    }

    $resolvedGameDir = Resolve-Path -LiteralPath $rawPath
    if ($resolvedGameDir.Provider.Name -ne "FileSystem") {
        throw "客户端目录必须是文件系统路径：$rawPath"
    }
    $gameRoot = [System.IO.Path]::GetFullPath($resolvedGameDir.ProviderPath)
    if (-not ($DryRun -or $Verify -or $AllowRevivalDir) -and (Test-IsRevivalDir $gameRoot)) {
        throw "检测到 Revival 目录，已拒绝写入：$gameRoot。请使用独立客户端目录，或明确指定 -AllowRevivalDir。"
    }

    $romRoot = Resolve-ConfinedPath $gameRoot "nativePC/rom"
    if (-not [System.IO.Directory]::Exists($romRoot)) {
        throw "找不到 nativePC\rom：$gameRoot"
    }

    if ($Restore) {
        Invoke-RestoreBackups -GameRoot $gameRoot -RomRoot $romRoot
    } else {
        Add-Type -TypeDefinition $csharpSource -ReferencedAssemblies @("System.IO.Compression") -Language CSharp
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        $packs = Load-FontPacks
        $exitCode = Invoke-ProcessPack -GameRoot $gameRoot -RomRoot $romRoot -Packs $packs
    }
} catch {
    [Console]::Error.WriteLine("错误：$($_.Exception.Message)")
    $exitCode = 1
} finally {
    if ($mode -ne "Q") {
        if ($Interactive) { Show-InteractiveOutcome -ExitCode $exitCode -Mode $mode }
        Show-RisingOrder
        if ($Interactive) {
            try { [void](Read-Host "按回车键退出") } catch {}
        }
    }
}

exit $exitCode
