# P1 試掃與控制標籤複核（2026-12-14）

以 `9c307b9` 的 Revival 補丁為基準。採納指實際修訂，包含依術語表和上下文重譯的項目。序號依輸入檔順序，標籤只計 `tag_mismatch`。

| 來源 | 複核 | 採納 | 排除 | 改動槽位 |
|---|---:|---:|---:|---:|
| static_findings.json | 131 | 92 | 39 | 98 |
| enemy_001 / 002 | 31 | 27 | 4 | 27 |
| simple_com_001 / 002 | 72 | 71 | 1 | 71 |
| 合計 | 234 | 190 | 44 | 196 |

以 `csv.reader` 取上游繁中 CSV 第 3 欄日文，按 `(ArcPath, GmdPath, ReadIndex)` 比對繁中、英文與 dist，並核對 Key。246 個槽位中 242 個各有一筆上游記錄。其餘 4 個只見於 Batch E（標籤 128–131），保留原語序。英文缺文時依日文和同類欄位判讀。

新增 D-3995 至 D-4128 共 134 組、140 行，原位修訂 D 3 行、G 24 行、H 29 行。兩組 H 記錄各有兩個索引。196 行均符合 7,269 基礎碼點（換行為控制字元），與 dca32ad 回退 758 行及服務端清單 1,688 行的交集均為 0。24 個重名 Key 槽位 均在包內留空，按 ReadIndex 定位。

## 複核依據

- 保留日文原欄。技能 05 的兩條確認分支各補最末的 `</KEYM>`。教程 238 捨棄多餘閉標，317 把結尾開標改為閉標。兩者均有英文佐證。q10320701 只保留一組紅色提示。以上五處按完整位置及原標籤序列校驗。教程 29 沿用日英一致的手把專用段落，只修正按鍵名。
- Batch G 沿用原有修復順序。插入缺失標籤時記錄補入前偏移及左側原文，還原後逐一核對完整日文序列。G-1821 只改譯文，沿用術語表的「異界転移」。
- 討伐成就支持「大樹人」「卡托布雷帕斯」「變異祖爾」，素材說明支持「大哥布林」，「紅祖爾」依術語表與「惡魔紅祖爾」。Burned Ent 依英文及素材炭化描述取「焦黑樹人」。Break 採教程 306 的「崩潰狀態」。字形僅處理本批候選，不替換固定詞中的「黒」「徳」「転」。

## 標籤排除明細

| 條數 | GMD 檔名與 ReadIndex | 理由 |
|---:|---|---|
| 1 | `ability_info#486` | 日文缺閉標，中文與英文均已閉合，六個副本全保留 |
| 1 | `tutorial_guide_step169#1` | 原文孤立 `</KEYM>` 已由 G-1975 移除，保留共用迴避鍵 |
| 6 | `bbi_situation_res#5`、`BtlContentReset_res#4`、`BtlContentReset_res#5`、`BtlContentReset_res#6`、`BtlContentReset_res#16`、`common_dialog#561` | 六位十六進位色值相同，僅字母大小寫不同 |
| 7 | `system_log#255`、`q10320601#89`、`q22018040#6`、`q60301058_00#4`、`q60301059_00#5`、`q60399006_00#5`、`q60399006_00#9` | 中文語序調整，具名標籤及參數完整 |
| 18 | `q21014003#4`、`q21014003#5`、`q21014004#3`、`q21014005#1`、`q21015005#1`、`q21015023#17`、`q21016005#1`、`q21017003#3`、`q21017003#4`、`q00020210_00#2`、`q20080001_00#4`、`q21016005_00#4`、`q22018007_00#4`、`q22018007_00#5`、`q22018007_00#6`、`q60200101_00#2`、`q60300203_00#0`、`q60301005_00#0` | 字面數量、時段、地名或標題序號，沒有控制參數缺失 |
| 4 | `q60200019#9`、`q60200019#10`、`q60200025#12`、`q60200025#15` | 日文尖括號內為口令、動作名或選單項，中文已譯為正文 |
| 2 | `q60215003_00#2`、`q60215003_00#5` | 日文 NPC 號前多一空格，中文與英文均為單空格 |

## 多份 ARC 核對

- `ability_info#486`（保留） `\ui\uGUICharacter.arc`、`\ui\uGUIDogmaOrb.arc`、`\ui\uGUIJobMaster.arc`、`\ui\uGUIJobOrbTree.arc`、`\ui\uGUIPopDetail01.arc`、`\ui\uGUIPopSkillInfo.arc`
- `character_edit#24`（修訂） `\ui\uGUICharacterEdit.arc`、`\ui\uGUICharacterEditDialog.arc`
- `item_strage_box#93`（修訂） `\ui\uGUIItem01.arc`、`\ui\uGUIPPShop.arc`、`\ui\uGUIShop.arc`
- `pawn_expedition#19`（修訂） `\ui\uGUIAreaMaster.arc`、`\ui\uGUIPawnExpedition.arc`、`\ui\uGUIPawnExpeditionResult.arc`、`\ui\uGUIPopBuffBonus.arc`
- `q00020210_00#2`（保留） `\quest\q00020210.arc`、`\ui\history\history_data_001.arc`

## 標籤修訂清單

以下省略 .gmd 副檔名。任務欄位 LQIM、LQEM、LQVA 分別為物品、敵人和數量。數量依日文保留動態值，調整相鄰語句以免把數量寫成地點、敵名或固定值。

| 序 | 檔名與索引 | Batch | 修訂 |
|---:|---|---|---|
| 1 | `area16_rank_reward#12` | D-3995 | `刪除重複的 <SPOT 944>，各地點保留一次` |
| 3 | `custom_skill_info_08#3` | D-3996 | `補段末 </COL>` |
| 4 | `custom_skill_info_09#7` | G-1928 | `補段末 </COL>` |
| 5 | `normal_skill_command_05#2` | D-3997 | `修正 <KCATTCK2>，分開選擇與確認的手把、鍵鼠分支，補兩個 </KEYM>` |
| 6 | `normal_skill_command_05#3` | D-3998 | `修正 <KCATTCK2>，分開選擇與確認的手把、鍵鼠分支，補兩個 </KEYM>` |
| 7 | `normal_skill_command_11#3` | D-3999 | `<KCATTCK1> → <KC ATTACK1>` |
| 8 | `tutorial_guide_step128#2` | G-1973 | `在囚禁說明後補 </COL>` |
| 10 | `tutorial_guide_step214#0` | D-1468 | `還原 <KC WEAPON_MAIN>、<KC HOLD_BOW>` |
| 11 | `tutorial_guide_step224#1` | D-4000 | `補 <KC UI_GAME_MENU>、<KC UI_SC_COMMU>` |
| 12 | `tutorial_guide_step233#0` | D-4001 | `補段末 </COL>` |
| 13 | `tutorial_guide_step237#0` | G-1983 | `補段末 </COL>` |
| 14 | `tutorial_guide_step238#0` | D-4002 | `還原區域等級標示，補段末 </COL>，不複製日文多出的閉標` |
| 15 | `tutorial_guide_step24#1` | D-4003 | `<KC UI_MAP_ZOOME_OUT> → <KC UI_MAP_ZOOM_OUT>` |
| 16 | `tutorial_guide_step240#0` | D-4004 | `刪除「可以挑戰」前重複的色標` |
| 17 | `tutorial_guide_step250#0` | G-1987 | `補段末 </COL>` |
| 18 | `tutorial_guide_step27#0` | G-1989 | `<COL ffddc78> → <COL ffdc78>` |
| 19 | `tutorial_guide_step29#1` | D-4005 | `修正 UI_SC_MULTI_LEFT、MULTI_UP、MULTI_PAGE_R` |
| 20 | `tutorial_guide_step29#2` | D-4006 | `修正 UI_SC_COMMU3、COMMU4、COMMU8` |
| 21 | `tutorial_guide_step317#0` | D-4007 | `按英版補氏族點數段開標，末尾錯置開標改為 </COL>` |
| 22 | `tutorial_guide_step32#0` | H-18724 | `在任務布告欄後補 </COL>` |
| 23 | `tutorial_guide_step334#2` | G-1995 | `在自動防禦效果後補 </COL>` |
| 24 | `tutorial_guide_step337#0` | G-1998 | `<COL fftdc78> → <COL ffdc78>` |
| 25 | `tutorial_guide_step348#1` | D-4008 | `<COL ffdc68> → <COL ffdc78>` |
| 26 | `tutorial_guide_step353#1` | D-4009 | `補段末 </COL>` |
| 27 | `tutorial_guide_step369#1` | G-2003 | `補體力限制的開標` |
| 28 | `tutorial_guide_step370#0` | D-4010 | `補破壞所有戰甲的開標` |
| 29 | `tutorial_guide_step374#0` | D-4011 | `補掩蔽、避開監視、移動信號三個開標` |
| 30 | `tutorial_guide_step374#3` | G-2005 | `補段末 </COL>` |
| 31 | `tutorial_guide_step376#1` | H-18756 | `<COL ffdc77> → <COL ffdc78>` |
| 32 | `tutorial_guide_step378#0` | D-4012 | `移回搭話開標並閉合` |
| 33 | `tutorial_guide_step378#1` | D-4013 | `帳篷外開標改閉標，ffdc79 改 ffdc78` |
| 34 | `tutorial_guide_step39#1` | H-18761 | `<KC UI_MINIMAMP> → <KC UI_MINIMAP>` |
| 35 | `tutorial_guide_step391#0` | D-4014 | `補可操作物色標對、紋章閉標` |
| 36 | `tutorial_guide_step411#0` | D-4015 | `補段末 </COL>` |
| 37 | `tutorial_guide_step411#2` | D-4016 | `補段末 </COL>` |
| 38 | `tutorial_guide_step42#1` | D-1029 | `移除世界任務資訊前的重複開標` |
| 39 | `tutorial_guide_step42#2` | G-2017 | `補段末 </COL>` |
| 40 | `tutorial_guide_step426#0` | D-4017 | `還原首次異變色標對和大龍晶閉標` |
| 41 | `tutorial_guide_step428#0` | G-2020 | `補每次增加、上限、死亡、失敗四個閉標` |
| 42 | `tutorial_guide_step43#0` | D-4018 | `補段末 </COL>` |
| 43 | `tutorial_guide_step435#0` | H-18780 | `定位對黒龍標題並閉合` |
| 44 | `tutorial_guide_step439#3` | D-4019 | `還原 DP 與解鎖條件色標對` |
| 45 | `tutorial_guide_step440#0` | D-4020 | `<COL ffddc78> → <COL ffdc78>` |
| 46 | `tutorial_guide_step46#1` | D-4021 | `補段末 </COL>` |
| 47 | `tutorial_guide_step80#0` | D-4022 | `<KCSHOT> → <KC SHOOT>` |
| 53 | `character_edit#24` | D-4023 | `輸入成功沿用日英 A39A70，避免顯示錯誤紅色` |
| 55 | `hud#40` | D-4024 | `還原 <UNIT R> 大小寫` |
| 56 | `hud#43` | D-4025 | `還原 <ICON MOUSE> 大小寫` |
| 57 | `hud#45` | D-4026 | `還原 <UNIT G> 大小寫` |
| 58 | `item_strage_box#93` | D-4027 | `<COL ffddc78> → <COL ffdc78>` |
| 59 | `myroom#30` | D-4028 | `補黃金石即時培育開標` |
| 60 | `myroom#49` | H-19004 | `補立即培育閉標` |
| 61 | `pawn_expedition#19` | D-4029 | `補稀有道具開標` |
| 63 | `evidence_info#2` | D-4030 | `補回截斷的證詞與 <NPC 691>` |
| 64 | `evidence_info#9` | D-4031 | `補回截斷的證詞與 <NPC 586>` |
| 65 | `ev000#124` | H-01023 | `在證據後補 </COL>` |
| 66 | `skill_info#12` | D-4032 | `補段末 </COL>` |
| 67 | `persona02#10` | H-07101 | `補道具名、數量及兩組 b92828 色標` |
| 68 | `persona04#71` | H-07152 | `還原第三個 <VAL> 頻率值` |
| 69 | `persona04#79` | H-07152 | `還原第三個 <VAL> 頻率值` |
| 70 | `q10300203#11` | G-0912 | `補巨大木材色標對` |
| 71 | `q10310302#76` | H-10424 | `移除「的」前多出的色標` |
| 72 | `q10310302#84` | H-10424 | `移除「的」前多出的色標` |
| 73 | `q10310302#90` | D-4033 | `補觀察變化色標對` |
| 74 | `q10320201#91` | D-4034 | `補夜間勸誘色標對` |
| 76 | `q10320601#219` | H-11139 | `補侯爵 <NPC 681>` |
| 77 | `q10320701#9` | D-4035 | `補戰力提示色標對，略去日文末尾多餘開標` |
| 88 | `q60000008#8` | D-4036 | `還原手把文字，第二個 <KEYM> 改為 </KEYM>` |
| 99 | `q40000054_00#1` | D-4037 | `還原動態欄位 · <LQIM><LQVA>` |
| 100 | `q40000061_00#1` | H-18236 | `數量不是地點，恢復敵名後接數量 · <LQEM><LQVA>` |
| 101 | `q40000074_00#1` | G-1687 | `還原動態欄位 · <LQIM><LQVA>` |
| 102 | `q40000096_00#1` | H-18260 | `還原動態欄位 · <LQIM><LQVA>` |
| 103 | `q40000112_00#1` | G-1692 | `還原動態欄位 · <LQIM><LQVA>` |
| 104 | `q40000137_00#1` | H-18279 | `還原動態欄位 · <LQIM><LQVA>` |
| 105 | `q40000210_00#1` | D-0977 | `刪除誤作主語的重複數量 · <LQEM><LQVA>` |
| 106 | `q40000222_00#1` | H-18323 | `刪除誤作敵名的重複數量 · <LQEM><LQVA>` |
| 107 | `q40000285_00#1` | H-18354 | `數量修飾討伐目標，恢復敵名後接數量 · <LQEM><LQVA>` |
| 108 | `q40200001_00#1` | D-4038 | `還原動態欄位 · <LQEM><LQVA>` |
| 109 | `q40200012_00#1` | G-1712 | `還原動態欄位 · <LQIM><LQVA>` |
| 110 | `q40200023_00#1` | D-4039 | `還原動態欄位 · <LQEM><LQVA>` |
| 111 | `q40200028_00#1` | H-18376 | `還原動態欄位 · <LQEM><LQVA>` |
| 112 | `q40200108_00#1` | G-1727 | `還原動態欄位 · <LQVA><LQEM>` |
| 113 | `q40200117_00#1` | G-1730 | `還原動態欄位 · <LQIM><LQVA>` |
| 114 | `q40200134_00#1` | G-1735 | `還原動態欄位 · <LQIM><LQVA>` |
| 115 | `q40200150_00#1` | D-4040 | `還原動態欄位 · <LQEM><LQVA>` |
| 116 | `q40200157_00#1` | D-4041 | `還原動態欄位 · <LQIM><LQVA>` |
| 117 | `q40300020_00#1` | G-1750 | `還原動態欄位 · <LQIM><LQVA>` |
| 118 | `q40300023_00#1` | G-1751 | `還原動態欄位 · <LQEM><LQVA>` |
| 119 | `q40300053_00#1` | G-1754 | `還原動態欄位 · <LQIM><LQVA>` |
| 120 | `q40300107_00#1` | D-4042 | `移除臆填的狗，恢復敵名和數量 · <LQEM><LQVA>` |
| 121 | `q40300113_00#1` | G-1764 | `還原動態欄位 · <LQIM><LQVA>` |
| 122 | `q40300139_00#1` | G-1767 | `還原動態欄位 · <LQIM><LQVA>` |

## P1 逐條結果

四條敵名受 dca32ad 保護。High Orb (HO) 同時受術語表和 H-18650 定稿保護。下表按 enemy_001、enemy_002、simple_com_001、simple_com_002 排列。

| 序 | 檔名與索引 | 日文 | 原譯 | 定稿或排除原因 | Batch |
|---:|---|---|---|---|---|
| 1 | `enemy_name#13` | オークバトラー | 獸人戰斗者 | 保留（回退保護） | 上游 |
| 2 | `enemy_name#74` | グランエント | 守衛樹人 | 大樹人 | D-4043 |
| 3 | `enemy_name#85` | コカトリス | 鶏蛇 | 雞蛇 | D-4044 |
| 4 | `enemy_name#88` | ブラックグリフィン | 黒色獅鷲 | 黑色獅鷲 | D-4045 |
| 5 | `enemy_name#119` | ポーンファイター | 随從戰士 | 保留（回退保護） | 上游 |
| 6 | `enemy_name#120` | ポーンシーカー | 随從追蹤者 | 保留（回退保護） | 上游 |
| 7 | `enemy_name#125` | ポーンウォリアー | 随從鬥士 | 保留（回退保護） | 上游 |
| 8 | `enemy_name#182` | グリーンガーディアン | 緑色守護者 | 綠色守護者 | D-4046 |
| 9 | `enemy_name#213` | ヨロイムシ | 尤羅伊姆西 | 鎧甲蟲 | D-4047 |
| 10 | `enemy_name#229` | マンドラゴラ | 曼徳拉草 | 曼德拉草 | D-4048 |
| 11 | `enemy_name#238` | イービルアイ | 邪悪之眼 | 邪惡之眼 | D-4049 |
| 12 | `enemy_name#250` | 狂侵デーモン | 狂侵悪魔 | 狂侵惡魔 | D-4050 |
| 13 | `enemy_name#251` | ニワトリ | 鶏 | 雞 | D-4051 |
| 14 | `enemy_name#255` | アルタード・ズール | 祖魯.墮天 | 變異祖爾 | D-4052 |
| 15 | `enemy_name#257` | 黒騎士 | 黒騎士 | 黑騎士 | D-4053 |
| 16 | `enemy_name#291` | 祈りの竜晶 | 祈祷的龍晶 | 祈禱的龍晶 | D-4054 |
| 17 | `enemy_name#294` | 黒騎士・幻影 | 黒騎士·幻影 | 黑騎士·幻影 | D-4055 |
| 18 | `enemy_name#298` | グレーターゴブリン | 偉大哥布林 | 大哥布林 | D-4056 |
| 19 | `enemy_name#313` | ハバネロ | 哈瓦内羅 | 哈瓦內羅 | D-4057 |
| 20 | `enemy_name#314` | バーンドエント | 邦徳恩特 | 焦黑樹人 | D-4058 |
| 21 | `enemy_name#329` | カトブレパス | 卡特布雷通行證 | 卡托布雷帕斯 | D-4059 |
| 22 | `enemy_name#343` | 悪しき竜 | 悪龍 | 惡龍 | D-4060 |
| 23 | `enemy_name#350` | レッドズール | 紅牛 | 紅祖爾 | D-4061 |
| 24 | `enemy_name#357` | メガド護衛兵 | 梅加徳護衛隊 | 梅加德護衛兵 | D-4062 |
| 25 | `enemy_name#361` | 悪しき竜 | 悪龍 | 惡龍 | D-4063 |
| 26 | `enemy_name#374` | 黒竜の覚者 | 黒龍的覺者 | 黑龍的覺者 | D-4064 |
| 27 | `enemy_name#378` | 黒竜 | 黒龍 | 黑龍 | D-4065 |
| 28 | `enemy_name#385` | 暗黒の竜晶 | 黒暗的龍晶 | 黑暗的龍晶 | D-4066 |
| 29 | `enemy_name#387` | 強い闇を放つ暗黒竜晶 | 釋放強烈黒暗的暗黒龍晶 | 釋放強烈黑暗的暗黑龍晶 | D-4067 |
| 30 | `enemy_name#390` | 黒竜イベント用 | 黒龍活動用 | 黑龍活動用 | D-4068 |
| 31 | `enemy_name#393` | 黒剣 | 黒劍 | 黑劍 | D-4069 |
| 32 | `chat_com_category#3` | 説明 | 説明 | 說明 | D-4070 |
| 33 | `chat_com_text_01#4` | こんばんは | 晩上好 | 晚上好 | D-4071 |
| 34 | `chat_com_text_01#5` | おやすみなさい | 晩安 | 晚安 | D-4072 |
| 35 | `chat_com_text_02#1` | どちらですか？ | 在何處？ | 哪一個？ | D-4073 |
| 36 | `chat_com_text_02#5` | いくつですか？ | 幾歲了？ | 有幾個？ | D-4074 |
| 37 | `chat_com_text_02#13` | 助けはいりますか？ | 需要幇助嗎？ | 需要幫助嗎？ | H-18609 |
| 38 | `chat_com_text_02#20` | どのジョブを持っていますか？ | 你有何些職業？ | 你有哪些職業？ | H-18602 |
| 39 | `chat_com_text_02#21` | 他にどのジョブができますか？ | 你還能做何些職業？ | 你還能用哪些職業？ | H-18608 |
| 40 | `chat_com_text_03#9` | せっかくですが遠慮します | 難得有機會，我就不客氣了。 | 謝謝你的好意，還是不用了。 | D-4075 |
| 41 | `chat_com_text_03#12` | えっ！？ | 納呢！？ | 咦！？ | D-4076 |
| 42 | `chat_com_text_03#24` | いいですね！ | 好吧！ | 真不錯！ | D-4077 |
| 43 | `chat_com_text_04#13` | 経験値が欲しいです | 我想要經驗値。 | 我想要經驗值。 | D-4078 |
| 44 | `chat_com_text_04#14` | 間違えました | 我説錯了。 | 我弄錯了。 | D-4079 |
| 45 | `chat_com_text_04#21` | リム転移します | 我要進行傳送了。 | 我要進行異界転移了。 | G-1821 |
| 46 | `chat_com_text_04#28` | 離脱します！ | 我要脱離了！ | 我要脫離了！ | D-4080 |
| 47 | `chat_com_text_05#6` | 入れてください | 請讓我進去。 | 請讓我加入。 | D-4081 |
| 48 | `chat_com_text_05#10` | 手伝ってください | 請幇幇忙。 | 請幫幫忙。 | D-4082 |
| 49 | `chat_com_text_05#15` | 近距離アタッカー | 近距離攻撃者 | 近戰攻擊者 | D-4083 |
| 50 | `chat_com_text_05#16` | 遠距離アタッカー | 遠程攻撃者 | 遠程攻擊者 | D-4084 |
| 51 | `chat_com_text_05#19` | 魔法攻撃役 | 魔法攻撃角色 | 魔法攻擊角色 | D-4085 |
| 52 | `chat_com_text_05#21` | ソロ | 獨奏 | 單人 | D-4086 |
| 53 | `chat_com_text_05#23` | ポーンを参加させます | 讓随從參與 | 讓隨從參與 | D-4087 |
| 54 | `chat_com_text_05#24` | リーダーを変更します | 更改領導者 | 更改隊長 | D-4088 |
| 55 | `chat_com_text_06#11` | いまだ、攻撃を！ | 現在，繼續攻撃！ | 就是現在，攻擊！ | D-4089 |
| 56 | `chat_com_text_06#12` | いまこそ、攻撃を！ | 現在正是發動攻撃的時候！ | 現在正是進攻的時候！ | D-4090 |
| 57 | `chat_com_text_06#19` | 全力で攻撃！ | 全力攻撃！ | 全力攻擊！ | D-4091 |
| 58 | `chat_com_text_06#23` | 攻撃しないでください | 請不要攻撃 | 請不要攻擊 | D-4092 |
| 59 | `chat_com_text_06#29` | なくなりました | 消失了。 | 用完了。 | D-4093 |
| 60 | `chat_com_text_06#50` | エンチャントを頼む！ | 請施加魔法！ | 請幫我附魔！ | D-4094 |
| 61 | `chat_com_text_06#51` | エンチャントをお願い！ | 請施加魔法！ | 拜託幫我附魔！ | D-4095 |
| 62 | `chat_com_text_06#73` | スローにする！ | 放慢節奏！ | 我要讓敵人減速！ | D-4096 |
| 63 | `chat_com_text_06#75` | 眠らせる！ | 我要讓你睡着！ | 讓敵人睡著！ | H-18638 |
| 64 | `chat_com_text_06#76` | 眠らせます！ | 我要讓你睡着！ | 我來讓敵人睡著！ | H-18637 |
| 65 | `chat_com_text_06#79` | 状態異常にする！ | 使状態異常！ | 讓敵人陷入異常狀態！ | D-4097 |
| 66 | `chat_com_text_06#80` | 状態異常にします！ | 我要讓状態變得異常！ | 我來讓敵人陷入異常狀態！ | D-4098 |
| 67 | `chat_com_text_06#81` | 弱点を攻撃してくれ！ | 攻撃弱點！ | 攻擊弱點！ | D-4099 |
| 68 | `chat_com_text_06#82` | 弱点を攻撃して！ | 攻撃弱點！ | 攻擊弱點！ | D-4100 |
| 69 | `chat_com_text_06#87` | 弱点を出そう！ | 讓我們找出弱點！ | 讓弱點露出來吧！ | D-4101 |
| 70 | `chat_com_text_06#89` | 弱点を攻撃しよう！ | 攻撃弱點吧！ | 攻擊弱點吧！ | H-18634 |
| 71 | `chat_com_text_06#96` | おきろ！ | 喫吧！ | 快起來！ | H-18620 |
| 72 | `chat_com_text_06#98` | トドメだ！ | 要給他致命一撃！ | 給它最後一擊！ | D-4102 |
| 73 | `chat_com_text_07#12` | ハイオーブ集め行こう！ | 一起去收集High Orb (HO)吧！ | 保留（High Orb 定稿） | H-18650 |
| 74 | `chat_com_text_07#16` | 回復してくるね | 恢復過來了呢。 | 我去恢復一下。 | D-4103 |
| 75 | `chat_com_text_07#20` | おともします！ | 我也是！ | 我也一起去！ | D-4104 |
| 76 | `chat_com_text_07#27` | 決めポーズいくよ、せーの！ | 我要擺決定性姿勢了，一號！ | 擺好招牌姿勢，預備！ | D-4105 |
| 77 | `chat_com_text_07#30` | いち、にの、さんはい！ | 一、二、之、先生！ | 一、二、三，開始！ | D-4106 |
| 78 | `chat_com_text_07#33` | ハイ、チーズ！ | 嗨，奶酪！ | 來，說「茄子」！ | D-4107 |
| 79 | `chat_com_text_07#34` | よろこんで！ | 我很高興！ | 我很樂意！ | D-4108 |
| 80 | `chat_com_text_07#48` | ふっかーつ！！ | 哈哈哈！！ | 復活啦！！ | D-4109 |
| 81 | `chat_com_text_07#50` | 流れ変わった？ | 改變主意了？ | 局勢變了？ | D-4110 |
| 82 | `chat_com_text_07#65` | トリックオアトリート！ | 詭計競技！ | 不給糖就搗蛋！ | D-4111 |
| 83 | `chat_com_text_08#7` | 弱点は聖！ | 弱點是神聖的！ | 弱點是聖屬性！ | D-4112 |
| 84 | `chat_com_text_08#8` | 闇が弱点だ！ | 黒暗是弱點！ | 暗屬性是弱點！ | D-4113 |
| 85 | `chat_com_text_08#9` | 弱点は闇！ | 弱點是黒暗！ | 弱點是暗屬性！ | D-4114 |
| 86 | `chat_com_text_08#22` | 黄金化が有効だ！ | 黄金化有效！ | 黃金化有效！ | D-4115 |
| 87 | `chat_com_text_08#23` | 黄金化が有効よ！ | 黄金化有效！ | 黃金化有效！ | D-4116 |
| 88 | `chat_com_text_08#26` | ブレイクを狙おう！ | 讓我們瞄準爆款吧！ | 讓敵人陷入崩潰狀態！ | H-18659 |
| 89 | `chat_com_text_08#27` | ブレイクを狙いましょう！ | 瞄準突破口吧！ | 一起讓敵人陷入崩潰狀態吧！ | H-18658 |
| 90 | `chat_com_text_08#28` | 吹き飛ばし力の高い技が有効だ！ | 高爆發力的技能有效！ | 擊飛力高的技能有效！ | D-4117 |
| 91 | `chat_com_text_08#29` | 吹き飛ばし力の高い技が有効よ！ | 高爆發力的技能有效哦！ | 擊飛力高的技能很有效哦！ | D-4118 |
| 92 | `chat_com_text_08#30` | 侵食核を潰そう！ | 撃潰侵蝕核心！ | 擊破侵蝕核心！ | D-4119 |
| 93 | `chat_com_text_08#31` | 侵食核を潰しましょう！ | 撃潰侵蝕核吧！ | 擊破侵蝕核心吧！ | H-18660 |
| 94 | `chat_com_text_08#34` | コアを出す！ | 拿出核心！ | 讓核心露出來！ | D-4120 |
| 95 | `chat_com_text_08#35` | コア、出します！ | 核心，要出來了！ | 我來讓核心露出來！ | D-4121 |
| 96 | `chat_com_text_08#36` | コアを叩こう！ | 撃中核心！ | 攻擊核心吧！ | D-4122 |
| 97 | `chat_com_text_08#37` | コアを叩きましょう！ | 讓我們敲響核心吧！ | 一起攻擊核心吧！ | H-18657 |
| 98 | `chat_com_text_08#47` | 絶対に許さん | 絶對不允許 | 絕不原諒！ | D-4123 |
| 99 | `chat_com_text_08#57` | これより生死の検分に入る！ | 現在開始生死檢察！ | 現在開始生死考驗！ | D-4124 |
| 100 | `chat_com_text_08#64` | 大砲をこわそう！ | 大炮要壞了！ | 摧毀大炮吧！ | D-4125 |
| 101 | `chat_com_text_08#66` | 開門した！　全員突撃！ | 開門了！全體突撃！ | 開門了！全體突擊！ | D-4126 |
| 102 | `chat_com_text_08#67` | 開門したわ！　全員突撃！ | 開門了！全體突撃！ | 開門了！全體突擊！ | D-4127 |
| 103 | `chat_com_text_08#74` | 流れが悪い、反撃！ | 流程不對，反撃！ | 局勢不利，反擊！ | D-4128 |

## 成品回讀與驗收

與 `9c307b9` 的 dist 逐槽對照，新增 140 行、更新 56 行、刪除 0 行。修改行的日文、索引、路徑、Key（含重名留空規則）均與上游相符。五個輸入檔的 SHA-256 前後相同。若按原掃描器直接比較標籤，131 條中仍有 44 條不同，包含 39 條保留項及上述 5 條日文原文異常。未執行遊戲內測試。

根目錄與 dist 的 Revival ZIP 均為 2,814,819 bytes，SHA-256 為 `8283FFDBB1DCA2A326EECC2436B6B908230E711CA5350A7B4D7130E51742213E`。以下僅將本機絕對路徑改為相對路徑。

### `python tools/build_supplement_mod.py --validate-only`（退出碼 0）

```text
Batches: a,b,c,d,e,f,g,h
Batch A: 359 groups / 359 rows
Batch B: 1221 groups / 1221 rows
Batch C: 192 groups / 192 rows
Batch D: 4077 groups / 8232 rows
Batch E: 291 groups / 291 rows
Batch F: 415 groups / 590 rows
Batch G: 2132 groups / 2954 rows
Batch H: 19192 groups / 20144 rows
Total entries: 27879
Validation: 0 font errors, 0 tag errors, 0 control errors, 0 empty/broken entries, 0 conflicts, 0 duplicates
Expanded CSV rows: 33983
Pack CSV: 1,180 duplicate-Key rows protected; 0 Key leaks, 0 duplicate ReadIndex values.
Font payloads: 3 sets cover 7,269 code points, including 貓 U+8C93.
Font targets: gui_cmn = 1 ARC(s)
Font targets: ddo_font_jpn = 30 ARC(s)
Font targets: ddo_font_jpn_win_9p = 1 ARC(s)
Validation successful; no files written (--validate-only).
```

### `python tools/sync_zh_translation.py --verify --pack-only`（退出碼 0）

```text
=== DDON Traditional Chinese Verification ===
[OK] .\zh-hant-pack.zip (2,814,819 bytes) | 33,983 A-H CSV rows
[OK] Pack CSV: 1,180 duplicate-Key rows protected; 0 Key leaks, 0 duplicate ReadIndex values.
[OK] Manifest: 32 direct font ARCs (1 main, 30 UI, 1 stage); 3,583 GMD ARCs; 3,588 unique ARCs total
[OK] gui_cmn: 8,781 strictly increasing GFD records, TEX 1,048,596 bytes
     lang_cn 55/55, server_locale_han 246/246, base_charset 7,269/7,269, simplified_alias_map 1,512/1,512
[OK] ddo_font_jpn: 8,837 strictly increasing GFD records, TEX 1,048,596 bytes
     lang_cn 55/55, server_locale_han 246/246, base_charset 7,269/7,269, simplified_alias_map 1,512/1,512
[OK] ddo_font_jpn_win_9p: 8,781 strictly increasing GFD records, TEX 1,048,596 bytes
     lang_cn 55/55, server_locale_han 246/246, base_charset 7,269/7,269, simplified_alias_map 1,512/1,512
```

### `python tools/test_translation_regressions.py`（退出碼 0）

```text
......................
----------------------------------------------------------------------
Ran 22 tests in 1.946s

OK
```

### `python tools/verify_job2_translation.py`（退出碼 0）

```text
Font: 7269 code points. Effective cache: 130119 rows / 129118 identities
Font gaps: 849 raw cache rows -> 609 after A-E (602 identities, 148 code points) -> 0 after A-G
A-G: 13839 unique identities; 0 duplicates; F/G overlap assigned to G: 12
F/G: 590 / 2954 rows; 0 empty, 0 controls, 0 font errors, 0 format errors
Exact source token sequence: F 590/590, G 2487/2954; 467 G rows with documented token/label repairs
Mixed residue: 0 unresolved rows; 264 named examples/family identities cleared; shop 13 references across 5 keys
```

### `python tools/verify_server_localization.py`（退出碼 0）

```text
Mapped locations overlaid from dist: 48
Locations: 251 | safe: 214 | held: 6 | unmapped: 53
mapping_zh_hant.json: 214 keys, 0 mapping differences
zh-CN.json (zh-CH): 273 keys, 0 differences, 0 missing glyphs, 0 known mistranslations
```
