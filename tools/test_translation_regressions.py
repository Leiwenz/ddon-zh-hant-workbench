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
