"""Regression checks for the Revival pack and custom quest translations."""

import csv
import io
import json
from pathlib import Path
import re
import unittest
import zipfile

from build_server_texts_zh_hant import line_width
from build_supplement_mod import validate_record


DATA = Path(__file__).resolve().parent / "supplement_data"
PACK = DATA.parents[1] / "dist" / "DDON_Traditional_Chinese_Revival_launcher_mod.zip"


class TranslationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with zipfile.ZipFile(PACK) as archive:
            csv_text = archive.read("gmd_supplement.csv").decode("utf-8-sig")
        cls.rows = list(csv.DictReader(io.StringIO(csv_text, newline=""), strict=True))

    def test_latin_font_labels(self):
        hud = {
            2: ("hud_quest_qo", "Quest Owner"),
            10: ("hud_quest_qg_time", "Time"),
            11: ("hud_quest_qg_point", "Score"),
            13: ("hud_quest_qg_sec", "sec"),
            29: ("hud_enemy_engage", "In Combat!"),
            44: ("hud_gauge_xp_next", "Next"),
            96: ("hud_quest_qg_chain", "Chain"),
        }
        for index, (key, label) in hud.items():
            matches = [r for r in self.rows if r["ArcPath"] == r"\ui\gui_cmn.arc"
                       and r["GmdPath"] == r"ui\00_message\ui\hud.gmd"
                       and int(r["ReadIndex"]) == index]
            self.assertEqual([(r["Key"], r["MsgEn"]) for r in matches], [(key, label)])
            if index == 29:
                self.assertEqual(matches[0]["MsgJp"], "In Battle !")

        # These controls have separate Japanese-font captions. Never apply
        # the Latin-only rule to an entire GMD or to every *_deco key.
        titles = {
            "shop_title_cycle_contents": 1, "NFB_MSG_TITLE_E": 1,
            "areamaster_msg_questhint_e": 1, "album_msg_title_e": 1,
            "EFC_SEALED_TITLE": 1, "HISTORY_MSG_TITLE_EVENT_VIEWER_01": 1,
            "HISTRY_MSG_TITLE_01": 1, "OPTION_MSG_TITLE_M_TITLE00": 1,
            "OPTION_MSG_TITLE_M_TITLE02": 1, "TUTORIAL_MSG_TITLE_01": 2,
            "DELIVER_MSG_CAPTION_EN": 1, "QUEST_MSG_TITLE01": 10,
            "QUEST_MSG_BOARD_TITLE01": 10, "QUEST_MSG_CLAN_QUEST_TITLE_EN": 10,
            "QUEST_MSG_HARD_QUEST_TITLE_EN": 10, "QUEST_MSG_MOB_HUNT_TITLE_EN": 10,
        }
        for key, count in titles.items():
            copies = [r for r in self.rows if r["Key"] == key]
            self.assertEqual(len({r["ArcPath"] for r in copies}), count, key)
            for row in copies:
                self.assertEqual(row["MsgEn"], row["MsgJp"])
                self.assertRegex(row["MsgEn"], r"^[A-Za-z ]+$")

    def test_berg_dialogue(self):
        arc = r"\quest\q22018026.arc"
        rows = [r for r in self.rows if r["ArcPath"] == arc
                and r["GmdPath"] == r"ui\00_message\quest\q22018026.gmd"]
        self.assertCountEqual([int(r["ReadIndex"]) for r in rows], range(13))
        lines = {int(r["ReadIndex"]): r["MsgEn"] for r in rows}
        for row in rows:
            self.assertEqual(row["Key"], "")
            self.assertNotIn(",", row["MsgEn"])
            self.assertEqual(re.findall(r"<[^>]+>", row["MsgEn"]),
                             re.findall(r"<[^>]+>", row["MsgJp"]))
            self.assertLessEqual(max(map(line_width, row["MsgEn"].splitlines())), 40)
        self.assertEqual(lines[2], lines[3] + "\n那麼，就拜託你了。")
        self.assertEqual(len(lines[3].splitlines()), 3)
        self.assertIn("《<QDEL NAME 0 3>》\n<QDEL NUM 0 3>個，", lines[3])
        self.assertIn("抽不開身", lines[3])
        self.assertEqual(lines[8], lines[10])
        self.assertTrue(lines[7].endswith(lines[9]))
        objective = [r["MsgEn"] for r in self.rows if r["ArcPath"] == arc
                     and r["GmdPath"] == r"ui\00_message\quest_info\q22018026_00.gmd"
                     and r["ReadIndex"] == "4"]
        self.assertEqual(objective, ["將《<SQDI NAME>》<SQDI NUM>個交給委託人（剩餘：<SQDI DNUM>）"])

    def test_delivery_tags_match_japanese(self):
        tags = re.compile(r"<(?:QDEL|SQDI)\b[^>]*>")
        for row in self.rows:
            self.assertEqual(tags.findall(row["MsgEn"]), tags.findall(row["MsgJp"]),
                             (row["GmdPath"], row["ReadIndex"]))

    def test_frontline_companion_and_numbered_prefixes(self):
        q60319004 = {
            int(r["ReadIndex"]): r["MsgEn"]
            for r in self.rows
            if r["GmdPath"] == r"ui\00_message\quest\q60319004.gmd"
        }
        self.assertEqual(
            [q60319004[i] for i in (5, 6, 7)],
            ["前線同伴的下落1", "前線同伴的下落2", "前線同伴的下落3"],
        )

        q60319004_info = {
            int(r["ReadIndex"]): r["MsgEn"]
            for r in self.rows
            if r["GmdPath"] == r"ui\00_message\quest_info\q60319004_00.gmd"
        }
        self.assertEqual(q60319004_info[2], "確認前線同伴的下落")
        self.assertEqual(q60319004_info[3], "向前線的同伴打聽敵情")

        for row in self.rows:
            if "転戦" in row["MsgJp"]:
                self.assertNotIn("轉戰", row["MsgEn"], (row["GmdPath"], row["ReadIndex"]))

        items = {
            (r["GmdPath"], int(r["ReadIndex"])): r["MsgEn"]
            for r in self.rows
            if r["GmdPath"] == r"ui\00_message\common\item_name.gmd"
        }
        self.assertEqual(items[(r"ui\00_message\common\item_name.gmd", 3343)], "快動LV.5")
        self.assertEqual(items[(r"ui\00_message\common\item_name.gmd", 3344)], "快動LV.6")
        self.assertEqual(items[(r"ui\00_message\common\item_name.gmd", 3347)], "英氣LV.6")

        key_names = [
            r["MsgEn"]
            for r in self.rows
            if r["GmdPath"] == r"ui\00_message\ui\key_name_win.gmd" and r["ReadIndex"] == "63"
        ]
        self.assertEqual(key_names, ["Num9"])

    def test_katakana_dash_and_split_names(self):
        for row in self.rows:
            if "アッカ―シェラン" in row["MsgJp"]:
                self.assertIn("阿卡謝蘭", row["MsgEn"], (row["GmdPath"], row["ReadIndex"]))
                self.assertNotIn("阿卡――", row["MsgEn"], (row["GmdPath"], row["ReadIndex"]))
            if "ロンドジ―ル" in row["MsgJp"]:
                self.assertIn("倫吉爾", row["MsgEn"], (row["GmdPath"], row["ReadIndex"]))
            if "レス――タニア" in row["MsgJp"]:
                self.assertIn("雷斯塔尼亞", row["MsgEn"], (row["GmdPath"], row["ReadIndex"]))
            if "アッカ―王家" in row["MsgJp"]:
                self.assertIn("阿卡王室", row["MsgEn"], (row["GmdPath"], row["ReadIndex"]))

        q22018022 = {
            int(r["ReadIndex"]): r["MsgEn"]
            for r in self.rows
            if r["GmdPath"] == r"ui\00_message\quest\q22018022.gmd"
        }
        expected = "《<QDEL NAME 0 7>》\n是一種特別耐火的火山礦石。\n用它打造的裝備，\n最適合在阿卡謝蘭冒險時穿戴。"
        self.assertEqual(q22018022[2], expected)
        self.assertEqual(q22018022[4], expected)

    def test_all_14_qdel_quests_cleanup(self):
        qdel_rows = [r for r in self.rows if "<QDEL " in r["MsgJp"]]
        self.assertEqual(len(qdel_rows), 82)
        for row in qdel_rows:
            self.assertNotIn(",", row["MsgEn"], (row["GmdPath"], row["ReadIndex"]))
            self.assertNotIn("“《", row["MsgEn"], (row["GmdPath"], row["ReadIndex"]))
            self.assertNotIn("》”", row["MsgEn"], (row["GmdPath"], row["ReadIndex"]))
            self.assertLessEqual(max(map(line_width, row["MsgEn"].splitlines())), 40)
            if "<QDEL NAME" in row["MsgJp"]:
                self.assertRegex(row["MsgEn"], r"《<QDEL NAME \d+ \d+>》")
            if "<QDEL NUM" in row["MsgJp"]:
                self.assertRegex(row["MsgEn"], r"<QDEL NUM \d+ \d+>個")

        q40 = [
            r for r in self.rows
            if r["GmdPath"] == r"ui\00_message\quest\q22018040.gmd" and r["ReadIndex"] == "6"
        ]
        self.assertEqual(len(q40), 1)
        self.assertIn("《<QDEL NAME 0 3>》", q40[0]["MsgEn"])
        self.assertIn("《<STG 636>》", q40[0]["MsgEn"])

        q47 = [
            r for r in self.rows
            if r["GmdPath"] == r"ui\00_message\quest\q22018047.gmd" and r["ReadIndex"] == "22"
        ]
        self.assertEqual(len(q47), 1)
        self.assertIn("<NPC 3200>", q47[0]["MsgEn"])

    def test_machina_family(self):
        names = {
            "ギガン・マキナ": "巨型機兵",
            "ボルト・マキナ": "雷電機兵",
            "フロスト・マキナ": "寒霜機兵",
        }
        enemies = {r["MsgJp"]: r["MsgEn"] for r in self.rows
                   if r["GmdPath"].endswith(r"\enemy_name.gmd")}
        for jp, zh in names.items():
            self.assertEqual(enemies[jp], zh)
            self.assertEqual(enemies[jp + "トリニティ"], zh + "·三位一體")
            for row in self.rows:
                if jp in row["MsgJp"]:
                    self.assertIn(zh, row["MsgEn"])

    def test_mr2_hand_in(self):
        quest = r"ui\00_message\quest\q60399005.gmd"
        rows = {int(r["ReadIndex"]): r["MsgEn"] for r in self.rows if r["GmdPath"] == quest}
        self.assertEqual(set(rows), set(range(9)))
        with (DATA / "server_texts_zh_hant/server_texts.csv").open(encoding="utf-8-sig") as f:
            source = {r["id"]: r for r in csv.DictReader(f)}
        for index in range(4, 8):
            original = source[rf"rom\quest\q60399005.arc|{quest}|#{index}"]
            en = original["english"]
            zh = rows[index]
            self.assertEqual(zh, original["translation"])
            self.assertEqual(len(zh.splitlines()), len(en.splitlines()))
            # Conservative comparison with the shipped dialogue, not an engine limit.
            self.assertLessEqual(len(zh.encode()), len(en.encode()))
            self.assertLessEqual(max(map(line_width, zh.splitlines())), max(map(line_width, en.splitlines())))
        self.assertIn("1％", rows[6])
        self.assertIn("5000 PP", rows[7])

    def test_custom_quest_percent(self):
        charset = set(json.loads((DATA / "font_charset.json").read_text(encoding="utf-8"))["codepoints"])
        record = {"id": "test", "gmd_path": r"ui\00_message\quest\q60399005.gmd",
                  "source_text": "1 percent", "zh_text": "1%。"}
        self.assertTrue(any("literal percentages" in e for e in validate_record("e", record, charset)))
        for token in ("1％", "%s", "%d", "%%"):
            record.update(source_text=token, zh_text=token)
            self.assertEqual(validate_record("e", record, charset), [])


if __name__ == "__main__":
    unittest.main()
