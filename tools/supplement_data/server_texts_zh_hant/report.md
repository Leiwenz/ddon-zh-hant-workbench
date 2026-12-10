# Revival S3.1 服务端自定义文本与截图排查

## 交付文件

| 文件 | 内容 |
| --- | --- |
| [server_texts.csv](server_texts.csv) | 465 条繁中译文，供 Dixdros 仓库的 Traditional Chinese 目录使用 |
| [translations.json](translations.json) | 按上游完整 ID 保存译文，供构建脚本复跑 |
| [build_server_texts_zh_hant.py](../../build_server_texts_zh_hant.py) | 纯标准库构建、字节比对、字符与格式校验 |
| [term_evidence.csv](term_evidence.csv) | 术语、来源 key 或批次、用例 ID |
| [new_terms_review.csv](new_terms_review.csv) | 待确认名称、选词依据和出现的 ID |
| [kana_box_risk.csv](kana_box_risk.csv) | 实际客户端、启动器基线及 EXE 的假名缺字定位 |
| [report.md](report.md) | 本报告，附 30 条三语样本和验收命令输出 |

## 465 条译文

- 只读基准为 Dixdros `main` 提交 `37c3ac4fb031765f36e57435dc7c97b96d3b13c6`。输出保留 UTF-8 BOM、表头、前三列的原始引号和字节、记录顺序、CRLF 及末尾换行。嵌入多行译文也使用 CRLF。英文和日文参考文件的 `translation` 分别与该表的 `english` 和 `japanese` 完全相同。另对照了韩文参考中的装备、任务及徽章示例。
- 以 ZIP 内 `packGmd` 的最终内容为准，通过磁盘 CSV 保留的 Key 和归档内 `ReadIndex` 相互校对。465 条中有 **438 条**命中包内同一物理行，**208 条**沿用译文，**230 条**调整术语、标记、原文含义或版式。原包未覆盖的 **27 条**按日文逐句追到社区原汉化的旧任务，参照旧译恢复台词，并使用当前名牌及用字。旧任务是 `q50103020`、`q50203000` 与 `q50300003`。
- JP 与 EN 的格式序列有 **95 条**不同，其中 **7 条**涉及运行时标签。三条报告任务的 `<STG 200>` / `<NPC 1029>` 次序互换，两条普通继承的颜色参数为 `AA1414` / `aa1414`，两条黃金石继承的颜色标签和 `<UNTN GS>` / `<VAL GS>` 的次序不同。译文统一按 JP 的原样序列校验，包括 `【】`、`「」`、`《》` 和 `（）`。
- `item_info.gmd` 的 **68 条**译文全部与日文行数相同。运行时标签按不可见标记处理，按东亚字符宽度估算。原汉化同类文本实测上限 **72 个半角单位**，本次最宽 **38 个半角单位**。全部译文通过 7,269 码点校验。
- 上游原文件 SHA256 `79703034244B8EC1B8B58CCA283883615339E02EE35443A8F46E7D26F0D02BD2`，成品 SHA256 `EBA930094A79F08E81622E9437D115F8FFD0AF648DE0F94D2D0CFB0EFFA1C59F`。在临时目录重建的 CSV 与交付件字节一致。

## 术语和新词

| 术语证据 | 条数 |
| --- | ---: |
| 原汉化沿用 | 63 |
| 已拍板补全或项目固定译名沿用 | 9 |
| 待复核的新名称 | 127 |
| 总计 | 199 |

每条按原词、英文对照和采用译名计数。同系列的不同完整道具名分别记录，28 个蛇系伤害数值共用一个术语条目。待复核项也包含已有补全中缺少原版对应和明确拍板记录的名称。全量新译清单及每条依据和关联 ID 见 [new_terms_review.csv](new_terms_review.csv)。

这次反查沿用 `item_name|#2129` 的「黒咒死亡匣子」、`item_name|#3741` 的「最後的死亡盒子」、`item_name|#3634` 的「純黒翡翠」和 `item_name|#1368` 的「怪盜卡」。`ズール` 依本次要求的原汉化优先级采用 `enemy_name|ENEMY_NAME_106` 的「祖魯」。旧补全拍板表的 N-12 记录了「祖爾」，这里的改动只体现在新 CSV。异界石和货币 R 采用已拍板的统一译法。「大師等級／大師專精」「大九頭蛇」「閃耀的雪之結晶」和不死王、圣夜、虚空系列完整装备名均在复核表中。

## 启动器覆盖顺序与重复 Key

本机 `ddo_launcher.exe` 文件版本为 **1.0.10.0**。从 EXE 只读提取并反编译 `DDO_Launcher.dll`、`DdonRevival.Core.dll` 和 `Arrowgene.Ddon.Client.dll`，得到以下顺序。

1. 启动器构造普通 `TranslationLayer`、语言资源层和已启用的 Mod。`TranslationLayer.Order` 为 `0`，语言资源层为 `1`，本机 `mods.json` 的 `zh-hant-pack` 已启用且 `Order=50`。
2. `GameBuilder` 按 `Order` 排序，复制原件到工作目录后依次调用各层的 `Apply`，随后发布。普通 `TranslationWriter.Apply` 依据 `CustomTexts.IsCustom` 跳过受保护的行。当前 AppData 文件有 **0 个 Archives、284 个 Entries**，其中与这份 CSV 完整 ID 匹配的有 **255 条**。启动器还可叠加内嵌清单。
3. `ModLayer.ApplyPackGmd` 读取 ZIP 内的 CSV，调用 `GmdActions.Pack` 在同一份工作归档上写入。`Pack` 对匹配项赋值 `entry.Msg`，跳过空内容。因而在**服务器 CSV 纳入普通翻译阶段、Mod 仍在其后执行**的前提下，重叠的物理 GMD 行最终显示 Mod 的译文。此次与旧 Mod 有 230 条经校订的差异。

Dixdros README 说明 **1.0.11 及以上**会按语言下载并应用 `server_texts.csv`。本机 1.0.10 无新版服务器 CSV 的写入调用。官网下载连接被拒绝，提权请求返回 `approval request failed`，新版覆盖顺序和重复 Key 选择仍需在 1.0.11+ 验证。[Dixdros 说明](https://github.com/Dixdros/DDON_Translation/blob/main/README.md) · [Revival 下载入口](https://live.ddon.org/howtoplay.html)

| 上游任务说明 Key | 基础 GMD 的行 |
| --- | --- |
| `q50901001_00_49`、`q50901002_00_49` | 两者均为 `#0` 标题、`#1` 说明 |
| `q50902001_00_40`、`q50902002_00_43`、`q50902003_00_46` | 三者均为 `#0` 标题、`#1` 说明 |
| `q50902005_00_48`、`q50902006_00_49`、`q50902007_00_53`、`q50902010_00_80` | 四者均为 `#0` 标题、`#1` 说明 |

这 9 个上游 ID 对物理行存在歧义。这里以原英文准确对应 `#1` 并保留提交所需的上游 ID。已有 `packGmd` 对重复 Key 的保护会使用 `ReadIndex`。新版读取器选择首个 Key、全部匹配项或按原文校对，会产生不同结果。

## 截图四条

| 条目 | 定位结论 | 建议繁中 |
| --- | --- | --- |
| (a) `A mysterious power was scattered all around` | 本地无截图字面。客户端近义项为 `rom\ui\gui_cmn.arc` → `ui\00_message\ui\common_dialog.gmd` → `ana_epitaph_023` / `#541`。基础包原文为 `Mysterious force is scattered nearby.`，当前游戏归档该行已是繁中，社区 CSV 第 241575 物理行亦有同一译文。此 Key 的现状无法解释截图英文。运行时公告为候选，待服务端确认。 | 神奇的力量散布在周圍 |
| (b) `Collect scattered powers to unseal the door` | 本地无截图字面。`npc\n0606.arc` 的 `n0606.gmd` `#29` 为 NPC 自述解封大门，`npc\n0607.arc` 的 `n0607.gmd` `#1` 为 NPC 请求收集力量。两个位置均为对白。运行时公告为候选，待服务端确认。 | 收集散落的力量，解除門上的封印。 |
| (c) `The mysterious door has opened` | 本地无截图字面。社区的其他开门条目出现于不同语境，例如 `syslog_om_door_open_by_gimmik` 是机关开门提示。未定位可替换的目标，运行时公告为候选，待服务端确认。 | 神秘的門打開了。 |
| (d) `取得済□□報酬□明□□表示□□□□` | **已确认**来自当前 `DDO.exe`。CP932 原文为 `取得済みの報酬は明るく表示されます`，PE `.rdata` 文件偏移 `0x01750480`、VA `0x01B51480`。代码中 `push 0x01B51480` 的文件偏移为 `0x001F4A4C`。附近可见 `SeasonDungeonEnter` 和「移動先一覧」。`packGmd` 无法覆盖这个 EXE 字符串。 | 已取得的報酬會以亮色顯示。 |

- 扫描 `%LOCALAPPDATA%\DdonRevival\base\rom` 的 **4,292** 个 ARC，读取 **6,734** 个 GMD。实际 `nativePC\rom` 有 **33,830** 个 ARC，其中 119 个零字节文件无载荷，6 个明文 `ARC\0` 使用独立 zlib 解析，1,013 个成员无 GMD 或目标字面。其余读取 **7,276** 个 GMD。`client-download` 当前为空，另对照 `client-prepatch` 的 **83** 个 ARC、**219** 个 GMD。
- 以 UTF-8、UTF-16LE 和 CP932 检查 `DDO.exe` 等本地执行文件。扫描共 **2,162** 个非空文件，包括本地 Arrowgene 程序集、资源、C# 脚本、JSON、SQL 和日志。数据库目录是 SQL 迁移及种子文件。日志中有其他 `mysterious power` 句子，未命中三条截图英文的完整字面。本地资料没有定位 (a)–(c) 的实际发送函数或包名。若服务端确认它们是实时公告，应由服务端本地化发送内容。
- 四条均未找到本次可新增的 Batch I 定位。当前 AppData 的 `zh-hant-pack.zip` 已启用，与工作区 ZIP 的 SHA256 一致，为 `90A4CE023952EEFE03D082B12710416BBFA282860178FC8DB04678100D149F9A`。本次运行了包验证，没有重建 ZIP 或安装 AppData。游戏 EXE、原归档、社区 CSV 和上游克隆均为只读检查。

## 假名方块风险

以归档路径、GMD 路径和 ReadIndex 为单位。剥离运行时标签后检查正文中不在字库中的假名，检查社区 CSV 和包内同一物理行能否覆盖，再检查本次 465 条的目标。清单保留未覆盖位置和 (d) 的 EXE 条目。`live` 与 `base` 是两份快照，同一行可同时出现。实机触发取决于 UI、任务及当前客户端选择。

| 快照 | 扫描 GMD 文本行 | 含缺失假名行 | 社区可覆盖 | Mod 可覆盖 | 未覆盖行 / GMD 实例 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 启动器基础归档 | 132,978 | 21,091 | 8,855 | 10,830 | **1,406 / 127** |
| 当前游戏归档 | 136,051 | 2,936 | 0 | 0 | **2,936 / 138** |

当前游戏的 2,936 行包括 Caplink **2,632**、词过滤数据 **181**、启动器 GMD **24**、其他 GMD **72** 和任务对白 **27**。Caplink 由 14 份相同 GMD 的 188 条重复出现构成。27 条任务对白分别在 `q50902003`（6）、`q50902007`（18）、`q50902010`（3），均已加入本次服务器 CSV。词过滤条目属于功能数据，是否渲染为玩家可见文本需按位置判断。

实际 ZIP 的三套 GFD 中，32px 两套在假名区只保留 `U+30FE`、`U+30FF`，24px 还保留少数扩展字符。(d) 的 `み／の／は／く／さ／れ／る／す` 均缺失。本次没有改字库。

## 30 条 JP / EN / 繁中抽样

行号是 CSV 数据行的 1 基序号，不含表头。表格中的换行对应译文单元格内换行。

### 道具名称

| 行 / GMD 标识 | JP | EN | 繁中 |
| --- | --- | --- | --- |
| 028 `item_name.gmd` `#21531` | 黒呪のリングボックス | Bitterblack Ring Chest | 黒咒戒指寶箱 |
| 030 `item_name.gmd` `#21533` | 蛇系にダメージ+9 | Snake Slayer +9 | 對蛇系傷害+9 |
| 058 `item_name.gmd` `#21561` | 不死王の聖剣 | Deathless Kingsblade | 不死王的聖劍 |
| 069 `item_name.gmd` `#21572` | 聖夜のホーリースティレット【氷雪】 | Holy Night's Holly Stiletto (Frost) | 聖夜冬青短劍【冰霜】 |
| 438 `item_name.gmd` `#21506` | レートアップチケット【XP】 | XP Rate Ticket | 倍率提升票券【經驗值】 |
| 461 `item_name.gmd` `#21529` | ヴォイドスーパークリスタル | Void Super Crystal | 高濃度虛空結晶 |

### 道具说明

| 行 / GMD 标识 | JP | EN | 繁中 |
| --- | --- | --- | --- |
| 099 `item_info.gmd` `#21506` | サーバー全体で獲得できる経験値を<br>10分間2倍にするチケット<br>使用する枚数により<br>時間を延長することができる | A ticket that doubles the experience earned<br>on the whole server for 10 minutes.<br>Using more tickets extends the duration. | 全伺服器獲得的經驗值<br>在10分鐘內加倍的票券。<br>可依使用張數<br>延長效果時間。 |
| 100 `item_info.gmd` `#21507` | サーバー全体で消費アイテムと素材の<br>ドロップ数を10分間1個増やすチケット<br>使用する枚数により<br>時間を延長することができる | A ticket that adds one more item to every<br>consumable and material drop on the whole server<br>for 10 minutes. Using more tickets extends the duration. | 全伺服器的消耗道具與素材<br>掉落數在10分鐘內增加1個的票券。<br>可依使用張數<br>延長效果時間。 |
| 108 `item_info.gmd` `#21515` | ヴォイドより生まれしレリックウェポン<br>訓練官のもとでレリックレベルを上げると<br>強くなる | A relic weapon born of the Void.<br>Raise its relic level at the Trainer<br>to make it stronger. | 誕生於虛空的遺物武器。<br>在訓練官處提升遺物等級，<br>即可使其變得更強。 |
| 124 `item_info.gmd` `#21531` | 黒呪の迷宮でのみ入手できるアイテム<br>頑丈な造りに強固な封印が施された箱<br>開けるには特殊な技術が必要 | An item that can only be obtained in the<br>Bitterblack Maze.<br>A sturdy box with a strong seal.<br>Special techniques are required to open it. | 只能在黒咒迷宮取得的道具。<br>封印牢固的堅硬寶箱。<br>需要特殊技巧才能開啟。 |
| 126 `item_info.gmd` `#21533` | 対敵特効【蛇】を付加する | "Snake Slayer" added. | 附加對敵特效【蛇】。 |
| 154 `item_info.gmd` `#21561` | 一度も倒れなかった者のために鍛えられた<br>ハードコアを制した不死王だけが持つ黄金<br>力は宿らず、ただ栄光のみを宿す | Forged for those who never fell.<br>Only the Deathless who conquered<br>Hardcore mode may wield this gold.<br>It bears no power, only glory. | 為從未倒下的人鍛造的武器。<br>只有稱霸硬核模式的不死王才擁有的黃金。<br>其中並無力量，只有榮耀。 |

### 职业徽章与遗物界面

| 行 / GMD 标识 | JP | EN | 繁中 |
| --- | --- | --- | --- |
| 356 `job_emblem.gmd` `job_emblem_title` | Job Emblem | Vocation Emblem | 職業徽章 |
| 360 `job_emblem.gmd` `job_emblem_not_have_emblem` | 対象アイテムを装備していない<br>またはアイテムバッグ、保管ボックスにないため<br>設定できません | Can't set because the target item is not equipped<br>or it is not in the item bag or storage box. | 未裝備指定道具，或道具不在<br>道具包、保管箱中，<br>無法設定。 |
| 365 `job_emblem.gmd` `job_emblem_confirm_level_up` | レベルアップします。よろしいですか？<br>　消費プレイポイント：&lt;VAL PP&gt;<br>　獲得エンブレムポイント：&lt;VAL EP&gt; | Are you ready to level up?<br>Consumed Play Points: &lt;VAL PP&gt;<br>Acquired Emblem Points: &lt;VAL EP&gt; | 確定要升級嗎？<br>消耗Play Points (PP)：&lt;VAL PP&gt;<br>獲得徽章點數：&lt;VAL EP&gt; |
| 387 `job_emblem.gmd` `job_emblem_crest_confirm_gs` | ジュエリーを破壊して選択したスロットに<br>クレストを&lt;COL ffdc78&gt;黄金石継承&lt;/COL&gt;しますか？<br>ジュエリー：&lt;VAL&gt;<br>継承成功率：&lt;VAL&gt;％<br>継承失敗時：&lt;COL ffdc78&gt;失敗してもジュエリーは失われません&lt;/COL&gt;<br>&lt;COL ffdc78&gt;&lt;UNTN GS&gt; &lt;VAL GS&gt;&lt;/COL&gt;を消費します（所持数：&lt;HAVE GS&gt;）<br>以下のいずれかのクレストが継承されます | Do you want to Augment a Crest onto the selected<br>slot by destroying the jewelry?<br>Jewelry: &lt;VAL&gt;<br>Augmentation Success Rate: &lt;VAL&gt;％<br>In case of failure: &lt;COL ffdc78&gt;The jewelry will<br>not be lost&lt;/COL&gt;<br>&lt;COL ffdc78&gt;You will consume &lt;VAL GS&gt; &lt;UNTN GS&gt;<br>&lt;/COL&gt; (Current amount: &lt;HAVE GS&gt;)<br>One of the following Crests will be inherited: | 要銷毀珠寶，透過&lt;COL ffdc78&gt;黃金石的繼承&lt;/COL&gt;<br>將紋章繼承至所選欄位嗎？<br>珠寶：&lt;VAL&gt;<br>繼承成功率：&lt;VAL&gt;％<br>繼承失敗時：&lt;COL ffdc78&gt;珠寶不會消失&lt;/COL&gt;<br>將消耗&lt;COL ffdc78&gt;&lt;UNTN GS&gt; &lt;VAL GS&gt;&lt;/COL&gt;（持有數：&lt;HAVE GS&gt;）<br>將繼承下列紋章之一。 |
| 399 `job_emblem.gmd` `relic_point_name` | RELIC POINTS | RELIC POINTS | 遺物點數 |
| 425 `job_emblem.gmd` `relic_crest_confirm_gs` | ジュエリーを破壊して選択したスロットに<br>クレストを&lt;COL ffdc78&gt;黄金石継承&lt;/COL&gt;しますか？<br>ジュエリー：&lt;VAL&gt;<br>継承成功率：&lt;VAL&gt;％<br>継承失敗時：&lt;COL ffdc78&gt;失敗してもジュエリーは失われません&lt;/COL&gt;<br>&lt;COL ffdc78&gt;&lt;UNTN GS&gt; &lt;VAL GS&gt;&lt;/COL&gt;を消費します（所持数：&lt;HAVE GS&gt;）<br>以下のいずれかのクレストが継承されます | Do you want to Augment a Crest onto the selected<br>slot by destroying the jewelry?<br>Jewelry: &lt;VAL&gt;<br>Augmentation Success Rate: &lt;VAL&gt;％<br>In case of failure: &lt;COL ffdc78&gt;The jewelry will<br>not be lost&lt;/COL&gt;<br>&lt;COL ffdc78&gt;You will consume &lt;VAL GS&gt; &lt;UNTN GS&gt;<br>&lt;/COL&gt; (Current amount: &lt;HAVE GS&gt;)<br>One of the following Crests will be inherited: | 要銷毀珠寶，透過&lt;COL ffdc78&gt;黃金石的繼承&lt;/COL&gt;<br>將紋章繼承至所選欄位嗎？<br>珠寶：&lt;VAL&gt;<br>繼承成功率：&lt;VAL&gt;％<br>繼承失敗時：&lt;COL ffdc78&gt;珠寶不會消失&lt;/COL&gt;<br>將消耗&lt;COL ffdc78&gt;&lt;UNTN GS&gt; &lt;VAL GS&gt;&lt;/COL&gt;（持有數：&lt;HAVE GS&gt;）<br>將繼承下列紋章之一。 |

### 成就

| 行 / GMD 标识 | JP | EN | 繁中 |
| --- | --- | --- | --- |
| 007 `achievement_name.gmd` `ACHIEVEMENT_NAME_4001` | ハードコアファイター | Hardcore Fighter | 硬核戰士 |
| 016 `achievement_name.gmd` `ACHIEVEMENT_NAME_4010` | ハードコアスピリットランサー | Hardcore Spirit Lancer | 硬核霊槍手 |
| 018 `achievement_name.gmd` `ACHIEVEMENT_NAME_4012` | レスタニアの覇者 | Master of Lestania | 雷斯塔尼亞的霸者 |
| 019 `achievement_name.gmd` `ACHIEVEMENT_NAME_4013` | ハイドラスレイヤー | Hydra Slayer | 九頭蛇殺手 |
| 175 `achievement_info.gmd` `ACHIEVEMENT_INFO_4011` | ハードコアモードでハイセプターのレベルを95にする | Reach Lv 95 as High Scepter in Hardcore Mode | 在硬核模式中以魔法劍士達到Lv.95 |
| 184 `achievement_info.gmd` `ACHIEVEMENT_INFO_4020` | ビターブラックメイズ3.0で<br>10000フロアを踏破する | Clear 10000 floors<br>in Bitterblack Maze 3.0 | 在黒咒迷宮 3.0<br>通過10000層 |

### 任务

| 行 / GMD 标识 | JP | EN | 繁中 |
| --- | --- | --- | --- |
| 002 `quest_examine_q60301056.gmd` `#0` | 見たこともない不思議な雰囲気の「閃きの果実」を貰った | Received a [Fruit of Inspiration] with a<br>never before seen, strange aura. | 獲得了散發著從未見過的奇異氣息的「閃電果實」。 |
| 210 `q50902002_00.gmd` `q50902002_00_43` | 進撃の巨人とのコラボ！<br>古き地に巨人たちがうろつく<br>調査兵団のように戦い、報酬を手に入れよ | A collaboration with Attack on Titan!<br>Giants roam the ancient grounds.<br>Fight like the Survey Corps and<br>earn Survey Corps Tokens. | 與進擊的巨人的連動活動！<br>巨人正在古老的土地上徘徊。<br>像調查兵團一樣戰鬥，取得報酬吧！ |
| 237 `q50902005_00.gmd` `q50902005_00_48` | オーバーロードとのコラボ！<br>歪んだ礎からスカージが現れた<br>討伐して純黒の玉を手に入れよ | A collaboration with Overlord!<br>The Scourge rises from the corrupted<br>foundation. Defeat it and claim<br>Pure Black Jade. | 與OVERLORD的連動活動！<br>災厄從扭曲的基石出現了。<br>討伐災厄，取得純黒翡翠吧！ |
| 253 `q50902007.gmd` `#1` | リズは西、エリオットは東だ　俺は南を相手にする | リズは西、エリオットは東だ　俺は南を相手にする | 利茲負責西邊，艾略特負責東邊，我對付南邊。 |
| 278 `q50902010_00.gmd` `q50902010_00_80` | パジャマでのコラボイベント！<br>ズールが目覚めた<br>討伐して報酬を手に入れよ | A cozy collaboration event!<br>Zuhl has awakened. Defeat him in your<br>finest sleepwear and claim<br>the rewards. | 穿著睡衣參加連動活動！<br>祖魯甦醒了。<br>討伐祖魯，取得報酬吧！ |
| 314 `q60399003.gmd` `#11` | 最後まで辿り着くと、層ごとの竜の印と<br>封印された箱が手に入ります<br>黒呪のディードボックス、最果てのディードボックス…… | Reach the end and you receive Dragon Marks<br>for every floor, along with sealed boxes:<br>the Deed Box, the Chest of the Farthest End... | 抵達終點時，可取得各層的龍之印<br>和封印的寶箱：<br>黒咒死亡匣子、最後的死亡盒子…… |

## 验收命令和实际输出

```text
> python tools\build_server_texts_zh_hant.py
465/465 | 0 越界 | 0 标签不一致 | 0 空译文
BOM、表头、ID/JP/EN 原始字节及记录换行全部一致
item_info 原汉化最大行宽 72（半角单位），0 超宽
日英格式序列不同 95 行（其中运行时标签 7 行），按日文校验
输出 tools\supplement_data\server_texts_zh_hant\server_texts.csv
退出码 0
```

```text
> python tools\build_supplement_mod.py --validate-only --batches a,b,c,d,e,f,g,h
Batches: a,b,c,d,e,f,g,h
Batch A: 359 groups / 359 rows
Batch B: 1221 groups / 1221 rows
Batch C: 192 groups / 192 rows
Batch D: 1494 groups / 2609 rows
Batch E: 264 groups / 264 rows
Batch F: 415 groups / 590 rows
Batch G: 2132 groups / 2954 rows
Batch H: 19192 groups / 20144 rows
Total entries: 25269
Validation: 0 font errors, 0 tag errors, 0 control errors, 0 empty/broken entries, 0 conflicts, 0 duplicates
Expanded CSV rows: 28333
Pack CSV: 1,039 duplicate-Key rows protected; 0 Key leaks, 0 duplicate ReadIndex values.
Font payloads: 3 sets cover 7,269 code points, including 貓 U+8C93.
Font targets: gui_cmn = 1 ARC(s)
Font targets: ddo_font_jpn = 30 ARC(s)
Font targets: ddo_font_jpn_win_9p = 1 ARC(s)
Validation successful; no files written (--validate-only).
退出码 0
```

```text
> python tools\sync_zh_translation.py --verify --pack-only
=== DDON Traditional Chinese Verification ===
[OK] zh-hant-pack.zip (2,653,050 bytes) | 28,333 A-H CSV rows
[OK] Pack CSV: 1,039 duplicate-Key rows protected; 0 Key leaks, 0 duplicate ReadIndex values.
[OK] Manifest: 32 direct font ARCs (1 main, 30 UI, 1 stage); 3,536 GMD ARCs; 3,549 unique ARCs total
[OK] gui_cmn: 8,755 strictly increasing GFD records, TEX 1,048,596 bytes
     lang_cn 55/55, server_locale_han 246/246, base_charset 7,269/7,269, simplified_alias_map 1,486/1,486
[OK] ddo_font_jpn: 8,811 strictly increasing GFD records, TEX 1,048,596 bytes
     lang_cn 55/55, server_locale_han 246/246, base_charset 7,269/7,269, simplified_alias_map 1,486/1,486
[OK] ddo_font_jpn_win_9p: 8,755 strictly increasing GFD records, TEX 1,048,596 bytes
     lang_cn 55/55, server_locale_han 246/246, base_charset 7,269/7,269, simplified_alias_map 1,486/1,486
退出码 0
```

另在临时目录分别加入越界假名、修改占位符、清空译文。三次均退出 1，并保留已通过的成品。对最终 CSV 又用标准 CSV 读取器比对了 465 行前三列和译文数据。
