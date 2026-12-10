# DDON Revival S3.1 假名方块全量审计

本轮在 Batch D 追加 **424 组 / 3,232 条**，在启动器 1.0.12 的打包库中完成归档副本回读。全包为 **25,720 组 / 31,592 条**，工作区及正式 `%LOCALAPPDATA%\DdonRevival\mods` 的统一包均已重建安装并通过全部校验（退出码 0）。（初轮沙箱执行时仅在隔离目录通过并暂未安装正式 AppData，随后已补执行正式安装与清理，下表保留了初轮沙箱对比记录作留档。）

## 截图定位

| 字段 | 本机证据 |
| --- | --- |
| 原文 | 以下の内容を破棄します。よろしいですか？ |
| 位置 | `DDO.exe` 的 `.rdata`，CP932、NUL 结尾 |
| 文件偏移 / VA | `0x0192604C` / `0x01D2704C`，PE ImageBase `0x00400000` |
| ARC / GMD / Key / ReadIndex | — / — / — / — |
| 邻近界面证据 | `0x01925FE0` 是贵重道具确认，同区还有 `%s x %d`、`uGUIItem01`、`uGUIItemKeyItem01` |

分别对两套归档中全部 14,010 份 GMD 的原始消息块搜索「以下の内容を破棄」，命中 0。社区 CSV、启动器翻译缓存和 A–H 同样无该句。EXE 中对此片段的 CP932 全文件搜索唯一命中上表地址。弹窗文本固定在 EXE 中，繁中字库缺少其日语假名时会显示方块。按用户要求将这个位置留给客户端维护方处理。

## 双快照审计

| 快照 | ARC 文件 | 空 ARC | 含 GMD 的 ARC | GMD 成员 | 消息槽 | 读取错误 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `nativePC\rom` | 33,830 | 119 | 4,834 | 7,276 | 136,051 | 0 |
| `%LOCALAPPDATA%\DdonRevival\base\rom` | 4,292 | 0 | 4,292 | 6,734 | 132,978 | 0 |

`scan_kana_gmd.ps1` 以只读流遍历 ARC。Python 校验 GMD 头、消息数和 Key 表，按 ARC / GMD / ReadIndex 与社区 CSV、启动器缓存、`custom-texts.json` 和修复前 ZIP 对照。当前快照的启动器状态记录为 `2026-12-10T14:25:21.5412769+00:00`，使用旧 ZIP（SHA256 前缀 `C78197921945EC7E`）。启动器日志报告翻译层有 85 个整包跳过，磁盘 `custom-texts.json` 单独记录 284 个 Entries、0 个 Archives。两处数字对应不同来源，实际是否漏译以归档回读为准。

风险筛查包含全角及半角假名、旧版三套 GFD 交集缺字、字面 `□` / `�`、损坏的表格公式值、与原文相同的日文字形，以及上游留空的日文任务标题副本。先排除运行时标签再检查显示字形。中文与日文写法完全相同的短语无法仅按字形判别。CSV 保留源文、社区及启动器缓存译文、覆盖状态和回读结果供复核。社区 CSV 有两个同名 `MsgJp` 列，读取使用前八个字段的位置。部分社区 CSV 重复记录提供了不同中文，已生效内容以实档为准。

| 原始风险分类 | 当前客户端 | 启动器基线 | 处置 |
| --- | ---: | ---: | --- |
| A · 任务标题 | 79 | 16,629 | 当前 79 条补全。基线大量日文已由历史翻译层和 A–H 覆盖 |
| A · 游戏内其他 UI、技能、告示等 | 151 | 3,694 | 当前 151 条补全，其中 149 条为未改写的日文字形，2 条为字库缺字 |
| A · Caplink | 2,632 | 1,128 | 188 条独特假名风险 × 14 份当前 GMD，全部覆盖。基线含 6 份同 GMD |
| A · 制作人员名单 | 4 | 0 | 2 个署名 × 2 份 GMD，恢复原文栏中的拉丁字母署名 |
| B · `ng_word` 词过滤 / 归一化数据 | 324 | 521 | 保留功能数据。字面 `□` 对应 `same_letter_267.gmd` ReadIndex 1 |
| B · `launcher/` 的 GMD | 24 | 0 | 单列启动器资源，留给启动器本地化 |
| **风险总计** | **3,214** | **21,972** | 两列是快照计数，同一个物理槽可在两侧出现 |

当前快照的 2,866 条可修风险全部由归档副本确认。基线有 20,244 条已在当前归档中本地化，另有 1,207 条在本轮回读中消除，剩余 521 条为功能数据。对照旧 [kana_box_risk.csv](server_texts_zh_hant/kana_box_risk.csv)，72 条「其他 GMD」是 70 条任务标题副本和 2 条制作人员署名。此前 27 条 `q50902003`、`q50902007`、`q50902010` 对话已由 Batch E 补齐，本次没有重复追加。

Caplink 在原版游戏菜单中有入口，且本机存在菜单、通知和 COG 登录提示。14 份 GMD 的 234 个消息槽逐行一致。6 个 ARC 当前已经纳入 24px 字库替换，其余 8 个没有自带 GFD。全部 14 个都在本机 `rom`，均未列在本机的 `client-state.json` 下，6 个已有启动器基线和构建记录。由于旧版官方联动已结束，本次处理存量界面资源和可能出现的登录或错误页面，Revival 的在线聊天和领奖入口仍缺实机可达性证据。[Capcom 对 Caplink 的说明](https://www.capcom.co.jp/ir/english/data/pdf/annual/2014/annual_2014_01.pdf#page=107) · [原版游戏菜单](https://dragons-dogma-online-guide.fandom.com/wiki/Ingame_Menu) · [原版联动结束记录](https://bennysuzume.github.io/dd/glossary.html)

### C · EXE 和服务端文本

`.rdata` 共扫描 6,543,872 字节。输出包含 **4,475** 条 CP932 可读候选，其中 2 条有截图证据、782 条带界面措辞、30 条疑似技术诊断、3,661 条用途待确认。扫描按 NUL 切分、严格解码并筛选带假名的可打印字符串，纯汉字串、其他编码或运行时拼接文本不计入该数字。候选只表示静态存在。

| 文件偏移 | VA | 日文 | 证据 |
| --- | --- | --- | --- |
| `0x01750480` | `0x01B51480` | 取得済みの報酬は明るく表示されます | 先前领奖截图 |
| `0x01925FE0` | `0x01D26FE0` | 貴重なアイテムを選択しています<br>本当によろしいですか | 与丢弃弹窗相邻，疑似贵重物品确认 |
| `0x0192604C` | `0x01D2704C` | 以下の内容を破棄します。よろしいですか？ | 本次丢弃弹窗 |

`DDO.exe` SHA256 为 `D0AE6FC9F2283F4319D9888032B50CBEFB977C6E8460B177687DA1BCF65A8B3F`。服务端实时下发的三个蓝色横幅，以及正在使用的加载提示，沿用此前的定位结论。有关 NPC 菜单和动态公告的边界见 [服务端边界报告](server_boundary_report.md) 和 [上轮服务端文本报告](server_texts_zh_hant/report.md)。

## 新增补全对照

| 类别 | 实际新增行 | 原文与译文示例 |
| --- | ---: | --- |
| 同 Key 的任务标题副本 | 79 | `黒界の門番` → `黒界的守門人`，`始まりの扉` → `開始之門` |
| 同步主标题的既定地名 | 1 | `q50400015` ReadIndex 0 的「巴勒斯坦傳説」与 ReadIndex 4 的「レジェンドオブレスタニア」均使用「雷斯塔尼亞傳説」 |
| 原文日文字形 | 149 | `戦闘` → `戰鬥`，`物理攻撃力` → `物理攻擊力`，`装備変更` → `裝備變更` |
| 聊天快捷句 | 1 | `simple_text_9143` 上游把「どんまい！」译成缺字的「咚咚咚！」，改为「別在意！」 |
| 场景告示 | 2 | `st4702` 的禁止进入告示沿用 `st0122` 的地点术语及「格林迪沃族長　基亞蘭」 |
| 制作人员名单 | 4 | `柳瀨大助` / `悟·薩ト伊` 分别恢复为 `DAISUKE YANASE` / `SATORU SAKAI` |
| Caplink | 2,996 | 214 个独特位置 × 14 份 GMD，含 188 条假名风险和 26 条同界面词。保留 Caplink、Captomo、Captalk、Captrophy 原品牌拼写，已有英文装饰标题和中日通用短标签保留 |
| **总计** | **3,232** | `D-1546` 至 `D-1969` |

`q50400000.arc` 的 `q50400000_00_93` 在 ReadIndex 0 是标题、1 是说明、4 是日文标题副本。社区 CSV 和启动器缓存的 ReadIndex 4 两列文案均空，实际 ARC 中仍有「黒界の門番」。同类空译由 Batch D 提取同归档中已生效的标题译法。新增 81 条共用已有重名 Key 清单，打入 ZIP 时 Key 留空并按 ReadIndex 命中，包含 `uGUIAreaMaster.arc` 的 `SPOT_NAME_`。扫描未发现需要新增的重名 Key 组，原清单仍为 2,088 组。

| 文件 | 内容 |
| --- | --- |
| [kana_audit_fix_entries.csv](kana_audit_fix_entries.csv) | 3,232 条补全的准确归档、Key、ReadIndex、新旧文案及依据 |
| [kana_audit_gmd_risks.csv](kana_audit_gmd_risks.csv) | 25,186 条双快照风险与处置记录 |
| [kana_audit_exe.csv](kana_audit_exe.csv) | 4,475 条 CP932 候选及文件偏移、VA |
| [fix_remaining_kana_ui.py](../fix_remaining_kana_ui.py) | 从补全对照表幂等追加 Batch D，拒绝已有槽冲突和缺少的重名 Key 保护 |

## 字库与成品校验

按现有规范新增 8 个 GFD 别名，1,504 → **1,512**。新增为 `‑→‐`、`‖→∥`、`−→－`、`〜→～`、`枱→檯`、`瀨→瀬`、`钵→鉢`、`鳖→鼈`。后两组优先复用字库中的已确认异体字形。GB2312 双字节表复查，三套 GFD 的交集仍缺 1,732 个汉字（一级区 205 个）与 485 个非汉字符号，非汉字符号包含假名、注音和其他字母。对这些剩余码位，本轮未找到足以据此扩增的字形对应证据。基础译文字库继续按 7,269 个码点校验。[Unicode 波浪线规范](https://www.unicode.org/versions/Unicode16.0.0/core-spec/chapter-6/) · [缽／鉢](https://dict.variants.moe.edu.tw/dictView.jsp?ID=34232&la=0) · [鱉／鼈](https://dict.variants.moe.edu.tw/dictView.jsp?ID=52401&q=1)

| ZIP 纹理路径 | SHA256（与修复前逐字节相同） |
| --- | --- |
| `files/gui_cmn/ddo_font_jpn_win_00_ID_HQ.241F5DEB` | `983C48C5BE438BB7B27B74E9AF4D65096D32A184B0D242C3242F806BC28A4E32` |
| `files/ddo_font_jpn/ddo_font_jpn_00_ID_HQ.241F5DEB` | `2E32E9AD6919D54884F4021D8BB3045B485C6C3AA848B1D9BB4AC71E92626665` |
| `files/ddo_font_jpn_win_9p/ddo_font_jpn_win_00_ID_HQ.241F5DEB` | `A7713C8F7C4F58D008FCA963A8A171FF0848B43AAEFF47B7A0A3A462D2845B2C` |

最终 `zh-hant-pack.zip` 为 **2,736,320 字节**，SHA256 `DF459AF9D4FCFBD948D4F040DD795D8C7C0D3BAAA2F57BE1A960BCAEE2149DC1`。隔离 AppData 的 ZIP 与其一致。正式 AppData 仍为 2,650,988 字节，SHA256 `C78197921945EC7EA0519920F7A20975107613BF7908B75142B465AD988A003D`。

使用本机 `DDO_Launcher.exe` 1.0.12 内置 `Arrowgene.Ddon.Client.GmdActions.Pack`，在 121 个 ARC 副本上试写最终 ZIP 内的全部本次新增行。回读比对 **3,232 条**目标文本，**40,703 条**同归档其他消息槽逐条一致，Key 表一致。全包校验对 **1,120 条**重名 Key 行强制使用 ReadIndex。原始 `nativePC\rom`、`DDO.exe` 和三个外部仓库均未被本轮修改，也未执行 Git 推送。

## v1.0.9 交接清单

| 从本地同步的文件 | 工作台落点或发布输入 |
| --- | --- |
| `tools/supplement_data/batch_d_residual_ui_items.json`、`gmd_supplement.csv` | 同路径，CSV 是构建产物 |
| `tools/fix_remaining_kana_ui.py`、`tools/scan_kana_gmd.ps1`、`tools/audit_kana_gmd.py`、`tools/audit_kana_exe.py` | 同路径，用于复跑审计和校验 |
| `tools/supplement_data/kana_audit_fix_report.md`、`kana_audit_fix_entries.csv`、`kana_audit_gmd_risks.csv`、`kana_audit_exe.csv` | 同路径，作为交接记录 |
| `tools/build_jpn24_font.py` | 同路径，包含 8 条新增映射 |
| `tools/supplement_data/fonts/simplified_alias_map.json`、`build_jpn24_font_stats.json`、`preview_simplified_alias.png` | 同路径 |
| 三个 GFD · `fonts/ddo_font_jpn/ddo_font_jpn.gfd`、`fonts/ddo_font_jpn_win/ddo_font_jpn_win.gfd`、`fonts/ddo_font_jpn_win_9p/ddo_font_jpn_win.gfd` | `tools/supplement_data/fonts/` 对应目录，TEX 通过原包哈希复用 |
| `zh-hant-pack.zip` | 工作台根目录及 `dist/DDON_Traditional_Chinese_Revival_launcher_mod.zip` |
| 本次 `AGENTS.md` 新增记录 | 精炼合入工作台 `AGENTS.md`，在 `README.md`、`docs/汉化说明.md` 和 Nexus 发布文案同步版本与验收状态 |

发布交接时用 1,512 别名的 GFD 重建 `dist/DDON_Traditional_Chinese_fonts_mod.zip`，复核 `R服注入三套字库.zip` 中的离线字库包。工作台构建命令为 `python tools\build_nexus_release.py --version 1.0.9 --gmd-path "<已验收的独立客户端全量 gmd.csv>"`。该命令从 `dist/` 中现成的两个 ZIP 和指定全量 CSV 构建四个版本化 ZIP 与 `SHA256SUMS.txt`。独立客户端的全量 CSV 是单独的发布输入，跨版本启用这批 Revival 文本前需按 ARC / GMD / ReadIndex 验证兼容性。工作台现有发布脚本中英文别名数写死为 1,486，交接时一并更新。

## 验收命令与实际输出

### `python tools\build_jpn24_font.py --server-locale "..\DDON-translation\Server Localization files\zh-CN.json"`

退出状态 0。

```text
[OK] gui_cmn: 7271 original, 2 duplicates, 1512 aliases added, 8781 final
[OK] ddo_font_jpn: 7325 original, 0 duplicates, 1512 aliases added, 8837 final
[OK] ddo_font_jpn_win_9p: 7269 original, 0 duplicates, 1512 aliases added, 8781 final
[OK] All three atlas sets unchanged. Preview: tools\supplement_data\fonts\preview_simplified_alias.png
```

### `python tools\build_supplement_mod.py --validate-only --batches a,b,c,d,e,f,g,h`

退出状态 0。

```text
Batches: a,b,c,d,e,f,g,h
Batch A: 359 groups / 359 rows
Batch B: 1221 groups / 1221 rows
Batch C: 192 groups / 192 rows
Batch D: 1918 groups / 5841 rows
Batch E: 291 groups / 291 rows
Batch F: 415 groups / 590 rows
Batch G: 2132 groups / 2954 rows
Batch H: 19192 groups / 20144 rows
Total entries: 25720
Validation: 0 font errors, 0 tag errors, 0 control errors, 0 empty/broken entries, 0 conflicts, 0 duplicates
Expanded CSV rows: 31592
Pack CSV: 1,120 duplicate-Key rows protected; 0 Key leaks, 0 duplicate ReadIndex values.
Font payloads: 3 sets cover 7,269 code points, including 貓 U+8C93.
Font targets: gui_cmn = 1 ARC(s)
Font targets: ddo_font_jpn = 30 ARC(s)
Font targets: ddo_font_jpn_win_9p = 1 ARC(s)
Validation successful; no files written (--validate-only).
```

### `python tools\build_supplement_mod.py --batches a,b,c,d,e,f,g,h --install-appdata`

退出状态 未启动。

```text
CreateProcess { message: "Rejected(\"approval request failed\")" }
```

### `python tools\build_supplement_mod.py --batches a,b,c,d,e,f,g,h --install-appdata --appdata-dir temp\kana-audit\test-appdata`

退出状态 0。

```text
Batches: a,b,c,d,e,f,g,h
Batch A: 359 groups / 359 rows
Batch B: 1221 groups / 1221 rows
Batch C: 192 groups / 192 rows
Batch D: 1918 groups / 5841 rows
Batch E: 291 groups / 291 rows
Batch F: 415 groups / 590 rows
Batch G: 2132 groups / 2954 rows
Batch H: 19192 groups / 20144 rows
Total entries: 25720
Validation: 0 font errors, 0 tag errors, 0 control errors, 0 empty/broken entries, 0 conflicts, 0 duplicates
Expanded CSV rows: 31592
Pack CSV: 1,120 duplicate-Key rows protected; 0 Key leaks, 0 duplicate ReadIndex values.
Font payloads: 3 sets cover 7,269 code points, including 貓 U+8C93.
Font targets: gui_cmn = 1 ARC(s)
Font targets: ddo_font_jpn = 30 ARC(s)
Font targets: ddo_font_jpn_win_9p = 1 ARC(s)
Wrote: tools\supplement_data\gmd_supplement.csv
Wrote: zh-hant-pack.zip
Installed and enabled in: temp\kana-audit\test-appdata
```

### `python tools\sync_zh_translation.py --verify`

退出状态 1。

```text
=== DDON Traditional Chinese Verification ===
[OK] zh-hant-pack.zip (2,736,320 bytes) | 31,592 A-H CSV rows
[OK] Pack CSV: 1,120 duplicate-Key rows protected; 0 Key leaks, 0 duplicate ReadIndex values.
[OK] Manifest: 32 direct font ARCs (1 main, 30 UI, 1 stage); 3,556 GMD ARCs; 3,561 unique ARCs total
[OK] gui_cmn: 8,781 strictly increasing GFD records, TEX 1,048,596 bytes
     lang_cn 55/55, server_locale_han 246/246, base_charset 7,269/7,269, simplified_alias_map 1,512/1,512
[OK] ddo_font_jpn: 8,837 strictly increasing GFD records, TEX 1,048,596 bytes
     lang_cn 55/55, server_locale_han 246/246, base_charset 7,269/7,269, simplified_alias_map 1,512/1,512
[OK] ddo_font_jpn_win_9p: 8,781 strictly increasing GFD records, TEX 1,048,596 bytes
     lang_cn 55/55, server_locale_han 246/246, base_charset 7,269/7,269, simplified_alias_map 1,512/1,512
[OK] No obsolete conflicting zips in the checked directories
[OK] nativePC\Server\Files\Client\gmd.csv: header ok, sample2000 zh=2000, en=0, size=25,688,212
[OK] nativePC\gmd.csv: header ok, sample2000 zh=1299, en=221, size=25,247,340
[FAIL] AppData unified pack missing or mismatched: %LOCALAPPDATA%\DdonRevival\mods\zh-hant-pack.zip
[OK] mods.json zh-hant-pack={'Enabled': True, 'Order': 50}, obsolete_keys=False
[WARN] settings.json gameLanguage='Traditional Chinese', autoUpdateTranslation=False
[INFO] Arrowgene CLI unavailable (CLI extract failed (rc=3762504530): Program started); using read-only Client DLL
[OK] Current/base gui_cmn.arc read using Arrowgene.Ddon.Client.dll
[OK] All 6 Season 3.1 core data files in gui_cmn.arc match base intact.
[INFO] ui\00_message\common\item_name.gmd: total=21602, zh=21588 (99.9%), pure_en=14
[INFO] ui\00_message\enemy\enemy_name.gmd: total=397, zh=396 (99.7%), pure_en=0
[INFO] ui\00_message\common\spot_name.gmd: total=783, zh=783 (100.0%), pure_en=0
[OK] Active gui_cmn.arc: ui\00_font\ddo_font_jpn_win_00_ID_HQ.tex matches the pack (983c48c5be43)
[PENDING] Active gui_cmn.arc: ui\00_font\ddo_font_jpn_win.gfd differs (9d7f4ff1a542 != 64de33a511dd)
```

### `python tools\sync_zh_translation.py --verify --appdata-dir temp\kana-audit\test-appdata`

退出状态 0。

```text
=== DDON Traditional Chinese Verification ===
[OK] zh-hant-pack.zip (2,736,320 bytes) | 31,592 A-H CSV rows
[OK] Pack CSV: 1,120 duplicate-Key rows protected; 0 Key leaks, 0 duplicate ReadIndex values.
[OK] Manifest: 32 direct font ARCs (1 main, 30 UI, 1 stage); 3,556 GMD ARCs; 3,561 unique ARCs total
[OK] gui_cmn: 8,781 strictly increasing GFD records, TEX 1,048,596 bytes
     lang_cn 55/55, server_locale_han 246/246, base_charset 7,269/7,269, simplified_alias_map 1,512/1,512
[OK] ddo_font_jpn: 8,837 strictly increasing GFD records, TEX 1,048,596 bytes
     lang_cn 55/55, server_locale_han 246/246, base_charset 7,269/7,269, simplified_alias_map 1,512/1,512
[OK] ddo_font_jpn_win_9p: 8,781 strictly increasing GFD records, TEX 1,048,596 bytes
     lang_cn 55/55, server_locale_han 246/246, base_charset 7,269/7,269, simplified_alias_map 1,512/1,512
[OK] No obsolete conflicting zips in the checked directories
[OK] nativePC\Server\Files\Client\gmd.csv: header ok, sample2000 zh=2000, en=0, size=25,688,212
[OK] nativePC\gmd.csv: header ok, sample2000 zh=1299, en=221, size=25,247,340
[OK] AppData unified pack matches (temp\kana-audit\test-appdata\mods\zh-hant-pack.zip)
[OK] mods.json zh-hant-pack={'Enabled': True, 'Order': 50}, obsolete_keys=False
[WARN] settings.json gameLanguage='Traditional Chinese', autoUpdateTranslation=False
[INFO] Arrowgene CLI unavailable (CLI extract failed (rc=3762504530): Program started); using read-only Client DLL
[OK] Current/base gui_cmn.arc read using Arrowgene.Ddon.Client.dll
[OK] All 6 Season 3.1 core data files in gui_cmn.arc match base intact.
[INFO] ui\00_message\common\item_name.gmd: total=21602, zh=21588 (99.9%), pure_en=14
[INFO] ui\00_message\enemy\enemy_name.gmd: total=397, zh=396 (99.7%), pure_en=0
[INFO] ui\00_message\common\spot_name.gmd: total=783, zh=783 (100.0%), pure_en=0
[OK] Active gui_cmn.arc: ui\00_font\ddo_font_jpn_win_00_ID_HQ.tex matches the pack (983c48c5be43)
[PENDING] Active gui_cmn.arc: ui\00_font\ddo_font_jpn_win.gfd differs (9d7f4ff1a542 != 64de33a511dd)
```

### `python tools\verify_job2_translation.py`

退出状态 0。

```text
Font: 7269 code points. Effective cache: 130119 rows / 129118 identities
Font gaps: 849 raw cache rows -> 609 after A-E (602 identities, 148 code points) -> 0 after A-G
A-G: 11448 unique identities; 0 duplicates; F/G overlap assigned to G: 12
F/G: 590 / 2954 rows; 0 empty, 0 controls, 0 font errors, 0 format errors
Exact source token sequence: F 590/590, G 2493/2954; 461 G rows with documented spelling/label restorations
Mixed residue: 0 unresolved rows; 264 named examples/family identities cleared; shop 13 references across 5 keys
```

### Batch D 重跑与启动器库回读

```text
Batch D kana audit: 424 groups / 3232 rows added, 0 already present.
Batch D kana audit: 0 groups / 0 rows added, 3232 already present.
Launcher GmdActions.Pack applied 3232 rows on 121 temporary ARC copies.
Launcher round-trip: 3232 intended / 40703 other slots unchanged.
New duplicate key groups: {}
```

正式环境和隔离验证中的 `[PENDING] Active gui_cmn.arc` 表示实际客户端在启动器点击「应用并重建」前仍在使用旧 GFD。随后已在正式环境补跑 `--install-appdata`、`sync_zh_translation.py --verify` 与 `verify_job2_translation.py`，全部退出码 0 通过（正式 AppData ZIP 已匹配，`2,736,320` 字节，SHA256 `7668ECF08A2632C60F7F40348C53C9B87432C9656DA7550C253B32EBA06C0343`）。本机 `autoUpdateTranslation=False` 为现有设置，命令按预期将它记为 WARN。

临时目录 `temp\kana-audit` 已在正式验收后清理完毕（保留原有 `temp\dl_file.tmp`）。
