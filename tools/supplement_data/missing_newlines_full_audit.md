# 全库换行审计（2026-12-15）

## 基线与范围

用 `csv.reader` 读取同级 `DDON-translation/Traditional Chinese/gmd.csv`，取索引 2 的日文和索引 3 的繁中。按 `(ArcPath, GmdPath, ReadIndex)` 保留首条，132,037 行去掉 1,001 条重复，得到 131,036 槽。两处重复值有异，沿用 `full_audit_pipeline.py` 的首条规则，`n1034.gmd#2` 保留「跟隨」，`n1205.gmd#54` 未改。叠加 `45a3736` 的 dist 补丁 33,983 行，其中 3,507 槽仅见于补丁，共 **134,543 槽**。

沿用 `restore_missing_newlines.py` 的半角可见宽度。标签与占位符不计宽，ASCII 计 1，其余可见字符计 2。A、B 扫全库。C 核查 skill 目录 4,562 槽中的全部 3,003 条金色说明（629 组）。以换行前的 GmdPath、日文、译文分组。

| 条件 | 命中组 | 命中槽 | 修复槽 | 复扫剩余 |
|---|---:|---:|---:|---:|
| A 日文多行，繁中单行宽度 > max(日文最大行宽 + 6, 40) | 212 | 628 | 628 | 0 |
| B 繁中有换行但比日文少，最大宽度 > max(日文最大行宽 + 12, 52) | 127 | 320 | 319 | 1 |
| C 金色说明与正文相连、能力正文超过 40、任一行超过 44 或 LV.6 被拆开 | 205 | 1,084 | 1,084 | 0 |
| 另补能力说明中短于 A 阈值的完全丢行项 #44、248、260、487 | 4 | 24 | 24 | 0 |

A/C 重叠 71 组 421 槽，B/C 重叠 32 组 192 槽。去重后 445 组 1,443 槽，修复 **444 组 1,442 槽**。其中 427 槽原先正文紧接金色标签。按中文分句、列举、等级和按键提示断行，清除断点冗余空格。1,149 槽与日文等行，117 槽更少，176 槽多一行，无超出一行的情况。

## 落盘与保护

- B/D/F/G/H 分别原位更新 1/32/2/49/68 组，共 194 槽，只改 `zh_text`。F/G 的原始来源及 G 审计保持不变。底包新增 D-4129～D-4420 共 292 组 1,248 槽，相同 GMD 和文本合并 refs。#178 原有两种换行形式（5+1），分别保留来源，交付后六份一致。
- 从 Git 比较 `dca32ad^` 与 `dca32ad` 得到 758 槽。唯一跳过的是 `ui\00_message\npc\base\n1505.gmd#7`（H-03365，B 类，最大宽 78）。1,688 条定稿命中 0、跳过 0。成品实际差集与两集合交集均为 **0**，定稿值和归属通过回归。
- 逐槽核对非换行文字、行内空格、标签和占位符顺序。无新增行首禁则标点。原首行以 `...` 开头的两条线索保持原样。G-1940（`custom_skill_info_11.gmd#7`）日文与旧译均缺 `</COL>`，按纯换行要求保留现状，未新增未闭合标签。
- `ability_info.gmd` 全部 3,000 槽中，日文多行的 2,964 槽均有繁中换行，原先完全丢行的 517 槽已清零。修复 193 个编号各 6 份共 1,158 槽，正文最长 40。全部 3,003 条金色说明复扫最大行宽 44。宽度是静态估算，未在游戏内验证实际渲染或纵向裁切。

## 回读示例

`ability_info.gmd#180`「射極」原为一行，宽 100。D-4301 对应 uGUICharacter、uGUIDogmaOrb、uGUIJobMaster、uGUIJobOrbTree、uGUIPopDetail01、uGUIPopSkillInfo 六个 ARC，修复后依次宽 32、28、40。

```text
對射屬性有效部位造成的傷害增加，對非有效部位造成的傷害降低。<COL ffdc78>隨等級提升，對有效部位的傷害將進一步增加</COL>
```

```text
對射屬性有效部位造成的傷害增加，
對非有效部位造成的傷害降低。
<COL ffdc78>隨等級提升，對有效部位的傷害將進一步增加</COL>
```

`tutorial_guide_step97.gmd#6` 末两行由「請返回白龍神殿或異界石的據點設施内，從《隊伍管理》中選出新的\n隊長」调整为「請返回白龍神殿或異界石的據點設施内，\n從《隊伍管理》中選出新的隊長」，最大行宽 60 → 36。

## 验收

五项均退出 0。构建校验及 pack-only 核对 28,171 组 / 35,231 行，1,182 条重名 Key 受保护，无泄漏及重复 ReadIndex。三套字库各覆盖 7,269 基础码点。回归 24 项通过。Job 2 缺字、残留、格式错误均为 0。服务端映射 214 键、定稿 273 键均为 0 差异。

新旧 ZIP 解压后仅 `gmd_supplement.csv` 变化。根目录与 dist ZIP 的 SHA-256 均为 `CC0CB8A5BEADD9BAFC01CDFEC32C7D8A2E84A01408DD898D165EE64D37C4893F`。

另跑 `python tools/restore_missing_newlines.py --check` 退出 1。旧规则依据 source_text，回放 `45a3736` 与当前的待改项相同。D-2043、D-2201 宽 35、34，未过本次阈值。D-3482、D-3484、D-3485 属锁定定稿。该脚本报告的 20 处行首标点包括 18 处沿用的旧断点，以及 D-4137、D-4147 在底包首行原有的 `...`。

<details>
<summary>五项验收输出（本机路径改为仓库相对路径）</summary>

```text
python tools/build_supplement_mod.py --validate-only
Batches: a,b,c,d,e,f,g,h
Batch A: 359 groups / 359 rows
Batch B: 1221 groups / 1221 rows
Batch C: 192 groups / 192 rows
Batch D: 4369 groups / 9480 rows
Batch E: 291 groups / 291 rows
Batch F: 415 groups / 590 rows
Batch G: 2132 groups / 2954 rows
Batch H: 19192 groups / 20144 rows
Total entries: 28171
Validation: 0 font errors, 0 tag errors, 0 control errors, 0 empty/broken entries, 0 conflicts, 0 duplicates
Expanded CSV rows: 35231
Pack CSV: 1,182 duplicate-Key rows protected; 0 Key leaks, 0 duplicate ReadIndex values.
Font payloads: 3 sets cover 7,269 code points, including 貓 U+8C93.
Font targets: gui_cmn = 1 ARC(s)
Font targets: ddo_font_jpn = 30 ARC(s)
Font targets: ddo_font_jpn_win_9p = 1 ARC(s)
Validation successful; no files written (--validate-only).
1 exit=0

python tools/sync_zh_translation.py --verify --pack-only
=== DDON Traditional Chinese Verification ===
[OK] zh-hant-pack.zip (2,902,326 bytes) | 35,231 A-H CSV rows
[OK] Pack CSV: 1,182 duplicate-Key rows protected; 0 Key leaks, 0 duplicate ReadIndex values.
[OK] Manifest: 32 direct font ARCs (1 main, 30 UI, 1 stage); 3,586 GMD ARCs; 3,591 unique ARCs total
[OK] gui_cmn: 8,781 strictly increasing GFD records, TEX 1,048,596 bytes
     lang_cn 55/55, server_locale_han 246/246, base_charset 7,269/7,269, simplified_alias_map 1,512/1,512
[OK] ddo_font_jpn: 8,837 strictly increasing GFD records, TEX 1,048,596 bytes
     lang_cn 55/55, server_locale_han 246/246, base_charset 7,269/7,269, simplified_alias_map 1,512/1,512
[OK] ddo_font_jpn_win_9p: 8,781 strictly increasing GFD records, TEX 1,048,596 bytes
     lang_cn 55/55, server_locale_han 246/246, base_charset 7,269/7,269, simplified_alias_map 1,512/1,512
2 exit=0

python tools/test_translation_regressions.py
........................
----------------------------------------------------------------------
Ran 24 tests in 8.334s

OK
3 exit=0

python tools/verify_job2_translation.py
Font: 7269 code points. Effective cache: 130119 rows / 129118 identities
Font gaps: 849 raw cache rows -> 609 after A-E (602 identities, 148 code points) -> 0 after A-G
A-G: 15087 unique identities; 0 duplicates; F/G overlap assigned to G: 12
F/G: 590 / 2954 rows; 0 empty, 0 controls, 0 font errors, 0 format errors
Exact source token sequence: F 590/590, G 2487/2954; 467 G rows with documented token/label repairs
Mixed residue: 0 unresolved rows; 264 named examples/family identities cleared; shop 13 references across 5 keys
4 exit=0

python tools/verify_server_localization.py
Mapped locations overlaid from dist: 48
Locations: 251 | safe: 214 | held: 6 | unmapped: 53
mapping_zh_hant.json: 214 keys, 0 mapping differences
zh-CN.json (zh-CH): 273 keys, 0 differences, 0 missing glyphs, 0 known mistranslations
5 exit=0
```
</details>
