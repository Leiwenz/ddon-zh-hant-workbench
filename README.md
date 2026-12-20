# DDON 繁体中文汉化工作台（Season 3.1 / Revival）

本仓库为《Dragon's Dogma Online》（DDON）繁体中文汉化工程留档与构建工作台，涵盖三套中文字库（含简体码位别名映射）、S3.1 补全与清洗批次（Batch A–H，共 28,220 组 / 35,421 行）、构建/同步/校验/修复脚本、术语审核表，以及可直接安装使用的启动器 Mod 压缩包。

- 社区上游翻译仓库：[Sapphiratelaemara/DDON-translation](https://github.com/Sapphiratelaemara/DDON-translation)（PR #235 / #238 / #240 / #241 / #244 / #245 / #246 / #248 已合并，持续同步中）
- 历史旧源（已于 2025-05-28 停更）：Alex0920/DDON-Chinese

---

## 玩家快速下载与安装

[下载当前仓库的 Revival 繁中完整包](https://github.com/Leiwenz/ddon-zh-hant-workbench/raw/refs/heads/main/dist/DDON_Traditional_Chinese_Revival_launcher_mod.zip) 可获得最新 v1.0.17 全量修订内容（含随从培养倒地时状态错译修复、57 件武器与防具名实不符修复共 233 槽、全部 8 种随从性格入队招呼串位与剧情对白顺序修复、全库 1,442 个槽位缺失换行排版修复含 193 项能力说明 6 副本、98 处控制标签破损与 98 处怪物名/快捷聊天机翻修正，以及此前服务端本地化 273 键与 1,688 处同源污染清理、14 份 QDEL 交付任务校订、战斗提示 In Combat! 等 23 项拉丁字库 UI 恢复）。

不想自己运行构建脚本的玩家，请直接通过下方链接或前往 [GitHub Releases 最新版页面](https://github.com/Leiwenz/ddon-zh-hant-workbench/releases/latest) 下载对应成品包（不需从仓库目录中挑选）；如需回溯各版本更新说明与历史包，可访问 [全部历史版本与更新记录](https://github.com/Leiwenz/ddon-zh-hant-workbench/releases)。

| 适用版本 / 用途 | 压缩包名称 | 下载方式 | 说明 |
| --- | --- | --- | --- |
| **DDON Revival 启动器（推荐）** | 繁中完整包（Revival 专用） | [点击直接下载](https://github.com/Leiwenz/ddon-zh-hant-workbench/releases/latest/download/DDON_Traditional_Chinese_Revival_launcher_mod.zip) | 整合三套繁中字库（含 1,512 个简体别名）+ Batch A–H 全量补充译文（覆盖 3,591 个唯一 ARC，1,182 条重名 Key 防覆写保护，7,269 基础码点 0 缺字） |
| **其他服务器 / 纯字库需求** | 纯字库包 | [点击直接下载](https://github.com/Leiwenz/ddon-zh-hant-workbench/releases/latest/download/DDON_Traditional_Chinese_fonts_mod.zip) | 仅包含三套繁中字库（32px 主字库、24px 商店/UI 字库、9 页场景兼容字库），不含文本 CSV |
| **Dogma Rising（R 服）/ 独立客户端离线字库安装器** | 文件名含 Standalone_Font_Installer | [前往 Releases 页面下载](https://github.com/Leiwenz/ddon-zh-hant-workbench/releases/latest) | 内置一键安装脚本与三套离线字库，无需安装 Python、无需联网即可注入与还原 |
| **R 服 / 独立客户端离线文本包** | 文件名含 Full_GMD | [前往 Releases 页面下载](https://github.com/Leiwenz/ddon-zh-hant-workbench/releases/latest) | 最新的全量繁体中文文本快照（gmd.csv），供无法直连 GitHub Raw 的玩家离线导入 |

### Revival 启动器安装步骤（推荐）

1. [点击这里直接下载繁中完整包](https://github.com/Leiwenz/ddon-zh-hant-workbench/releases/latest/download/DDON_Traditional_Chinese_Revival_launcher_mod.zip)，下载后**请勿解压**。
2. **最简加载方式**：直接打开 Revival 启动器（ddo_launcher.exe），切换到 **模组（Mods）** 页面，直接在启动器中导入并加载刚才下载好的 ZIP 压缩包。
   - 如果你习惯手动放置模组文件，也可以把压缩包直接放入下方目录路径中（直接复制使用）：
     ```text
     %LOCALAPPDATA%\DdonRevival\mods\
     ```
3. 在模组列表中仅勾选 **繁中完整包（Traditional Chinese Pack）**，然后点击 **应用并重建**，等待重建完成后即可启动游戏。

> **注意（互斥组与字体冲突排查）**：Revival 启动器会自动将修改相同归档文件（例如界面字库文件 gui_cmn.arc）的模组归入同一个互斥单选组。请勿同时启用其他修改界面或字库的模组，也不要混装旧版拆开的字体包和补充包，更不要把老版本 S3.0 的界面文件直接覆写到 S3.1 客户端中（会导致核心数据被覆盖而闪退）。如有异常，移出其他冲突压缩包并用本完整包重新执行一次 **应用并重建** 即可无损恢复。

### Dogma Rising（R 服）/ LegacyDDON 独立客户端安装步骤

> 已实测 **Dogma Rising** 客户端完全兼容，Windows 10 / 11 开箱即用，**无需安装 Python**。按以下两步即可完成汉化（请对照启动器上的英文原界面菜单点击）：

1. **安装汉化文本**：
   - **在线（推荐）**：打开 R 服启动器，依次进入英文菜单 **Settings → Translation → Custom link**（对应中文意思是：设置 → 翻译 → 自定义链接），填入下方链接后，点击 **INSTALL TRANSLATION** 等待应用完成：
     ```text
     https://raw.githubusercontent.com/Sapphiratelaemara/DDON-translation/refs/heads/main/Traditional%20Chinese/gmd.csv
     ```
   - **离线**：前往 [GitHub Releases 最新版页面](https://github.com/Leiwenz/ddon-zh-hant-workbench/releases/latest) 下载文件名包含 Full_GMD 的压缩包，解压后取出里面的 gmd.csv，按启动器说明导入。

2. **安装三套中文字库（二选一）**：
   - **方式一（在线脚本，最省事）**：点击打开本仓库根目录的 [R服注入三套字库.cmd](https://github.com/Leiwenz/ddon-zh-hant-workbench/blob/main/R%E6%9C%8D%E6%B3%A8%E5%85%A5%E4%B8%89%E5%A5%97%E5%AD%97%E5%BA%93.cmd)，点击页面右上角的下载图标保存到本地后双击运行（首次联网会自动拉取脚本与字库并备份原版）。
   - **方式二（完全离线安装器）**：前往 [GitHub Releases 最新版页面](https://github.com/Leiwenz/ddon-zh-hant-workbench/releases/latest) 下载文件名包含 Standalone_Font_Installer 的压缩包，**完整解压到一个单独的新文件夹中**（不要直接在压缩软件的预览窗口里双击运行，也不要只单独拖出脚本文件），再双击解压目录里的 Install_Chinese_Fonts.cmd。
   - **运行后按提示操作**：
     - 输入数字 **1** 并按回车键，开始注入字库；
     - 把你的 R 服游戏根目录文件夹（例如 E:\Dogma Rising）**直接拖进命令行窗口**（注意：要拖入整个游戏文件夹本身，不要选到里面的 DDO.exe 或启动器 exe 文件），按回车即可完成。

> **小贴士**
> - 若更新客户端后汉字变回方块，重新双击脚本并选 **1** 注入一次即可；
> - 随时可双击脚本选 **4** 一键还原回原版字库；
> - 如果是其他未测试过的私服，可先选 **2** 做只读兼容性检查，不兼容会自动拦截，绝不会改坏游戏文件。

<details>
<summary>进阶说明：离线使用、命令行参数与跨服兼容性检查机制（普通玩家无需展开）</summary>

- **离线分发**：如自行基于仓库打包离线工具，将 R服注入三套字库.cmd、tools/apply_fonts_for_rising.ps1 与 dist/DDON_Traditional_Chinese_fonts_mod.zip 按原有结构或同目录打包即可全程离线执行，也可直接使用 Releases 提供的 Standalone_Font_Installer 离线安装器压缩包。
- **跨服兼容性拦截与诊断报告**：在暂存或改写任何游戏归档前，工具会全量检查清单内 32 个归档是否齐全、ARC/ARCC v7 容器格式、目标字体成员、GFD/TEX 头文件参数及 13 张原版伴随字库贴图的 SHA256 指纹。任一不兼容都会零写入拦截（退出码 2），并在启动器同目录（不可写时回退系统临时目录）生成 rising_font_compat_report.txt；选 2 做兼容性检查时也会产出此报告供反馈排查。
- **备份与目录保护**：首次写入前的完整原版归档保存在游戏目录的 _zh_font_backup/rom 中，后续注入沿用首次备份，还原前会核对备份 SHA256。检测到 Revival 的目录默认禁止写入。
- **PowerShell 命令行**（支持 -Interactive / -Verify / -Restore / -ZipPath / -Download / -AllowMissingArchives / -ForceIncompatible / -AllowRevivalDir / -ReportPath）：
  ```powershell
  powershell -NoProfile -ExecutionPolicy Bypass -File tools\apply_fonts_for_rising.ps1 -GameDir "D:\Dogma Rising" -DryRun
  ```
- **Python 命令行**（跨平台备选，支持 --verify / --restore / --zip / --download / --allow-missing-archives / --force-incompatible / --allow-revival-dir / --report）：
  ```bash
  python tools/apply_fonts_for_rising.py --game-dir "D:\Dogma Rising" --dry-run
  ```

</details>

### Mod 界面变化说明与 PS4 / Xbox 手柄按键图标加装教程

#### 1. 为什么加入繁中包后启动器 Mod 页面排版变了？
这属于启动器的正常机制，**不是破坏性修改，且 100% 可逆**：
- Revival 启动器在 %LOCALAPPDATA%\DdonRevival\base\ 中保存了完整原版文件备份，每次点击应用并重建都会基于原版重新生成。随时把繁中 Mod 移出 mods 目录或取消勾选并重建，界面与游戏文件就会恢复原状。
- 启动器自带的 PS4/Xbox 按键图标 Mod 修改了界面字库归档 gui_cmn.arc，英文菜单 Mod 修改了 uGUIDogmaOrb.arc、uGUIJobOrbTree.arc、uGUIRetrySelect.arc；而繁中完整包也修改了这些归档里的字库或文本。虽然双方改动的是归档内部完全不同的文件，但启动器目前按外层归档文件名做冲突归组，因此会把原先分开的卡片合并成一个大互斥单选组，导致启用繁中包时无法同时单独勾选官方内置的 PS4/Xbox 图标包。

#### 2. 将 PS4 / Xbox 手柄按键图标合并进繁中包

如果你需要使用手柄按键图标，可以从你本机 Revival 启动器自带的 ps4-button-layout.zip 或 xbox-button-layout.zip（作者 Genolka）中提取 4 个贴图配置文件，直接合并进繁中完整包中。

**方式 A：在 PowerShell 中一键合并（推荐，Windows 自带、无需 Python）**

先将繁中完整包放入 %LOCALAPPDATA%\DdonRevival\mods\（无论是直接导入产生的 zh-hant-pack.zip，还是下载的 DDON_Traditional_Chinese_Revival_launcher_mod.zip 或带版本号的文件名均可），**完全关闭 ddo_launcher.exe** 后，打开 Windows PowerShell，将第一行的 "ps4" 按需改为 "ps4" 或 "xbox"，整段复制粘贴后按回车运行：

```powershell
$layout = "ps4"  # 按需改为 "ps4" 或 "xbox"
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
Add-Type -AssemblyName System.Web.Extensions

$modsDir = Join-Path $env:LOCALAPPDATA "DdonRevival\mods"
$btnZipPath = Join-Path $modsDir "$layout-button-layout.zip"
if (-not (Test-Path -LiteralPath $btnZipPath)) { throw "未找到 $btnZipPath，请先运行过一次 Revival 启动器" }

$cands = @()
foreach ($f in (Get-ChildItem -LiteralPath $modsDir -Filter "*.zip" -File)) {
    $z = [IO.Compression.ZipFile]::OpenRead($f.FullName)
    try {
        $me = $z.GetEntry("manifest.json")
        if ($null -ne $me) {
            $sr = New-Object IO.StreamReader($me.Open(), [Text.Encoding]::UTF8)
            try { $m = ConvertFrom-Json $sr.ReadToEnd() } finally { $sr.Dispose() }
            if ($m.group -eq "zh-hant-pack") { $cands += $f }
        }
    } finally { $z.Dispose() }
}
if ($cands.Count -eq 0) { throw "在 $modsDir 中未找到繁中完整包 ZIP" }
$cands = @($cands | Sort-Object LastWriteTime -Descending)
if ($cands.Count -gt 1) { Write-Warning "检测到多个繁中包，仅合并最新的：$($cands[0].Name)（建议移出旧包）" }
$targetZipPath = $cands[0].FullName

$payloads = @{}
$btnArcs = @()
$zBtn = [IO.Compression.ZipFile]::OpenRead($btnZipPath)
try {
    foreach ($entry in $zBtn.Entries) {
        $s = $entry.Open()
        try {
            if ($entry.FullName -eq "manifest.json") {
                $sr = New-Object IO.StreamReader($s, [Text.Encoding]::UTF8)
                try { $btnManifest = ConvertFrom-Json $sr.ReadToEnd() } finally { $sr.Dispose() }
                $btnArcs = @($btnManifest.arcs)
            } elseif (-not $entry.FullName.EndsWith("/")) {
                $ms = New-Object IO.MemoryStream
                $s.CopyTo($ms)
                $payloads[$entry.FullName] = $ms.ToArray()
                $ms.Dispose()
            }
        } finally { $s.Dispose() }
    }
} finally { $zBtn.Dispose() }

$ser = New-Object Web.Script.Serialization.JavaScriptSerializer
$ser.MaxJsonLength = 67108864
$tmpZipPath = "$targetZipPath.tmp"
if (Test-Path -LiteralPath $tmpZipPath) { Remove-Item -LiteralPath $tmpZipPath -Force }

$zIn = [IO.Compression.ZipFile]::OpenRead($targetZipPath)
$zOut = [IO.Compression.ZipFile]::Open($tmpZipPath, [IO.Compression.ZipArchiveMode]::Create)
try {
    $me = $zIn.GetEntry("manifest.json")
    $sr = New-Object IO.StreamReader($me.Open(), [Text.Encoding]::UTF8)
    try { $manifest = $ser.DeserializeObject($sr.ReadToEnd()) } finally { $sr.Dispose() }

    $arcsList = New-Object Collections.ArrayList
    foreach ($a in $manifest["arcs"]) { [void]$arcsList.Add($a) }
    foreach ($ba in $btnArcs) {
        $bArcKey = ($ba.arc -replace "\\", "/").ToLowerInvariant()
        $bJson = $ser.DeserializeObject(($ba | ConvertTo-Json -Depth 10 -Compress))
        $existing = $null
        foreach ($item in $arcsList) {
            if ($null -ne $item["arc"] -and (($item["arc"] -replace "\\", "/").ToLowerInvariant() -eq $bArcKey)) {
                $existing = $item; break
            }
        }
        if ($null -eq $existing) {
            [void]$arcsList.Add($bJson)
        } else {
            $newDsts = @($bJson["actions"] | ForEach-Object { $_["dst"] })
            $actList = New-Object Collections.ArrayList
            foreach ($act in $existing["actions"]) {
                if ($act["dst"] -notin $newDsts) { [void]$actList.Add($act) }
            }
            foreach ($act in $bJson["actions"]) { [void]$actList.Add($act) }
            $existing["actions"] = $actList.ToArray()
        }
    }
    $manifest["arcs"] = $arcsList.ToArray()

    foreach ($entry in $zIn.Entries) {
        if ($entry.FullName -eq "manifest.json" -or $payloads.ContainsKey($entry.FullName)) { continue }
        $dstEntry = $zOut.CreateEntry($entry.FullName, [IO.Compression.CompressionLevel]::Optimal)
        $srcStream = $entry.Open(); $dstStream = $dstEntry.Open()
        try { $srcStream.CopyTo($dstStream) } finally { $dstStream.Dispose(); $srcStream.Dispose() }
    }
    foreach ($kv in $payloads.GetEnumerator()) {
        $dstEntry = $zOut.CreateEntry($kv.Key, [IO.Compression.CompressionLevel]::Optimal)
        $dstStream = $dstEntry.Open()
        try { $dstStream.Write($kv.Value, 0, $kv.Value.Length) } finally { $dstStream.Dispose() }
    }
    $mEntry = $zOut.CreateEntry("manifest.json", [IO.Compression.CompressionLevel]::Optimal)
    $mBytes = ([Text.UTF8Encoding]::new($false)).GetBytes(($ser.Serialize($manifest)))
    $mStream = $mEntry.Open()
    try { $mStream.Write($mBytes, 0, $mBytes.Length) } finally { $mStream.Dispose() }
} finally { $zOut.Dispose(); $zIn.Dispose() }

Move-Item -LiteralPath $tmpZipPath -Destination $targetZipPath -Force
Write-Host "已将 $($layout.ToUpper()) 按键图标合并写入：$targetZipPath"
```

完成后重新打开 ddo_launcher.exe，在模组列表中仅勾选 **繁中完整包（Traditional Chinese Pack）** 并点击 **应用并重建** 即可同时生效繁中汉化与对应手柄按键图标。

**方式 B：手动编辑步骤**

1. **先完全关闭 ddo_launcher.exe**，避免启动器占用模组文件。
2. 从下方模组目录中的 ps4-button-layout.zip（或 xbox-button-layout.zip）里解压出以下 4 个文件，放入繁中包解压目录的根目录（与 manifest.json 同级）：
   ```text
   %LOCALAPPDATA%\DdonRevival\mods\
   ```
   - button_hud_win_00_ID_HQ.dds
   - button_hud_win_00_ID_HQ.txt
   - button_win_00_ID_HQ.dds
   - button_win_00_ID_HQ.txt
3. 用记事本等纯文本编辑器（UTF-8 无 BOM）打开繁中包根目录下的 manifest.json，在 arcs 数组中做两处补充：
   - 在已有的 "arc": "ui/gui_cmn.arc" 的 actions 列表末尾追加一条（注意上一条结尾加英文逗号）：
     ```json
     {
       "action": "convert",
       "src": "button_hud_win_00_ID_HQ.dds",
       "txt": "button_hud_win_00_ID_HQ.txt",
       "dst": "ui\\00_font\\button_hud_win_00_ID_HQ"
     }
     ```
   - 在 arcs 数组末尾新增一项 "arc": "ui/gui_cmn_win.arc"（注意前一项结尾加英文逗号）：
     ```json
     {
       "arc": "ui/gui_cmn_win.arc",
       "actions": [
         {
           "action": "convert",
           "src": "button_win_00_ID_HQ.dds",
           "txt": "button_win_00_ID_HQ.txt",
           "dst": "ui\\00_font\\button_win_00_ID_HQ"
         }
       ]
     }
     ```
4. **重新打包成 ZIP（切勿套层）**：进入解压后的目录内部，全选所有文件和 files 文件夹右键压缩为 ZIP，确保打开该 ZIP 第一眼就能直接看到 manifest.json（不要在外层再包一层同名文件夹，否则启动器无法识别），放回 %LOCALAPPDATA%\DdonRevival\mods\ 后，打开启动器仅勾选 **繁中完整包** 并点击 **应用并重建**。

> **提示**：日后重新运行 更新汉化.cmd 或下载新版繁中完整包覆盖后，原有合并会重置，如有需要请在更新完成后重新执行一次上述合并步骤。

---

## 仓库目录结构

```text
ddon-zh-hant-workbench/
├── AGENTS.md                                           # 工作台协作规范与检查基线
├── README.md                                           # 项目主说明与玩家安装教程
├── R服注入三套字库.cmd                                 # Dogma Rising (R服) 一键字库注入入口
├── dist/                                               # 成品启动器 Mod 压缩包
│   ├── DDON_Traditional_Chinese_Revival_launcher_mod.zip
│   └── DDON_Traditional_Chinese_fonts_mod.zip
├── docs/                                               # 说明文档、发布模板与术语审核归档
│   ├── 汉化说明.md
│   ├── nexus_release_page.md
│   ├── 术语对齐逐条审核表.xlsx
│   └── 新汉化自造词逐条审核表.xlsx
├── tools/                                              # 构建、同步、修复与校验工具链
│   ├── apply_fonts_for_rising.ps1                      # R 服字库注入与兼容性检查脚本（PowerShell）
│   ├── apply_fonts_for_rising.py                       # R 服字库注入跨平台备选脚本（Python）
│   ├── build_jpn24_font.py                             # 构建 32px / 24px / 9页 兼容 GFD（含 1,512 简体别名）
│   ├── build_supplement_mod.py                         # 校验 Batch A–H、防护重名 Key 并打包 zh-hant-pack.zip
│   ├── build_batch_h_legacy_chars.py                   # 生成 Batch H，全库安全还原旧代字 祢/巴/阿/嘛 及修复尖括号
│   ├── restore_missing_newlines.py                     # 恢复 Batch D/F/G 丢失换行与超宽技能说明换行
│   ├── fix_corrupted_question_marks.py                 # 修复全库因 ・/≪/≫/■/♪ 导致的异常半角问号
│   ├── sync_zh_translation.py                          # 拉取上游 gmd.csv / gui_cmn.arc，同步并校验
│   ├── export_upstream_pr.py                           # 无损将 Batch A–H 回写至上游 DDON-translation/Traditional Chinese/gmd.csv
│   ├── build_nexus_release.py                          # 生成 Nexus Mods / Releases 四件套及 SHA256SUMS.txt
│   ├── extract_missing_texts.py                        # 提取 A/B/C/D 批缺失与错误条目
│   ├── extract_batch_e.py                              # 提取渠道服整包 GMD（Batch E）
│   ├── extract_batch_f_missing_chars.py                # 提取残余缺字条目（Batch F）
│   ├── extract_batch_g_mixed_cleanup.py                # 清洗中英混杂、罗马字与坏标签（Batch G）
│   ├── job2_translation.py                             # Job 2 翻译共享校验逻辑
│   ├── full_audit_pipeline.py                          # 全库静态扫描与分片质检脚本
│   ├── test_translation_regressions.py                 # 27 项全自动回归测试
│   ├── verify_server_localization.py                   # 273 键服务端本地化与防回灌校验
│   ├── verify_job2_translation.py                      # 对上游缓存与 A–G 叠加结果做 0 缺字及残留验收
│   ├── scan_rom_fonts_and_texts.ps1                    # 只读扫描 ROM 字体与服务端边界审计
│   ├── char_mapping_rules.json                         # 字符映射与简繁替换规则
│   ├── mixed_cleanup_rules.json                        # 中英混杂/术语统一/格式修复规则
│   └── supplement_data/                                # Batch A–H 数据、重名 Key 清单、字库码点表与预构建字库
│       ├── batch_a_custom_new.json ~ batch_h_legacy_char_restore.json
│       ├── batch_g_audit.json
│       ├── duplicate_key_groups.json                   # 2,088 组重名 Key 静默保护清单
│       ├── gmd_supplement.csv
│       ├── font_charset.json                           # 7,269 个基础允许码点
│       ├── glossary.md
│       ├── mapping_zh_hant.json                        # 服务端防回灌映射表
│       ├── missing_newlines_full_audit.md              # 全库缺失换行修复审计记录
│       ├── p1_pilot_and_tags_audit.md                  # 控制标签破损与机翻修复审计记录
│       ├── server_localization_audit.md                # 服务端本地化同源清理审计记录
│       ├── hud_qdel_audit.md                           # HUD 与 QDEL 任务审计记录
│       ├── rom_font_audit.json
│       ├── server_boundary_audit.json
│       ├── server_boundary_report.md                   # 服务端下发不可翻译文本边界分析
│       ├── server_localization/                        # 精校后 273 键 zh-CN.json
│       └── fonts/                                      # 三套预构建 GFD / TEX、别名映射与预览图
└── 更新汉化.cmd                                        # Windows 一键同步与校验入口
```

---

## 维护与开发工作流

### 1. 独立校验（无需游戏客户端文件）

在仓库根目录直接运行即可校验全部 A–H 批次（7,269 码点覆盖、标签闭合与占位符序列、无重复/冲突引用、重名 Key 防覆写保护）：

```powershell
python tools\build_supplement_mod.py --validate-only --batches a,b,c,d,e,f,g,h
python tools\test_translation_regressions.py
python tools\verify_server_localization.py
```

### 2. 在游戏目录同步上游与构建统一 Mod

将本仓库的 tools\ 目录与 更新汉化.cmd 复制到你的 <DDON游戏目录> 下：

- **一键运行**：双击 <DDON游戏目录>\更新汉化.cmd，或执行下方命令，自动从 Sapphiratelaemara/DDON-translation 同步 gmd.csv 与 gui_cmn.arc、清理旧冲突包、重新构建并安装至 %LOCALAPPDATA%\DdonRevival\mods\zh-hant-pack.zip：
  ```powershell
  python tools\sync_zh_translation.py
  ```
- **只读校验打包结果**：
  ```powershell
  python tools\sync_zh_translation.py --verify --pack-only
  python tools\sync_zh_translation.py --verify
  ```
- **重建三套 GFD 字库（需本地 nativePC）**：
  ```powershell
  python tools\build_jpn24_font.py
  ```
- **数据后处理管线（仅在修改规则/上游缓存后按需重跑）**：
  ```powershell
  python tools\build_batch_h_legacy_chars.py
  python tools\restore_missing_newlines.py
  python tools\fix_corrupted_question_marks.py
  python tools\verify_job2_translation.py
  ```
- **导出到上游 DDON-translation 仓库**：
  ```powershell
  python tools\export_upstream_pr.py --repo <DDON-translation路径>
  ```
- **打包 Nexus Mods / Releases 发布件**（输出 4 个纯 ASCII ZIP 及 SHA256SUMS.txt 至 dist/nexus/，发布页表单与 BBCode 模板见 [docs/nexus_release_page.md](docs/nexus_release_page.md)）：
  ```powershell
  python tools\build_nexus_release.py --version 1.0.17
  ```

---

## 字库与数据概览

- **三套字库**：
  1. ui/gui_cmn.arc 32px 主字库（10 页，8,781 条 GFD 记录）
  2. 30 个游戏内 ui/*.arc 使用的 24px ddo_font_jpn 字库（5 页，8,837 条 GFD 记录）
  3. stage/st0151/st0151.arc 使用的 9 页兼容 32px 字库（9 页，8,781 条 GFD 记录）
- **简体码位别名**：每套 GFD 均包含 1,512 条简体/符号码位别名映射至已有繁体字形纹理坐标（见 tools/supplement_data/fonts/simplified_alias_map.json），用于支持 /lang cn 系统提示及玩家简体聊天显示，同时繁体补充文本仍严格校验 7,269 基础码点不缺字。
- **已知服务端边界**：部分 Revival 运行时文本由服务端直接下发，不在客户端 GMD 或 Server Localization files 中（例如 NPC 菜单中的 Fashion Shop、Relic Weapons、Transmog、Transmog: Weapons，加载提示 "This server is made possible by the hardworking developers at White Dragon Temple."，以及活动名称 "S3.1 HYPE!"）。详见 [服务端边界报告](tools/supplement_data/server_boundary_report.md)。

---

## 致谢

- 感谢 [Sapphiratelaemara/DDON-translation](https://github.com/Sapphiratelaemara/DDON-translation) 社区及原繁体中文贡献者长期维护基础翻译表与主字库。
- 更多技术细节与历史修复记录可查阅 [docs/汉化说明.md](docs/汉化说明.md) 与 [tools/supplement_data/glossary.md](tools/supplement_data/glossary.md)。
