"""Regression checks for the Revival pack and custom quest translations."""

from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import unittest
import zipfile

from build_server_texts_zh_hant import line_width
from build_supplement_mod import (
    BATCH_FILES, LEGACY_TOKEN_RE, TOKEN_RE, check_format_repair, expand_record, load_duplicate_key_groups,
    normalize_asset_path, validate_record,
)
from restore_missing_newlines import BRACE_TOKEN, max_line_width, starts_with_punctuation
from verify_server_localization import (
    BAD_TERMS, MAPPING, PACK, REVIEWED, UPSTREAM, builder_value, position, read_json, reviewed_mapping, validate_server,
)


DATA = Path(__file__).resolve().parent / "supplement_data"
JOBS = dict(zip(
    "Fighter Seeker Hunter Priest ShieldSage Sorcerer Warrior ElementArcher Alchemist SpiritLancer HighScepter".split(),
    "戰士 追蹤者 獵人 牧師 盾之賢者 巫師 鬥士 元素弓手 煉金術士 靈槍手 魔法劍士".split(),
))
FORCES = dict(zip("Fire Ice Lightning Light Dark".split(), "炎冰雷光闇"))


def slot(row):
    return row["ArcPath"], row["GmdPath"], row["ReadIndex"]


SKILL_DIR = "ui\\00_message\\skill\\"
ABILITY = SKILL_DIR + "ability_info.gmd"
GOLD = "<COL ffdc78>"


def historical_rows(rev):
    data = subprocess.check_output(
        ["git", "show", f"{rev}:tools/supplement_data/gmd_supplement.csv"], cwd=DATA.parents[1],
    )
    return csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)


def needs_reflow(gmd, jp, zh):
    jp_nl, zh_nl = jp.count("\n"), zh.count("\n")
    if gmd == ABILITY and jp_nl and not zh_nl:
        return True
    if gmd.startswith(SKILL_DIR) and GOLD in zh:
        body = zh.partition(GOLD)[0]
        if (not body.rstrip(" \t　").endswith("\n") or max_line_width(zh) > 44
                or (gmd == ABILITY and max_line_width(body) > 40)
                or re.search(r"LV\.\s*\n\s*\d", zh)):
            return True
    if jp_nl <= zh_nl or len(zh) <= 20:  # At most two half units per character.
        return False
    limit = max(max_line_width(jp) + (12 if zh_nl else 6), 52 if zh_nl else 40)
    return max_line_width(zh) > limit


class TranslationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with zipfile.ZipFile(PACK) as archive:
            csv_text = archive.read("gmd_supplement.csv").decode("utf-8-sig")
        cls.rows = list(csv.DictReader(io.StringIO(csv_text, newline=""), strict=True))

        cls.packed = {slot(r): r for r in cls.rows}
        with (DATA / "server_localization_candidates.csv").open(encoding="utf-8-sig", newline="") as f:
            cls.changes = list(csv.DictReader(f, strict=True))

    def test_server_schema_and_font(self):
        doc = read_json(REVIEWED)
        validate_server(doc)
        self.assertEqual(set(doc), {"locale", "NotFound", "translations"})
        self.assertEqual((doc["locale"], doc["NotFound"]), ("zh-CH", "MISSING"))
        values = doc["translations"]
        # Sorted, LF-separated names from the audited ja-JP schema (224 enum + 49 extensions).
        self.assertEqual(len(values), 273)
        self.assertEqual(hashlib.sha256("\n".join(sorted(values)).encode()).hexdigest(),
                         "46341de820e399d8c6165e9b91a3197713475080868f53e4b6cfba3ec756e36a")
        font = set(read_json(DATA / "font_charset.json")["codepoints"])
        self.assertEqual(len(font), 7269)
        self.assertTrue({ord("靈"), ord("霊")} <= font)
        messages = {"AvailableLocales", "CurrentLocale", "LocaleUpdated", "InvalidLocale"}
        for key, value in {**values, "NotFound": doc["NotFound"], "locale": doc["locale"]}.items():
            self.assertIsInstance(value, str, key)
            self.assertTrue(value and value.strip() == value, key)
            self.assertFalse(set(map(ord, value)) - font, key)
            self.assertNotRegex(value, BAD_TERMS)
            self.assertNotRegex(value, r"\?\?|�|语言|当前|无效|环境")
            self.assertEqual(value.count("{0}"), int(key in messages), key)
            self.assertNotRegex(value.replace("{0}", ""), r"[{}]", key)

    def test_server_terms(self):
        values = read_json(REVIEWED)["translations"]
        self.assertEqual((values["HealthPoints"], values["Stamina"], values["Gilded"]),
                         ("體力", "耐力", "黃金化"))
        for prefix, element in FORCES.items():
            self.assertEqual(values[prefix + "Force"], element + "之力")
        types = ("Demihuman Skeleton Ogrekin Giant Cursed Beast Corrupted Human WarReady "
                 "MagickalConstructs Formless Undead Fiend Winged Dragonkin Spirit Alchemy").split()
        names = "亞人 骸骨 鬼人 巨人 詛咒 野獸 侵蝕 人類 戰甲 造魔 軟體 腐死 魔族 有翼 龍族 靈體 煉金".split()
        self.assertEqual({k: v for k, v in values.items() if k.endswith("Slayer")},
                         {k + "Slayer": f"對敵特效【{n}】" for k, n in zip(types, names)})
        attributes = dict(zip("Slash Strike Pierce Nonattribute Fire Ice Lightning Holy Dark".split(),
                              "斬擊 打擊 射擊 無 火炎 冰 雷 聖 暗".split()))
        damage = {k: v for k, v in values.items() if k.endswith("DamageUP")}
        self.assertEqual(len(damage), 86)
        for key, value in damage.items():
            job = next(prefix for prefix in JOBS if key.startswith(prefix))
            attribute = key[len(job):-len("DamageUP")]
            self.assertEqual(value, f"{JOBS[job]}的{attributes[attribute]}屬性傷害UP", key)

    def test_builder_locations_and_collisions(self):
        # Overlay the shipped rows on the upstream snapshot without a sibling clone.
        mapping, current, shipped = {}, {}, {}
        reviewed = read_json(REVIEWED)["translations"]
        packed = {position(r): r["MsgEn"] for r in self.rows}
        with (DATA / "server_localization_mapping.csv").open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f, strict=True):
                entry = mapping.setdefault(row["MappingKey"], {"MatchType": row["MatchType"], "Locations": []})
                self.assertEqual(len(entry["Locations"]) + 1, int(row["Order"]))
                entry["Locations"].append({k: row[k] for k in ("GmdPath", "ArcName", "ReadIndex")})
                pos = position(row)
                current[pos] = row["CSV_36cbcfaa"]
                shipped[pos] = packed.get(pos, current[pos])
                self.assertEqual(shipped[pos], row["Proposed"], pos)
                self.assertEqual(reviewed[row["Key"]], row["Reviewed"])
        self.assertEqual((len(mapping), len(current)), (220, 251))
        self.assertEqual(len(packed.keys() & current.keys()), 48)
        for rows, expected in ((current, 176), (shipped, 214)):
            safe, held = reviewed_mapping(mapping, reviewed, rows)
            self.assertEqual((len(safe), len(held)), (expected, 220 - expected))
            self.assertIn("FirstStrike", safe)
            self.assertNotIn("FirstImpact", safe)
            for key, entry in safe.items():
                loc, = entry["Locations"]
                if key.endswith("Slayer"):
                    self.assertTrue(loc["GmdPath"].endswith(r"\parameter.gmd"))
                self.assertEqual(builder_value(entry, rows[position(loc)]), reviewed[key], key)
        self.assertEqual(set(held), {"PhysicalAttack", "MagickAttack", "KnockdownPower",
                                     "StunPower", "PhysicalAtkDown", "MagickAtkDown"})
        stored = read_json(MAPPING)
        self.assertEqual(set(stored), set(safe))
        for key, entry in stored.items():
            self.assertEqual(entry["MatchType"], safe[key]["MatchType"])
            location, = entry["Locations"]
            self.assertEqual(position(location), position(safe[key]["Locations"][0]))
            self.assertEqual(builder_value(entry, shipped[position(location)]), reviewed[key])
        # A newer CSV that regresses must fail closed even for an Exact match.
        shipped[position(mapping["Stamina"]["Locations"][0])] = "體力"
        self.assertIn("Stamina", reviewed_mapping(mapping, reviewed, shipped)[1])

    def test_client_pack_force_and_legacy_terms(self):
        # Only the supplement is shipped here. The audit separately covers untranslated base rows.
        names = dict(zip("ファイア アイス サンダー ライト ダーク".split(), FORCES.values()))
        found = set()
        for row in self.rows:
            self.assertNotRegex(re.sub(r"\s+", "", row["MsgEn"]), BAD_TERMS)
            if not row["GmdPath"].endswith(r"\item_name.gmd"):
                continue
            match = re.fullmatch(r"(.+?)フォース(\d+)", row["MsgJp"])
            if match and match[1] in names:
                self.assertEqual(row["MsgEn"], names[match[1]] + "之力" + match[2])
                found.add(row["ReadIndex"])
        self.assertEqual(len(found), 98)

    def test_client_batch_ownership(self):
        changes = {slot(r): r for r in self.changes}
        owners = {}
        for batch, name in BATCH_FILES.items():
            for record in read_json(DATA / name):
                for row in expand_record(batch, record):
                    key = row["arc_path"], row["gmd_path"], str(row["read_index"])
                    if key in changes:
                        self.assertNotIn(key, owners)
                        owners[key] = record["id"]
                        self.assertEqual(row["msg_en"], self.packed[key]["MsgEn"], key)
        new = set()
        for key, row in changes.items():
            if row["Batch"]:
                self.assertEqual(owners[key], row["Batch"], key)
            else:
                new.add(owners[key])
        self.assertEqual(new, {f"D-{i}" for i in range(2580, 3995)})
        self.assertEqual(Counter(r["Batch"][:1] for r in self.changes),
                         {"A": 31, "D": 44, "G": 19, "H": 35, "": 1559})

    def test_shipped_client_rows(self):
        font = set(read_json(DATA / "font_charset.json")["codepoints"])
        duplicates = load_duplicate_key_groups(DATA)
        self.assertEqual(len(self.packed), len(self.rows))
        self.assertEqual(len(self.changes), 1688)
        self.assertEqual(len({slot(r) for r in self.changes}), 1688)
        protected = 0
        for row in self.changes:
            key = slot(row)
            actual = self.packed[key]
            new = actual["MsgEn"]
            self.assertEqual(new, row["Proposed"], key)
            self.assertNotEqual(row["Current"], new, key)
            self.assertEqual(actual["MsgJp"], row["Japanese"], key)
            group = (normalize_asset_path(key[0]), normalize_asset_path(key[1]), row["Key"])
            self.assertEqual(actual["Key"], "" if group in duplicates else row["Key"], key)
            protected += int(bool(row["Key"]) and not actual["Key"])
            self.assertTrue(new.strip(), key)
            self.assertFalse(set(map(ord, new)) - font - {10, 13}, key)
            self.assertLessEqual(max(map(line_width, new.splitlines())), 40, key)
            self.assertNotRegex(new, BAD_TERMS)
            self.assertNotRegex(new, r"霊槍手|攻\s*機|對敵特效【(?:獸|戦甲)】")
            if row["Category"] in {"特效加值", "五屬性", "能力錯譯", "能力字形"}:
                self.assertEqual(re.findall(r"\d+", actual["MsgJp"]), re.findall(r"\d+", new), key)
        self.assertEqual(protected, 14)

    def test_client_format_sequences(self):
        for row in self.changes:
            key = slot(row)
            actual = self.packed[key]
            expected = TOKEN_RE.findall(actual["MsgJp"])
            if row["Batch"] == "G-1975":
                self.assertEqual(expected, ["<KC AVOID>", "</KEYM>"])
                expected.pop()  # Orphan in both original languages, no input-mode block.
            text = actual["MsgEn"]
            self.assertNotRegex(TOKEN_RE.sub("", text), r"[<>{}%]")
            self.assertEqual(TOKEN_RE.findall(text), expected, key)
            stack = []
            for token in expected:
                if token.startswith("<COL "):
                    stack.append("</COL>")
                elif token == "<PADM>":
                    stack.append("<KEYM>")
                elif token == "<KEYM>" or token.startswith("</"):
                    self.assertTrue(stack, key)
                    self.assertEqual(stack.pop(), token, key)
                    if token == "<KEYM>":
                        stack.append("</KEYM>")
            self.assertFalse(stack, key)

    def test_client_term_families(self):
        groups = defaultdict(list)
        for row in self.changes:
            groups[row["Category"]].append(self.packed[slot(row)]["MsgEn"])
        self.assertEqual({k: len(v) for k, v in groups.items()}, {
            "五屬性": 25, "職業傷害": 49, "職業傷害說明": 185, "特效加值": 476,
            "特效說明": 31, "特效能力": 12, "靈槍手字形": 317, "煉金術士": 98,
            "職業誤植": 13, "成就誤植": 27, "職業飾品": 22, "職業解鎖": 10,
            "職業": 12, "耐力": 131, "體力": 12, "能力錯譯": 101, "能力字形": 137,
            "攻擊誤植": 16, "能力": 3, "High Orb": 11,
        })
        for category, term in (("耐力", "耐力"), ("體力", "體力"), ("High Orb", "High Orb (HO)"),
                               ("靈槍手字形", "靈槍手"), ("煉金術士", "煉金術士")):
            for text in groups[category]:
                self.assertIn(term, text)
        server = read_json(REVIEWED)["translations"]
        self.assertEqual(Counter(v.split("+")[0] for v in groups["特效加值"]),
                         {v: 28 for k, v in server.items() if k.endswith("Slayer")})
        jobs = "|".join(JOBS.values())
        attr = "斬擊|打擊|射擊|無|火炎|冰|雷|聖|暗"
        for text in groups["職業傷害"]:
            self.assertRegex(text, rf"^({jobs})的({attr})屬性傷害UP$")
        for text in groups["職業傷害說明"]:
            self.assertRegex(text, rf"^({jobs})造成的({attr})屬性(魔法)?傷害增加。")
            self.assertEqual("魔法傷害增加" in text, "無屬性" in text)
        for text in groups["職業飾品"]:
            self.assertRegex(text, rf"鑑定後可獲得附有({jobs})能力的飾品。")
        self.assertEqual(Counter(t.split("【")[-1] for t in groups["職業誤植"]),
                         {"盾之賢者】": 11, "巫師】": 2})
        self.assertCountEqual(groups["成就誤植"],
                              [f"盾之賢者職業等級達到{i}級" for i in range(61, 81)] +
                              [f"巫師職業等級達到{i}級" for i in range(81, 88)])
        for text in groups["能力錯譯"] + groups["能力字形"]:
            self.assertRegex(text, r"^.+LV\.\d+$")
        self.assertTrue({"敏動", "受得", "挑煉", "延臨"} <=
                        {v.split("LV.")[0] for v in groups["能力錯譯"]})

    def test_rollback_and_shipped_delta(self):
        def snapshot(rev):
            return texts(historical_rows(rev))

        def texts(rows):
            # Git normalizes embedded CRLF in historical CSV blobs.
            result = {}
            for row in rows:
                key = position(row)
                self.assertNotIn(key, result)
                result[key] = row["MsgEn"].replace("\r\n", "\n")
            return result

        def delta(a, b):
            return {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)}

        original = snapshot("dca32ad^")
        reverted = delta(original, snapshot("dca32ad"))
        self.assertEqual(len(reverted), 758)
        self.assertEqual(snapshot("6f05eca"), original)
        final = texts(self.rows)
        targets = {position(self.packed[slot(r)]) for r in self.changes}
        self.assertEqual(len(targets), 1688)
        self.assertTrue(targets <= delta(snapshot("15145d4"), final))
        self.assertFalse(reverted & targets)
        self.assertFalse(reverted & delta(original, final))
        locations = {position(p) for entry in read_json(MAPPING).values() for p in entry["Locations"]}
        self.assertFalse(reverted & locations)

    def test_ability_180_all_archives(self):
        arcs = {"Character", "DogmaOrb", "JobMaster", "JobOrbTree", "PopDetail01", "PopSkillInfo"}
        copies = [r for r in self.rows if slot(r)[1:] == (ABILITY, "180")]
        self.assertCountEqual([r["ArcPath"] for r in copies], [rf"\ui\uGUI{name}.arc" for name in arcs])
        expected = ("對射屬性有效部位造成的傷害增加，\n對非有效部位造成的傷害降低。\n"
                    "<COL ffdc78>隨等級提升，對有效部位的傷害將進一步增加</COL>")
        for row in copies:
            self.assertEqual((row["Key"], row["MsgEn"]), ("ABILITY_INFO_45", expected))
            self.assertEqual(list(map(max_line_width, row["MsgEn"].splitlines())), [32, 28, 40])

    def test_full_newline_overlay(self):
        # Keep the first occurrence, as in full_audit_pipeline. The last MsgJp header is empty.
        # Read the pre-PR#246 upstream snapshot (fd597e9d) so this regression stays deterministic
        # even after upstream merges our exported newline fixes.
        before = {}
        try:
            raw_upstream = subprocess.check_output(
                ["git", "show", "fd597e9d:Traditional Chinese/gmd.csv"],
                cwd=UPSTREAM,
                stderr=subprocess.DEVNULL,
            ).decode("utf-8-sig")
            csv_stream = io.StringIO(raw_upstream, newline="")
        except Exception:
            csv_stream = (UPSTREAM / "Traditional Chinese/gmd.csv").open(encoding="utf-8-sig", newline="")
        with csv_stream as f:
            reader = csv.reader(f, strict=True)
            self.assertEqual(next(reader)[2:4], ["MsgJp", "MsgEn"])
            for r in reader:
                before.setdefault((r[5], r[4], r[7]), (r[2], r[3]))
        after = before.copy()
        before.update((slot(r), (r["MsgJp"], r["MsgEn"])) for r in historical_rows("45a3736"))
        self.assertEqual(len(before), 134543)
        after.update((slot(r), (r["MsgJp"], r["MsgEn"])) for r in self.rows)
        self.assertEqual(len(after), 134543)
        exception = (r"\npc\n1505.arc", r"ui\00_message\npc\base\n1505.gmd", "7")
        self.assertEqual({k for k, (jp, zh) in after.items() if needs_reflow(k[1], jp, zh)}, {exception})
        self.assertEqual(sum(k[1] == ABILITY for k in after), 3000)
        self.assertEqual(sum(k[1].startswith(SKILL_DIR) and GOLD in zh
                             for k, (_, zh) in after.items()), 3003)

        def snapshot(rev):
            return {slot(r): r["MsgEn"].replace("\r\n", "\n") for r in historical_rows(rev)}

        a, b = snapshot("dca32ad^"), snapshot("dca32ad")
        reverted = {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)}
        self.assertEqual(len(reverted), 758)
        self.assertIn(exception, reverted)
        self.assertEqual(before[exception], after[exception])
        targets = {k for k, (jp, zh) in before.items() if needs_reflow(k[1], jp, zh)} - {exception}
        self.assertEqual(len(targets), 1442)
        protected = reverted | {slot(r) for r in self.changes}
        self.assertFalse(targets & protected)
        self.assertFalse({k for k in protected if before.get(k) != after.get(k)})
        self.assertTrue(targets <= self.packed.keys())
        by_index = defaultdict(set)
        for key in targets:
            jp, old = before[key]
            new_jp, new = after[key]
            self.assertEqual(new_jp, jp, key)
            self.assertNotEqual(old, new, key)
            self.assertLessEqual(new.count("\n"), max(jp.count("\n") + 1, 2), key)
            # Consume the old text in order. Only a break may replace existing spaces.
            rest = re.sub(r"\r?\n *", "", old)
            for i, line in enumerate(new.split("\n")):
                if i:
                    self.assertFalse(starts_with_punctuation(line), key)
                    rest = rest.lstrip(" ")
                self.assertTrue(line and rest.startswith(line), key)
                rest = rest[len(line):]
            self.assertEqual(rest, "", key)
            for token in (TOKEN_RE, LEGACY_TOKEN_RE, BRACE_TOKEN):
                self.assertEqual(token.findall(old), token.findall(new), key)
            self.assertNotRegex(new, r"[a-zA-Z0-9]\n[a-zA-Z0-9]|LV\.\s*\n\s*\d", key)
            if key[1] == ABILITY:
                by_index[key[2]].add(new)
        self.assertEqual(len(by_index), 193)
        for index, values in by_index.items():
            self.assertEqual(len(values), 1, index)
            self.assertEqual(sum(k[1:] == (ABILITY, index) for k in targets), 6, index)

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

    def test_pilot_enemies_and_quick_chat(self):
        def text(gmd, index):
            return self.packed[(r"\ui\gui_cmn.arc", rf"ui\00_message\{gmd}.gmd", str(index))]["MsgEn"]

        for index, name in {
            74: "大樹人", 85: "雞蛇", 182: "綠色守護者", 213: "鎧甲蟲", 229: "曼德拉草",
            238: "邪惡之眼", 255: "變異祖爾", 291: "祈禱的龍晶", 298: "大哥布林",
            313: "哈瓦內羅", 314: "焦黑樹人", 329: "卡托布雷帕斯", 343: "惡龍",
            350: "紅祖爾", 361: "惡龍", 378: "黑龍",
        }.items():
            self.assertEqual(text(r"enemy\enemy_name", index), name, index)
        for (group, index), phrase in {
            (3, 9): "謝謝你的好意，還是不用了。", (4, 21): "我要進行異界転移了。",
            (5, 21): "單人", (6, 96): "快起來！", (7, 12): "一起去收集High Orb (HO)吧！",
            (7, 27): "擺好招牌姿勢，預備！", (7, 30): "一、二、三，開始！",
            (7, 33): "來，說「茄子」！", (7, 48): "復活啦！！", (7, 65): "不給糖就搗蛋！",
            (8, 26): "讓敵人陷入崩潰狀態！", (8, 28): "擊飛力高的技能有效！",
        }.items():
            self.assertEqual(text(rf"simple_com\chat_com_text_{group:02}", index), phrase, (group, index))

    def test_repaired_input_and_color_tags(self):
        def check(gmd, index, copies=1, expected=None):
            rows = [r for r in self.rows if r["GmdPath"].endswith("\\" + gmd + ".gmd")
                    and r["ReadIndex"] == str(index)]
            self.assertEqual(len({r["ArcPath"] for r in rows}), copies, gmd)
            for row in rows:
                actual = TOKEN_RE.findall(row["MsgEn"])
                self.assertEqual(actual, expected if expected is not None else TOKEN_RE.findall(row["MsgJp"]),
                                 slot(row))
                self.assertEqual(actual.count("<KEYM>"), actual.count("</KEYM>"), slot(row))
                depth = 0
                for token in actual:
                    depth += int(token.startswith("<COL ")) - int(token == "</COL>")
                    self.assertIn(depth, (0, 1), slot(row))
                self.assertEqual(depth, 0, slot(row))

        check("area16_rank_reward", 12, expected=["<SPOT 910>", "<SPOT 944>"])
        for index in (2, 3):
            check("normal_skill_command_05", index, expected=[
                "<PADM>", "<KC ATTACK2>", "<KEYM>", "<KC ATTACK2>", "</KEYM>",
                "<PADM>", "<KC ATTACK2>", "<KEYM>", "<KC ATTACK1>", "<KC ATTACK2>", "</KEYM>",
            ])
        check("normal_skill_command_11", 3)
        for guide, index in ((27, 0), (29, 1), (29, 2), (80, 0), (214, 0), (224, 1),
                             (337, 0), (348, 1), (369, 1), (374, 0), (378, 1), (428, 0)):
            check(f"tutorial_guide_step{guide}", index)
        gold = ["<COL ffdc78>", "</COL>"]
        check("tutorial_guide_step238", 0, expected=gold * 3)
        check("tutorial_guide_step317", 0, expected=["<COL 78f5ff>", "</COL>"] + gold * 3)
        check("q10320701", 9, expected=["<COL ff2600>", "</COL>"])
        check("q60000008", 8)
        check("character_edit", 24, 2)
        check("item_strage_box", 93, 3)
        check("pawn_expedition", 19, 4)
        for index in (40, 43, 45):
            check("hud", index)
        for index in (71, 79):
            check("persona04", index, expected=["<VAL>"] * 3)

    def test_board_quest_variables_and_duplicate_keys(self):
        ids = (40000054, 40000061, 40000074, 40000096, 40000112, 40000137, 40000210, 40000222,
               40000285, 40200001, 40200012, 40200023, 40200028, 40200108, 40200117, 40200134,
               40200150, 40200157, 40300020, 40300023, 40300053, 40300107, 40300113, 40300139)
        for quest in ids:
            key = rf"\quest\q{quest}.arc", rf"ui\00_message\quest_info\q{quest}_00.gmd", "1"
            row = self.packed[key]
            self.assertEqual(row["Key"], "", key)
            tokens = TOKEN_RE.findall(row["MsgEn"])
            self.assertEqual(tokens, TOKEN_RE.findall(row["MsgJp"]), key)
            self.assertEqual(tokens.count("<LQVA>"), 1, key)
            self.assertEqual(tokens.count("<LQIM>") + tokens.count("<LQEM>"), 1, key)

    def test_tag_repair_guards(self):
        record = next(r for r in read_json(DATA / BATCH_FILES["d"]) if r["id"] == "D-3997")
        font = set(read_json(DATA / "font_charset.json")["codepoints"])
        self.assertFalse(validate_record("d", record, font))
        self.assertTrue(validate_record("d", dict(record, zh_text=record["jp_text"]), font))
        wrong = dict(record, refs=[dict(record["refs"][0], read_index=4)])
        self.assertTrue(validate_record("d", wrong, font))
        repair = dict(offset=6, before="", after="<LQVA>", left_context="<LQIM>")
        jp = "<LQIM><LQVA>"
        self.assertEqual(check_format_repair("<LQIM>", jp, repair, {}), jp)
        for source in ("<LQEM>", jp):
            with self.assertRaises(ValueError):
                check_format_repair(source, jp, repair, {})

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

    def test_pwtlk_greetings_and_ev005_alignment(self):
        expected_greetings = {
            "pwtlk01.gmd": ("よろしくお願いします", "請多多指教。"),
            "pwtlk02.gmd": ("お役に立てるかどうか――", "不知道能不能幫上忙呢――"),
            "pwtlk03.gmd": ("目指しましょう！\u3000共に勝利を！！", "一起朝目標邁進吧！共同贏得勝利！！"),
            "pwtlk04.gmd": ("協力し、ともに使命達成を", "齊心協力，共同完成使命。"),
            "pwtlk05.gmd": ("ご機嫌麗しゅう。誉れ高き覚者殿", "您好，尊敬的覺者閣下。"),
            "pwtlk06.gmd": ("よぉし、ぼくも頑張ります！", "好，我也會加油的！"),
            "pwtlk07.gmd": ("おう！\u3000覚者様、よろしくお願いします", "哦！覺者大人，請多多關照！"),
            "pwtlk08.gmd": ("素敵な方。お目にかかれて光栄よ", "真是位了不起的人呢，很榮幸能見到您。"),
        }
        for name, (exp_jp, exp_zh) in expected_greetings.items():
            row = self.packed[(r"\game_common.arc", rf"ui\00_message\pw\{name}", "0")]
            self.assertEqual(row["MsgJp"], exp_jp, name)
            self.assertEqual(row["MsgEn"], exp_zh, name)
        # Keep the real pawn-learned-specialty line intact at #124.
        spec = self.packed[(r"\game_common.arc", r"ui\00_message\pw\pwtlk01.gmd", "124")]
        self.assertEqual(spec["MsgJp"], "雇われたポーンから、特技を学びました！")
        self.assertEqual(spec["MsgEn"], "我從受雇的隨從那裏學到了特技！")

        ev15 = self.packed[(r"\event\st0133\st0133ev005.arc", r"ui\00_message\event\st0133\ev005.gmd", "15")]
        ev16 = self.packed[(r"\event\st0133\st0133ev005.arc", r"ui\00_message\event\st0133\ev005.gmd", "16")]
        self.assertEqual(ev15["MsgJp"], "辛い報せだが――伝えておこう――")
        self.assertIn("難過的消息", ev15["MsgEn"])
        self.assertIn("誠に立派な最期であった", ev16["MsgJp"])
        self.assertIn("父親大人", ev16["MsgEn"])

        en_csv = DATA.parents[2] / "DDON-translation" / "English" / "gmd.csv"
        if en_csv.exists():
            en_pw = {}
            with en_csv.open(encoding="utf-8-sig", newline="") as f:
                reader = csv.reader(f)
                next(reader, None)
                for r in reader:
                    if len(r) >= 8 and r"\pw\pwtlk" in r[4].lower():
                        en_pw[(r[5].lower(), r[4].lower(), str(r[7]))] = r[2].replace("\r\n", "\n").strip()
            checked = 0
            for row in self.rows:
                if r"\pw\pwtlk" not in row["GmdPath"].lower():
                    continue
                k = (row["ArcPath"].lower(), row["GmdPath"].lower(), str(row["ReadIndex"]))
                if k in en_pw:
                    self.assertEqual(row["MsgJp"].replace("\r\n", "\n").strip(), en_pw[k], k)
                    checked += 1
            self.assertGreaterEqual(checked, 1221)

    def test_equipment_type_mismatch_fixes(self):
        items = {
            int(r["ReadIndex"]): (r["MsgJp"], r["MsgEn"])
            for r in self.rows
            if r["GmdPath"].lower() == r"ui\00_message\common\item_name.gmd"
        }
        expected = {
            6953: ("豪傑のデュアルハンズ", "豪傑之器"),
            6271: ("アルケミーシーザー", "煉金凱撒臂甲"),
            5408: ("アルビオン", "白堊臂甲"),
            5731: ("邪印のソウルランペイジ", "邪印的狂魂魔弓"),
            5726: ("ドラゴンズスペル", "龍之魔弓"),
            8653: ("真・ポリッシュドスペル", "真·精工魔弓"),
            8758: ("クリムゾンスペル", "緋紅魔弓"),
            8835: ("スペルオブストライフ", "爭鬥魔弓"),
            9404: ("デザストル", "災禍大杖"),
            4143: ("マジシャンズソート", "術士之杖"),
            5073: ("ルズレスエンフォーサー", "酷吏之杖"),
            5063: ("エキストラクター", "萃取之杖"),
            9909: ("オーフリングケイン【柳緑】", "奧爾弗林法杖【柳綠】"),
            10008: ("オーフリングケイン【朱】", "奧爾弗林法杖【朱】"),
            10020: ("オーフリングケイン【精】", "奧爾弗林法杖【精】"),
            9654: ("オーフリングケイン【鉄】", "奧爾弗林法杖【鐵】"),
            5538: ("サーヴァントフェイト", "從者命運匕首"),
            5543: ("ディープクリムゾン", "深紅匕首"),
            8796: ("ブレイドオブバンガード", "先鋒大劍"),
            6947: ("遺宝のウイングボウ", "遺寶之弓"),
            6971: ("遺宝のツインスペル", "遺寶魔弓"),
            6899: ("遺宝のレイスソード", "遺寶的怨靈劍"),
            19859: ("アルキュミア・マグナ", "大煉金披風"),
            14350: ("リーベルタスローブ", "自由長袍"),
            13173: ("獄卒のアームドベルト", "獄卒的武裝胸帶"),
            17514: ("アイアングリーブ", "鐵製護脛"),
            18374: ("パラディングリーブ", "聖騎士護脛"),
            18511: ("モノクロームグリーブ", "黑白護脛"),
            18788: ("パンディットグリーブ", "班迪特護脛"),
            19020: ("聖印のグラドナスグリーブ", "聖印格拉多納斯護脛"),
        }
        for ridx, exp in expected.items():
            self.assertEqual(items.get(ridx), exp, ridx)

    def test_pawn_cultivation_down_time_fix(self):
        matches = {
            (r["ArcPath"], str(r["ReadIndex"])): (r["MsgJp"], r["MsgEn"])
            for r in self.rows
            if r["GmdPath"].lower() == r"ui\00_message\ui\pawn_cultivation.gmd"
            and r["Key"] == "pawn_cultivation_element_2_2"
        }
        expected = {
            (r"\MyRoom.arc", "11"): ("ダウン時", "倒地時"),
            (r"\ui\uGUIArisenCard.arc", "11"): ("ダウン時", "倒地時"),
        }
        self.assertEqual(matches, expected)


if __name__ == "__main__":
    unittest.main()
