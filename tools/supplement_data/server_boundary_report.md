# DDON Revival S3.1 商店、幻化与遗物文本边界

核查对象为本地 DDON Revival S3.1 客户端当前安装及其本地繁中素材。客户端的通用商店操作、遗物强化界面、物品名称和说明、幻化与遗物教程均有可定位的 GMD。当前繁中 Mod 无法通过这些 GMD 替换运行时菜单中的 `Fashion Shop`、`Transmog: Weapons` 或 `Relic Weapons`。后者还有一份可汉化的同名教程。

## 检索范围与结果

| 本地证据 | 检索与结果 |
| --- | --- |
| [server_boundary_audit.json](server_boundary_audit.json) | 使用 `scan_rom_fonts_and_texts.ps1` 和 `Arrowgene.Ddon.Client.dll` 只读遍历 `nativePC\rom` 下 33,830 个 ARC，解包 GMD 并读取 UTF-8 消息块。历史审计及本次复扫均为 0 命中、0 报错。原扫描还匹配了 `Transmog`、单数 `Relic Weapon` 和分隔符后空白变体。另对全部 7,276 个 GMD 和 514 个 GUI 的解包载荷作 ASCII／UTF-8、UTF-16LE／BE 字面量检查，含冒号附近空白变体及 Loading 前缀，0 命中、0 报错。119 个零字节 ARC 无可检索载荷。 |
| [rom_font_audit.json](rom_font_audit.json) 与七个 DLL 提取包 | 全盘识别出 66 个含 GFD 的 ARC。六个商店／遗物 UI 包使用相同的 24px、5 页、7,325 条字库。 `uGUIShopTitle.arc` 使用 22px、1 页、53 条的 `ddo_font_calli109`。其 `ui\00_common\title00.gui` 是标题界面资源，包内共 0 个 GMD。七包合计 9 份 GMD、540 条消息，逐包按 ARC 路径、GMD 路径及 key／读取序号对照。 |
| `DDO.exe` | 在完整 68,260,352 字节中作不区分大小写的 ASCII／UTF-8 字面量和 UTF-16LE／BE 检索。三个完整标题均为 0。单数 `Relic Weapon` 在文件偏移 `0x4113B70` 有 1 处 ASCII 命中，紧邻 UTF-8 `レリックウェポン`。这是一条内置文本，静态证据未定位其显示场景。 |
| `%LOCALAPPDATA%\DdonRevival\custom-texts.json` | 本机本次快照有 1,954 条 `Entries`、0 条 `Archives`。三标题字面量均为 0。全部 1,954 个选择器已回读到当前 ARC 的 GMD，其中 `TUTORIAL_448`、`TUTORIAL_449` 和 38 个 `relic_*` 键通过标识符定位。当前空 `Archives` 数组与项目纪要记录的历史跳包清单属于不同快照。 |
| 上游缓存 `gmd.csv`（`Sapphiratelaemara/DDON-translation`） 与 [Batch A](batch_a_custom_new.json)、[Batch E](batch_e_server_archives.json) | 上游繁中 CSV 的 132,037 条数据行按 CSV 字段读取，原文、译文及定位字段均无三个完整英文标题。Batch A/E 保存了部分 Revival 文本的补译前原文，当前 ARC 已应用不少译文。表中的「原文」取自对应批次或上游原文列，「当前」取自本机 ARC，并与 [补充 GMD CSV](gmd_supplement.csv) 交叉核对。 |

## 服务端下发不可改清单

「不可改」适用于当前繁中 Mod 的 GMD 替换方式。运行时来源按本地静态证据判定，未采集 S3.1 在线封包或服务端配置。以下命中数只计当前安装中的完整英文串。

| 运行时文本 | ARC 文本／DDO.exe／custom-texts.json | 判定依据 |
| --- | --- | --- |
| `Fashion Shop` | 0／0／0 | 时装商店的菜单或标题。通用商店 GMD 只提供固定店型名称及购买、出售、试穿文案。字面量没有可用的本地 GMD 键，按服务端提供的运行时标题处理。 |
| `Transmog: Weapons` | 0／0／0 | 武器幻化分类标题。任务 `q60399004` 的对白确认武器有按当前职业过滤的独立分类，教程确认入口在 Renton 菜单。标题本身无本地 GMD 定位。 |
| `Transmog`（Renton 菜单入口） | 0／0／0 | Batch E 的教程步骤和任务对白明确引用该菜单选项。Batch A 还收录了同名教程标题；翻译教程只覆盖教程。 |
| `Relic Weapons`（运行时菜单或标题） | 0／0／0 | Batch A 的 `TUTORIAL_448` 曾直接使用这个英文标题，Batch E 的教程正文也包含它。两处已汉化，当前 ARC 英文零命中。遗物界面 GMD 的补译前原文与 `DDO.exe` 字面量中另有单数 `Relic Weapon`。本次未定位到用于运行时复数标题的本地键，因此将该位置列入 GMD 替换边界，其确切下发字段待在线确认。 |
| `This server is made possible…`（Loading 提示前缀） | 0／0／0 | 项目共享纪要记录为 Revival 加载阶段下发。只核对可识别前缀，未取得整段提示。 |

同一画面可以同时含两种来源。商店窗口的固定「購買」「試穿」和遗物窗口的强化确认取自客户端 GMD。运行时提供的标题、分类名或动态提示，需要分别按其原文验证。此次没有可核实的其他独立提示原文。

## 客户端可汉化清单

有 key 的消息使用 CSV 的 `Index`，所列数字同时是本机 GMD 的 `ReadIndex`。无 key 的消息使用 `Index=0` 和实际 `ReadIndex=#n`。多行原文中的换行写成 `\n`。

### 七个界面包的覆盖盘点

| ARC（均位于 `nativePC\rom\ui`） | GMD（完整内部路径） | 消息与当前覆盖 |
| --- | --- | --- |
| `uGUIClanShop.arc` | `ui\00_message\clan_shop\clan_shop_lineups.gmd` | 50 条上游覆盖。物品／据点效果使用 `CLAN_SHOP_LINEUP_ID_18` 至 `_67`，读取序号 0–49。 |
| `uGUIClanShop.arc` | `ui\00_message\ui\clan_kyoten.gmd` | 34 条。33 条由上游提供，`CLAN_KYOTEN_MSG_EXT_TITLE` 由补充 CSV 覆盖。 |
| `uGUIGPShopDialog.arc` | `ui\00_message\ui\GPShopDialog_res.gmd` | 35 条上游覆盖，包括黄金石、事件代码及购买历史。 |
| `uGUIJobEmblem.arc` | `ui\00_message\ui\job_emblem.gmd` | 76 条。38 条遗物文本来自 Batch A，37 条职业徽章文本来自 Batch E，`job_emblem_point_name` 由补充 CSV 覆盖。 |
| `uGUIPPShop.arc`、`uGUIShop.arc`、`uGUIShopBuy.arc` | 各有 `ui\00_message\ui\shop.gmd` | 每包 43 条上游覆盖，含通用店型、库存、交易和试穿。 |
| `uGUIPPShop.arc`、`uGUIShop.arc` | 各有 `ui\00_message\ui\item_strage_box.gmd` | 每包 108 条。104 条以上游为准，4 条采用补充 CSV。 |
| `uGUIShopTitle.arc` | 无 GMD | 有 `title00.gui`、贴图及字库。当前包没有可加入 CSV 的标题记录。 |

540 条界面消息均能找到现有上游或补充行，当前 GMD 文本与对应译文一致。部分现有译文仍有英文残留，逐条列于末节。 `custom-texts.json` 中，1,580 个选择器对应现有补充行且本机文本一致。其余 374 个包括 205 条过滤词、135 条命令等 `simple_text` 记录、29 条空物品说明和 5 条标点或占位符，未发现属于这三项功能的待译正文。

### 通用商店、试穿与货币界面

普通商店、PP 商店和购买窗口共享 `ui\00_message\ui\shop.gmd` 的 key。下表适用于 `ui\uGUIShop.arc`、`ui\uGUIPPShop.arc`、`ui\uGUIShopBuy.arc`。两条购买确认的 ARC 内文案有标点差异，见表后。

| Key | Index / ReadIndex | 原文 | 当前 | 覆盖 |
| --- | --- | --- | --- | --- |
| `title_general` | 0 | `よろず屋` | `萬事屋` | 上游 CSV |
| `SHOP_TEXT_PRICE` | 1 | `価格` | `價格` | 上游 CSV |
| `SHOP_TEXT_BUYED` | 5 | `<NAME ITEM>を購入しました` | `已購買<NAME ITEM>` | 上游 CSV |
| `SHOP_TEXT_BUY` | 6 | `購入` | `購買` | 上游 CSV |
| `SHOP_TEXT_SELL` | 7 | `売却` | `出售` | 上游 CSV |
| `SHOP_TEXT_CANCEL` | 8 | `キャンセル` | `取消` | 上游 CSV |
| `SHOP_TEXT_SELECTBUYNUM` | 9 | `購入する個数を入力してください` | `請輸入祢要購買的個數` | 上游 CSV |
| `SHOP_TEXT_SELECTSELLNUM` | 10 | `売却する個数を入力してください` | `請輸入要出售的個數` | 上游 CSV |
| `SHOP_TEXT_ATTENTIONBUY_1` | 11 | `以下の内容で購入します。よろしいですか？\n　アイテム：<VAL>\n　合計個数：<VAL>個\n　購入価格：<VAL>` | `購買内容如下：可以嘛？\n商品：<VAL>\n總件數：<VAL>個別購買價格：<VAL>` | 上游 CSV |
| `SHOP_TEXT_ATTENTIONSELL` | 12 | `以下の内容で売却します。よろしいですか？\n　アイテム：<NAME ITEM>\n　合計個数：<VAL>個\n　売却価格：<VAL GOLD>` | `以下内容出售。可以嘛？\n商品：<NAME ITEM>\n總件數：<VAL>個別出售價格：<VAL GOLD>` | 上游 CSV |
| `SHOP_TEXT_MANNEQUIN` | 13 | `マネキン` | `人偶` | 上游 CSV |
| `SHOP_TEXT_ATTENTIONBUY_ERR` | 14 | `以下の内容で購入します。よろしいですか？\n<COL AA1414>ジョブやレベル、装備状態が合わないため\nこのアイテムを装備することはできません</COL>\n\n　アイテム：<VAL>\n　合計個数：<VAL>個\n　購入価格：<VAL>` | `購買内容如下：可以嘛？\n<COL AA1414>由於職業、等級\n和裝備状態不匹配，無法裝備此道具</COL>\n道具：<VAL>\n總個數：<VAL>個別購買價格：<VAL>` | 上游 CSV |
| `SHOP_TEXT_BTN_GUIDE_SELL` | 15 | `アイテムを売る` | `出售商品` | 上游 CSV |
| `SHOP_TEXT_ITEM` | 16 | `アイテム名` | `物品名稱` | 上游 CSV |
| `SHOP_TEXT_BUG_SELL` | 17 | `アイテムバッグから売却` | `從道具包出售` | 上游 CSV |
| `title_weapon` | 18 | `武具屋` | `武器店` | 上游 CSV |
| `title_item` | 19 | `道具屋` | `道具店` | 上游 CSV |
| `title_material` | 20 | `素材屋` | `材料店` | 上游 CSV |
| `title_orb_enhance_material` | 21 | `オーブ交換：クレスト` | `寶石交換：紋章` | 上游 CSV |
| `title_orb_craft_material` | 22 | `オーブ交換：レア素材` | `寶石交換：稀有材料` | 上游 CSV |
| `heading_sell` | 23 | `売却` | `出售` | 上游 CSV |
| `heading_buy` | 24 | `購入` | `購買` | 上游 CSV |
| `dialog_buy_how_many` | 25 | `いくつ購入しますか？` | `祢會買多少？` | 上游 CSV |
| `dialog_sell_how_many` | 26 | `いくつ売却しますか？` | `祢打算出售多少？` | 上游 CSV |
| `SHOP_TEXT_BUY_TITLE` | 27 | `Buy` | `購買` | 上游 CSV |
| `SHOP_TEXT_BUY_JP` | 28 | `買う` | `買` | 上游 CSV |
| `SHOP_TEXT_EQUIPCHANGE` | 29 | `試着切り替え` | `試穿切換` | 上游 CSV |
| `SHOP_TEXT_PREVIEW` | 30 | `試着` | `試穿` | 上游 CSV |
| `SHOP_TEXT_BTN_GUIDE_BUY` | 31 | `アイテムを買う` | `購買商品` | 上游 CSV |
| `SHOP_TEXT_DIALOG_TRYON` | 32 | `キャラクターを選択してください` | `請選擇角色` | 上游 CSV |
| `SHOP_TEXT_ATTENTIONBUY_BO` | 33 | `以下の内容で購入します。よろしいですか？\n　アイテム：<NAME ITEM>\n　合計個数：<VAL>個\n　購入価格：<VAL BO>` | `購買内容如下：可以嘛？\n商品：<NAME ITEM>\n總件數：<VAL>個別購買價格：<VAL BO>` | 上游 CSV |
| `SHOP_TEXT_CHOOSE_TRY_ON` | 34 | `試着する対象を選択してください` | `請選擇要試穿的物品` | 上游 CSV |
| `SHOP_TEXT_STOCK` | 35 | `在庫数` | `庫存數` | 上游 CSV |
| `SHOP_TEXT_PURCHASED` | 36 | `購入済み` | `已購買` | 上游 CSV |
| `SHOP_TEXT_ATTENTIONPPBUY_1` | 37 | `以下を購入します。よろしいですか？\n　アイテム：<NAME ITEM>\n　合計個数：<VAL>個\n　購入価格：<VAL PP>` | `購買以下商品。可以嘛？\n商品：<NAME ITEM>\n總件數：<VAL>個別購買價格：<VAL PP>` | 上游 CSV |
| `SHOP_TEXT_ATTENTIONPPBUY_2` | 38 | `以下を購入します。よろしいですか？\n　アイテム：<NAME ITEM>\n　購入価格：<VAL PP>` | `購買以下商品。可以嘛？\n商品：<NAME ITEM>\n購買價\n格：<VAL PP>` | 上游 CSV |
| `SHOP_TEXT_ERR_01` | 39 | `対象のジョブでは、まだ購入する権利がありません` | `對象職業尚無購買權` | 上游 CSV |
| `SHOP_TEXT_ERR_02` | 40 | `すでに購入済みです` | `已經購買了` | 上游 CSV |
| `SHOP_TEXT_ERR_03` | 41 | `プレイポイントが足りません` | `遊戲點數不足` | 上游 CSV |
| `SHOP_TEXT_ACHIEVE_NG` | 42 | `条件未達成` | `條件未滿足` | 上游 CSV |

在 `uGUIShop.arc` 中，`SHOP_TEXT_ATTENTIONBUY_ERR`（14）的首行用「購買内容如下。可以嘛？」。`SHOP_TEXT_ATTENTIONBUY_BO`（33）的结尾多了一个逗号和换行。两处均与该 ARC 的上游行一致。

`ui\uGUIClanShop.arc` → `ui\00_message\clan_shop\clan_shop_lineups.gmd`。

| Key | Index / ReadIndex | 原文 | 当前 | 覆盖 |
| --- | --- | --- | --- | --- |
| `CLAN_SHOP_LINEUP_ID_18` | 0 | `クランエンブレムの入ったフラッグを\n掲げられるようになります` | `祢將可以昇起帶有氏族徽章的旗幟。` | 上游 CSV |
| `CLAN_SHOP_LINEUP_ID_52` | 34 | `クラン拠点の内装を\n変更できるようになります` | `可以變更氏族據點内部裝飾了` | 上游 CSV |

`ui\uGUIClanShop.arc` → `ui\00_message\ui\clan_kyoten.gmd`。

| Key | Index / ReadIndex | 原文 | 当前 | 覆盖 |
| --- | --- | --- | --- | --- |
| `CLAN_KYOTEN_MSG_EXT_TITLE` | 1 | `Base Extention` | `據點擴建` | 补充 CSV |
| `CLAN_KYOTEN_MSG_EXT_ITEM` | 2 | `拡張項目` | `擴展項目` | 上游 CSV |
| `CLAN_KYOTEN_MSG_EXT_PRICE` | 3 | `価格` | `價格` | 上游 CSV |
| `CLAN_KYOTEN_MSG_EXT_CONDITION` | 6 | `購入条件` | `購買條件` | 上游 CSV |
| `CLAN_KYOTEN_MSG_EXT_BUY_FUNC_CONFIRM` | 10 | `以下を購入します。よろしいですか？\n　拡張項目：<VAL>\n　購入価格：<VAL CP>` | `購買以下内容。可以嘛？\n擴展項目：<VAL>\n購\n買價格：<VALCP>` | 上游 CSV |
| `CLAN_KYOTEN_MSG_EXT_BUY_BUFF_CONFIRM` | 14 | `以下を購入します。よろしいですか？\n　支援効果：<VAL>\n　購入価格：<VAL CP>` | `購買以下内容。可以嘛？\n支持效果：<VAL>\n購\n買價格：<VALCP>` | 上游 CSV |
| `CLAN_KYOTEN_MSG_EXT_ERR_NOT_ENOUGH_CP` | 19 | `クランポイントが足りません` | `氏族點數不足` | 上游 CSV |
| `CLAN_KYOTEN_MSG_EXT_BUFF_TITLE` | 21 | `Pawn Expedition Support` | `随從 Expedition Support` | 上游 CSV |

`ui\uGUIGPShopDialog.arc` → `ui\00_message\ui\GPShopDialog_res.gmd`。

| Key | Index / ReadIndex | 原文 | 当前 | 覆盖 |
| --- | --- | --- | --- | --- |
| `OSD_title_goldstone` | 5 | `所持黄金石` | `所持黄金石` | 上游 CSV |
| `OSD_announce_disbuyable` | 22 | `現在黄金石の購入を利用することができません` | `目前無法購買黄金石` | 上游 CSV |
| `OSD_buy` | 27 | `オンラインショップで購入` | `在網店購買的` | 上游 CSV |
| `OSD_buy_by_bonus` | 28 | `オンラインショップで購入（ボーナス）` | `在網上商店購買(獎勵)` | 上游 CSV |
| `OSD_ps_buy` | 33 | `PlayStation™Storeで購入` | `在PlayStationTMStore上購買` | 上游 CSV |
| `OSD_ps_buy_by_bonus` | 34 | `PlayStation™Storeで購入（ボーナス）` | `在PlayStationTMStore購買(獎勵)` | 上游 CSV |

`ui\uGUIShop.arc` → `ui\00_message\ui\item_strage_box.gmd`。 `ui\uGUIPPShop.arc` 的同路径 GMD 使用相同的这些 key 和译文。

| Key | Index / ReadIndex | 原文 | 当前 | 覆盖 |
| --- | --- | --- | --- | --- |
| `submenu_buy` | 16 | `売却` | `出售` | 上游 CSV |
| `item_title_sell_en` | 35 | `Sell` | `Sell(賣出)` | 上游 CSV |
| `item_btnguide_buy` | 38 | `アイテムを買う` | `購買商品` | 上游 CSV |
| `item_conf_buy` | 41 | `以下のアイテムを売却します。よろしいですか？\n　売却価格：<VAL GOLD>` | `出售以下商品。可以嘛？\n出售價格：<VAL GOLD>` | 上游 CSV |
| `submenu_jump_onlineshop` | 48 | `オンラインショップを開く` | `打開網上商店` | 上游 CSV |
| `item_conf_jump_onlineshop` | 49 | `オンラインショップを開きます\nよろしいですか？` | `打開網上商店可以嘛？` | 上游 CSV |

### 静态时装界面与幻化教程、任务

原版装饰装备界面和教程的固定文字也由客户端提供。

| ARC → GMD | Key | Index / ReadIndex | 原文 | 当前 | 覆盖 |
| --- | --- | --- | --- | --- | --- |
| `tutorial_guide.arc` → `ui\00_message\tutorial_guide\tutorial_guide.gmd` | `TUTORIAL_176` | 84 | `着飾り装備` | `裝飾裝備` | 上游 CSV |
| `ui\gui_cmn.arc` → `ui\00_message\common\release_content.gmd` | `RELEASE_CONTENT_6` | 4 | `着飾り装備` | `裝飾裝備` | 上游 CSV |
| `ui\uGUICharacter.arc` → `ui\00_message\ui\equip_status_win.gmd` | `status_select_mirage_equip` | 47 | `着飾り装備選択` | `飾品裝備選擇` | 上游 CSV |
| `ui\uGUIPopItemSelect.arc` → `ui\00_message\ui\equip_status_win.gmd` | `status_select_mirage_equip` | 47 | `着飾り装備選択` | `飾品裝備選擇` | 上游 CSV |
| `ui\uGUIPresetEquip.arc` → `ui\00_message\ui\equip_status_win.gmd` | `status_select_mirage_equip` | 47 | `着飾り装備選択` | `飾品裝備選擇` | 上游 CSV |

Revival 幻化教程、任务和借用规则的固定正文如下。

| ARC → GMD | Key | Index / ReadIndex | 原文 | 当前 | 覆盖 |
| --- | --- | --- | --- | --- | --- |
| `tutorial_guide.arc` → `ui\00_message\tutorial_guide\tutorial_guide.gmd` | `TUTORIAL_449` | 269 | `Transmog` | `外觀幻化` | A-0005 |
| `tguide\tutorial_guide_449.arc` → `ui\00_message\tutorial_guide\steps\tutorial_guide_step449.gmd` | `TUTORIAL_STEP_1220` | 0 | `<COL ffdc78>Transmog</COL> lets you wear the appearance\nof equipment you have collected.\nEvery piece of armor and every weapon any\nof your characters has ever owned is\nadded to your collection.\nChoose <COL ffdc78>"Transmog"</COL> from Renton's menu.` | `<COL ffdc78>外觀幻化</COL> 能讓你套用自己收集到的裝備外觀。\n你名下任何角色曾經擁有過的\n每一件防具與武器都會被收錄進收藏庫。\n從雷頓的選單中選擇 <COL ffdc78>「外觀幻化」</COL> 即可使用。` | E-0222 |
| `tguide\tutorial_guide_449.arc` → `ui\00_message\tutorial_guide\steps\tutorial_guide_step449.gmd` | `TUTORIAL_STEP_1221` | 1 | `Picking a piece is <COL ffdc78>free</COL>. It goes straight\ninto your dress slot as a <COL ffdc78>loan</COL>.\nIf you take it off or swap it,\nthe loaned piece disappears.\nIt cannot be sold, traded or stored.\nYour own equipment is never touched.` | `挑選外觀完全 <COL ffdc78>免費</COL>，會直接作為\n<COL ffdc78>借用外觀</COL> 套用至你的時裝欄位。\n一旦卸下或替換，借用的外觀就會消失。\n無法出售、交易或存放倉庫。\n你原本的裝備絕不會被更動。` | E-0223 |
| `quest\q60399004.arc` → `ui\00_message\quest\q60399004.gmd` | — | 0 / #0 | `Arisen, you've gathered quite a lot of\nequipment on your journey, haven't you?` | `覺者，你在旅途中\n收集了不少裝備吧？` | E-0143 |
| `quest\q60399004.arc` → `ui\00_message\quest\q60399004.gmd` | — | 0 / #1 | `Every piece of armor and every weapon\nyou have ever owned is remembered...\nby any of your characters.` | `你名下任何角色曾經擁有過的\n每一件防具與武器……\n都已被完整記錄下來。` | E-0144 |
| `quest\q60399004.arc` → `ui\00_message\quest\q60399004.gmd` | — | 0 / #2 | `I can lend you their appearance. Choose\n"Transmog" from my menu and pick a piece.\nIt goes straight into your dress slot, free.` | `我可以把它們的外觀借給你穿。\n在我的選單中選擇「外觀幻化」並挑一件，\n就會免費直接套用到你的時裝欄位上。` | E-0145 |
| `quest\q60399004.arc` → `ui\00_message\quest\q60399004.gmd` | — | 0 / #3 | `Give it a try. Wear one piece through\nTransmog, then come back to me.` | `試試看吧。透過外觀幻化\n穿戴任意一件裝備，然後再回來找我。` | E-0146 |
| `quest\q60399004.arc` → `ui\00_message\quest\q60399004.gmd` | — | 0 / #4 | `That suits you! But remember, the piece\nis only on loan. Take it off or swap it,\nand it disappears again.` | `很適合你呢！但請記住，這件外觀\n只是暫時借用的。一旦卸下或更換，\n它就會隨之消失。` | E-0147 |
| `quest\q60399004.arc` → `ui\00_message\quest\q60399004.gmd` | — | 0 / #5 | `It can't be sold, traded or stored.\nYour own equipment is never touched.` | `它無法出售、交易或存入倉庫。\n你原本的裝備絕不會受到任何影響。` | E-0148 |
| `quest\q60399004.arc` → `ui\00_message\quest\q60399004.gmd` | — | 0 / #6 | `My collection only shows what fits your\ncurrent vocation. Weapons have their own\ncategory, for your vocation only.` | `我的收藏只會顯示符合你目前職業的裝備。\n武器也有專屬分類，\n只會列出當前職業可用的款式。` | E-0149 |
| `quest\q60399004.arc` → `ui\00_message\quest\q60399004.gmd` | — | 0 / #7 | `If you own many pieces, the menu splits\nthem by slot. Come by whenever you\nwant a new look.` | `若你擁有的外觀很多，選單會依部位分類。\n隨時想換新造型時再來找我吧。` | E-0150 |
| `quest\q60399004.arc` → `ui\00_message\quest\q60399004.gmd` | — | 0 / #8 | `Choose "Transmog" from my menu\nand try on a piece.` | `從我的選單中選擇「外觀幻化」，\n試穿一件裝備看看吧。` | E-0151 |
| `quest\q60399004.arc` → `ui\00_message\quest_info\q60399004_00.gmd` | `q60399004_00_0` | 0 | `A New Look` | `煥然一新` | E-0152 |
| `quest\q60399004.arc` → `ui\00_message\quest_info\q60399004_00.gmd` | `q60399004_00_1` | 1 | `Renton offers to lend you the appearance\nof equipment you have collected` | `雷頓提議借給你使用\n已收集裝備的外觀` | E-0153 |
| `quest\q60399004.arc` → `ui\00_message\quest_info\q60399004_00.gmd` | `q60399004_00_2` | 2 | `Wear a piece in a dress slot via Transmog\nat <NPC 1029>` | `在<NPC 1029>處透過外觀幻化\n將裝備套用至時裝欄位` | E-0154 |

### 遗物武器界面、教程和任务

`ui\uGUIJobEmblem.arc` → `ui\00_message\ui\job_emblem.gmd`。`relic_*` 由 Batch A 写入补充 CSV，38 条全部命中当前 GMD。同一窗口的普通徽章标题与线上商店入口来自 Batch E。

| Key | Index / ReadIndex | 原文 | 当前 | 覆盖 |
| --- | --- | --- | --- | --- |
| `job_emblem_title` | 1 | `Vocation Emblem` | `職業徽章` | E-0229 |
| `job_emblem_open_online_shop` | 22 | `Open online shop` | `開啟線上商店` | E-0249 |
| `relic_reset` | 38 | `Reset` | `重置` | A-0354 |
| `relic_title` | 39 | `Relic Weapon` | `遺物武器` | A-0358 |
| `relic_sub_title` | 40 | `Relic Weapon` | `遺物武器` | A-0357 |
| `relic_header_base` | 41 | `Base` | `基礎` | A-0346 |
| `relic_header_status` | 42 | `Status` | `狀態` | A-0347 |
| `relic_not_have_emblem` | 43 | `Can't set because the relic weapon is not equipped\nor it is not in the item bag or storage box.` | `遺物武器未裝備，或不在道具袋及\n收納箱中，因此無法設定。` | A-0351 |
| `relic_point_name` | 44 | `RELIC POINTS` | `遺物點數` | A-0353 |
| `relic_update_param` | 45 | `Assign` | `分配` | A-0359 |
| `relic_err_level_max` | 46 | `Can't level up any more than this` | `無法再提升等級` | A-0339 |
| `relic_err_pp_shortage` | 47 | `You do not have enough {U} or materials.` | `{U}或素材不足。` | A-0341 |
| `relic_confirm_level_up` | 48 | `Upgrade this relic weapon?\nCost: <VAL> {U}\nRelic Points gained: <VAL EP>` | `要強化此遺物武器嗎？\n費用：<VAL> {U}\n獲得的遺物點數：<VAL EP>` | A-0325 |
| `relic_crest_open_lv` | 49 | `Expansion at Relic <UNIT LV><VAL>` | `遺物 <UNIT LV><VAL> 時擴充` | A-0333 |
| `relic_empty` | 50 | `Empty` | `空` | A-0338 |
| `relic_confirm_update_param` | 51 | `Apply the current point allocation?` | `要套用目前的點數分配嗎？` | A-0328 |
| `relic_notice_update_param` | 52 | `Point allocation applied.` | `已套用點數分配。` | A-0350 |
| `relic_choice_reset_title` | 53 | `Please select a reset method.` | `請選擇重置方式。` | A-0324 |
| `relic_reset_pp` | 54 | `Reset by consuming <UNIT PP>` | `消耗 <UNIT PP> 重置` | A-0356 |
| `relic_reset_gs` | 55 | `Reset by consuming Golden Gemstone` | `消耗黃金石重置` | A-0355 |
| `relic_confirm_reset_pp` | 56 | `Do you want to reset the allocated points by\nconsuming <COL ffdc78><VAL PP></COL>?` | `要消耗 <COL ffdc78><VAL PP></COL>\n來重置已分配的點數嗎？` | A-0327 |
| `relic_err_reset_pp_shortage` | 57 | `You do not have enough <UNIT PP>.\n(Current amount: <VAL>)` | `<UNIT PP>不足。\n（目前持有：<VAL>）` | A-0343 |
| `relic_confirm_reset_gs` | 58 | `Do you want to reset the allocated points by\nconsuming<COL ffdc78><VAL GS> Golden\nGemstone?</COL>` | `要消耗<COL ffdc78><VAL GS> 黃金\n石</COL>來重置已分配的點數嗎？` | A-0326 |
| `relic_err_reset_gs_shortage` | 59 | `You are running out of golden stones\n(number in possession：<VAL>)` | `黃金石不足\n（持有數量：<VAL>）` | A-0342 |
| `relic_open_online_shop` | 60 | `Open online shop` | `開啟線上商店` | A-0352 |
| `relic_notice_reset` | 61 | `Allocated points reset` | `已重置分配點數` | A-0349 |
| `relic_err_not_release` | 62 | `Not unlocked yet.` | `尚未解鎖。` | A-0340 |
| `relic_guide_add` | 63 | `Add` | `增加` | A-0344 |
| `relic_guide_sub` | 64 | `Reduce` | `減少` | A-0345 |
| `relic_item_sel_title` | 65 | `Please choose a jewelry` | `請選擇珠寶` | A-0348 |
| `relic_crest_select_kind` | 66 | `Please select your augmentation method` | `請選擇強化方式` | A-0334 |
| `relic_crest_select_kind_normal` | 67 | `Normal augmentation` | `一般強化` | A-0336 |
| `relic_crest_select_kind_gs` | 68 | `Golden Gemstone augmentation` | `黃金石強化` | A-0335 |
| `relic_crest_confirm_normal` | 69 | `Do you want to augment a Crest to the selected\nslot by destroying the jewelry?\nJewelry: <VAL>\nAugmentation Success Rate: <VAL>％\nIn case of failure: <COL aa1414>You will lose the\njewelry</COL>\nOne of the following Crests will be inherited:` | `要破壞珠寶，將紋章強化至所選\n欄位嗎？\n珠寶：<VAL>\n強化成功率：<VAL>％\n失敗時：<COL aa1414>將失去\n珠寶</COL>\n將繼承以下其中一個紋章：` | A-0330 |
| `relic_crest_confirm_gs` | 70 | `Do you want to Augment a Crest onto the selected\nslot by destroying the jewelry?\nJewelry: <VAL>\nAugmentation Success Rate: <VAL>％\nIn case of failure: <COL ffdc78>The jewelry will\nnot be lost</COL>\n<COL ffdc78>You will consume <VAL GS> <UNTN GS>\n</COL> (Current amount: <HAVE GS>)\nOne of the following Crests will be inherited:` | `要破壞珠寶，將紋章強化至所選\n欄位嗎？\n珠寶：<VAL>\n強化成功率：<VAL>％\n失敗時：<COL ffdc78>珠寶\n不會消失</COL>\n<COL ffdc78>將消耗 <VAL GS> <UNTN GS>\n</COL>（目前持有：<HAVE GS>）\n將繼承以下其中一個紋章：` | A-0329 |
| `relic_crest_success_notice` | 71 | `Augmentation succeeded` | `強化成功` | A-0337 |
| `relic_crest_failed_notice` | 72 | `Augmentation failed` | `強化失敗` | A-0332 |
| `relic_crest_confirm_retry` | 73 | `The Augmentation failed.\nThe jewelry was not lost.\nWould you like to attempt the Augmentation again\nwith the same jewelry?` | `強化失敗。\n珠寶並未消失。\n要使用相同珠寶再次嘗試\n強化嗎？` | A-0331 |
| `relic_break_confirm` | 74 | `Are you sure you want to destroy\nthe crest in this slot?` | `確定要破壞此欄位中的\n紋章嗎？` | A-0322 |
| `relic_break_notice` | 75 | `The crest has been broken.` | `紋章已被破壞。` | A-0323 |

教程标题、教程步骤、前置任务标题及关键对白如下。 任务 `q60399001.arc` 内该对白 GMD 共有 11 条（E-0109–E-0119），任务信息 GMD 有 6 条（E-0120–E-0125），均已汉化。

| ARC → GMD | Key | Index / ReadIndex | 原文 | 当前 | 覆盖 |
| --- | --- | --- | --- | --- | --- |
| `tutorial_guide.arc` → `ui\00_message\tutorial_guide\tutorial_guide.gmd` | `TUTORIAL_448` | 268 | `Relic Weapons` | `遺物武器` | A-0004 |
| `tguide\tutorial_guide_448.arc` → `ui\00_message\tutorial_guide\steps\tutorial_guide_step448.gmd` | `TUTORIAL_STEP_1210` | 0 | `<COL ffdc78>Relic Weapons</COL> are weapons forged with\nthe power of the Void.\nThey come from another timeline,\nwhere the Black Knight conquered Lestania.\nEach vocation has its own Relic Weapon.` | `<COL ffdc78>遺物武器</COL> 是以虛空之力鍛造的武器。\n它們來自另一條時間線——\n黑騎士征服了雷斯塔尼亞的世界。\n每個職業都擁有專屬的遺物武器。` | E-0220 |
| `tguide\tutorial_guide_448.arc` → `ui\00_message\tutorial_guide\steps\tutorial_guide_step448.gmd` | `TUTORIAL_STEP_1211` | 1 | `A Relic Weapon <COL ffdc78>grows together with\nits wielder</COL>.\nEvery Relic Weapon keeps its own level\nand its own stats, so each one can be\nshaped the way you want.` | `遺物武器會 <COL ffdc78>隨著持有者一同成長</COL>。\n每一把遺物武器都保有各自獨立的等級\n與屬性數值，因此每把都能照你的想法\n自由培養。` | E-0221 |
| `quest\q60399001.arc` → `ui\00_message\quest\q60399001.gmd` | — | 0 / #8 | `Take this. A Relic Weapon, forged from what\nyou brought back. It grows together\nwith the one who wields it.` | `收下這個吧。這是用你帶回的戰利品\n鍛造出的遺物武器。\n它會隨著持有者一同成長。` | E-0117 |
| `quest\q60399001.arc` → `ui\00_message\quest\q60399001.gmd` | — | 0 / #9 | `Temper it with Void Crystals and it will\ncarry you through that timeline.\nThis was only the beginning, Arisen.` | `用虛空結晶淬鍊它，它就能支撐你\n渡過那條時間線的考驗。\n這還僅僅是個開始，覺者。` | E-0118 |
| `quest\q60399001.arc` → `ui\00_message\quest\q60399001.gmd` | — | 0 / #10 | `Void Lestania lies beyond the Rift Stones.\nFind out what feeds the crystal...\nand come back alive.` | `虛空雷斯塔尼亞就在利姆石的彼端。\n查明是什麼在滋養著那塊結晶……\n並且務必活著回來。` | E-0119 |
| `quest\q60399001.arc` → `ui\00_message\quest_info\q60399001_00.gmd` | `q60399001_00_0` | 0 | `Relic of the Void` | `虛空遺物` | E-0120 |

### 遗物武器与素材的名称和说明

`ui\gui_cmn.arc` → `ui\00_message\common\item_name.gmd`。

| Key | Index / ReadIndex | 原文 | 当前 | 覆盖 |
| --- | --- | --- | --- | --- |
| — | 0 / #21505 | `Relict Weapon` | `遺物武器` | A-0071 |
| — | 0 / #21515 | `Voidborn Sword` | `虛空之劍` | A-0081 |
| — | 0 / #21516 | `Voidborn Daggers` | `虛空雙匕首` | A-0082 |
| — | 0 / #21517 | `Voidborn Bow` | `虛空之弓` | A-0083 |
| — | 0 / #21518 | `Voidborn Staff` | `虛空法杖` | A-0084 |
| — | 0 / #21519 | `Voidborn Wall` | `虛空大盾` | A-0085 |
| — | 0 / #21520 | `Voidborn Wand` | `虛空魔杖` | A-0086 |
| — | 0 / #21521 | `Voidborn Saber` | `虛空軍刀` | A-0087 |
| — | 0 / #21522 | `Voidborn Spell` | `虛空魔導書` | A-0088 |
| — | 0 / #21523 | `Voidborn Arm` | `虛空臂甲` | A-0089 |
| — | 0 / #21524 | `Voidborn Lance` | `虛空長槍` | A-0090 |
| — | 0 / #21525 | `Voidborn Scimitar` | `虛空彎刀` | A-0091 |
| — | 0 / #21526 | `Voidborn Shield` | `虛空之盾` | A-0092 |
| — | 0 / #21527 | `Voidborn Torch` | `虛空提燈` | A-0093 |
| — | 0 / #21528 | `Void Crystal` | `虛空結晶` | A-0094 |
| — | 0 / #21529 | `Void Super Crystal` | `高純度虛空結晶` | A-0095 |

`ui\item_info.arc` → `ui\00_message\common\item_info.gmd`。

| Key | Index / ReadIndex | 原文 | 当前 | 覆盖 |
| --- | --- | --- | --- | --- |
| — | 0 / #21515–#21525 | `A relic weapon born of the Void.\nRaise its relic level at the Trainer\nto make it stronger.` | `誕生自虛空的遺物武器。\n在訓練師處提升遺物等級，\n即可使其變得更強。` | A-0243–A-0253 |
| — | 0 / #21526 | `A shield born of the Void.` | `誕生自虛空的盾。` | A-0254 |
| — | 0 / #21527 | `A torch born of the Void.` | `誕生自虛空的提燈。` | A-0255 |
| — | 0 / #21528 | `A crystal steeped in the power of the Void.\nUsed to raise the level of relic weapons.` | `浸透虛空之力的結晶。\n用於提升遺物武器的等級。` | A-0256 |
| — | 0 / #21529 | `A highly concentrated crystal of Void power.\nUsed to raise relic weapons to higher levels.` | `高度濃縮虛空之力的結晶。\n用於將遺物武器提升至更高等級。` | A-0257 |

### 核实的漏译与保留项

七包内没有发现整行缺少繁中覆盖的相关 GMD。以下 5 个 key、9 个 ARC 记录已进入上游繁中 CSV，当前仍含未译英文或罗马字。

| ARC → GMD | Key | Index / ReadIndex | 原文 | 当前 | 覆盖 | 现状 |
| --- | --- | --- | --- | --- | --- | --- |
| `ui\uGUIClanShop.arc` → `ui\00_message\ui\clan_kyoten.gmd` | `CLAN_KYOTEN_MSG_EXT_BUFF_TITLE` | 21 | `Pawn Expedition Support` | `随從 Expedition Support` | 上游 CSV | 标题英文残留 |
| `ui\uGUIPPShop.arc`、`ui\uGUIShop.arc` → `ui\00_message\ui\item_strage_box.gmd` | `submenu_sort_buy_ascending` | 14 | `せいとん（装備優先）` | `Seidun(裝備優先)` | 上游 CSV | 排序标签为罗马字 |
| `ui\uGUIPPShop.arc`、`ui\uGUIShop.arc` → `ui\00_message\ui\item_strage_box.gmd` | `submenu_sort_buy_descending` | 15 | `せいとん（素材優先）` | `Seidon(優先使用素材)` | 上游 CSV | 排序标签为罗马字 |
| `ui\uGUIPPShop.arc`、`ui\uGUIShop.arc` → `ui\00_message\ui\item_strage_box.gmd` | `item_title_sell_en` | 35 | `Sell` | `Sell(賣出)` | 上游 CSV | 标题中英重复 |
| `ui\uGUIPPShop.arc`、`ui\uGUIShop.arc` → `ui\00_message\ui\item_strage_box.gmd` | `title_allbox_e` | 78 | `All Box` | `所有Box` | 上游 CSV | 标题英文残留 |

`GPShopDialog_res.gmd` 的 `OSD_ps_buy`（33）与 `OSD_ps_buy_by_bonus`（34）已汉化句子，保留平台品牌写法 `PlayStationTMStore`。`custom-texts.json` 另包含 `ui\item_info.arc` → `ui\00_message\common\item_info.gmd` 的 `#21505`。同号道具名为「遺物武器」，说明在当前 GMD 为空，Batch A/E 与上游无对应说明原文。
