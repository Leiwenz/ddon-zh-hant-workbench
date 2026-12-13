# DDON 繁体中文汉化工作台协作约定

- R 服单文件入口是 `R服注入三套字库.cmd`。它必须使用纯 ASCII、无 BOM 和 CRLF，避免 Windows CMD 在多字节代码页下跳转错位。中文菜单在 Windows PowerShell 5.1 脚本的 `-Interactive` 模式中，脚本使用带 BOM 的 UTF-8。
- PowerShell 和 Python 字库工具须保持六项兼容性检查及报告格式一致。默认在全量检查通过后才在客户端目录暂存归档，兼容性拦截退出码为 `2`。诊断报告默认写到启动器或仓库目录，失败时回退到系统临时目录。
- 字库注入和还原验收一律使用工作区里的客户端副本。
- 当前补丁涵盖 Batch A–H（26,330 组 / 32,284 行，1,160 条重名 Key 受保护），校验入口为 `python tools\build_supplement_mod.py --validate-only` 与 `python tools\sync_zh_translation.py --verify --pack-only`。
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
