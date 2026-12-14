# 服务端本地化与繁中 CSV 溯源审计

2026-12-14，工作台基线 `15145d4`，只读上游 `DDON-translation@36cbcfaa`。参考客户端、服务端、上游仓库均未写入。没有启动服务端进程，没有修改游戏 ARC、发布页或远端分支。

**结论**　旧中文包可以从历史繁中 CSV 复现。上游 Builder 只从 CSV 向 JSON 取值，未发现它把 JSON 写回客户端的路径。简体语言提示、历史 CSV 误译、英文同名误配、手工改键是不同来源。工作台的 273 键定稿已复核。**已将 1,688 处客户端修订全部合入 Batch A–H 并重建两个 ZIP，尚未发布。**

- [客户端逐行对照表](server_localization_candidates.csv) 的 Current 和 Batch 记录合入前状态，空 Batch 表示本轮新增至 D。Proposed 为实际打包定稿，OriginalProposed 仅在复核调整过的行保留原建议。按 CSV 逻辑记录读取，文案内部有换行。表中含字形和成套文案统一项，不能把总数解释为严重错译数。
- [全部映射位置](server_localization_mapping.csv) 保留旧键、现键、匹配模式、候选顺序、日文定位、历史和当前原始 CSV 值、候选、旧 JSON、定稿与两次校验的选取结果。CSV 是去后缀前的值。下方另列完整 273 键。
- [定稿](server_localization/zh-CN.json) 是唯一待导出的语言文件。不要把映射、清单或报告放入服务端的 localization 目录。

## 1. 本地服务端版本边界

用 ILSpy 只读反编译两套 `Arrowgene.Ddon.Shared.dll` 和 `Arrowgene.Ddon.GameServer.dll`，并核对对应 PDB 与 `Files/Assets/scripts/chat_commands/locale.csx`。表中指纹为 SHA-256 前 16 位。

| 相对目录 | Shared | GameServer | 识别结果 |
|---|---|---|---|
| `nativePC/Server` | `b1f0aecf652d361a` | `f9ffd92eead4af70` | `StartServer.cmd` 指向此处。AssetRepository 不含 LocalizationAssets，ChatCommandHandler 构造函数注册固定命令，未注册 lang 或 locale。仅有脚本和语言文件无法证明此 DLL 会加载它们。 |
| `nativePC/win-x64-1.0.0.0 2026.08.08/Server` | `32bd427ef66722f7` | `47d2d43d572ae08f` | PDB 含 Localization.cs、LocalizationAsset.cs 和 LocalizationAssetDeserializer.cs。可读出加载器、Translated 枚举与脚本式命令模块。 |

两套脚本指纹均为 `963ee28bb0746550`，中文 JSON 均为 `bb8560e36a10a2b3`，与上游旧中文对象一致。以下命令与加载行为特指第二套实现。

### 语言命令

- `ChatCommandModule` 按脚本的 CommandName 注册。命令名转小写，参数保持原样。脚本只声明 `locale`。`/locale` 显示当前语言和可选列表。`/locale <代码>` 精确匹配 `LocalizationAssets.NotFound` 的键，成功则写入 Account.Locale、调用 UpdateAccount，并使用新语言提示。无效代码按当前语言提示。
- 两处本地资源都提供 `/locale en-US`、`/locale es-ES`、`/locale ja-JP`、`/locale pt-BR`、`/locale uk-UA`、`/locale vi-VN`、`/locale zh-CH`。上游另外有 fr-FR、ko-KR，需装入才会出现在列表中。文件名 zh-CN.json 的内部代码是 **zh-CH**。未装入 zh-CN、zh-TW 或 cn。加载器允许单独提供新的 locale，文件改名本身不会注册语言。
- 上游 README 的字体说明提到 `/lang cn`，两套本地命令注册与脚本均无此入口，也没有 cn 到某个 locale 的别名表。不能据此推断线上私服的命令、别名、语言列表或加载版本。未连接线上服，未修改账号。

### 加载规则与实际回读

1. `AssetRepository` 初始化 LocalizationAsset 并调用 `LoadLocalizationsFromDirectory`，目录监听过滤器是 `*.json`，初次加载直接调用 `EnumerateFiles()`。严格解析 JSON，区分大小写。缺 `locale` 或 `NotFound` 返回 false。缺 `translations`、非字符串值、非法 JSON 可能在取属性或反序列化时抛错。不要混放 mapping.json。监视器的删除处理为空，同 locale 的文件逐键覆盖，旧键可能继续留在内存中。
2. `CheckKeys` 遍历 `Arrowgene.Ddon.Shared.Model.Localization.Translated` 的 224 个名字，缺键记录错误，扩展键不会被删除。按枚举名或字符串查找，缺译先回退 en-US，再生成 `[MISSING:key:locale]` 形式的标记。空串不走缺键回退。带参数时调用 string.Format，格式异常直接生成缺译标记。四条语言提示各保留一个 `{0}`。
3. DLL 的 Util.IsFileLocked 先请求读写独占句柄。实际读回测试使用工作区临时副本和独立内存对象。初始 7 个 locale，zh-CH 为 222 键，Stamina 显示「體力」，FireForce 回退为 Fire Force。加载工作台文件后仍为 7 个 locale，zh-CH 为 273 键。全部 224 个枚举名存在，以字符串调用 273 次，返回值与定稿逐键一致，包含「目前語言：zh-CH」「耐力」「炎之力」。直接请求未加载的 zh-TW 的 Stamina 得到英文，不能据此判断它可由命令选中。

| 数据 | 键数 | 与枚举的差异 |
|---|---:|---|
| 兼容 DLL、两处本地 en-US / ja-JP、上游 en-US | 224 | 集合相同 |
| 旧 zh-CN | 222 | 缺 FireForce、IceForce |
| 上游 ja-JP、工作台 zh-CN | 273 | 224 个基础键加 49 个扩展键，分别为 BaseExpansion 4、PawnExpedition 4、PioneeringExpedition 18、ExpeditionSupport 8、Clan 15 |

工作台相对 `15145d4` 保留全部键及 NotFound，把内部代码从 zh-CN 调回 zh-CH，避免原有账号失配。调整 42 个值，包括 4 条提示、Gilded「鍍金」改为 condition_name #10 的「黃金化」、据点与远征提示。原有技能专名按客户端保留，例如「攻氷」「避霊」。上游日文中两组 Explorers / Seekers 的地图与装具文字相同，暂依键名维持探險者与追蹤者之分。正确拼写沿用枚举，包括 ActiveSupression。校验使用 7,269 个基础码点，缺字 0，未依赖别名字形。人工核对与已知误译检测未见残留，字库检查本身不能证明翻译语义。

## 2. 从 CSV 到 JSON 的证据

上游 `Tools/DDON_Translation_JSON_Builder.py` 的 Generate Mapping 读取 en-US.translations 与英文主 CSV 的 MsgEn。先按完整英文匹配，否则按去等级、括号内容、箭头、尾数及标点等规则归一化，取首个匹配的英文分组，保留该组全部位置。未匹配则不写映射。现存 mapping 是历史产物，不能假设与当前英文键同步。

Build JSON 的 Japanese 模式取映射首个非空 MsgJp。CSV Translation 模式默认取 MsgEn，按 **GmdPath、ArcName、字符串 ReadIndex** 建表，同一位置后行覆盖前行。按 Locations 的顺序选首个存在的位置，即使内容为空也停止。Exact 原样复制，Normalized 仅剥离 LV / 等级、尾数和加号。只覆盖源 JSON 已有的键，找不到时保留源值并写 missing 报告。输出 locale 来自界面输入，默认 ja-JP。繁中 CSV 重复出现 MsgJp 表头，审计用第 3 列读原日文，不能让末尾空列遮蔽原文。

- 当前 mapping 共 220 键，131 Exact、89 Normalized，251 个唯一位置全部存在，13 个键有多个位置。按 GMD 分别为 item_name 110、ability_name 94、parameter 23、ArisenCard_win 8、condition_name 5、ArisenCard 4、skill_name 3、achievement_name 2、emote_text_pawn 1、normal_skill_name_01 1。合入前只有 10 个位置已有补丁覆盖。
- 上游 `7238f44c` 和 `397c8bf5` 的繁中 CSV 字节相同。用最初的 mapping 与 CSV 可逐字复现当时 218 个映射且中文存在的值。另 4 条简体提示没有映射，当时缺火、冰两个键。不能将这些提示归因于繁中 CSV。
- 英文与中文改用 FirstStrike 及 10 个 StrikeDamageUP，现存 mapping 仍用 FirstImpact 与 10 个 ImpactDamageUP。与现有旧中文 JSON 直接同名的 207 个映射键可复现 206 个，校正这 11 个键名后可复现 217/218。唯一例外是 Stamina。
- 早期 Stamina 依次映射 item_work #1、parameter #159、ability_category #8。首项「體力恢復」被取走。上游 `397c8bf5` 删除前后两项，同时将 JSON 值从「體力恢復」改为「體力」。这个结果无法由剩下的 #159「耐力」生成。HealthPoints 则来自 parameter #158「體力」。
- `6ff95361` 时大量职业名已经修过，旧 JSON 仍保留历史字段。以下是数据复现结果，无法由字符串反推具体使用了哪款翻译引擎。

| 键及位置 | 历史 CSV 取值 | 现状与处理 |
|---|---|---|
| LightningForce，item_name #2398 | 桑徳福斯5 | 归一化后为桑徳福斯，补丁已改为雷之力5 |
| FighterFireDamageUP，#3640 | 戰鬥機的火炎屬性傷害UP | 当前 CSV 已是戰士 |
| ShieldSageNonattributeDamageUP，#3666 | 盾式減速器的無屬性傷害UP | 当前已是盾之賢者 |
| HighScepterPierceDamageUP，#3728 | 高音七分音符的射撃屬性傷害UP | 当前已是魔法劍士，另有高音七重奏、高音塞普特、高七度等历史变体 |
| BeastSlayer、SpiritSlayer，skill_name #1/#3 | 「獸族剋星」??、「靈體剋星」?? | 当前为「獸族殺手」「幽靈殺手」，服务端应取 parameter #31/#38 |
| FiendSlayer、DragonkinSlayer，achievement_name #239/#242 | 悪魔殺手、龍殺手 | 当前为滅魔、殺龍，服务端应取 parameter #44/#43。Fiend 的备用位置还含 item_name #7036–7040 装备名 |
| SorcererNonattributeDamageUP，item_name #3684 | 射手的無屬性傷害UP | 上游原 CSV 仍错，补丁已改为巫師的無屬性傷害UP |

### 如何避免重新抽回错译

`python tools/verify_server_localization.py` 默认只读相邻上游，并在内存中叠加 dist 内的补丁。用 `--upstream` 指定上游，用 `--csv` 指定已合并的全量 CSV 时不再叠加。逐项核对本页第 4 节的 273 键、基础字库、已知误译及 [校正映射](mapping_zh_hant.json)。加 `--write-mapping` 后在工作台生成 `tools/supplement_data/mapping_zh_hant.json`。每次更换 CSV 都要重新生成。仅用于 Builder 的 **CSV Translation** 模式，源必须是工作台 273 键定稿，列为 MsgEn，输出 locale 设为 zh-CH，输出另存后与定稿比较。仅部署定稿时无需经过 Builder。

工具纠正 11 个旧键，将全部 17 个 Slayer 绑定到 parameter，其他键保留原有第一顺位。只输出可逐字复现定稿的位置，其他键留给源 JSON。缺位置、同一位置的译文冲突或键集漂移会报错。不能把过滤后的映射用于其他语言或再次用于变动后的 CSV。直接用原映射无法保证安全，强行改写合法的成就名和技能名也会损害客户端。

在工作区临时目录调用上游原始 build_json 和 normalize_text_variant 函数，替代 GUI 输入，未启动图形界面。以定稿为源，逐键比对实际输出。本次将 dist 内 33,843 行叠加到上游 132,037 行，命中 30,336 个原有位置，另追加 3,507 个位置。临时全量 CSV 共 135,544 行，包含本轮 1,686 个原有位置和仅补丁提供的 2 个硬核成就。实际 Builder 取 214 键，保留 6 个字形差异键及 53 个未映射键，273 键、locale 和 NotFound 与工作台定稿一致，无需再改 zh-CN.json。

| CSV 与映射 | 覆盖键 | 保留源值 | 与定稿不同 |
|---|---:|---:|---:|
| 上游原 CSV，原映射 | 209 | 64 | 38 |
| 先前模拟候选 CSV，原映射 | 209 | 64 | 10 |
| 上游原 CSV，校正并过滤 | 176 | 97 | 0 |
| 合入后全量 CSV，校正并过滤 | 214 | 59 | 0 |

原映射即使配合候选 CSV，仍有四个 Slayer 同名冲突与六个「撃 / 擊」字形差异。后者为 PhysicalAttack、MagickAttack、KnockdownPower、StunPower、PhysicalAtkDown、MagickAtkDown。过滤后 missing 表示沿用定稿，最终 JSON 不缺键。

## 3. 客户端合入与验证

繁中 CSV 有 132,037 条数据记录，按 Builder 位置去重为 131,036。与合入后 A–H 的 33,843 个位置合并得到 134,543 个位置。扫描日文和繁中时兼顾断行、全半角缩写与数字后缀，按含义排除同名装备、怪物、成就及普通对白。重点文件包括 item_name 21,602、item_info 21,573、ability_name 500、ability_info 3,000、efcSealedItemInfo 220、parameter 228。修订覆盖 89 个不同 GMD 路径、105 个 ARC 内 GMD 实例、79 个 ARC，未发现目标位置存在重复的上游三元组。数字、格式标签和字库可检查，仍需单独验收屏幕行宽与实际效果。

| 主分类（每位置只计一次） | 行数 | 对照与依据 |
|---|---:|---|
| 五属性 | 25 | 五组各 20 个等级。雷 19 行含桑徳福斯、桑徳部隊、桑徳軍及《桑徳軍》，光 #2419 雷特福斯，闇 5 行黒暗力量。保留数值，统一炎、冰、雷、光、闇之力。其余 75 行已正确。 |
| 职业伤害名称 / 说明 | 49 / 185 | 11 职业 × 9 属性共 99 个名称，另核对 item_info 99 行、efcSealedItemInfo 86 行。#3663 盾牌改盾之賢者，#3684 射手改巫師。说明区分物理、魔法与附魔变化条件，保留无属性魔法的含义。 |
| 特效加值 / 说明 / 能力 | 476 / 31 / 12 | 17 类各 28 行的「對骸骨系統的傷害+N」等已统一为「對敵特效【骸骨】+N」。另有【獸】、【戦甲】及能力说明中的獸系、鍊金系。parameter 原有 17 类均正确。蛇属于额外的客户端类别，28 个名称及相应说明保留。 |
| 靈槍手字形 / 煉金術士称谓 | 317 / 98 | job_name #10 已改为靈槍手。合入前全库含霊槍手 359 处，靈槍手 4 处。霊 U+970A、靈 U+9748 均在基础字库。仅改职业用字，不能全库替换霊。部分位置另归职业错植或说明。 |
| 职业错植 / 成就错植 | 13 / 27 | 11 条 Sセージ 和 2 条ソーサラー的饰品被写成霊槍手。achievement_info #1017–1036 将盾之賢者 61–80 级错作牧師 81–100 级，achievement_name #1418–1424 将巫師 81–87 级错作盾之賢者 101–107 级。 |
| 职业饰品 / 解锁 / 其他职业 | 22 / 10 / 12 | 鉴定交换后的职业能力，避免误写成珠宝职业。第 1～2 季误拼第 12 季。#20469 的 E·煉金術士紋章石应为元素弓手紋章石，#20471 的徽章石S槍騎兵应为靈槍手紋章石。含 n4513 #19 高音譜號、教程盾之獸及盾牌遊戲。 |
| 耐力 / 体力 | 131 / 12 | 431 个含スタミナ的位置中区分 ST、HP 和普通语义。#2266–2275 中有體力、堅持、魔力，已改为对应耐力值。技能同时提及两者时分别保留。「體力和體力」改为「體力與耐力」。含原「耐力量」的措辞统一。 |
| 能力错译 / 字形与空格 | 101 / 137 | 865 个等级道具名可关联 ability_name，其中 238 行有差异。例为敏捷→敏動、獲得→受得、挑戰→挑煉、延期→延臨。优先沿用实际能力标签，单列异体字与空格差异。 |
| 攻击错字 / 能力说明 | 16 / 3 | efcSealedItemInfo 有 103 行含攻機，部分已归职业伤害说明。#79 应增加攻击力幅度，#133 耗盡攻機应为疲勞攻擊力。 |
| High Orb | 11 | ハイオーブ的高音交換、高音部、高級魔法杖等按术语表改为 High Orb (HO)，区别于ハイセプター。 |
| **合计** | **1,688** | **1,539 组不同的 GMD、日文、现译与建议译文组合** |

### 批次落盘

| 批次 | 原地修改（组 / 行） | 新增（组 / 行） | 合入后（组 / 行） |
|---|---:|---:|---:|
| A | 31 / 31 | 0 / 0 | 359 / 359 |
| D | 44 / 44 | 1,415 / 1,559 | 3,943 / 8,092 |
| G | 14 / 19 | 0 / 0 | 2,132 / 2,954 |
| H | 35 / 35 | 0 / 0 | 19,192 / 20,144 |

按 ARC 相对路径、GMD 路径和 ReadIndex 定位。原有 124 组的 129 个引用全部在清单内，只改 zh_text。D-2580～D-3994 按 GMD、日文、旧译和定稿分组，保留各自 Index、Key 与 ReadIndex。B、C、E、F 未改动。映射表与修订清单交集 38 个位置，补丁覆盖的映射位置从 10 增至 48。

- 1,630 处照录建议，另 35 组 / 58 处在同一范围内按日文修订断行、控件标签及文意，原建议可从 OriginalProposed 回查。例为 job_info #10 的 4 份靈槍手介绍，去掉日文没有的四元素、模式和每秒 2% 恢复数据。教程 306 日文参考列按清单省略一处行尾空格，实际打包使用 MsgEn。
- 教程 159 #0（H-18685）按日文补回主武器组合中的 `<KC ATTACK1>`。教程 169 #1（G-1975）在日文和原译中都只有 `<KC AVOID>` 和孤立的 `</KEYM>`。仅删除该结束标记，保留按键。修复记录写入 batch_g_audit.json，构建和 Job 2 共同核实位置与原始序列。其余各行严格对照日文标签顺序，另检查 COL 嵌套与 PADM、KEYM 分支。
- 成品全部 1,688 处可见字符落在 7,269 基础码点内，缺字 0，格式错误 0。按项目 line_width 去除引擎标签后最大行宽为 40。全量 CSV 五属性各 20 等级、职业伤害名 11 × 9 均已核对。补丁自身覆盖五属性 98 行，其余 2 行来自原 CSV。未实测游戏内控件宽度或动态标签渲染。

### 回退与产物核验

从 Git 读取 `dca32ad^`、`dca32ad` 和 `6f05eca` 的 gmd_supplement.csv，按 GmdPath、ArcName、ReadIndex 比较 MsgEn，计入新增和删除。正向与反向差异各 758，父提交与回退后差异 0。758 个位置与本次 1,688 处变更、251 个上游映射位置的交集分别为 **0、0**。此前已存在的 95 个位置保持回退后译文。对 Git 文本快照比较时统一内嵌 CRLF 与 LF，避免将 98 条原有换行差异计作本轮修改。对旧包和新包直接比较则无需换行归一化。回归测试需要上述历史提交及 `15145d4`。

- Batch A–H 合计 **27,745 组 / 33,843 行**，重名 Key 保护 **1,174 行**，其中本轮新增 14 行。原始补丁 CSV 保留 Key，ZIP 内按保护清单置空，强制按 ReadIndex 匹配。
- 旧包 SHA-256 为 `6747CAFC388A4431E748E4DB9E917F7AA89E672CF800910CE9DB2DE1D3CE84FA`。新包 `dist/DDON_Traditional_Chinese_Revival_launcher_mod.zip` 与 `zh-hant-pack.zip` 字节相同，均为 2,800,978 字节，SHA-256 为 `77604AF122BBBFA68DDDCB83025657D0351D8AAA6A6F374C8158F42124D9C12C`。8 个成员仅 gmd_supplement.csv 改变，新增 1,559 行，原地更新 129 行，无删除。服务端文件未混入 ZIP。

### 启动器 ARC 实测

使用本机 Revival 1.0.13.0 内置 GmdCsvSource.Load 和 GmdActions.Pack（English，读取 MsgEn）。从 base 和现用 ROM 分别复制清单所涉 79 个 ARC，各自准备独立的旧包和新包副本。筛取这批 ARC 的全部补丁行，旧包 69 个 ARC / 5,965 行，新包 79 个 ARC / 7,524 行。用 ArcArchive.ReadFileStream 逐成员解压，按 GMD 的 ReadIndex 回读文本、Key 和索引。以下文本差异均比较同源的旧包和新包输出。

| 来源 | ARC | GMD / 文本 | 新包全覆盖 | 本轮命中且变化 | 目标外未变 / 误改 | 非 GMD 未变 / 改动 |
|---|---:|---:|---:|---:|---:|---:|
| 启动器 base | 79 | 439 / 68,582 | 7,524 / 7,524 | 1,688 / 1,688 | 66,894 / 0 | 1,469 / 0 |
| 现用 ROM | 79 | 439 / 68,582 | 7,524 / 7,524 | 1,688 / 1,688 | 66,894 / 0 | 1,469 / 0 |

两组新旧输出的成员集合、Key、索引表都相同。以未打包副本为参照，base 有 6 份 GMD 在新旧两次打包时均重写了内部索引链接，ReadIndex 到 Key 对应不变。新包相对输入各改变 7,497 / 2,011 行，7,524 条覆盖范围外均无变化。非 GMD 按解压字节逐个比对 SHA-256，原始 158 份 ARC 哈希全部不变。只验证 GMD 打包，不涉及安装、联网或实机显示。已清理本轮临时副本及提取文件，保留工作台原有 gmd.csv 和 gui_cmn.arc 缓存。

## 4. 逐键核对

下表按上游日文顺序列出。基础键与 DLL 的 Translated 枚举逐一比对。扩展键在该 DLL 可经字符串查询，是否由线上版本实际调用尚未确认。

| 分类 | 键 | 上游日文列 | 旧中文 | 工作台定稿 |
|---|---|---|---|---|
| 基础 | `AvailableLocales` | 利用可能なロケール： {0} | 可用语言环境: {0} | 可用語言：{0} |
| 基础 | `CurrentLocale` | 現在のロケール： {0} | 当前语言环境: {0} | 目前語言：{0} |
| 基础 | `LocaleUpdated` | ロケールが更新されました： {0} | 语言环境已更新为: {0} | 已切換至：{0} |
| 基础 | `InvalidLocale` | 無効なロケールです。以下のいずれかを指定してください： {0} | 无效的语言环境，它必须是以下之一: {0} | 語言代碼無效，請選用下列代碼之一：{0} |
| 基础 | `PhysicalAttack` | 物理攻撃力 | 物理攻撃力 | 物理攻擊力 |
| 基础 | `MagickAttack` | 魔法攻撃力 | 魔法攻撃力 | 魔法攻擊力 |
| 基础 | `PhysicalDefense` | 物理防御力 | 物理防禦力 | 物理防禦力 |
| 基础 | `MagickDefense` | 魔法防御力 | 魔法防禦力 | 魔法防禦力 |
| 基础 | `HealthPoints` | 体力 | 體力 | 體力 |
| 基础 | `Stamina` | スタミナ | 體力 | 耐力 |
| 基础 | `RecoveryLimit` | 生命治癒力 | 生命治癒力 | 生命治癒力 |
| 基础 | `Endurance` | 耐久力 | 耐久力 | 耐久力 |
| 基础 | `KnockdownPower` | 吹き飛ばし力 | 撃飛強度 | 擊飛強度 |
| 基础 | `StunPower` | 気絶攻力 | 眩暈攻撃力 | 眩暈攻擊力 |
| 基础 | `FireForce` | ファイアフォース | 缺键 | 炎之力 |
| 基础 | `IceForce` | アイスフォース | 缺键 | 冰之力 |
| 基础 | `LightningForce` | サンダーフォース | 桑徳福斯 | 雷之力 |
| 基础 | `LightForce` | ライトフォース | 光之力 | 光之力 |
| 基础 | `DarkForce` | ダークフォース | 黒暗力量 | 闇之力 |
| 基础 | `Gilded` | 黄金化 | 鍍金 | 黃金化 |
| 基础 | `Sleep` | 睡眠 | 睡眠 | 睡眠 |
| 基础 | `Petrification` | 石化 | 石化 | 石化 |
| 基础 | `Slow` | 遅延 | 緩慢 | 緩慢 |
| 基础 | `Frail` | 軟化 | 軟化 | 軟化 |
| 基础 | `PhysicalAtkDown` | 物理攻撃低下 | 物理攻撃力下降 | 物理攻擊力下降 |
| 基础 | `MagickAtkDown` | 魔法攻撃低下 | 魔法攻撃力下降 | 魔法攻擊力下降 |
| 基础 | `PhysicalDefDown` | 物理防御低下 | 物理防禦力下降 | 物理防禦力下降 |
| 基础 | `MagickDefDown` | 魔法防御低下 | 魔法防禦力下降 | 魔法防禦力下降 |
| 基础 | `DemihumanSlayer` | 亜人系にダメージUP | 對敵特效【亞人】 | 對敵特效【亞人】 |
| 基础 | `SkeletonSlayer` | 骸骨系にダメージUP | 對敵特效【骸骨】 | 對敵特效【骸骨】 |
| 基础 | `OgrekinSlayer` | 鬼人系にダメージUP | 對敵特效【鬼人】 | 對敵特效【鬼人】 |
| 基础 | `GiantSlayer` | 巨人系にダメージUP | 對敵特效【巨人】 | 對敵特效【巨人】 |
| 基础 | `CursedSlayer` | 呪詛系にダメージUP | 對敵特效【詛咒】 | 對敵特效【詛咒】 |
| 基础 | `BeastSlayer` | 獣系にダメージUP | 「獸族剋星」?? | 對敵特效【野獸】 |
| 基础 | `CorruptedSlayer` | 侵食系にダメージUP | 對敵特效【侵蝕】 | 對敵特效【侵蝕】 |
| 基础 | `HumanSlayer` | 人間系にダメージUP | 對敵特效【人類】 | 對敵特效【人類】 |
| 基础 | `WarReadySlayer` | 戦甲系にダメージUP | 對敵特效【戰甲】 | 對敵特效【戰甲】 |
| 基础 | `MagickalConstructsSlayer` | 造魔系にダメージUP | 對敵特效【造魔】 | 對敵特效【造魔】 |
| 基础 | `FormlessSlayer` | 軟体系にダメージUP | 對敵特效【軟體】 | 對敵特效【軟體】 |
| 基础 | `UndeadSlayer` | 腐死系にダメージUP | 對敵特效【腐死】 | 對敵特效【腐死】 |
| 基础 | `FiendSlayer` | 魔族系にダメージUP | 悪魔殺手 | 對敵特效【魔族】 |
| 基础 | `WingedSlayer` | 有翼系にダメージUP | 對敵特效【有翼】 | 對敵特效【有翼】 |
| 基础 | `DragonkinSlayer` | 竜族系にダメージUP | 龍殺手 | 對敵特效【龍族】 |
| 基础 | `SpiritSlayer` | 霊体系にダメージUP | 「靈體剋星」?? | 對敵特效【靈體】 |
| 基础 | `AlchemySlayer` | 錬金系にダメージUP | 對敵特效【煉金】 | 對敵特效【煉金】 |
| 基础 | `AgileMotion` | 敏動 | 敏動 | 敏動 |
| 基础 | `DireGouge` | 狂刺 | 狂刺 | 狂刺 |
| 基础 | `CrushReceive` | 受崩 | 受崩 | 受崩 |
| 基础 | `Counter` | 受倒 | 受倒 | 受倒 |
| 基础 | `AdvantageousFeeling` | 受得 | 受得 | 受得 |
| 基础 | `Onslaught` | 猛攻 | 猛攻 | 猛攻 |
| 基础 | `Resilience` | 強靭 | 強靭 | 強靭 |
| 基础 | `Precision` | 精密 | 精密 | 精密 |
| 基础 | `ArrowIncrease` | 充矢 | 充矢 | 充矢 |
| 基础 | `SkilledReload` | 巧填 | 巧填 | 巧填 |
| 基础 | `AggressionArrow` | 侵矢 | 侵矢 | 侵矢 |
| 基础 | `PerfectReload` | 匠填 | 匠填 | 匠填 |
| 基础 | `HerculeanStrength` | 剛力 | 剛力 | 剛力 |
| 基础 | `ToughSkin` | 硬皮 | 硬皮 | 硬皮 |
| 基础 | `RelaxedCure` | 緩療 | 緩療 | 緩療 |
| 基础 | `SpiritOverflow` | 漲魂 | 漲魂 | 漲魂 |
| 基础 | `Compassion` | 慈覧 | 慈覧 | 慈覽 |
| 基础 | `LongExposure` | 長露 | 長露 | 長露 |
| 基础 | `Encouragement` | 激励 | 激励 | 激励 |
| 基础 | `DivineProtection` | 加護 | 加護 | 加護 |
| 基础 | `Prominence` | 異彩 | 異彩 | 異彩 |
| 基础 | `ViolentRelease` | 烈放 | 烈放 | 烈放 |
| 基础 | `Supercharge` | 過給 | 過給 | 過給 |
| 基础 | `DividedStrength` | 岐精 | 岐精 | 岐精 |
| 基础 | `FrugalDefense` | 長守 | 長守 | 長守 |
| 基础 | `Robust` | 壮健 | 壮健 | 壮健 |
| 基础 | `Invigorated` | 活性 | 活性 | 活性 |
| 基础 | `Perky` | 溌剌 | 溌剌 | 溌剌 |
| 基础 | `EasedBlade` | 緩刃 | 緩刃 | 緩刃 |
| 基础 | `Longline` | 延縄 | 延縄 | 延繩 |
| 基础 | `RopeReversal` | 縄倒 | 縄倒 | 繩倒 |
| 基础 | `SpinAvoid` | 避旋 | 避旋 | 避旋 |
| 基础 | `HighJump` | 高跳 | 高跳 | 高跳 |
| 基础 | `FlyingEvasion` | 跳避 | 跳避 | 跳避 |
| 基础 | `FuriousGrip` | 握烈 | 握烈 | 握烈 |
| 基础 | `Quakemaker` | 与震 | 与震 | 与震 |
| 基础 | `EnduringGrip` | 耐握 | 耐握 | 耐握 |
| 基础 | `SkyHammer` | 空撃 | 空撃 | 空擊 |
| 基础 | `DestructiveFall` | 烈墜 | 烈墜 | 烈墜 |
| 基础 | `BreakFormation` | 倒陣 | 倒陣 | 倒陣 |
| 基础 | `SpiritChant` | 精唱 | 精唱 | 精唱 |
| 基础 | `GracefulChant` | 麗詠 | 麗詠 | 麗詠 |
| 基础 | `ContinuedChant` | 続詠 | 続詠 | 續詠 |
| 基础 | `MagickEnergy` | 魔精 | 魔精 | 魔精 |
| 基础 | `FireAttack` | 攻炎 | 攻炎 | 攻炎 |
| 基础 | `IceAttack` | 攻氷 | 攻氷 | 攻氷 |
| 基础 | `ThunderAttack` | 攻雷 | 攻雷 | 攻雷 |
| 基础 | `HolyAttack` | 攻聖 | 攻聖 | 攻聖 |
| 基础 | `DarkAttack` | 攻闇 | 攻闇 | 攻闇 |
| 基础 | `TwinMagick` | 魔双 | 魔双 | 魔双 |
| 基础 | `UnitedEnergy` | 一勢 | 一勢 | 一勢 |
| 基础 | `LengthyAssistance` | 拡助 | 拡助 | 拡助 |
| 基础 | `QuickArrow` | 迅矢 | 迅矢 | 迅矢 |
| 基础 | `HealExtension` | 延療 | 延療 | 延療 |
| 基础 | `HealThyself` | 自療 | 自療 | 自療 |
| 基础 | `SelfFeedback` | 自回 | 自回 | 自回 |
| 基础 | `QuickHealing` | 急活 | 急活 | 急活 |
| 基础 | `FireAffinity` | 炎襲 | 炎襲 | 炎襲 |
| 基础 | `IceAffinity` | 氷襲 | 氷襲 | 氷襲 |
| 基础 | `ThunderAffinity` | 雷襲 | 雷襲 | 雷襲 |
| 基础 | `HolyAffinity` | 聖襲 | 聖襲 | 聖襲 |
| 基础 | `DarkAffinity` | 闇襲 | 闇襲 | 闇襲 |
| 基础 | `Aggression` | 超恨 | 超恨 | 超恨 |
| 基础 | `Malice` | 熟怨 | 熟怨 | 熟怨 |
| 基础 | `Mangle` | 斬刻 | 斬刻 | 斬刻 |
| 基础 | `FirstStrike` | 初突 | 初突 | 初突 |
| 基础 | `FullBodied` | 渾身 | 渾身 | 渾身 |
| 基础 | `Weighted` | 重当 | 重当 | 重当 |
| 基础 | `HeavyAttack` | 重攻 | 重攻 | 重攻 |
| 基础 | `UnyieldingPosture` | 高堪 | 高堪 | 高堪 |
| 基础 | `Challenger` | 挑錬 | 挑煉 | 挑煉 |
| 基础 | `AlchemicalInvasion` | 侵錬 | 侵煉 | 侵煉 |
| 基础 | `ProlongedLure` | 延囮 | 延囮 | 延囮 |
| 基础 | `WellPracticed` | 速錬 | 速煉 | 速煉 |
| 基础 | `LivelyRomp` | 舞活 | 舞活 | 舞活 |
| 基础 | `VigorousVitality` | 盛精 | 盛精 | 盛精 |
| 基础 | `Relaxedness` | 快動 | 快動 | 快動 |
| 基础 | `HeroicSpirit` | 英気 | 英気 | 英氣 |
| 基础 | `Efficacy` | 薬効 | 薬効 | 藥效 |
| 基础 | `Extension` | 延臨 | 延臨 | 延臨 |
| 基础 | `Avoidance` | 避活 | 避活 | 避活 |
| 基础 | `ExtendedHealing` | 長癒 | 長癒 | 長癒 |
| 基础 | `Critical` | 臨堅 | 臨堅 | 臨堅 |
| 基础 | `EvasiveSpirit` | 避霊 | 避霊 | 避霊 |
| 基础 | `GreatEnchantment` | 強附 | 強附 | 強附 |
| 基础 | `MagickalCharge` | 魔充 | 魔充 | 魔充 |
| 基础 | `ExtendedGlyph` | 延印 | 延印 | 延印 |
| 基础 | `FierceFlight` | 烈翔 | 烈翔 | 烈翔 |
| 基础 | `MagickalChant` | 節魔 | 節魔 | 節魔 |
| 基础 | `ComplementChant` | 節補 | 節補 | 節補 |
| 基础 | `FortunesofWar` | 武運 | 武運 | 武運 |
| 基础 | `SourceLuck` | 源運 | 源運 | 源運 |
| 基础 | `ActiveSupression` | 活鎮 | 活鎮 | 活鎮 |
| 基础 | `FighterSlashDamageUP` | ファイターの斬属性ダメージUP | 格鬥家的斬撃屬性傷害UP | 戰士的斬擊屬性傷害UP |
| 基础 | `FighterStrikeDamageUP` | ファイターの打属性ダメージUP | 格鬥家的打撃屬性傷害UP | 戰士的打擊屬性傷害UP |
| 基础 | `FighterNonattributeDamageUP` | ファイターの無属性ダメージUP | 戰鬥機的無屬性傷害UP | 戰士的無屬性傷害UP |
| 基础 | `FighterFireDamageUP` | ファイターの炎属性ダメージUP | 戰鬥機的火炎屬性傷害UP | 戰士的火炎屬性傷害UP |
| 基础 | `FighterIceDamageUP` | ファイターの氷属性ダメージUP | 戰鬥機的冰屬性傷害UP | 戰士的冰屬性傷害UP |
| 基础 | `FighterLightningDamageUP` | ファイターの雷属性ダメージUP | 戰鬥者的雷屬性傷害UP | 戰士的雷屬性傷害UP |
| 基础 | `FighterHolyDamageUP` | ファイターの聖属性ダメージUP | 戰士的聖屬性傷害UP | 戰士的聖屬性傷害UP |
| 基础 | `FighterDarkDamageUP` | ファイターの闇属性ダメージUP | 戰士的暗屬性傷害UP | 戰士的暗屬性傷害UP |
| 基础 | `SeekerSlashDamageUP` | シーカーの斬属性ダメージUP | 探索者的斬撃屬性傷害UP | 追蹤者的斬擊屬性傷害UP |
| 基础 | `SeekerStrikeDamageUP` | シーカーの打属性ダメージUP | 探索者的打撃屬性傷害UP | 追蹤者的打擊屬性傷害UP |
| 基础 | `SeekerNonattributeDamageUP` | シーカーの無属性ダメージUP | 探索者的無屬性傷害UP | 追蹤者的無屬性傷害UP |
| 基础 | `SeekerFireDamageUP` | シーカーの炎属性ダメージUP | 探索者的火屬性傷害UP | 追蹤者的火炎屬性傷害UP |
| 基础 | `SeekerIceDamageUP` | シーカーの氷属性ダメージUP | 探索者的冰屬性傷害UP | 追蹤者的冰屬性傷害UP |
| 基础 | `SeekerLightningDamageUP` | シーカーの雷属性ダメージUP | 探索者的雷屬性傷害UP | 追蹤者的雷屬性傷害UP |
| 基础 | `SeekerHolyDamageUP` | シーカーの聖属性ダメージUP | 探索者的聖屬性傷害UP | 追蹤者的聖屬性傷害UP |
| 基础 | `SeekerDarkDamageUP` | シーカーの闇属性ダメージUP | 探索者的暗屬性傷害UP | 追蹤者的暗屬性傷害UP |
| 基础 | `HunterStrikeDamageUP` | ハンターの打属性ダメージUP | 獵人的打撃屬性傷害UP | 獵人的打擊屬性傷害UP |
| 基础 | `HunterPierceDamageUP` | ハンターの射属性ダメージUP | 獵人的射撃屬性傷害UP | 獵人的射擊屬性傷害UP |
| 基础 | `HunterNonattributeDamageUP` | ハンターの無属性ダメージUP | 獵人的無屬性傷害UP | 獵人的無屬性傷害UP |
| 基础 | `HunterFireDamageUP` | ハンターの炎属性ダメージUP | 獵人的火屬性傷害UP | 獵人的火炎屬性傷害UP |
| 基础 | `HunterIceDamageUP` | ハンターの氷属性ダメージUP | 獵人的冰屬性傷害UP | 獵人的冰屬性傷害UP |
| 基础 | `HunterLightningDamageUP` | ハンターの雷属性ダメージUP | 獵人的雷屬性傷害UP | 獵人的雷屬性傷害UP |
| 基础 | `HunterHolyDamageUP` | ハンターの聖属性ダメージUP | 獵人的聖屬性傷害UP | 獵人的聖屬性傷害UP |
| 基础 | `HunterDarkDamageUP` | ハンターの闇属性ダメージUP | 獵人的暗屬性傷害UP | 獵人的暗屬性傷害UP |
| 基础 | `PriestNonattributeDamageUP` | プリーストの無属性ダメージUP | 祭司的無屬性傷害UP | 牧師的無屬性傷害UP |
| 基础 | `PriestFireDamageUP` | プリーストの炎属性ダメージUP | 祭司的火屬性傷害UP | 牧師的火炎屬性傷害UP |
| 基础 | `PriestIceDamageUP` | プリーストの氷属性ダメージUP | 祭司的冰屬性傷害UP | 牧師的冰屬性傷害UP |
| 基础 | `PriestLightningDamageUP` | プリーストの雷属性ダメージUP | 祭司的雷屬性傷害UP | 牧師的雷屬性傷害UP |
| 基础 | `PriestHolyDamageUP` | プリーストの聖属性ダメージUP | 祭司的聖屬性傷害UP | 牧師的聖屬性傷害UP |
| 基础 | `PriestDarkDamageUP` | プリーストの闇属性ダメージUP | 祭司的黒暗屬性傷害UP | 牧師的暗屬性傷害UP |
| 基础 | `ShieldSageStrikeDamageUP` | シールドセージの打属性ダメージUP | 盾式減速器的打撃屬性傷害UP | 盾之賢者的打擊屬性傷害UP |
| 基础 | `ShieldSageNonattributeDamageUP` | シールドセージの無属性ダメージUP | 盾式減速器的無屬性傷害UP | 盾之賢者的無屬性傷害UP |
| 基础 | `ShieldSageFireDamageUP` | シールドセージの炎属性ダメージUP | 盾牌靜止的火炎屬性傷害UP | 盾之賢者的火炎屬性傷害UP |
| 基础 | `ShieldSageIceDamageUP` | シールドセージの氷属性ダメージUP | 盾牌靜止的冰屬性傷害UP | 盾之賢者的冰屬性傷害UP |
| 基础 | `ShieldSageLightningDamageUP` | シールドセージの雷属性ダメージUP | 盾牌聖劍的雷屬性傷害UP | 盾之賢者的雷屬性傷害UP |
| 基础 | `ShieldSageHolyDamageUP` | シールドセージの聖属性ダメージUP | 盾牌魔法的聖屬性傷害UP | 盾之賢者的聖屬性傷害UP |
| 基础 | `ShieldSageDarkDamageUP` | シールドセージの闇属性ダメージUP | 盾牌聖劍的暗屬性傷害UP | 盾之賢者的暗屬性傷害UP |
| 基础 | `SorcererSlashDamageUP` | ソーサラーの斬属性ダメージUP | 秘法師的斬撃屬性傷害UP | 巫師的斬擊屬性傷害UP |
| 基础 | `SorcererStrikeDamageUP` | ソーサラーの打属性ダメージUP | 秘法師的打撃屬性傷害UP | 巫師的打擊屬性傷害UP |
| 基础 | `SorcererPierceDamageUP` | ソーサラーの射属性ダメージUP | 射手的射撃屬性傷害UP | 巫師的射擊屬性傷害UP |
| 基础 | `SorcererNonattributeDamageUP` | ソーサラーの無属性ダメージUP | 射手的無屬性傷害UP | 巫師的無屬性傷害UP |
| 基础 | `SorcererFireDamageUP` | ソーサラーの炎属性ダメージUP | 秘法師的火屬性傷害UP | 巫師的火炎屬性傷害UP |
| 基础 | `SorcererIceDamageUP` | ソーサラーの氷属性ダメージUP | 秘法師的冰屬性傷害UP | 巫師的冰屬性傷害UP |
| 基础 | `SorcererLightningDamageUP` | ソーサラーの雷属性ダメージUP | 秘法師的雷屬性傷害UP | 巫師的雷屬性傷害UP |
| 基础 | `SorcererHolyDamageUP` | ソーサラーの聖属性ダメージUP | 秘法師的聖屬性傷害UP | 巫師的聖屬性傷害UP |
| 基础 | `SorcererDarkDamageUP` | ソーサラーの闇属性ダメージUP | 秘法師的暗屬性傷害UP | 巫師的暗屬性傷害UP |
| 基础 | `WarriorSlashDamageUP` | ウォリアーの斬属性ダメージUP | 狂戰士的斬撃屬性傷害UP | 鬥士的斬擊屬性傷害UP |
| 基础 | `WarriorStrikeDamageUP` | ウォリアーの打属性ダメージUP | 狂戰士的打撃屬性傷害UP | 鬥士的打擊屬性傷害UP |
| 基础 | `WarriorNonattributeDamageUP` | ウォリアーの無属性ダメージUP | 狂戰士的無屬性傷害UP | 鬥士的無屬性傷害UP |
| 基础 | `WarriorFireDamageUP` | ウォリアーの炎属性ダメージUP | 狂戰士的火屬性傷害UP | 鬥士的火炎屬性傷害UP |
| 基础 | `WarriorIceDamageUP` | ウォリアーの氷属性ダメージUP | 狂戰士的冰屬性傷害UP | 鬥士的冰屬性傷害UP |
| 基础 | `WarriorLightningDamageUP` | ウォリアーの雷属性ダメージUP | 狂戰士的雷屬性傷害UP | 鬥士的雷屬性傷害UP |
| 基础 | `WarriorHolyDamageUP` | ウォリアーの聖属性ダメージUP | 狂戰士的聖屬性傷害UP | 鬥士的聖屬性傷害UP |
| 基础 | `WarriorDarkDamageUP` | ウォリアーの闇属性ダメージUP | 狂戰士的暗屬性傷害UP | 鬥士的暗屬性傷害UP |
| 基础 | `ElementArcherStrikeDamageUP` | エレメントアーチャーの打属性ダメージUP | 元素弓手的打撃屬性傷害UP | 元素弓手的打擊屬性傷害UP |
| 基础 | `ElementArcherPierceDamageUP` | エレメントアーチャーの射属性ダメージUP | 元素弓箭手的射撃屬性傷害UP | 元素弓手的射擊屬性傷害UP |
| 基础 | `ElementArcherNonattributeDamageUP` | エレメントアーチャーの無属性ダメージUP | 元素弓箭手的無屬性傷害UP | 元素弓手的無屬性傷害UP |
| 基础 | `ElementArcherFireDamageUP` | エレメントアーチャーの炎属性ダメージUP | 元素弓手的火屬性傷害UP | 元素弓手的火炎屬性傷害UP |
| 基础 | `ElementArcherIceDamageUP` | エレメントアーチャーの氷属性ダメージUP | 元素弓手的冰屬性傷害UP | 元素弓手的冰屬性傷害UP |
| 基础 | `ElementArcherLightningDamageUP` | エレメントアーチャーの雷属性ダメージUP | 元素弓手的雷屬性傷害UP | 元素弓手的雷屬性傷害UP |
| 基础 | `ElementArcherHolyDamageUP` | エレメントアーチャーの聖属性ダメージUP | 元素弓手的聖屬性傷害UP | 元素弓手的聖屬性傷害UP |
| 基础 | `ElementArcherDarkDamageUP` | エレメントアーチャーの闇属性ダメージUP | 元素弓手的暗屬性傷害UP | 元素弓手的暗屬性傷害UP |
| 基础 | `AlchemistStrikeDamageUP` | アルケミストの打属性ダメージUP | 煉金術士的打撃屬性傷害UP | 煉金術士的打擊屬性傷害UP |
| 基础 | `AlchemistNonattributeDamageUP` | アルケミストの無属性ダメージUP | 煉金術士的無屬性傷害UP | 煉金術士的無屬性傷害UP |
| 基础 | `AlchemistFireDamageUP` | アルケミストの炎属性ダメージUP | 煉金術士的火屬性傷害UP | 煉金術士的火炎屬性傷害UP |
| 基础 | `AlchemistIceDamageUP` | アルケミストの氷属性ダメージUP | 煉金術士的冰屬性傷害UP | 煉金術士的冰屬性傷害UP |
| 基础 | `AlchemistLightningDamageUP` | アルケミストの雷属性ダメージUP | 煉金術士的雷屬性傷害UP | 煉金術士的雷屬性傷害UP |
| 基础 | `AlchemistHolyDamageUP` | アルケミストの聖属性ダメージUP | 煉金術士的聖屬性傷害UP | 煉金術士的聖屬性傷害UP |
| 基础 | `AlchemistDarkDamageUP` | アルケミストの闇属性ダメージUP | 煉金術士的暗屬性傷害UP | 煉金術士的暗屬性傷害UP |
| 基础 | `SpiritLancerSlashDamageUP` | スピリットランサーの斬属性ダメージUP | 靈魂槍兵的斬撃屬性傷害UP | 靈槍手的斬擊屬性傷害UP |
| 基础 | `SpiritLancerStrikeDamageUP` | スピリットランサーの打属性ダメージUP | 靈魂槍兵的打撃屬性傷害UP | 靈槍手的打擊屬性傷害UP |
| 基础 | `SpiritLancerNonattributeDamageUP` | スピリットランサーの無属性ダメージUP | 靈魂槍兵的無屬性傷害UP | 靈槍手的無屬性傷害UP |
| 基础 | `SpiritLancerFireDamageUP` | スピリットランサーの炎属性ダメージUP | 靈魂槍兵的火屬性傷害UP | 靈槍手的火炎屬性傷害UP |
| 基础 | `SpiritLancerIceDamageUP` | スピリットランサーの氷属性ダメージUP | 靈魂槍兵的冰屬性傷害UP | 靈槍手的冰屬性傷害UP |
| 基础 | `SpiritLancerLightningDamageUP` | スピリットランサーの雷属性ダメージUP | 靈魂槍兵的雷屬性傷害UP | 靈槍手的雷屬性傷害UP |
| 基础 | `SpiritLancerHolyDamageUP` | スピリットランサーの聖属性ダメージUP | 靈魂槍兵的聖屬性傷害UP | 靈槍手的聖屬性傷害UP |
| 基础 | `SpiritLancerDarkDamageUP` | スピリットランサーの闇属性ダメージUP | 靈魂槍兵的暗屬性傷害UP | 靈槍手的暗屬性傷害UP |
| 基础 | `HighScepterSlashDamageUP` | ハイセプターの斬属性ダメージUP | 高音塞普特的斬撃屬性傷害UP | 魔法劍士的斬擊屬性傷害UP |
| 基础 | `HighScepterStrikeDamageUP` | ハイセプターの打属性ダメージUP | 高音七分音符的打撃屬性傷害UP | 魔法劍士的打擊屬性傷害UP |
| 基础 | `HighScepterPierceDamageUP` | ハイセプターの射属性ダメージUP | 高音七分音符的射撃屬性傷害UP | 魔法劍士的射擊屬性傷害UP |
| 基础 | `HighScepterNonattributeDamageUP` | ハイセプターの無属性ダメージUP | 高音七重奏的無屬性傷害UP | 魔法劍士的無屬性傷害UP |
| 基础 | `HighScepterFireDamageUP` | ハイセプターの炎属性ダメージUP | 高音七重奏的火屬性傷害UP | 魔法劍士的火炎屬性傷害UP |
| 基础 | `HighScepterIceDamageUP` | ハイセプターの氷属性ダメージUP | 高音七重奏的冰屬性傷害UP | 魔法劍士的冰屬性傷害UP |
| 基础 | `HighScepterLightningDamageUP` | ハイセプターの雷属性ダメージUP | 高音七重奏的雷屬性傷害UP | 魔法劍士的雷屬性傷害UP |
| 基础 | `HighScepterHolyDamageUP` | ハイセプターの聖属性ダメージUP | 高音塞普特的聖屬性傷害UP | 魔法劍士的聖屬性傷害UP |
| 基础 | `HighScepterDarkDamageUP` | ハイセプターの闇属性ダメージUP | 高七度的暗屬性傷害UP | 魔法劍士的暗屬性傷害UP |
| 扩展 | `BaseExpansion1stFloor` | 拠点の拡張：拠点1階の解放 | 缺键 | 據點擴建：開放一樓 |
| 扩展 | `BaseExpansion2ndFloor` | 拠点の拡張：拠点2階の解放 | 缺键 | 據點擴建：開放二樓 |
| 扩展 | `BaseExpansionHiddenRoom` | 拠点の拡張：拠点の隠し部屋の解放 | 缺键 | 據點擴建：開放隱藏房間 |
| 扩展 | `BaseExpansionInteriorChangePermit` | 拠点の拡張：内装変更許可証 | 缺键 | 據點擴建：內裝變更許可證 |
| 扩展 | `PawnExpeditionFacilities` | ポーン遠征隊の設備 | 缺键 | 隨從遠征隊設備 |
| 扩展 | `PawnExpeditionEquipmentSearchingForHiddenTreasures` | ポーン遠征隊の設備：秘宝探索の解放 | 缺键 | 隨從遠征隊設備：開放祕寶探索 |
| 扩展 | `PawnExpeditionEquipmentTactics` | ポーン遠征隊の設備：戦術指南の解放 | 缺键 | 隨從遠征隊設備：開放戰術指南 |
| 扩展 | `PawnExpeditionEquipmentContinentalTransfer` | ポーン隊遠征隊の設備：大陸転移の解放 | 缺键 | 隨從遠征隊設備：開放大陸轉移 |
| 扩展 | `PioneeringExpeditionVoldenMines` | 解放遠征先開拓：ボルド鉱山 | 缺键 | 開放遠征地點：波爾多礦山 |
| 扩展 | `PioneeringExpeditionDoweValley` | 解放遠征先開拓：ダウ渓谷 | 缺键 | 開放遠征地點：達烏溪谷 |
| 扩展 | `PioneeringExpeditionMysreeGrove` | 解放遠征先開拓：ミスリウ森林 | 缺键 | 開放遠征地點：密蘇里森林 |
| 扩展 | `PioneeringExpeditionDeenanWoods` | 解放遠征先開拓：ディナン深層林 | 缺键 | 開放遠征地點：迪南深層森林 |
| 扩展 | `PioneeringExpeditionBetlandPlains` | 解放遠征先開拓：バートランド平原 | 缺键 | 開放遠征地點：巴特蘭德平原 |
| 扩展 | `PioneeringExpeditionNorthernBetlandPlains` | 解放遠征先開拓：バートランド平原北部 | 缺键 | 開放遠征地點：巴特蘭德平原北部 |
| 扩展 | `PioneeringExpeditionEasternZandora` | 解放遠征先開拓：ザンドラ東部 | 缺键 | 開放遠征地點：贊徳拉東部 |
| 扩展 | `PioneeringExpeditionZandoraWastelands` | 解放遠征先開拓：ザンドラ禁域 | 缺键 | 開放遠征地點：贊徳拉禁區 |
| 扩展 | `PioneeringExpeditionMergodaRuins` | 解放遠征先開拓：亡都メルゴダ | 缺键 | 開放遠征地點：亡都梅爾戈達 |
| 扩展 | `PioneeringExpeditionBloodbaneIsle` | 解放遠征先開拓：魔赤島 | 缺键 | 開放遠征地點：魔赤島 |
| 扩展 | `PioneeringExpeditionElanWaterGrove` | 解放遠征先開拓：エラン水林 | 缺键 | 開放遠征地點：艾蘭水林 |
| 扩展 | `PioneeringExpeditionFaranaPlains` | 解放遠征先開拓：ファーラナ平原 | 缺键 | 開放遠征地點：法拉納平原 |
| 扩展 | `PioneeringExpeditionMorrowForest` | 解放遠征先開拓：モロー樹林 | 缺键 | 開放遠征地點：莫羅樹林 |
| 扩展 | `PioneeringExpeditionKingalCanyon` | 解放遠征先開拓：キンガル峡谷 | 缺键 | 開放遠征地點：金加爾峽谷 |
| 扩展 | `PioneeringExpeditionRathniteFoothills` | 解放遠征先開拓：ラスニテ山麓 | 缺键 | 開放遠征地點：拉斯尼特山麓 |
| 扩展 | `PioneeringExpeditionFeryanaWilderness` | 解放遠征先開拓：フェルヤナ荒原 | 缺键 | 開放遠征地點：費爾亞那荒原 |
| 扩展 | `PioneeringExpeditionMegadosysPlateau` | 解放遠征先開拓：メガドシス高地 | 缺键 | 開放遠征地點：美加多西斯高地 |
| 扩展 | `PioneeringExpeditionUrtecaMountains` | 解放遠征先開拓：ウルテカ山岳 | 缺键 | 開放遠征地點：烏爾提加山脈 |
| 扩展 | `ExpeditionSupportExplorersMap` | 解放遠征隊支援：探検者の地図 | 缺键 | 開放遠征隊支援：探險者的地圖 |
| 扩展 | `ExpeditionSupportExplorersEquipment` | 解放遠征隊支援：探検者の装具 | 缺键 | 開放遠征隊支援：探險者的裝具 |
| 扩展 | `ExpeditionSupportSeekersMap` | 解放遠征隊支援：探検者の地図 | 缺键 | 開放遠征隊支援：追蹤者的地圖 |
| 扩展 | `ExpeditionSupportSeekersEquipment` | 解放遠征隊支援：探検者の装具 | 缺键 | 開放遠征隊支援：追蹤者的裝具 |
| 扩展 | `ExpeditionSupportGreedTalisman` | 解放遠征隊支援：強欲の護符 | 缺键 | 開放遠征隊支援：強慾護符 |
| 扩展 | `ExpeditionSupportSupportersAmulet` | 解放遠征隊支援：従者のお守り | 缺键 | 開放遠征隊支援：隨從護身符 |
| 扩展 | `ExpeditionSupportSupportersTalisman` | 解放遠征隊支援：従者の護符 | 缺键 | 開放遠征隊支援：隨從護符 |
| 扩展 | `ExpeditionSupportSealoftheSquire` | 解放遠征隊支援：従者の印章 | 缺键 | 開放遠征隊支援：隨從印章 |
| 扩展 | `ClanChristmasTree` | 内装変更許可証の解放クラン：クリスマスツリー | 缺键 | 開放氏族據點內裝變更許可證：聖誕樹 |
| 扩展 | `ClanChristmasCarpet` | 内装変更許可証の解放クラン：クリスマスカーペット | 缺键 | 開放氏族據點內裝變更許可證：聖誕地毯 |
| 扩展 | `ClanChristmasDecoration` | 内装変更許可証の解放クラン：クリスマスデコレーション | 缺键 | 開放氏族據點內裝變更許可證：聖誕裝飾 |
| 扩展 | `ClanLittleFrost` | 内装変更許可証の解放クラン：リトル・フロスト | 缺键 | 開放氏族據點內裝變更許可證：小霜 |
| 扩展 | `ClanChristmasCuisine` | クラン拠点・クリスマス料理 | 缺键 | 氏族據點·聖誕料理 |
| 扩展 | `ClanWhiteTree` | クラン拠点・ホワイトツリー | 缺键 | 氏族據點·白樹 |
| 扩展 | `Clan3rdAnniversaryStuffedToy` | 内装変更許可証の解放クラン：3周年ぬいぐるみ | 缺键 | 開放氏族據點內裝變更許可證：3週年玩偶 |
| 扩展 | `Clan3rdAnniversaryCuisine` | 内装変更許可証の解放クラン：3周年料理 | 缺键 | 開放氏族據點內裝變更許可證：3週年料理 |
| 扩展 | `Clan3rdAnniversaryCarpet` | 内装変更許可証の解放クラン：3周年じゅうたん | 缺键 | 開放氏族據點內裝變更許可證：3週年地毯 |
| 扩展 | `Clan3rdAnniversaryDecoration` | 内装変更許可証の解放クラン：3周年デコレーション | 缺键 | 開放氏族據點內裝變更許可證：3週年裝飾 |
| 扩展 | `ClanHalloweenStuffedToy` | クラン拠点・ハロウィンぬいぐるみ | 缺键 | 氏族據點·萬聖節玩偶 |
| 扩展 | `ClanHalloweenCuisine` | クラン拠点・ハロウィン料理 | 缺键 | 氏族據點·萬聖節料理 |
| 扩展 | `ClanHalloweenCarpet` | クラン拠点・ハロウィン大絨毯 | 缺键 | 氏族據點·萬聖節大地毯 |
| 扩展 | `ClanHalloweenDecoration` | クラン拠点・ハロウィン装飾 | 缺键 | 氏族據點·萬聖節裝飾 |
| 扩展 | `ClanHalloweenTower` | クラン拠点・ハロウィンツリー | 缺键 | 氏族據點·萬聖節樹 |

## 5. 验收命令与实际输出

五项均针对合入后的工作台，输出中仅把工作台绝对路径替换为相对路径。

### `python tools\build_supplement_mod.py --validate-only`（退出码 0）

```text
Batches: a,b,c,d,e,f,g,h
Batch A: 359 groups / 359 rows
Batch B: 1221 groups / 1221 rows
Batch C: 192 groups / 192 rows
Batch D: 3943 groups / 8092 rows
Batch E: 291 groups / 291 rows
Batch F: 415 groups / 590 rows
Batch G: 2132 groups / 2954 rows
Batch H: 19192 groups / 20144 rows
Total entries: 27745
Validation: 0 font errors, 0 tag errors, 0 control errors, 0 empty/broken entries, 0 conflicts, 0 duplicates
Expanded CSV rows: 33843
Pack CSV: 1,174 duplicate-Key rows protected; 0 Key leaks, 0 duplicate ReadIndex values.
Font payloads: 3 sets cover 7,269 code points, including 貓 U+8C93.
Font targets: gui_cmn = 1 ARC(s)
Font targets: ddo_font_jpn = 30 ARC(s)
Font targets: ddo_font_jpn_win_9p = 1 ARC(s)
Validation successful; no files written (--validate-only).
```

### `python tools\sync_zh_translation.py --verify --pack-only`（退出码 0）

```text
=== DDON Traditional Chinese Verification ===
[OK] .\zh-hant-pack.zip (2,800,978 bytes) | 33,843 A-H CSV rows
[OK] Pack CSV: 1,174 duplicate-Key rows protected; 0 Key leaks, 0 duplicate ReadIndex values.
[OK] Manifest: 32 direct font ARCs (1 main, 30 UI, 1 stage); 3,568 GMD ARCs; 3,573 unique ARCs total
[OK] gui_cmn: 8,781 strictly increasing GFD records, TEX 1,048,596 bytes
     lang_cn 55/55, server_locale_han 246/246, base_charset 7,269/7,269, simplified_alias_map 1,512/1,512
[OK] ddo_font_jpn: 8,837 strictly increasing GFD records, TEX 1,048,596 bytes
     lang_cn 55/55, server_locale_han 246/246, base_charset 7,269/7,269, simplified_alias_map 1,512/1,512
[OK] ddo_font_jpn_win_9p: 8,781 strictly increasing GFD records, TEX 1,048,596 bytes
     lang_cn 55/55, server_locale_han 246/246, base_charset 7,269/7,269, simplified_alias_map 1,512/1,512
```

### `python tools\test_translation_regressions.py`（退出码 0）

```text
..................
----------------------------------------------------------------------
Ran 18 tests in 1.410s

OK
```

### `python tools\verify_job2_translation.py`（退出码 0）

```text
Font: 7269 code points. Effective cache: 130119 rows / 129118 identities
Font gaps: 849 raw cache rows -> 609 after A-E (602 identities, 148 code points) -> 0 after A-G
A-G: 13699 unique identities; 0 duplicates; F/G overlap assigned to G: 12
F/G: 590 / 2954 rows; 0 empty, 0 controls, 0 font errors, 0 format errors
Exact source token sequence: F 590/590, G 2492/2954; 462 G rows with documented token/label repairs
Mixed residue: 0 unresolved rows; 264 named examples/family identities cleared; shop 13 references across 5 keys
```

### `python tools\verify_server_localization.py`（退出码 0）

```text
Mapped locations overlaid from dist: 48
Locations: 251 | safe: 214 | held: 6 | unmapped: 53
mapping_zh_hant.json: 214 keys, 0 mapping differences
zh-CN.json (zh-CH): 273 keys, 0 differences, 0 missing glyphs, 0 known mistranslations
```
