# Nexus Mods (`dragonsdogmaonline`) 发布页配置与文案模板

> 将本仓库构建产物上传至 [Nexus Mods - Dragon's Dogma Online](https://www.nexusmods.com/games/dragonsdogmaonline) 时的后台逐栏对照模板。使用前先在仓库根目录运行：
>
> ```powershell
> python tools\build_nexus_release.py --version 1.0.6
> ```

---

## 1. 基本信息（Mod Details）

| 后台字段 | 建议填写内容 |
| :--- | :--- |
| **Game** | `Dragon's Dogma Online` |
| **Mod Name** | `Traditional Chinese Full Pack and 3-Set Fonts (DDON 繁體中文完整漢化與三套字庫)` |
| **Category** | `Miscellaneous` |
| **Version** | `1.0.6` |
| **Author / Credits Name** | 可填你的 N 网用户名或 `吃不瘦的大霖 / Leiwenz`（并在正文致谢社区贡献者） |

### Brief Overview (Summary)（实测 237 字符，严格满足 ≤ 255 字符限制）

```text
3-set Traditional Chinese fonts (32px/24px/9-page, 1,486 Simplified aliases) + S3.1 Batches A-H translation for DDON Revival, Dogma Rising & LegacyDDON. 繁體中文三套字庫 + S3.1 全量補全漢化，適配 Revival / R服 / Legacy。完全免費，切勿付費。
```

---

## 2. 文件上传配置（Files Tab）

所有待上传 ZIP 均输出在 `dist/nexus/`，包内文件名全部为纯 ASCII，请按以下分组逐个上传：

| File Category | File Name（网页显示名） | Version | 本地对应文件（相对路径） | File Description（文件简述） |
| :--- | :--- | :--- | :--- | :--- |
| **Main files** | `DDON Traditional Chinese Pack - Revival Launcher` | `1.0.6` | `dist/nexus/DDON_Traditional_Chinese_Revival_Launcher_v1.0.6.zip` | For DDON Revival Launcher (`ddo_launcher.exe`). Includes 3-set Chinese fonts + Batches A-H supplemental gmd (28,333 rows, 1,039 duplicate-Key protections). Drop into `%LOCALAPPDATA%\DdonRevival\mods\`. |
| **Main files** | `Standalone 3-Set Chinese Font Installer (Dogma Rising / LegacyDDON)` | `1.0.6` | `dist/nexus/DDON_Traditional_Chinese_Standalone_Font_Installer_v1.0.6.zip` | Offline 1-click font installer for Dogma Rising / LegacyDDON standalone clients (no Python required, auto-backup & compatibility check). |
| **Optional files** | `Full Traditional Chinese gmd.csv (Offline)` | `1.0.6` | `dist/nexus/DDON_Traditional_Chinese_Full_GMD_v1.0.6.zip` | Offline snapshot of `Traditional Chinese/gmd.csv` for standalone clients when GitHub Raw is unreachable. |
| **Optional files** | `3-Set Chinese Fonts Only (Manual / Modders)` | `1.0.6` | `dist/nexus/DDON_Traditional_Chinese_Fonts_Only_v1.0.6.zip` | Clean 3-set Traditional Chinese fonts (`32px + 24px + 9-page`) with `manifest.json` only, without supplemental text CSV. |

> 上传提示：Revival 版与 Fonts Only 版的 `manifest.json` 均直接位于 ZIP 根目录，**切勿二次套壳压缩**。

---

## 3. 图片上传配置（Images Tab）

处理后的图片均位于 `dist/nexus/images/`：

| 上传顺序 | 本地文件 | 设为封面？ | 建议 Caption |
| :--- | :--- | :--- | :--- |
| 1 | `dist/nexus/images/01_cover_credits.png` | **设为 Main Image（主封面图）** | `Credits & Update Channels (Bilibili / Douyin: 吃不瘦的大霖)`（备选原生 1:1 零缩放超锐版：`01_cover_credits_1to1_sharp.png`） |
| 2 | `dist/nexus/images/02_notice_free.png` | 否 | `100% Free Community Translation - Do Not Pay For This Mod` |
| 3 | `dist/nexus/images/03_screenshot_lestania_news.png` | 否 | `In-game Preview: Lestania News & Area Quests (Traditional Chinese)` |
| 4 | `dist/nexus/images/04_screenshot_adventure_guide.png` | 否 | `In-game Preview: Adventure Guide & Quest Descriptions` |

---

## 4. Detailed Description（可直接复制粘贴的完整 BBCode）

```bbcode
[center][size=4][b][color=#f5c542]該漢化完全免費，請勿支付任何費用[/color][/b][/size]
[b]This translation & font mod is 100% FREE. Never pay anyone for it.[/b][/center]

[size=4][b]Overview / 簡介[/b][/size]
A complete [b]Traditional Chinese (繁體中文)[/b] translation and 3-set font package for [i]Dragon's Dogma Online[/i] (Season 3.1), supporting [b]DDON Revival[/b], [b]Dogma Rising[/b], and [b]LegacyDDON[/b].
本模组为《龙之信条 Online》（DDON S3.1）提供[b]繁體中文完整漢化 + 三套中文字庫[/b]，完整适配 [b]DDON Revival[/b]、[b]Dogma Rising（R服）[/b] 及 [b]LegacyDDON[/b]。

[size=4][b]Key Features / 核心特性[/b][/size]
[list]
[*][b]3-Set Custom Chinese Fonts (三套繁中字庫)：[/b]Covers [code]ui/gui_cmn.arc[/code] (32px main, 10 pages), 30 [code]ui/*.arc[/code] files (24px shop/UI font, 5 pages), and [code]stage/st0151/st0151.arc[/code] (9-page compatible 32px font).
[*][b]Zero Missing Glyphs + Simplified Aliases (零缺字 + 簡體兼容)：[/b]7,269 base codepoints fully covered; each GFD additionally maps [b]1,486 Simplified Chinese aliases[/b] to Traditional glyphs so [code]/lang cn[/code] system notices and Simplified Chinese player chat display cleanly without tofu boxes.
[*][b]Batches A–H Supplemental Translations (S3.1 全量補全與深度清洗)：[/b]25,269 groups / 28,333 expanded lines across 3,549 unique ARC archives, restoring S3.1 quests, items, relic weapons, transmog tutorials, pawn dialogues ([code]pwtlk01~08[/code]), damaged [code]#NAME?[/code] lines, 47 mistranslation term groups, legacy JIS homophones ([code]祢/巴/阿/嘛[/code] -> [code]你/吧/啊/嗎[/code]), 1,536 stripped line breaks, 151 corrupted half-width [code]?[/code] symbols, and 1,039 duplicate-Key overwrite protections.
[*][b]Safe & Reversible (安全可逆)：[/b]Revival builds cleanly from launcher backups; the standalone installer runs 6 compatibility checks before touching any file and creates an automatic [code]_zh_font_backup[/code] before patching.
[/list]

[size=4][b]Installation / 安裝教程[/b][/size]

[b]Option 1: DDON Revival Launcher (ddo_launcher.exe) / DDON Revival 啟動器用戶[/b]
[list=1]
[*]Download [b]Main File 1[/b]: [code]DDON_Traditional_Chinese_Revival_Launcher_v1.0.6.zip[/code] (do not unzip).
[*]Put the ZIP file into [code]%LOCALAPPDATA%\DdonRevival\mods\[/code] (or import it inside the launcher).
[*]Open [code]ddo_launcher.exe[/code] -> [b]Mods (模组)[/b], check [b]Traditional Chinese Pack (繁中完整包)[/b], and click [b]Apply & Rebuild (应用并重建)[/b].
[/list]
[i]Note on Revival Conflict Grouping (互斥組說明):[/i] Because Revival's launcher automatically groups mods touching [code]ui/gui_cmn.arc[/code] into a single radio group, do not enable multiple font/UI packs at the same time. Removing the ZIP and rebuilding restores the vanilla client 100%.

[b]Option 2: Dogma Rising (R服) / LegacyDDON Standalone Clients / 獨立客戶端用戶[/b]
[list=1]
[*][b]Install Chinese Text (安裝漢化文本):[/b] In Dogma Rising launcher, go to [b]Settings -> Translation -> Custom link[/b], paste the URL below and click [b]INSTALL TRANSLATION[/b]:
[code]https://raw.githubusercontent.com/Leiwenz/DDON-translation/refs/heads/zh-hant-s31-font-and-cleanup/Traditional%20Chinese/gmd.csv[/code]
[i](If GitHub Raw is unreachable, download Optional File [b]Full Traditional Chinese gmd.csv (Offline)[/b].)[/i]
[*][b]Inject 3-Set Fonts (注入三套中文字庫):[/b] Download and extract [b]Main File 2[/b] ([code]DDON_Traditional_Chinese_Standalone_Font_Installer_v1.0.6.zip[/code]). Keep [code]Install_Chinese_Fonts.cmd[/code] alongside the [code]tools\[/code] and [code]fonts_pack\[/code] folders.
[*]Double-click [code]Install_Chinese_Fonts.cmd[/code] (no Python needed). Enter [b]1[/b] to inject fonts (or [b]2[/b] for a read-only compatibility check, [b]4[/b] to restore original backups).
[*]Drag and drop your DDON game root folder (e.g. [code]E:\Dogma Rising[/code]) into the console window and press Enter.
[/list]

[spoiler="Revival Users: How to merge PS4 / Xbox Controller Button Icons / Revival 合併 PS4 / Xbox 手柄按鍵圖標"]
Because the Revival launcher groups mods that edit [code]ui/gui_cmn.arc[/code] together, you can merge the 4 texture files ([code]button_hud_win_00_ID_HQ.dds/.txt[/code] and [code]button_win_00_ID_HQ.dds/.txt[/code]) from [code]ps4-button-layout.zip[/code] or [code]xbox-button-layout.zip[/code] (by Genolka) directly into this pack's ZIP and register them in [code]manifest.json[/code].
A 1-click PowerShell merge snippet and step-by-step manual guide are provided on GitHub:
[url=https://github.com/Leiwenz/ddon-zh-hant-workbench#2-%E5%B0%86-ps4--xbox-%E6%89%8B%E6%9F%84%E6%8C%89%E9%94%AE%E5%9B%BE%E6%A0%87%E5%90%88%E5%B9%B6%E8%BF%9B%E7%B9%81%E4%B8%AD%E5%8C%85]PS4 / Xbox Button Merge Guide on GitHub[/url]
[/spoiler]

[size=4][b]Known Server-Side Limitations / 已知服務端邊界[/b][/size]
A few strings are sent directly by the private server at runtime rather than read from client GMD archives (for example: NPC menu entries like [i]Fashion Shop[/i], [i]Relic Weapons[/i], [i]Transmog[/i], event banner [i]S3.1 HYPE![/i], and Revival's loading notice). Those strings cannot be localized client-side.

[size=4][b]Credits & Links / 致謝與相關連結[/b][/size]
[list]
[*][b]Latest Updates (獲取最新漢化):[/b] B站 / 抖音關注 [b]吃不瘦的大霖[/b]
[*][b]Special Thanks (特別致謝):[/b] @TWDT(白龍寺), @原味赤瞳, @eyeofkobold, @HEHE, @幼兒園園長老凜, @勿忘雪痕, @HxH
[*][b]Upstream Community Translation:[/b] [url=https://github.com/Sapphiratelaemara/DDON-translation]Sapphiratelaemara/DDON-translation[/url] (and historical base [url=https://github.com/Alex0920/DDON-Chinese]Alex0920/DDON-Chinese[/url])
[*][b]Workbench & Source Code:[/b] [url=https://github.com/Leiwenz/ddon-zh-hant-workbench]Leiwenz/ddon-zh-hant-workbench[/url]
[*][b]DDON Chinese Database & Interactive Map:[/b] [url=https://ddon-hub.com]ddon-hub.com[/url]
[/list]
```

---

## 5. 更新日志（Changelog `1.0.6`）

```text
v1.0.6 (2026-12-09)
- Fixed 151 corrupted half-width question marks (`・`/`≪`/`≫`/`■`/`♪` and garbled dialogue `?`), including `common_message.gmd` #138 (`戰甲蜥蜴人·輕裝`), `named_param.gmd` (14 boss prefixes), and `item_name.gmd` (54 crest/item names).

v1.0.5 (2026-12-09)
- Fixed missing line breaks across Batches D/F/G (1,536 entries, including `custom_skill_info_01.gmd` #13 盾影飛掠) without altering Chinese wording.

v1.0.2 - v1.0.4 (2026-12-08)
- Protected 1,039 duplicate-Key rows in Revival pack CSV (`0 Key leaks`, `0 duplicate ReadIndex`).
- Applied 47 in-place mistranslation term fixes, deterministic runtime tag/bracket fixes (65 `<SQDI NUM>`, `<ITEM>`, `<STG>`, `<COL>`, 69 mismatched angle brackets), and safe Batch H restoration of legacy JIS homophones (`祢/巴/阿/嘛` -> `你/吧/啊/嗎`).

v1.0.0 (2026-12-06)
- Initial Nexus Mods release with 3-set Traditional Chinese fonts (7,269 base codepoints + 1,486 Simplified aliases), S3.1 Batches A-G supplemental translations, Standalone Font Installer, and offline GMD/Fonts packages.
```

---

## 6. 权限设置建议（Permissions Tab）

- **Distribution / Modification**：允许社区协作修改与再分发需注明来源（Credit authors & upstream `DDON-translation`）。
- **Commercial Use / Paywall**：**严禁商业用途与任何形式收费倒卖**（勾选不允许用于付费内容/出售）。
- **Requirements / Mirror**：勾选已注明社区前置与原作者致谢。
