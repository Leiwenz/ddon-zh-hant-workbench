# DDON 繁体中文汉化工作台协作约定

- R 服单文件入口是 `R服注入三套字库.cmd`。它必须使用纯 ASCII、无 BOM 和 CRLF，避免 Windows CMD 在多字节代码页下跳转错位。中文菜单在 Windows PowerShell 5.1 脚本的 `-Interactive` 模式中，脚本使用带 BOM 的 UTF-8。
- PowerShell 和 Python 字库工具须保持六项兼容性检查及报告格式一致。默认在全量检查通过后才在客户端目录暂存归档，兼容性拦截退出码为 `2`。诊断报告默认写到启动器或仓库目录，失败时回退到系统临时目录。
- 字库注入和还原验收一律使用工作区里的客户端副本。
- 当前补丁涵盖 Batch A–H（28,171 组 / 35,231 行，1,182 条重名 Key 受保护），校验入口为 `python tools\build_supplement_mod.py --validate-only` 与 `python tools\sync_zh_translation.py --verify --pack-only`。
- 2026-12-10 已同步 Dixdros `DDON_Translation` 服务端自定义文本 465 行繁中定稿（`tools\supplement_data\server_texts_zh_hant\`、`tools\build_server_texts_zh_hant.py`、`tools\sync_server_texts_to_batches.py`），并将全部校订与 27 条新增任务对白（`E-0265`～`E-0291`）合入 Batch A/E 及 `dist\DDON_Traditional_Chinese_Revival_launcher_mod.zip`；随后完成全客户端假名方块审计（`tools\supplement_data\kana_audit_fix_report.md`、`tools\fix_remaining_kana_ui.py`），在 Batch D 追加 424 组 / 3,232 行（含 79 条任务标题副本、149 条原日文字形 UI/技能、2,996 条 Caplink 界面等），三套字库在 `build_jpn24_font.py` 中补齐至 1,512 条别名（GFD 记录数 8,781 / 8,837 / 8,781）。
- 公开仓内所有脚本与文档必须保持相对路径脱敏，严禁写入本机用户名或硬编码盘符路径。

## 2026-12-12 机兵译名与《超越極限》交任务

- Batch D 的 D-1970～D-1983 统一「巨型機兵、雷電機兵、寒霜機兵」及相关变体、成就、材料和地点。`area12_spot_info.gmd` 的 `SPOT_INFO_` 重名，打包只按 `ReadIndex=7` 覆盖。
- `q60399005` 中倫滕（NPC 1029）在 MR2 交任务时播放 `#4`～`#7`，`#0`～`#3` 为接取，`#8` 为未达标提示。交付对白从 `server_texts_zh_hant/translations.json` 同步到 Batch E，缩短行宽，`#6` 和 `q79000004` 的五条倍率选项使用全角「％」。两个构建入口均检查自定义任务中的半角百分号，保留格式占位符。重建服务端文本时通过 `--upstream` 指定尚未填译的原始 CSV。
- Revival 1.0.12 的 `ModLayer.Apply` 已对原版和现用的各 8 个 ARC 副本完成对照。与旧包相比，两组各只改变 23 条文本，其余 57,669 条、索引表和任务脚本一致。闪退原因仍需游戏内 MR2 交任务复测确认。用 `python tools/test_translation_regressions.py` 检查 dist 包的机兵译名、MR2 交付对白与百分号保护。

## 2026-12-12 发布与译名审核

- GitHub 正式发布 `v2026.12.12-v1.0.10` 对应提交 `6f05eca`。Revival 附件与该提交中的 `dist/DDON_Traditional_Chinese_Revival_launcher_mod.zip` 的 SHA-256 一致，包含机兵译名与 MR2 交付对白修订。发布页同时提供纯字库、离线字库安装器和全量 CSV。
- GitHub Releases 附件独立于主分支的 `dist/`。若任务含更新 Releases，上传后核对 `releases/latest` 的标签及附件的 SHA-256。旧标签的链接始终指向对应发布页。
- 批量译名校订的 758 处变更已经回退至机兵和 MR2 修订版。带次数的译名拍板表用于审核，表内填写的译名仍待用户指示应用。

## 2026-12-13 战斗提示与貝爾克交付对白

- `hud.gmd` #29 在独立的 `uGUIEngageInfo.arc` 中由 `enemy_engage.gui` 的 `m_enemy` 使用 vivi 渲染，保留英文 `In Combat!`。按控件核对装饰标题及 HUD 的无汉字字库，勿按文件名、Key 后缀批量翻译。Job 2 的 Grand Mission 例外仅适用于 `shop_title.gmd` #3。
- `q22018026` #2/#3 分属 MSS 23576/23577，保留原版 QDEL 的两个选择参数 `0 3`。本地服务端交付记录后两字段默认为零，且消息号与 MSS 不一致。线上仍须核对交付列表，禁止用物品名或固定数量覆盖动态标签。详见 [排查与回读记录](tools/supplement_data/hud_qdel_audit.md)，回归入口为 `python tools/test_translation_regressions.py`。
- GitHub 正式发布 `v2026.12.13-v1.0.11`（对应提交 `d24ceae`），4 个附件及 SHA-256 校验通过；同步更新 `Leiwenz/DDON-translation` 分支 `zh-hant-v1.0.11-update` 与 `Leiwenz/DDON_Translation` 分支 `zh-hant-mr2-dialogue-update`。

## 2026-12-13 系统性全库清理（転戦/连续编号、片假名破折号、14 份 QDEL）

- 将 `q60319004` #5/#6/#7 统一为 `前線同伴的下落1/2/3` 并修正三地任务目标；全库扫描 471 组连续编号选项，消除 126 组（652 行，实际修订 396 行）前缀不一致与数字错译。
- 全库扫描片假名非标准长音/破折号断词（去重 191 处），修正 36 处专名断裂（含 `アッカ―シェラン` → `阿卡謝蘭`、`ハ―ピー` → `鷹身女妖`、`ロンドジ―ル` → `倫吉爾`、`レス――タニア` → `雷斯塔尼亞`、`ウ―ズ` → `軟泥`、`アッカ―王家` → `阿卡王室` 及 `q22018022` #2/#4）。
- 系统性校订全部 14 份 QDEL 任务（428 行中修订 391 行），清理 `“《...》”` 重复引号、半角逗号、缺《》与缺量词「個」，保留全部 91 个原版 QDEL 选择参数；本地服务端 DLL 实测发现 8 份兼容任务仅序列化出 `(0,0)`、`q22018040` `NewDeliverItems` 生成空列表、`q60300010` 有两分支冲突，故维持原版标签、优先反馈服务端修复。
- 回归与统计见 `tools/supplement_data/hud_qdel_audit.md` 与 `python tools/test_translation_regressions.py`（9 项通过）。
- GitHub 正式发布 `v2026.12.13-v1.0.12`（对应提交 `9dcec20`，ZIP SHA-256 `6747CAFC388A4431E748E4DB9E917F7AA89E672CF800910CE9DB2DE1D3CE84FA`），并同步更新 `Leiwenz/DDON-translation` PR #244（`zh-hant-v1.0.11-update`）。

## 2026-12-14 服务端本地化与客户端机翻溯源

- [审计、逐键对照与合入清单](tools/supplement_data/server_localization_audit.md)。工作台 `server_localization/zh-CN.json` 内部沿用 `zh-CH`。本地默认目录 DLL 没有该加载器，兼容副本支持 `/locale zh-CH`，枚举 224 键，已回读含 49 个扩展键的 273 键定稿。没有本地证据证明线上 `/lang cn` 的别名关系。
- 不要直接用原 mapping 覆盖定稿。`python tools/verify_server_localization.py` 默认只读上游繁中 CSV 并叠加 dist，显式 `--csv` 按已合并的全量 CSV 读取。用 `--write-mapping` 生成工作台 `mapping_zh_hant.json`。校正 11 个旧键，17 个 Slayer 只取 parameter。Builder 取 214 键，余下 59 键保留定稿，实际回读 273 键一致。只部署语言文件。
- 已解除 500 行限制，合入清单 1,688 处。A 31、D 44、G 19、H 35 行原地更新，D-2580～D-3994 新增 1,415 组 / 1,559 行。清单 Batch 记录原归属，Proposed 为成品，OriginalProposed 留存 58 处调整前建议。H-18685 补主武器 ATTACK1。G-1975 仅清除原文孤立的 KEYM 结束标记，须保留 Batch G 审计与精确位置校验。
- `python tools/test_translation_regressions.py` 直接核对 dist、归属和 Git 回退历史，与 `dca32ad` 回退的 758 处交集为 0。Revival 1.0.13.0 的 GmdActions.Pack 已在 base 与现用 ROM 各 79 个 ARC 副本验证，新旧包每组仅改变 1,688 条目标文本，非 GMD 成员无变化。
- GitHub 正式发布 `v2026.12.14-v1.0.13`（ZIP SHA-256 `77604AF122BBBFA68DDDCB83025657D0351D8AAA6A6F374C8158F42124D9C12C`），并同步推送 `Leiwenz/DDON-translation` 新分支 `zh-hant-server-loc-and-cleanup`（含精校版 `Server Localization files/zh-CN.json` 与 1,686 行繁中 CSV 更新）。

## 2026-12-14 全库三方协作质检流水线（DeepSeek Harness + Codex）

- 新增 `tools/full_audit_pipeline.py`（中间分片与缓存位于已忽略的 `.audit_cache/`），支持 `prepare` / `scan-static` / `run-dsh` 三步断点续跑：
  - **基线合并注意事项**：上游 `DDON-translation/Traditional Chinese/gmd.csv` 存在两个同名 `MsgJp` 表头（第 2 列为真日文，第 8 列为空），必须用 `csv.reader` 按列索引读取并叠加 `dist` 的 `gmd_supplement.csv`。合并后全库唯一 `(ArcPath, GmdPath, ReadIndex)` 共 134,543 槽位，去重非空可审 103,218 条 / 422 片（`P1` 77 片、`P2` 110 片、`P3` 235 片），自动标注 Batch 归属与 `dca32ad` 758 条回退红线。
  - **Zero-Token 静态全检**已定位 1,237 条线索，其中含 **131 处标签序列差异**（如 `<KCATTCK2>`、`<KCWEAON_MAIN>`、`<COL ffddc78>`、`</COL>` 缺失等）与 612 处疑似断词线索。
  - **首批 DeepSeek 官方 API 试扫**完成 `enemy` + `simple_com`（4 片 / 796 条，239.7s，0 失败），产出 103 条候选。

## 2026-12-14 P1 试扫与标签复核

- [逐条清单和验收输出](tools/supplement_data/p1_pilot_and_tags_audit.md)。标签采纳 92/131，试扫采纳 98/103。新增 D-3995～D-4128，原位更新 D/G/H，共改动 196 个槽位。旧缓存只读，复扫前注意基线差异。
- 原文自身有误的 5 个槽位按完整位置和日文标签序列限定修复。Batch G 补入缺失标签时，`batch_g_audit.json` 的 `offset` 和 `left_context` 指向依次执行已有修复后的文本，最终序列必须与日文一致。保留 G-1975 的孤立闭标例外。
- `build_supplement_mod.py` 写入根目录 `zh-hant-pack.zip`，`--verify --pack-only` 读取该文件。回归与服务端验证读取 dist，重建后务必同步 Revival ZIP 并核对 SHA-256。

## 2026-12-15 全库换行与技能详情

- [全库换行审计](tools/supplement_data/missing_newlines_full_audit.md)以 `45a3736` 为基线。用 `csv.reader` 取上游第 3 列（日文，索引 2），同槽取首条，再叠加 dist。134,543 槽位中只调整换行与断点空格 444 组 / 1,442 槽。B/D/F/G/H 原位 194 槽，D-4129～D-4420 新增 1,248 槽。D-4301 为「射極」六份副本。
- `python tools/test_translation_regressions.py` 的全库检查使用同级 `DDON-translation/Traditional Chinese/gmd.csv` 和 Git 历史。能力正文按 40、技能金色说明整段按每行 44 半角单位复核。仅 `n1505.gmd#7`（H-03365）因 758 回退保护保留超宽行。G-1940 原日文与译文同缺 `</COL>`，仅重排，未改标签。与 758 回退、1,688 定稿交集均为 0。
- GitHub 正式发布 `v2026.12.15-v1.0.14`（对应提交 `58f1e61`，Revival ZIP 大小 `2,902,326` 字节、SHA-256 `CC0CB8A5BEADD9BAFC01CDFEC32C7D8A2E84A01408DD898D165EE64D37C4893F`，4 个附件及 SHA-256 已校验），并同步推送 `Leiwenz/DDON-translation` 新分支 `zh-hant-newlines-and-tags-cleanup`（`4133f243`，更新 1,642 行）。

## 2026-12-18 随从入队招呼串位与过场对白修复

- 修复 `batch_b_pwtlk_restore.json` 中全部 8 种随从性格（`pwtlk01.gmd#0`～`pwtlk08.gmd#0`，`B-0001 / B-0152 / B-0304 / B-0457 / B-0610 / B-0763 / B-0916 / B-1069`）的 `#0` 入队招呼串位问题（原 `pwtlk01#0` 错串为「我從受雇的隨從那裏學到了特技！」等战斗/特技台词），同时保持原 `#124` 等真正特技/战斗台词完好；另修复 `st0133/ev005.gmd#15`（新增 `D-4421`）与 `#16`（原位更新 `H-00325`）两句剧情对白颠倒。
- `tools/test_translation_regressions.py` 新增 `test_pwtlk_greetings_and_ev005_alignment`（校验 8 条入队招呼、`ev005#15/#16` 及全部 1,222 条 `pwtlk` 与权威 `English/gmd.csv` 日文一致性，共 25 项测试通过），并将 `test_full_newline_overlay` 锁定到合并 PR #246 前的上游快照 `fd597e9d`。
- 当前补丁涵盖 Batch A–H（28,172 组 / 35,232 行，1,182 条重名 Key 受保护）；GitHub 正式发布 `v2026.12.18-v1.0.15`（Revival ZIP 大小 `2,902,592` 字节、SHA-256 `C0DF0C8291ACA4F326CE20D9CBFC3B0968F9AE17B3F6580E1454FD50B4005527`），并同步推送 `Leiwenz/DDON-translation` 新分支 `zh-hant-fix-pwtlk-greetings`（`b5b83aec`，更新 10 行）。

## 2026-12-20 武器与防具名实不符错译修复

- 基于 `equipment.json` 底层装备槽位与职业交叉审计，一次性修复 **57 件装备（22 把武器 + 35 件防具，共 233 个槽位）**名实不符错译：含 `豪傑のデュアルハンズ`（豪傑大劍 → 豪傑之器）、`アルケミーシーザー`/`アルビオン`、`スペル系` 5 把魔弓（魔導書/臂甲 → 魔弓）、`デザストル` 等 4 把巫師大杖、`オーフリングケイン` 4 把法杖、追蹤者匕首、鬥士大劍、`遺寶` 前缀错植与怨靈劍、32 件腳部 `グリーブ`（手套/護腕/手環/手鐲 → 護脛）、`アルキュミア・マグナ`（大煉金臂甲 → 大煉金披風，同步更新 `glossary.md`）及 2 件胴体装备。
- 原位更新 Batch D 4 组（`D-0010 / D-0046 / D-0054 / D-0061`）与 Batch G 6 组（`G-0055 / G-0117 / G-0146 / G-0174 / G-0247 / G-0269`），新增 `D-4422`～`D-4468` 共 47 组 / 187 槽；与 758 条回退及 1,688 条锁定集交集为 0。
- `tools/test_translation_regressions.py` 新增 `test_equipment_type_mismatch_fixes`（共 26 项测试全过）；当前补丁涵盖 Batch A–H（**28,219 组 / 35,419 行**，1,182 条重名 Key 受保护），GitHub 正式发布 `v2026.12.20-v1.0.16`（Revival ZIP 大小 `2,904,043` 字节、SHA-256 `15239ED1BBFAD78A6BBF60106F9EC59D7154099720EB23028B2749C31D04270E`），并基于已合并 PR #248 的最新 `upstream/main`（`c6bc5c64`）推送 `Leiwenz/DDON-translation` 新分支 `zh-hant-fix-equipment-names`（`d3ab63b2`，精确更新 233 行）。
- 随后新增 `D-4469` 修复随从培养界面 `pawn_cultivation.gmd` 中 `pawn_cultivation_element_2_2`（`ダウン時` / `下線時間` → `倒地時`，2 槽：`\MyRoom.arc` 与 `\ui\uGUIArisenCard.arc`），新增回归测试 `test_pawn_cultivation_down_time_fix`（27 项测试全过）；当前补丁涵盖 Batch A–H（**28,220 组 / 35,421 行**，1,182 条重名 Key 受保护），GitHub 正式发布 `v2026.12.20-v1.0.17`（Revival ZIP 大小 `2,904,108` 字节、SHA-256 `AC98B1DF199DE4E6FBC7877C32659A2546B1840613C5721C4F8802DBC4CF1BA5`），并同步追加 2 行至 `Leiwenz/DDON-translation` 的 `zh-hant-fix-equipment-names`（PR #249）。
