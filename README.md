# DDON 繁体中文汉化工作台（Season 3.1 / Revival）

本仓库为《Dragon's Dogma Online》（DDON）繁体中文汉化工程留档与构建工作台，涵盖三套中文字库（含简体码位别名映射）、S3.1 补全与清洗批次（Batch A–G，共 5,646 组 / 7,629 行）、构建/同步/校验脚本、术语审核表，以及可直接安装使用的启动器 Mod 压缩包。

- 社区上游翻译仓库：[Sapphiratelaemara/DDON-translation](https://github.com/Sapphiratelaemara/DDON-translation)（对应 PR #235）
- 历史旧源（已于 2025-05-28 停更）：`Alex0920/DDON-Chinese`

---

## 玩家快速下载与安装

不想自己运行构建脚本的玩家，可以直接使用仓库 `dist/` 目录或 GitHub Releases 中的成品 Mod 包：

| 压缩包 | 适用场景 | 说明 |
| --- | --- | --- |
| `dist/DDON_Traditional_Chinese_Revival_launcher_mod.zip` | **DDON Revival 启动器（推荐）** | 整合三套繁中字库（含 1,486 个简体别名）+ Batch A–G 全量补充译文（覆盖 1,310 个唯一 ARC，7,269 基础码点 0 缺字） |
| `dist/DDON_Traditional_Chinese_fonts_mod.zip` | **其他服务器 / 纯字库需求** | 仅包含三套繁中字库（32px 主字库、24px 商店/UI 字库、9 页场景兼容字库），不含文本 CSV |

### Revival 启动器安装步骤

1. 下载 `DDON_Traditional_Chinese_Revival_launcher_mod.zip`，放到 `%LOCALAPPDATA%\DdonRevival\mods\` 目录中（或通过启动器导入）。
2. 打开 `ddo_launcher.exe`，进入 **模组（Mods）** 页面。
3. 勾选 **「繁中完整包」**（`Traditional Chinese Pack`），然后点击 **「应用并重建」**。

> **注意（互斥组机制）**：Revival 启动器会自动将修改相同 `.arc`（例如 `ui/gui_cmn.arc`）的 Mod 归入同一个互斥单选组，因此请勿同时启用多个修改 `gui_cmn.arc` 的繁体中文 Mod，也不要把纯字库包和文本补全包拆开同时安装。

---

## 仓库目录结构

```text
ddon-zh-hant-workbench/
├── dist/                                               # 成品启动器 Mod 压缩包
│   ├── DDON_Traditional_Chinese_Revival_launcher_mod.zip
│   └── DDON_Traditional_Chinese_fonts_mod.zip
├── docs/                                               # 说明文档与术语审核归档
│   ├── 汉化说明.md
│   ├── 术语对齐逐条审核表.xlsx
│   └── 新汉化自造词逐条审核表.xlsx
├── tools/                                              # 构建、同步、提取与校验工具链
│   ├── build_jpn24_font.py                             # 构建 32px / 24px / 9页 兼容 GFD（含 1,486 简体别名）
│   ├── build_supplement_mod.py                         # 校验 Batch A–G 并打包 zh-hant-pack.zip
│   ├── sync_zh_translation.py                          # 拉取上游 gmd.csv / gui_cmn.arc，同步并校验
│   ├── export_upstream_pr.py                           # 无损将 Batch A–G 回写至上游 DDON-translation/Traditional Chinese/gmd.csv
│   ├── extract_missing_texts.py                        # 提取 A/B/C/D 批缺失与错误条目
│   ├── extract_batch_e.py                              # 提取渠道服整包 GMD（Batch E）
│   ├── extract_batch_f_missing_chars.py                # 提取残余缺字条目（Batch F）
│   ├── extract_batch_g_mixed_cleanup.py                # 清洗中英混杂、罗马字与坏标签（Batch G）
│   ├── job2_translation.py                             # Job 2 翻译辅助逻辑
│   ├── verify_job2_translation.py                      # 对上游缓存与 A–G 叠加结果做 0 缺字验收
│   ├── scan_rom_fonts_and_texts.ps1                    # 只读扫描 ROM 字体与服务端边界审计
│   ├── char_mapping_rules.json                         # 字符映射与简繁替换规则
│   ├── mixed_cleanup_rules.json                        # 中英混杂/术语统一/格式修复规则
│   └── supplement_data/                                # Batch A–G 数据、字库码点表、预构建字库与报告
│       ├── batch_a_custom_new.json ~ batch_g_mixed_cleanup.json
│       ├── batch_g_audit.json
│       ├── gmd_supplement.csv
│       ├── font_charset.json                           # 7,269 个基础允许码点
│       ├── glossary.md
│       ├── rom_font_audit.json
│       ├── server_boundary_audit.json
│       ├── server_boundary_report.md                   # 服务端下发不可翻译文本边界分析
│       └── fonts/                                      # 三套预构建 GFD / TEX、别名映射与预览图
└── 更新汉化.cmd                                        # Windows 一键同步与校验入口
```

---

## 维护与开发工作流

### 1. 独立校验（无需游戏客户端文件）

在仓库根目录直接运行即可校验全部 A–G 批次（7,269 码点覆盖、标签闭合与占位符序列、无重复/冲突引用）：

```powershell
python tools\build_supplement_mod.py --validate-only --batches a,b,c,d,e,f,g
```

### 2. 在游戏目录同步上游与构建统一 Mod

将本仓库的 `tools\` 目录与 `更新汉化.cmd` 复制到你的 `<DDON游戏目录>` 下：

- **一键运行**：双击 `<DDON游戏目录>\更新汉化.cmd`（或命令行执行 `python tools\sync_zh_translation.py`），自动从 `Sapphiratelaemara/DDON-translation` 同步 `gmd.csv` 与 `gui_cmn.arc`、清理旧冲突包、重新构建并安装至 `%LOCALAPPDATA%\DdonRevival\mods\zh-hant-pack.zip`。
- **只读校验打包结果**：
  ```powershell
  python tools\sync_zh_translation.py --verify --pack-only
  python tools\sync_zh_translation.py --verify
  ```
- **重建三套 GFD 字库（需本地 `nativePC`）**：
  ```powershell
  python tools\build_jpn24_font.py
  ```
- **导出到上游 `DDON-translation` 仓库**：
  ```powershell
  python tools\export_upstream_pr.py --repo <DDON-translation路径>
  ```

---

## 字库与数据概览

- **三套字库**：
  1. `ui/gui_cmn.arc` 32px 主字库（10 页，8,755 条 GFD 记录）
  2. 30 个游戏内 `ui/*.arc` 使用的 24px `ddo_font_jpn` 字库（5 页，8,811 条 GFD 记录）
  3. `stage/st0151/st0151.arc` 使用的 9 页兼容 32px 字库（9 页，8,755 条 GFD 记录）
- **简体码位别名**：每套 GFD 均包含 1,486 条简体码位别名映射至已有繁体字形纹理坐标（见 `tools/supplement_data/fonts/simplified_alias_map.json`），用于支持 `/lang cn` 系统提示及玩家简体聊天显示，同时繁体补充文本仍严格校验 7,269 基础码点不缺字。
- **已知服务端边界**：部分 Revival 运行时文本由服务端直接下发，不在客户端 GMD 或 `Server Localization files` 中（例如 NPC 菜单中的 `Fashion Shop`、`Relic Weapons`、`Transmog`、`Transmog: Weapons`，加载提示 `"This server is made possible by the hardworking developers at White Dragon Temple."`，以及活动名称 `"S3.1 HYPE!"`）。详见 [服务端边界报告](tools/supplement_data/server_boundary_report.md)。

---

## 致谢

- 感谢 [Sapphiratelaemara/DDON-translation](https://github.com/Sapphiratelaemara/DDON-translation) 社区及原繁体中文贡献者长期维护基础翻译表与主字库。
- 更多技术细节与历史修复记录可查阅 [docs/汉化说明.md](docs/汉化说明.md) 与 [tools/supplement_data/glossary.md](tools/supplement_data/glossary.md)。
