param(
    [string]$Root = (Split-Path $PSScriptRoot -Parent),
    [string]$AppDataDir = (Join-Path $env:LOCALAPPDATA "DdonRevival"),
    [string]$OutputDir
)

$ErrorActionPreference = "Stop"
if (-not $OutputDir) { $OutputDir = Join-Path $Root "temp\kana-audit" }
[void][IO.Directory]::CreateDirectory($OutputDir)
[void][Reflection.Assembly]::LoadFrom((Join-Path $Root "nativePC\Server\Arrowgene.Ddon.Client.dll"))
$search = [Arrowgene.Ddon.Client.ArcArchive+FileIndexSearch]::new()
$utf8 = [Text.UTF8Encoding]::new($false)

foreach ($snapshot in @(
    @{ Name = "live"; Path = (Join-Path $Root "nativePC\rom") },
    @{ Name = "base"; Path = (Join-Path $AppDataDir "base\rom") }
)) {
    $stats = [ordered]@{ arcs = 0; empty_arcs = @(); gmd_arcs = 0; gmds = 0; errors = @() }
    $writer = [IO.StreamWriter]::new((Join-Path $OutputDir ($snapshot.Name + ".tsv")), $false, $utf8)
    try {
        foreach ($file in [IO.Directory]::EnumerateFiles($snapshot.Path, "*.arc", [IO.SearchOption]::AllDirectories)) {
            $stats.arcs++
            $arc = $file.Substring($snapshot.Path.Length + 1)
            $stream = [IO.File]::OpenRead($file)
            try {
                if ($stream.Length -eq 0) {
                    $stats.empty_arcs += $arc
                    continue
                }
                $indices = [Arrowgene.Ddon.Client.ArcArchive]::IndexProbeStream($stream, $search)
                $gmd = [Collections.Generic.List[Arrowgene.Ddon.Client.ArcArchive+FileIndex]]::new()
                foreach ($index in $indices) {
                    if ($index.Extension -eq "gmd") { $gmd.Add($index) }
                }
                if ($gmd.Count -eq 0) { continue }
                $stats.gmd_arcs++
                $stream.Position = 0
                foreach ($member in [Arrowgene.Ddon.Client.ArcArchive]::ReadFileStream($stream, $gmd)) {
                    $stats.gmds++
                    $path = $member.Index.ArcPath + ".gmd"
                    $writer.WriteLine($arc + "`t" + $path + "`t" + [Convert]::ToBase64String($member.Data))
                }
            } catch {
                $stats.errors += @{ arc = $arc; error = $_.Exception.Message }
            } finally {
                $stream.Dispose()
            }
        }
    } finally {
        $writer.Dispose()
    }
    $stats | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $OutputDir ($snapshot.Name + ".json")) -Encoding UTF8
    Write-Output "$($snapshot.Name): $($stats.arcs) ARC / $($stats.empty_arcs.Count) empty / $($stats.gmd_arcs) GMD ARC / $($stats.gmds) GMD / $($stats.errors.Count) errors"
}
