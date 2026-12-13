"""Verify the committed Job 2 artifacts against the original cache and font."""

import re
from collections import Counter, defaultdict

from build_supplement_mod import check_format_repair, index_g_repairs
from extract_batch_f_missing_chars import FontRepair
from extract_batch_g_mixed_cleanup import MixedCleanup, RULES, STORE_KEYS
from job2_translation import (
    F_BATCH, G_AUDIT, G_BATCH, TOKEN, charset, expanded, existing, identity,
    load_json, missing_chars, read_rows, translation_errors,
)


NAMED_RESIDUE = re.compile(
    r"offl?ing(?:bow|sword|cain|breaker|shell|dagger|rod|wangs|shooter)|"
    r"darkparazonium|crimsonfilangi|everlance|sniprince|snaipglove|"
    r"modestree|modotte|wildhunt|melgoda|relicsteel|alchemy熟練工|"
    r"grand\s*mission|expedition\s+support|seidun|seidon|所有box|"
    r"^\s*(?:buy|sell)\s*[（(]",
    re.I,
)


def main():
    font = charset()
    rules = load_json(RULES)
    audit = load_json(G_AUDIT)
    cache = defaultdict(list)
    for row in read_rows():
        cache[identity(row)].append(row)
    cache_count = sum(map(len, cache.values()))
    repairs_by_ref = index_g_repairs(audit)

    paths = {**existing(), "f": F_BATCH, "g": G_BATCH}
    overlays = {}
    counts = Counter()
    prior_counts = Counter()
    changed_b = set(rules["prior_batch_cleanup"]["batch_b_cleaned_ids"])
    strict_unchanged_format = Counter()
    for batch, record, row in expanded(paths):
        ref = identity(row)
        if ref in overlays:
            raise ValueError(f"Duplicate overlay {ref!r} in {overlays[ref][0]} and {batch}")
        overlays[ref] = (batch, row)
        counts[batch] += 1
        if batch == "b" and record["id"] in changed_b:
            prior_counts["batch_b_cleaned"] += 1
            if errors := translation_errors(record["source_text"], row["msg_en"], font):
                raise ValueError(f"{record['id']}: {errors}")
        if batch not in ("f", "g"):
            continue
        source, jp = record["source_text"], record["jp_text"]
        if not any((r["msg_en"], r["msg_jp"]) == (source, jp) for r in cache.get(ref, ())):
            raise ValueError(f"{record['id']} does not match the cache: {ref!r}")
        expected = source
        for repair in repairs_by_ref.get(ref, ()):
            if batch != "g":
                raise ValueError(f"Unexpected restoration log outside Batch G: {ref!r}")
            expected = check_format_repair(expected, jp, repair, rules["decorative_labels"])
        if errors := translation_errors(expected, row["msg_en"], font):
            raise ValueError(f"{record['id']} {ref!r}: {errors}")
        if TOKEN.findall(source) == TOKEN.findall(row["msg_en"]):
            strict_unchanged_format[batch] += 1
    if repairs_by_ref.keys() - overlays.keys():
        raise ValueError("Restoration log contains references absent from the overlay")
    if prior_counts["batch_b_cleaned"] != len(changed_b):
        raise ValueError("Batch B audit and current entries disagree")

    missing_before = 0
    missing_after = 0
    missing_after_prior = 0
    gaps = set()
    points = set()
    store_before = Counter()
    store_after = Counter()
    named_before = set()
    named_after = set()
    unresolved = {}
    cleanup = MixedCleanup(FontRepair())
    for ref, rows in cache.items():
        batch, override = overlays.get(ref, (None, None))
        for row in rows:
            source = row["msg_en"]
            glyphs = missing_chars(source, font)
            missing_before += bool(glyphs)
            if glyphs and batch in (None, "f", "g"):
                missing_after_prior += 1
                gaps.add(ref)
                points.update(glyphs)
            final = override["msg_en"] if override else source
            missing_after += bool(missing_chars(final, font))
            if NAMED_RESIDUE.search(source):
                named_before.add(ref)
            # title00.gui draws the decorative title with calli109. The
            # localized subtitle is a separate entry and remains checked.
            latin_title = (
                ref == (r"\ui\gui_cmn.arc", r"ui\00_message\ui\shop_title.gmd",
                        3, "shop_title_cycle_contents", 3)
                and final == row["msg_jp"] == "Grand Mission"
            )
            if NAMED_RESIDUE.search(final) and not latin_title:
                named_after.add(ref)
            if row["key"] in STORE_KEYS:
                store_before[row["key"]] += 1
                if batch == "g" and final != source and not NAMED_RESIDUE.search(final):
                    store_after[row["key"]] += 1
            _, category, _, residue = cleanup.new_text({**row, "msg_en": final})
            if category or residue:
                unresolved[ref] = (category, residue, final)

    if (
        missing_after or named_after or unresolved or store_before != store_after
        or set(store_before) != STORE_KEYS
    ):
        raise ValueError(
            f"Overlay incomplete: missing={missing_after}; named leftovers={len(named_after)}; "
            f"shop={store_after!r}/{store_before!r}; "
            f"remaining={len(unresolved)}, examples={list(unresolved.items())[:6]!r}"
        )
    if any(overlays.get(ref, (None,))[0] not in ("f", "g") for ref in gaps):
        raise ValueError("Some gap identities lack a Batch F/G repair")
    overlap = sum(overlays[ref][0] == "g" for ref in gaps)
    actual = {
        "effective_cache_rows": cache_count,
        "effective_cache_identities": len(cache),
        "font_gap_cache_rows_after_prior_batches": missing_after_prior,
        "font_gap_identities_after_prior_batches": len(gaps),
        "font_gap_codepoints_after_prior_batches": len(points),
        "batch_f_identities": counts["f"],
        "batch_g_identities": counts["g"],
        "batch_g_also_fixes_font_gaps": overlap,
    }
    for key, value in actual.items():
        if audit[key] != value:
            raise ValueError(f"Audit mismatch for {key}: {audit[key]!r} vs {value!r}")

    # Exercise empty dual-language labels even when the current source has no
    # instance of the exact spelling shown in the Job 2 instructions.
    for english, expected in (("Sell( ) 出售", "出售"), ("Buy( )", "購買"), ("Sell(賣出)", "出售")):
        test = {"msg_en": english, "msg_jp": "", "key": "", "gmd_path": "shop.gmd"}
        if cleanup.new_text(test)[0] != expected:
            raise ValueError(f"UI label rule failed for {english!r}")

    print(f"Font: {len(font)} code points. Effective cache: {cache_count} rows / {len(cache)} identities")
    print(f"Font gaps: {missing_before} raw cache rows -> {missing_after_prior} after A-E "
          f"({len(gaps)} identities, {len(points)} code points) -> {missing_after} after A-G")
    print(f"A-G: {len(overlays)} unique identities; 0 duplicates; F/G overlap assigned to G: {overlap}")
    print(f"F/G: {counts['f']} / {counts['g']} rows; 0 empty, 0 controls, 0 font errors, 0 format errors")
    print(f"Exact source token sequence: F {strict_unchanged_format['f']}/{counts['f']}, "
          f"G {strict_unchanged_format['g']}/{counts['g']}; "
          f"{len(repairs_by_ref)} G rows with documented spelling/label restorations")
    print(f"Mixed residue: {len(unresolved)} unresolved rows; {len(named_before)} named examples/family "
          f"identities cleared; shop {sum(store_after.values())} references across {len(store_after)} keys")


if __name__ == "__main__":
    main()
