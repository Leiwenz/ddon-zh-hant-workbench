"""Regression checks for the Revival pack and custom quest translations."""

import csv
import io
import json
from pathlib import Path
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

    def test_enemy_branches_and_named_variants(self):
        expected = {
            "フォレストゴブリンファイター": "森林哥布林戰士",
            "シャドーゴブリン": "暗影哥布林",
            "ダムドゴブリン": "咒術哥布林",
            "オークバンガー": "獸人先鋒",
            "侵食オークバンガー": "侵蝕獸人先鋒",
            "スケルトンブルート": "骷髏蠻獸",
            "スケルトンサイクロプス": "骷髏獨眼巨人",
            "スノーハーピー": "雪鷹身女妖",
            "侵食スノーハーピー": "侵蝕雪鷹身女妖",
            "ブレイズハーピー": "烈焰鷹身女妖",
        }
        for jp, zh in [("フレイム", "烈焰"), ("フロスト", "寒霜"), ("ボルト", "雷電")]:
            expected["スケルトンサイクロプス・" + jp] = zh + "骷髏獨眼巨人"
        for jp, zh in [("フレイム", "烈焰"), ("フロスト", "寒霜"), ("ボルト", "雷電"),
                       ("ルクス", "輝光"), ("ダーク", "黑暗")]:
            expected["スケルトンブルート・" + jp] = zh + "骷髏蠻獸"
        for filename, terms in [
            ("enemy_name", expected),
            ("named_param", {
                "ヒュージフリージングスライム": "巨型凍結史萊姆",
                "ヒュージディープスライム": "巨型深淵史萊姆",
                "ヒュージパイロスライム": "巨型噴火史萊姆",
                "霧をさまようリトルミストウィルム": "霧中徘徊的小型迷霧冰龍",
            }),
            ("achievement_info", {
                "《スケルトンブルート》系エネミーを50体討伐": "討伐50隻「骷髏蠻獸」系敵人",
                "ミストドレイクを10体討伐": "討伐10名迷霧火龍",
            }),
        ]:
            for jp, zh in terms.items():
                with self.subTest(file=filename, jp=jp):
                    self.assertEqual({r["MsgEn"] for r in self.rows
                                      if r["MsgJp"] == jp and r["GmdPath"].endswith(
                                          "\\" + filename + ".gmd")}, {zh})

    def test_quest_names_and_scope(self):
        plates = [r for r in self.rows if r["GmdPath"].endswith(r"\npc_name.gmd")]
        for jp, zh in [("スライ", "斯雷"), ("フィン", "芬恩"), ("リングディール", "林迪爾"),
                       ("エコール", "埃科爾"), ("マコーミック", "馬可米克")]:
            self.assertEqual({r["MsgEn"] for r in plates if r["MsgJp"] == jp}, {zh})
        self.assertEqual(sum(r["MsgJp"] == "リングディール" for r in plates), 2)
        # These names are deliberately left to the base translation pending review.
        self.assertFalse({"ネド", "エルネド", "メイロワ", "レヤ"} & {r["MsgJp"] for r in plates})
        records = json.loads((DATA / "batch_d_residual_ui_items.json").read_text(encoding="utf-8"))
        for record in records:
            if record.get("reason") == "term_consistency":
                self.assertNotIn("item", record["gmd_path"].lower(), record["id"])

    def test_skill_branches(self):
        for jp, zh in [("天蓋斬り", "天蓋斬"), ("フォースシールド", "力場護盾")]:
            for branch in "剛技":
                entries = {r["MsgEn"] for r in self.rows if r["MsgJp"] == jp + " " + branch
                           and "custom_skill_name_" in r["GmdPath"]}
                self.assertEqual(entries, {zh + "·" + branch})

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
