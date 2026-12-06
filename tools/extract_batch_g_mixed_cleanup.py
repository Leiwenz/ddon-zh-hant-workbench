"""Audit mixed-language cache text, repair Batch G and resolve its overlap with Batch F."""

import argparse
import re
import unicodedata
from collections import Counter, defaultdict

from extract_batch_f_missing_chars import FontRepair, build_f, font_candidates
from job2_translation import (
    F_BATCH, G_AUDIT, G_BATCH, HAN, LATIN, TOKEN, TOOLS, charset, expanded,
    existing, identity, load_json, missing_chars, read_rows, records_for, translation_errors,
    visible, write_json,
)


RULES = TOOLS / "mixed_cleanup_rules.json"
CONTROL_TAG = re.compile(r"</?[A-Za-z][A-Za-z0-9_]*(?: [\w.+:-]+)*>")
STORE_KEYS = {
    "CLAN_KYOTEN_MSG_EXT_BUFF_TITLE", "submenu_sort_buy_ascending",
    "submenu_sort_buy_descending", "item_title_sell_en", "title_allbox_e",
}
UI_LABEL = re.compile(r"^\s*(?:Buy|Sell)\s*(?:[(（]|$)", re.I)
GEAR_SUFFIX = re.compile(r"【[\u3400-\u9fffIVXⅠ-Ⅻ]+】")
RUNTIME_TOKEN = re.compile(
    r"(?:/?COL|STG|LQVA|LQEM|LQIM|NAME|QDEL|VAL|SPOT|AREA|ITEM|"
    r"UNIT|UNTN|ICON|KC|KCT|KCP|SQDI|EMNM|HAVE|NPC|PFWD|PADM|KEYM|DATE)"
)
OPEN = r"[<＜〈《【（(\[“\"‘]"
CLOSE = r"[>＞〉》】）)\]”\"’]"
SPECIFIC_TOKEN_SPELLINGS = {
    "<UNTN TK>": ("<UNITNTK>",),
    "<VAL PRICE_PARLOR_TK>": ("<VALPRICE_PAROLOR_TK>",),
    "<VAL PRICE_REBORN_TK>": ("<VALPRICE_REBRN_TK>",),
    "<KC UI_GAME_MENU>": ("<KC UI_GOME_MENU>",),
}


def compact(text):
    return re.sub(r"\s+", "", text).casefold()


def same_token(left, right):
    return " ".join(left.casefold().split()) == " ".join(right.casefold().split())


def jp_token_spellings(token):
    if token.startswith("<") and RUNTIME_TOKEN.match(token[1:-1]):
        return token[1:-1]
    if token.startswith("%") and token != "%%":
        return token[1:]
    return ""


def restore_tokens(source, jp):
    """Restore only damaged spellings that can be matched to a token in MsgJp."""
    normalized = source
    repairs = []
    jp_tokens = Counter(TOKEN.findall(jp))
    malformed_close = r"<COL\s+＞"
    missing_col = jp_tokens["</COL>"] - TOKEN.findall(normalized).count("</COL>")
    if missing_col > 0:
        for match in reversed(list(re.finditer(malformed_close, normalized))[-missing_col:]):
            normalized = normalized[:match.start()] + "</COL>" + normalized[match.end():]
            repairs.append({"offset": match.start(), "before": match.group(), "after": "</COL>"})
    for token, required in sorted(jp_tokens.items(), key=lambda item: -len(item[0])):
        spelling = jp_token_spellings(token)
        if not spelling:
            continue
        # Keep byte-for-byte spellings already present, including case.
        existing = sum(same_token(t, token) for t in TOKEN.findall(normalized)
                       if not t.startswith("<") or CONTROL_TAG.fullmatch(t))
        if existing >= required:
            continue
        inner = r"\s*".join(re.escape(char) for char in spelling if not char.isspace())
        if token.startswith("<"):
            opening = rf"{OPEN}/?" if spelling.startswith("COL ") else OPEN
            alternatives = [
                rf"{opening}\s*{inner}\s*{CLOSE}",
                rf"[<＜〈]\s*{inner}(?![A-Za-z0-9_])",
                rf"(?<![A-Za-z0-9_/]){inner}\s*[>＞〉]",
            ]
            # Opening/closing color tags are only valid with delimiters.
            if not spelling.startswith(("COL", "/COL")):
                alternatives.append(rf"(?<![A-Za-z0-9_]){inner}(?![A-Za-z0-9_])")
        else:
            alternatives = [rf"[%％]\s*{inner}(?![A-Za-z0-9_])"]
            if spelling[0].isdigit():
                alternatives.append(rf"(?<![A-Za-z0-9_%]){inner}(?![A-Za-z0-9_])")
        aliases = SPECIFIC_TOKEN_SPELLINGS.get(token, ())
        pattern = re.compile("|".join([*map(re.escape, aliases), *alternatives]), re.I)
        found = 0
        for match in reversed(list(pattern.finditer(normalized))):
            if found == required - existing:
                break
            # A span already constituting a real, differently spelled token
            # remains intact. Recover only compressed or damaged spellings.
            if any(m.start() < match.end() and m.end() > match.start()
                   and compact(m.group()) != compact(token)
                   and CONTROL_TAG.fullmatch(m.group()) and " " in m.group()
                   and m.group() not in aliases
                   for m in TOKEN.finditer(normalized)):
                continue
            original = match.group()
            if same_token(original, token) or any(m.start() <= match.start() < m.end()
                                        and same_token(m.group(), token)
                                        for m in TOKEN.finditer(normalized)):
                continue
            normalized = normalized[:match.start()] + token + normalized[match.end():]
            repairs.append({"offset": match.start(), "before": original, "after": token})
            found += 1
    return normalized, repairs


class MixedCleanup:
    def __init__(self, font_repair):
        self.rules = load_json(RULES)
        self.font_repair = font_repair
        self.phrases = self.rules["phrases"]
        self.terms = {word.casefold(): replacement for word, replacement in self.rules["terms"].items()}
        self.keep = set(self.rules["preserve"]["terms"])
        self.exact = self.rules["source_overrides"]
        self.decorations = self.rules["decorative_labels"]
        self.prose_tokens = re.compile(TOKEN.pattern + "|" + "|".join(
            re.escape(phrase) for phrase in self.rules["preserve"]["phrases"]
        ))
        self.phrase_pattern = re.compile("|".join(
            re.escape(word) for word in sorted(self.phrases, key=lambda word: (-len(word), word))
        ))

    def preserved(self, word, plain, row):
        if word in self.keep:
            return True
        jp = unicodedata.normalize("NFKC", visible(row["msg_jp"]))
        # Development asset IDs and class/version hints appear identically in
        # Japanese. Preserve the actual identifier, not an arbitrary acronym.
        token = re.escape(word)
        if re.search(rf"(?<![A-Za-z]){token}(?![A-Za-z])", jp, re.I):
            if len(word) <= 3 or word in self.rules["preserve"]["context_terms"]:
                return True
        if re.fullmatch(r"[IVX]{1,5}", word) and (
            GEAR_SUFFIX.search(plain) or re.search(r"[Ⅰ-ⅫＩＶＸ]", row["msg_jp"])
        ):
            return True
        if re.match(r"\s*/d\s+", plain) and re.match(r"\s*/d\s+", jp):
            return True
        return False

    def new_text(self, row):
        source, jp = row["msg_en"], row["msg_jp"]
        if not (HAN.search(source) or UI_LABEL.match(source) or row["key"] in STORE_KEYS):
            return source, "", [], []
        restored, repairs = restore_tokens(source, jp)
        category = "runtime_tokens" if repairs else ""
        for label, (japanese, translated) in self.decorations.items():
            if japanese not in jp:
                continue
            for match in reversed(list(re.finditer(re.escape(label), restored))):
                offset = match.start()
                restored = restored[:offset] + translated + restored[match.end():]
                repairs.append({"offset": offset, "before": label, "after": translated})
                if not category:
                    category = "fragments"

        exact = self.exact.get(source)
        if exact is not None:
            category, target = exact
        elif UI_LABEL.match(source):
            category = "shop_ui"
            target = "出售" if source.lstrip().lower().startswith("sell") else "購買"
        else:
            target = self.replace_prose(restored, row)
            if target != restored and not category:
                category = self.categorize(row)
        if not category:
            return source, "", [], self.residue(restored, row)
        target = self.font_repair(target)
        # Word replacement can expose an adjacent phrase, such as "氏族酒巴".
        target = self.replace_prose(target, row)
        return target, category if target != source else "", repairs, self.residue(target, row)

    def categorize(self, row):
        gmd = row["gmd_path"].lower()
        if row["key"] in STORE_KEYS or "\\item_strage_box.gmd" in gmd:
            return "shop_ui"
        if gmd.endswith(("\\item_name.gmd", "\\item_info.gmd", "\\enemy_name.gmd", "\\spot_name.gmd")):
            return "gear_and_names"
        if re.search(r"\b(?:En|duo|x000b)\b", visible(row["msg_en"])):
            return "fragments"
        return "mixed_terms"

    def replace_prose(self, source, row):
        parts = []
        start = 0
        for token in self.prose_tokens.finditer(source):
            parts.append(self.replace_part(source[start:token.start()], row))
            parts.append(token.group())
            start = token.end()
        parts.append(self.replace_part(source[start:], row))
        return "".join(parts)

    def replace_part(self, text, row):
        if self.phrases:
            text = self.phrase_pattern.sub(lambda match: self.phrases[match.group()], text)

        def replace(match):
            original = match.group()
            word = unicodedata.normalize("NFKC", original)
            if self.preserved(word, text, row):
                return original
            return self.terms.get(word.casefold(), original)

        return LATIN.sub(replace, text)

    def residue(self, value, row):
        plain = self.prose_tokens.sub(" ", value)
        return [
            match.group() for match in LATIN.finditer(plain)
            if not self.preserved(unicodedata.normalize("NFKC", match.group()), plain, row)
        ]


def format_source(source, repairs):
    expected = source
    for repair in repairs:
        start = repair["offset"]
        end = start + len(repair["before"])
        if expected[start:end] != repair["before"]:
            raise ValueError(f"Invalid restoration span: {repair!r}")
        expected = expected[:start] + repair["after"] + expected[end:]
    return expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inspect", action="store_true", help="print the remaining comparable rows")
    args = parser.parse_args()
    font = charset()
    font_repair = FontRepair()
    cleanup = MixedCleanup(font_repair)
    paths = existing()
    old = list(expanded(paths))
    covered = {identity(row) for _, _, row in old}
    rows = list(read_rows())
    changes = {}
    unresolved = defaultdict(list)
    retained = Counter()
    repair_log = {}
    errors = []
    for row in rows:
        ref = identity(row)
        if ref in covered:
            continue
        target, category, repairs, residue = cleanup.new_text(row)
        if residue:
            unresolved[(row["msg_en"], row["msg_jp"])].append((ref, residue, target))
        if not category:
            if HAN.search(visible(row["msg_en"])):
                retained.update(set(LATIN.findall(visible(row["msg_en"]))))
            continue
        if errors_found := translation_errors(format_source(row["msg_en"], repairs), target, font):
            errors.append((ref, errors_found, row["msg_en"], target, row["msg_jp"]))
        if ref in changes and changes[ref][1] != target:
            raise ValueError(f"Cache variants produced different Batch G translations: {ref!r}")
        changes[ref] = (row, target, category)
        if repairs:
            repair_log[ref] = repairs

    old_findings = {}
    for batch, record, row in old:
        target, category, repairs, residue = cleanup.new_text(row)
        if category or residue:
            old_findings[(batch, record["id"])] = (row, target, category, repairs, residue)

    if args.inspect:
        print(f"{len(changes)} G changes; {len(unresolved)} unresolved groups; {len(errors)} validation failures")
        print(f"Prior batch findings: {len(old_findings)}")
        for (source, jp), refs in unresolved.items():
            print(f"Unresolved: {refs[0][0]!r}: {refs[0][1]!r}\n{source!r}\n{jp!r}")
        for error in errors:
            print(f"Validation failure: {error!r}")
        for (batch, entry), (row, target, _, _, residue) in old_findings.items():
            print(f"Prior batch {batch} {entry}: {row['msg_en']!r} -> {target!r} ({residue!r})")
        return
    if errors or unresolved or old_findings:
        raise ValueError("Mixed cleanup is incomplete. Run with --inspect to review unresolved cases.")
    candidates = list(font_candidates(rows, covered, font))
    f_records = build_f(candidates, changes, font, font_repair)
    g_records = records_for("G", ((row, target) for row, target, _ in changes.values()))
    overlap = set(map(identity, candidates)) & changes.keys()
    write_json(F_BATCH, f_records)
    write_json(G_BATCH, g_records)
    write_json(G_AUDIT, {
        "effective_cache_rows": len(rows),
        "effective_cache_identities": len(set(map(identity, rows))),
        "font_gap_cache_rows_after_prior_batches": len(candidates),
        "font_gap_identities_after_prior_batches": len(set(map(identity, candidates))),
        "font_gap_codepoints_after_prior_batches": len(set().union(
            *(missing_chars(row["msg_en"], font) for row in candidates)
        )),
        "batch_f_groups": len(f_records),
        "batch_f_identities": sum(len(record["refs"]) for record in f_records),
        "batch_g_groups": len(g_records),
        "batch_g_identities": len(changes),
        "batch_g_categories": Counter(category for _, _, category in changes.values()),
        "batch_g_also_fixes_font_gaps": len(overlap),
        "prior_batch_cleanup": cleanup.rules["prior_batch_cleanup"],
        "runtime_and_decorative_repairs": [
            {"identity": ref, "repaired_spellings": repairs}
            for ref, repairs in sorted(repair_log.items())
        ],
        "preserved_terms_on_unmodified_cache_rows": dict(sorted(retained.items())),
        "prior_batch_remaining_findings": len(old_findings),
        "unresolved_candidate_groups": len(unresolved),
    })
    print(f"Batch F: {len(f_records)} groups; Batch G: {len(g_records)} groups / {len(changes)} identities")
    print(f"F/G overlap assigned to G: {len(overlap)} identities")


if __name__ == "__main__":
    main()
