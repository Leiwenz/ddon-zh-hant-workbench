"""Repair all font gaps in the cached translation and produce Batch F."""

import argparse
import re
import unicodedata

from job2_translation import (
    F_BATCH, G_BATCH, TOKEN, TOOLS, charset, expanded, existing,
    identity, load_json, missing_chars, read_rows, records_for, translation_errors, write_json,
)


class FontRepair:
    def __init__(self):
        rules = load_json(TOOLS / "char_mapping_rules.json")
        self.overrides = rules["source_overrides"]
        self.phrases = rules["phrases"]
        self.phrase_pattern = re.compile("|".join(
            re.escape(phrase) for phrase in sorted(self.phrases, key=lambda phrase: (-len(phrase), phrase))
        ))
        self.characters = str.maketrans(rules["characters"])

    def __call__(self, source):
        if source in self.overrides:
            return self.overrides[source]
        text = []
        start = 0
        for token in TOKEN.finditer(source):
            text.append(self.prose(source[start:token.start()]))
            text.append(token.group())
            start = token.end()
        text.append(self.prose(source[start:]))
        return "".join(text).strip()

    def prose(self, source):
        # The cache hard-wraps prose in the middle of words. Join those wraps
        # while retaining spacing for labels and codes.
        value = re.sub(r"[ \t\u3000]*[\r\n]+[ \t\u3000]*", "\n", source)
        value = re.sub(r"(?<=[\u3400-\u9fff，。！？：；、）》」】―])\n(?=[\u3400-\u9fff《「【，。！？])", "", value)
        value = "".join(" " if unicodedata.category(ch) == "Cc" else ch
                        for ch in value if unicodedata.category(ch) != "Cf")
        return self.phrase_pattern.sub(
            lambda match: self.phrases[match.group()], value
        ).translate(self.characters)


def font_candidates(rows, covered, font):
    for row in rows:
        if identity(row) not in covered and missing_chars(row["msg_en"], font):
            yield row


def build_f(candidates, mixed, font, repair):
    changes = {}
    for row in candidates:
        ref = identity(row)
        if ref in mixed:
            continue
        target = repair(row["msg_en"])
        if errors := translation_errors(row["msg_en"], target, font):
            raise ValueError(f"{ref!r}: {', '.join(errors)}\n{target}\n{row['msg_jp']}")
        if ref in changes and changes[ref][1] != target:
            raise ValueError(f"Cache variants produced different Batch F translations: {ref!r}")
        changes[ref] = (row, target)
    return records_for("F", changes.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", action="store_true", help="include font gaps also assigned to G")
    args = parser.parse_args()
    covered = {identity(row) for _, _, row in expanded(existing())}
    font = charset()
    candidates = list(font_candidates(read_rows(), covered, font))
    mixed = set()
    if not args.stage and G_BATCH.exists():
        mixed = {identity(row) for _, _, row in expanded({"g": G_BATCH})}
    records = build_f(candidates, mixed, font, FontRepair())
    write_json(F_BATCH, records)
    count = sum(len(record["refs"]) for record in records)
    print(f"Batch F: {len(candidates)} cache rows with gaps, {len(records)} groups / {count} identities")


if __name__ == "__main__":
    main()
