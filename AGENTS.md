# DDON 繁体中文汉化工作台协作约定

- R 服单文件入口是 `R服注入三套字库.cmd`。它必须使用纯 ASCII、无 BOM 和 CRLF，避免 Windows CMD 在多字节代码页下跳转错位。中文菜单在 Windows PowerShell 5.1 脚本的 `-Interactive` 模式中，脚本使用带 BOM 的 UTF-8。
- PowerShell 和 Python 字库工具须保持六项兼容性检查及报告格式一致。默认在全量检查通过后才在客户端目录暂存归档，兼容性拦截退出码为 `2`。诊断报告默认写到启动器或仓库目录，失败时回退到系统临时目录。
- 字库注入和还原验收一律使用工作区里的客户端副本。
- 当前补丁涵盖 Batch A–H（26,284 组 / 32,269 行，1,212 条重名 Key 受保护），校验入口为 `python tools\build_supplement_mod.py --validate-only` 与 `python tools\sync_zh_translation.py --verify --pack-only`。
- 2026-12-10 已同步 Dixdros `DDON_Translation` 服务端自定义文本 465 行繁中定稿（`tools\supplement_data\server_texts_zh_hant\`、`tools\build_server_texts_zh_hant.py`、`tools\sync_server_texts_to_batches.py`），并将全部校订与 27 条新增任务对白（`E-0265`～`E-0291`）合入 Batch A/E 及 `dist\DDON_Traditional_Chinese_Revival_launcher_mod.zip`；随后完成全客户端假名方块审计（`tools\supplement_data\kana_audit_fix_report.md`、`tools\fix_remaining_kana_ui.py`），在 Batch D 追加 424 组 / 3,232 行（含 79 条任务标题副本、149 条原日文字形 UI/技能、2,996 条 Caplink 界面等），三套字库在 `build_jpn24_font.py` 中补齐至 1,512 条别名（GFD 记录数 8,781 / 8,837 / 8,781）。
- 公开仓内所有脚本与文档必须保持相对路径脱敏，严禁写入本机用户名或硬编码盘符路径。

## 2026-12-12 机兵译名与《超越極限》交任务

- Batch D 的 D-1970～D-1983 统一「巨型機兵、雷電機兵、寒霜機兵」及相关变体、成就、材料和地点。`area12_spot_info.gmd` 的 `SPOT_INFO_` 重名，打包只按 `ReadIndex=7` 覆盖。
- `q60399005` 中倫滕（NPC 1029）在 MR2 交任务时播放 `#4`～`#7`，`#0`～`#3` 为接取，`#8` 为未达标提示。交付对白从 `server_texts_zh_hant/translations.json` 同步到 Batch E，缩短行宽，`#6` 和 `q79000004` 的五条倍率选项使用全角「％」。两个构建入口均检查自定义任务中的半角百分号，保留格式占位符。重建服务端文本时通过 `--upstream` 指定尚未填译的原始 CSV。
- Revival 1.0.12 的 `ModLayer.Apply` 已对原版和现用的各 8 个 ARC 副本完成对照。与旧包相比，两组各只改变 23 条文本，其余 57,669 条、索引表和任务脚本一致。闪退原因仍需游戏内 MR2 交任务复测确认。用 `python tools/test_translation_regressions.py` 检查 dist 包的机兵译名、MR2 交付对白与百分号保护。
- 2026-12-12 译名校订覆盖 758 个文本位置。人名按同一日文角色的任务用例统一。目标、对白、调查或剧情记录有分歧的先保留，例如「ネド」「メイロワ」。核对完整原名，避免将「エルネド」并入「ネド」。道具名、说明和封印道具信息只列问题。本轮怪物按族名和分支核对普通名、具名变体、成就和引用，地图以能确认的任务写法优先。
- 新增译名记录位于 Batch D（`reason=term_consistency`），已有记录原位修正。更新完整翻译表时用未清空 Key 的补丁 CSV，打包后再按 ARC、GMD、ReadIndex 核对。109 份客户端归档副本应用新旧包后，读回 435 个 GMD，只有预期的 758 处文本发生变化。正式客户端仍需通过启动器重建。
