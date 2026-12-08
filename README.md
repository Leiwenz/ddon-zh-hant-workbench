# DDON 繁体中文汉化工作台（Season 3.1 / Revival）

本仓库为《Dragon's Dogma Online》（DDON）繁体中文汉化工程留档与构建工作台，涵盖三套中文字库（含简体码位别名映射）、S3.1 补全与清洗批次（Batch A–H，共 25,146 组 / 28,190 行）、构建/同步/校验脚本、术语审核表，以及可直接安装使用的启动器 Mod 压缩包。

- 社区上游翻译仓库：[Sapphiratelaemara/DDON-translation](https://github.com/Sapphiratelaemara/DDON-translation)（对应 PR #235）
- 历史旧源（已于 2025-05-28 停更）：`Alex0920/DDON-Chinese`

---

## 玩家快速下载与安装

不想自己运行构建脚本的玩家，可以直接使用仓库 `dist/` 目录或 GitHub Releases 中的成品 Mod 包：

| 压缩包 | 适用场景 | 说明 |
| --- | --- | --- |
| `dist/DDON_Traditional_Chinese_Revival_launcher_mod.zip` | **DDON Revival 启动器（推荐）** | 整合三套繁中字库（含 1,486 个简体别名）+ Batch A–H 全量补充译文（覆盖 3,541 个唯一 ARC，7,269 基础码点 0 缺字，1,038 条重名 Key 防覆写保护） |
| `dist/DDON_Traditional_Chinese_fonts_mod.zip` | **其他服务器 / 纯字库需求** | 仅包含三套繁中字库（32px 主字库、24px 商店/UI 字库、9 页场景兼容字库），不含文本 CSV |

### Dogma Rising（R 服）/ LegacyDDON 独立客户端安装步骤

> 已实测 **Dogma Rising** 客户端完全兼容，Windows 10 / 11 开箱即用，**无需安装 Python**，只需两步：

1. **安装汉化文本**：打开 R 服启动器 **Settings → Translation → Custom link**，填入下方链接，点击 **INSTALL TRANSLATION** 等待应用完成。

   ```text
   https://raw.githubusercontent.com/Leiwenz/DDON-translation/refs/heads/zh-hant-s31-font-and-cleanup/Traditional%20Chinese/gmd.csv
   ```

2. **安装中文字库**：下载 [R服注入三套字库.cmd](https://github.com/Leiwenz/ddon-zh-hant-workbench/blob/main/R%E6%9C%8D%E6%B3%A8%E5%85%A5%E4%B8%89%E5%A5%97%E5%AD%97%E5%BA%93.cmd)（打开页面后点击右上角下载图标），双击运行：
   - 输入 **`1`** 并按回车（首次联网会自动下载字库并备份原版）；
   - 把你的 R 服游戏根目录文件夹（例如 `E:\Dogma Rising`）**直接拖进窗口**（**注意：拖入整个游戏文件夹，不要选到里面的 `DDO.exe` 或启动器 `.exe` 文件**），按回车即可完成。

> **小贴士**
> - 若更新客户端后汉字变回方块，重新双击执行一次 **`1`** 即可；
> - 随时可双击选 **`4`** 一键还原回原版字库；
> - 如果是其他未测试过的私服，可先选 **`2`** 做只读兼容性检查，不兼容会自动拦截，绝不会改坏游戏文件。

<details>
<summary>进阶说明：离线使用、命令行参数与跨服兼容性检查机制（普通玩家无需展开）</summary>

- **离线分发**：如需在无 GitHub 网络的电脑上运行，将 `R服注入三套字库.cmd`、`tools/apply_fonts_for_rising.ps1` 与 `dist/DDON_Traditional_Chinese_fonts_mod.zip`（可与 `.cmd` 放同目录）按原结构打包即可全程离线执行。
- **跨服兼容性拦截与诊断报告**：在暂存或改写任何游戏归档前，工具会全量检查清单内 32 个 `.arc` 是否齐全、ARC/ARCC v7 容器格式、目标字体成员、GFD/TEX 头文件参数及 13 张原版伴随字库贴图的 SHA256 指纹。任一不兼容都会零写入拦截（退出码 `2`），并在启动器同目录（不可写时回退系统临时目录）生成 `rising_font_compat_report.txt`；选 `[2]` 时也会产出此报告供反馈排查。
- **备份与目录保护**：首次写入前的完整原版归档保存在游戏目录的 `_zh_font_backup/rom`，后续注入沿用首次备份，还原前会核对备份 SHA256。检测到 Revival 的目录默认禁止写入。
- **PowerShell 命令行**：`powershell -NoProfile -ExecutionPolicy Bypass -File tools\apply_fonts_for_rising.ps1 -GameDir "D:\Dogma Rising" -DryRun`（去掉 `-DryRun` 即可注入；支持 `-Interactive` / `-Verify` / `-Restore` / `-ZipPath` / `-Download` / `-AllowMissingArchives` / `-ForceIncompatible` / `-AllowRevivalDir` / `-ReportPath`）。
- **Python 命令行（跨平台备选）**：`python tools/apply_fonts_for_rising.py --game-dir "D:\Dogma Rising" --dry-run`（支持 `--verify` / `--restore` / `--zip` / `--download` / `--allow-missing-archives` / `--force-incompatible` / `--allow-revival-dir` / `--report`）。

</details>

### Revival 启动器安装步骤

1. 下载 `DDON_Traditional_Chinese_Revival_launcher_mod.zip`，放到 `%LOCALAPPDATA%\DdonRevival\mods\` 目录中（或通过启动器导入）。
2. 打开 `ddo_launcher.exe`，进入 **模组（Mods）** 页面。
3. 勾选 **「繁中完整包」**（`Traditional Chinese Pack`），然后点击 **「应用并重建」**。

> **注意（互斥组机制）**：Revival 启动器会自动将修改相同 `.arc`（例如 `ui/gui_cmn.arc`）的 Mod 归入同一个互斥单选组，因此请勿同时启用多个修改 `gui_cmn.arc` 的繁体中文 Mod，也不要把纯字库包和文本补全包拆开同时安装。

### Mod 界面变化说明与 PS4 / Xbox 手柄按键图标加装教程

#### 1. 为什么加入繁中包后启动器 Mod 页面排版变了？
这属于启动器的正常机制，**不是破坏性修改，且 100% 可逆**：
- Revival 启动器在 `%LOCALAPPDATA%\DdonRevival\base\` 中保存了完整原版文件备份，每次「应用并重建」都会基于原版重新生成。随时把繁中 Mod 移出 `mods\` 目录或取消勾选并重建，界面与游戏文件就会恢复原状。
- 启动器自带的 `PS4/Xbox 按键图标` Mod 修改了 `ui/gui_cmn.arc`，`英文菜单` Mod 修改了 `ui/uGUIDogmaOrb.arc`、`ui/uGUIJobOrbTree.arc`、`ui/uGUIRetrySelect.arc`；而繁中完整包也修改了这些 `.arc` 里的字库或文本。虽然双方改动的是 `.arc` 内部完全不同的文件，但启动器目前按外层 `.arc` 文件名做冲突归组，因此会把原先分开的卡片合并成一个大互斥单选组，导致启用繁中包时无法同时单独勾选官方内置的 PS4/Xbox 图标包。

#### 2. 将 PS4 / Xbox 手柄按键图标合并进繁中包

如果你需要使用手柄按键图标，可以从你本机 Revival 启动器自带的 `ps4-button-layout.zip` 或 `xbox-button-layout.zip`（作者 Genolka）中提取 4 个贴图配置文件，直接合并进繁中完整包中。

**方式 A：在 PowerShell 中一键合并（推荐）**

先将 `DDON_Traditional_Chinese_Revival_launcher_mod.zip`（或 `zh-hant-pack.zip`）放到 `%LOCALAPPDATA%\DdonRevival\mods\`，关闭 `ddo_launcher.exe` 后，在 PowerShell 中运行以下命令（将第一行 `$layout` 设为 `"ps4"` 或 `"xbox"`）：

```powershell
$layout = "ps4"  # 按需改为 "ps4" 或 "xbox"
@"
import json, os, pathlib, zipfile

layout = "$layout".strip().lower()
assert layout in {"ps4", "xbox"}, f"不支持的布局: {layout}"
mods_dir = pathlib.Path(os.environ["LOCALAPPDATA"]) / "DdonRevival" / "mods"
btn_zip = mods_dir / f"{layout}-button-layout.zip"
assert btn_zip.is_file(), f"未找到 {btn_zip}，请先运行过一次 Revival 启动器"

target_zip = next(
    (mods_dir / n for n in ("zh-hant-pack.zip", "DDON_Traditional_Chinese_Revival_launcher_mod.zip") if (mods_dir / n).is_file()),
    None,
)
assert target_zip is not None, f"在 {mods_dir} 中未找到繁中完整包 ZIP"

btn_files = [
    "button_hud_win_00_ID_HQ.dds",
    "button_hud_win_00_ID_HQ.txt",
    "button_win_00_ID_HQ.dds",
    "button_win_00_ID_HQ.txt",
]
with zipfile.ZipFile(btn_zip, "r") as zbtn:
    payloads = {name: zbtn.read(name) for name in btn_files}

tmp_zip = target_zip.with_suffix(".zip.tmp")
with zipfile.ZipFile(target_zip, "r") as zin:
    manifest = json.loads(zin.read("manifest.json").decode("utf-8-sig"))
    arcs = manifest.setdefault("arcs", [])
    hud_action = {
        "action": "convert",
        "src": "button_hud_win_00_ID_HQ.dds",
        "txt": "button_hud_win_00_ID_HQ.txt",
        "dst": "ui\\00_font\\button_hud_win_00_ID_HQ",
    }
    win_action = {
        "action": "convert",
        "src": "button_win_00_ID_HQ.dds",
        "txt": "button_win_00_ID_HQ.txt",
        "dst": "ui\\00_font\\button_win_00_ID_HQ",
    }

    gui_cmn = next((a for a in arcs if (a.get("arc") or "").replace("\\", "/").lower() == "ui/gui_cmn.arc"), None)
    assert gui_cmn is not None, "manifest.json 中缺少 ui/gui_cmn.arc"
    gui_cmn_actions = [x for x in gui_cmn.get("actions", []) if x.get("dst") != hud_action["dst"]]
    gui_cmn_actions.append(hud_action)
    gui_cmn["actions"] = gui_cmn_actions

    arcs = [a for a in arcs if (a.get("arc") or "").replace("\\", "/").lower() != "ui/gui_cmn_win.arc"]
    arcs.append({"arc": "ui/gui_cmn_win.arc", "actions": [win_action]})
    manifest["arcs"] = arcs

    skip = set(btn_files) | {"manifest.json"}
    with zipfile.ZipFile(tmp_zip, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            if info.filename not in skip:
                zout.writestr(info, zin.read(info.filename))
        for name, data in payloads.items():
            zout.writestr(name, data)
        zout.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

tmp_zip.replace(target_zip)
print(f"已将 {layout.upper()} 按键贴图合并写入: {target_zip}")
"@ | python -
```

完成后重新打开 `ddo_launcher.exe`，勾选 **「繁中完整包」** 并点击 **「应用并重建」** 即可同时生效繁中汉化与对应手柄按键图标。

**方式 B：手动编辑步骤**

1. 从 `%LOCALAPPDATA%\DdonRevival\mods\ps4-button-layout.zip`（或 `xbox-button-layout.zip`）中解压出以下 4 个文件，放入繁中包 ZIP 根目录：
   - `button_hud_win_00_ID_HQ.dds`
   - `button_hud_win_00_ID_HQ.txt`
   - `button_win_00_ID_HQ.dds`
   - `button_win_00_ID_HQ.txt`
2. 打开繁中包 ZIP 内的 `manifest.json`，在 `arcs` 数组中做两处补充：
   - 在已有的 `"arc": "ui/gui_cmn.arc"` 的 `actions` 列表末尾追加一条：
     ```json
     {
       "action": "convert",
       "src": "button_hud_win_00_ID_HQ.dds",
       "txt": "button_hud_win_00_ID_HQ.txt",
       "dst": "ui\\00_font\\button_hud_win_00_ID_HQ"
     }
     ```
   - 在 `arcs` 数组末尾新增一项 `"arc": "ui/gui_cmn_win.arc"`：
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
3. 保存压缩回 `%LOCALAPPDATA%\DdonRevival\mods\`，在启动器点击 **「应用并重建」**。

> **提示**：日后重新运行 `更新汉化.cmd` 或 `sync_zh_translation.py` 会重新生成 `zh-hant-pack.zip`，如有需要请在同步完成后重新执行一次上述合并步骤。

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
- **打包 Nexus Mods 发布件**（输出 4 个纯 ASCII ZIP 及 `SHA256SUMS.txt` 至 `dist/nexus/`，发布页表单与 BBCode 模板见 [docs/nexus_release_page.md](docs/nexus_release_page.md)）：
  ```powershell
  python tools\build_nexus_release.py --version 1.0.0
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
