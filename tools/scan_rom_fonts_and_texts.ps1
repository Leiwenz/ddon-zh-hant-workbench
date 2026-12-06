param(
    [string]$RomRoot = (Join-Path (Split-Path -Parent $PSScriptRoot) "nativePC\rom"),
    [string]$DllPath = (Join-Path (Split-Path -Parent $PSScriptRoot) "nativePC\Server\Arrowgene.Ddon.Client.dll"),
    [string]$OutFontJson = (Join-Path $PSScriptRoot "supplement_data\rom_font_audit.json"),
    [string]$OutBoundaryJson = (Join-Path $PSScriptRoot "supplement_data\server_boundary_audit.json")
)

$ErrorActionPreference = "Stop"
[System.Reflection.Assembly]::LoadFrom($DllPath) | Out-Null

$arcType = [Arrowgene.Ddon.Client.ArcArchive]
$searchType = [Arrowgene.Ddon.Client.ArcArchive+FileIndexSearch]
$sha256 = [System.Security.Cryptography.SHA256]::Create()

function Get-Sha256Hex([byte[]]$bytes) {
    if ($null -eq $bytes) { return "" }
    $hash = $sha256.ComputeHash($bytes)
    return ([System.BitConverter]::ToString($hash)).Replace("-", "").ToLowerInvariant()
}

function Parse-GmdMessages([byte[]]$b) {
    $result = @()
    if ($null -eq $b -or $b.Length -lt 40) { return $result }
    if ($b[0] -ne 0x47 -or $b[1] -ne 0x4D -or $b[2] -ne 0x44 -or $b[3] -ne 0x00) { return $result }
    $keyCnt = [System.BitConverter]::ToUInt32($b, 20)
    $msgCnt = [System.BitConverter]::ToUInt32($b, 24)
    $keySz  = [System.BitConverter]::ToUInt32($b, 28)
    $msgSz  = [System.BitConverter]::ToUInt32($b, 32)
    $nameSz = [System.BitConverter]::ToUInt32($b, 36)
    $msgStart = $b.Length - [int]$msgSz
    $keyStrStart = $msgStart - [int]$keySz
    if ($msgStart -lt 40 -or $msgStart -ge $b.Length) { return $result }

    # Decode message block split by 0x00
    $msgs = New-Object System.Collections.Generic.List[string]
    $pos = $msgStart
    for ($i = $msgStart; $i -lt $b.Length; $i++) {
        if ($b[$i] -eq 0) {
            $s = [System.Text.Encoding]::UTF8.GetString($b, $pos, $i - $pos)
            $msgs.Add($s)
            $pos = $i + 1
        }
    }

    # Try map read_index -> key
    $msgToKey = @{}
    $infoStart = 40 + [int]$nameSz + 1
    if ($keyCnt -gt 0 -and ($infoStart + [int]$keyCnt * 20 + 1024) -eq $keyStrStart) {
        for ($i = 0; $i -lt $keyCnt; $i++) {
            $off = $infoStart + $i * 20
            $sIdx = [System.BitConverter]::ToUInt32($b, $off)
            $kOff = [System.BitConverter]::ToUInt32($b, $off + 12)
            $kPos = $keyStrStart + [int]$kOff
            $kEnd = $kPos
            while ($kEnd -lt $msgStart -and $b[$kEnd] -ne 0) { $kEnd++ }
            $kStr = [System.Text.Encoding]::UTF8.GetString($b, $kPos, $kEnd - $kPos)
            if (-not $msgToKey.ContainsKey([int]$sIdx)) {
                $msgToKey[[int]$sIdx] = $kStr
            }
        }
    }

    for ($ridx = 0; $ridx -lt $msgs.Count; $ridx++) {
        $k = ""
        if ($msgToKey.ContainsKey($ridx)) { $k = $msgToKey[$ridx] }
        $result += [PSCustomObject]@{
            read_index = $ridx
            key = $k
            text = $msgs[$ridx]
        }
    }
    return $result
}

$emptySearch = [Arrowgene.Ddon.Client.ArcArchive+FileIndexSearch]::new()
$allArcs = Get-ChildItem -Path $RomRoot -Recurse -Filter "*.arc" -File | Sort-Object FullName
$totalArcs = $allArcs.Count
Write-Output "Scanning $totalArcs .arc files under $RomRoot ..."

$fontHits = New-Object System.Collections.Generic.List[object]
$uniqueGfdHashes = @{}
$uniqueTexHashes = @{}
$gmdBoundaryHits = New-Object System.Collections.Generic.List[object]
$errors = New-Object System.Collections.Generic.List[object]

$exactKeywords = @("Fashion Shop", "Transmog: Weapons", "Relic Weapons")
$broadPattern = [regex]::new("Fashion Shop|Transmog:\s*Weapons|Relic Weapons|Transmog|Relic Weapon", [System.Text.RegularExpressions.RegexOptions]::IgnoreCase)

$processed = 0
$sw = [System.Diagnostics.Stopwatch]::StartNew()

foreach ($arcFile in $allArcs) {
    $processed++
    if ($processed % 5000 -eq 0) {
        Write-Output ("Progress: {0}/{1} ({2:N1}s) font_hits={3} boundary_hits={4}" -f $processed, $totalArcs, $sw.Elapsed.TotalSeconds, $fontHits.Count, $gmdBoundaryHits.Count)
    }
    if ($arcFile.Length -eq 0) { continue }
    $relArc = $arcFile.FullName.Substring($RomRoot.Length).TrimStart('\', '/')
    $fs = $null
    try {
        $fs = [System.IO.File]::OpenRead($arcFile.FullName)
        $indices = [Arrowgene.Ddon.Client.ArcArchive]::IndexProbeStream($fs, $emptySearch)
        if ($null -eq $indices -or $indices.Count -eq 0) { continue }

        $gfdIndices = New-Object System.Collections.Generic.List[Arrowgene.Ddon.Client.ArcArchive+FileIndex]
        $fontTexIndices = New-Object System.Collections.Generic.List[Arrowgene.Ddon.Client.ArcArchive+FileIndex]
        $gmdIndices = New-Object System.Collections.Generic.List[Arrowgene.Ddon.Client.ArcArchive+FileIndex]

        foreach ($idx in $indices) {
            $ext = ""
            if ($null -ne $idx.Extension) { $ext = $idx.Extension.ToLowerInvariant() }
            $ap = ""
            if ($null -ne $idx.ArcPath) { $ap = $idx.ArcPath }

            if ($ext -eq "gfd") {
                $gfdIndices.Add($idx)
            } elseif ($ext -eq "tex" -and ($ap -like "*00_font*" -or $ap -like "*font*")) {
                $fontTexIndices.Add($idx)
            } elseif ($ext -eq "gmd") {
                $gmdIndices.Add($idx)
            }
        }

        if ($gfdIndices.Count -gt 0) {
            $readList = New-Object System.Collections.Generic.List[Arrowgene.Ddon.Client.ArcArchive+FileIndex]
            foreach ($x in $gfdIndices) { $readList.Add($x) }
            foreach ($x in $fontTexIndices) { $readList.Add($x) }
            $fs.Position = 0
            $files = [Arrowgene.Ddon.Client.ArcArchive]::ReadFileStream($fs, $readList)

            $gfdsInfo = @()
            $texsInfo = @()
            foreach ($af in $files) {
                $ext = $af.Index.Extension.ToLowerInvariant()
                $sha = Get-Sha256Hex $af.Data
                $ap = $af.Index.ArcPath
                if ($ext -eq "gfd") {
                    $glyphCnt = 0
                    $pageCnt = 0
                    $fontSize = 0
                    if ($af.Data.Length -ge 36 -and $af.Data[0] -eq 0x47 -and $af.Data[1] -eq 0x46 -and $af.Data[2] -eq 0x44) {
                        $fontSize = [System.BitConverter]::ToUInt32($af.Data, 20)
                        $pageCnt  = [System.BitConverter]::ToUInt32($af.Data, 24)
                        $glyphCnt = [System.BitConverter]::ToUInt32($af.Data, 28)
                    }
                    $gfdsInfo += [PSCustomObject]@{
                        arc_path = $ap
                        size = $af.Data.Length
                        sha256 = $sha
                        font_size = $fontSize
                        page_count = $pageCnt
                        glyph_count = $glyphCnt
                    }
                    if (-not $uniqueGfdHashes.ContainsKey($ap)) { $uniqueGfdHashes[$ap] = @{} }
                    if (-not $uniqueGfdHashes[$ap].ContainsKey($sha)) {
                        $uniqueGfdHashes[$ap][$sha] = New-Object System.Collections.Generic.List[string]
                    }
                    $uniqueGfdHashes[$ap][$sha].Add($relArc)
                } else {
                    $texsInfo += [PSCustomObject]@{
                        arc_path = $ap
                        size = $af.Data.Length
                        sha256 = $sha
                    }
                    if (-not $uniqueTexHashes.ContainsKey($ap)) { $uniqueTexHashes[$ap] = @{} }
                    if (-not $uniqueTexHashes[$ap].ContainsKey($sha)) {
                        $uniqueTexHashes[$ap][$sha] = New-Object System.Collections.Generic.List[string]
                    }
                    $uniqueTexHashes[$ap][$sha].Add($relArc)
                }
            }

            $fontHits.Add([PSCustomObject]@{
                arc = $relArc
                gfds = $gfdsInfo
                font_texs = $texsInfo
            })
        }

        if ($gmdIndices.Count -gt 0) {
            $fs.Position = 0
            $gmdFiles = [Arrowgene.Ddon.Client.ArcArchive]::ReadFileStream($fs, $gmdIndices)
            foreach ($af in $gmdFiles) {
                $gmdPath = $af.Index.ArcPath + "." + $af.Index.Extension
                $msgs = Parse-GmdMessages $af.Data
                foreach ($m in $msgs) {
                    if ([string]::IsNullOrEmpty($m.text)) { continue }
                    if ($broadPattern.IsMatch($m.text)) {
                        $exactMatches = @()
                        foreach ($ek in $exactKeywords) {
                            if ($m.text.IndexOf($ek, [System.StringComparison]::OrdinalIgnoreCase) -ge 0) {
                                $exactMatches += $ek
                            }
                        }
                        $gmdBoundaryHits.Add([PSCustomObject]@{
                            arc = $relArc
                            gmd = $gmdPath
                            read_index = $m.read_index
                            key = $m.key
                            exact_hits = $exactMatches
                            text = $m.text
                        })
                    }
                }
            }
        }
    } catch {
        $errors.Add([PSCustomObject]@{
            arc = $relArc
            error = $_.Exception.Message
        })
    } finally {
        if ($null -ne $fs) { $fs.Dispose() }
    }
}

$sw.Stop()
Write-Output ("Done in {0:N1}s: total_arcs={1}, font_arcs={2}, boundary_hits={3}, errors={4}" -f $sw.Elapsed.TotalSeconds, $totalArcs, $fontHits.Count, $gmdBoundaryHits.Count, $errors.Count)

$fontAudit = [PSCustomObject]@{
    scanned_arcs = $totalArcs
    elapsed_seconds = [Math]::Round($sw.Elapsed.TotalSeconds, 2)
    font_arcs_count = $fontHits.Count
    unique_gfd_variants = $uniqueGfdHashes
    unique_tex_variants = $uniqueTexHashes
    font_arcs = $fontHits
    errors = $errors
}
$fontAudit | ConvertTo-Json -Depth 8 | Set-Content -Path $OutFontJson -Encoding UTF8

$boundaryAudit = [PSCustomObject]@{
    scanned_arcs = $totalArcs
    exact_keywords = $exactKeywords
    hits_count = $gmdBoundaryHits.Count
    hits = $gmdBoundaryHits
    errors = $errors
}
$boundaryAudit | ConvertTo-Json -Depth 6 | Set-Content -Path $OutBoundaryJson -Encoding UTF8
