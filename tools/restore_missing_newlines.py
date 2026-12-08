#!/usr/bin/env python3
"""Restore DDON message line breaks in Batches D, F and G."""

import argparse
import json
import re
import unicodedata
from bisect import bisect_left
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path
from tempfile import NamedTemporaryFile

from build_supplement_mod import (
    BATCH_FILES, LEGACY_TOKEN_RE, TOKEN_RE, ensure_utf8_stdio, load_json, validate_record,
)


DATA = Path(__file__).resolve().parent / "supplement_data"
LINE_END = re.compile(r"(\r?\n)")
SKILL_INFO = re.compile(
    r"(?:^|/)(?:(?:custom|normal)_skill_info_[^/]+|dragon_skill/skill_info|"
    r"ability_info|job_info)\.gmd$",
    re.I,
)
REFLOW = re.compile(r"(?:^|/)(?:mandragora_species_info\.gmd|tutorial_guide/)", re.I)
CLOSING = frozenset("，。、！？：；）》」』,.!?:;】〕〉”’]…‥")
OPENING = frozenset("（《「『【〔〈“‘([※・")
SENTENCE_END = frozenset("。！？!?")
CLAUSE_END = frozenset("，、；：/／,;:—―")
STRUCTURE = re.compile(r"<COL [^<>\r\n]+>|</COL>|LV[.．][0-9０-９]+|[※【・]", re.I)
BRACE_TOKEN = re.compile(r"\{[^{}\r\n]*\}")
FORMAT_PATTERN = f"(?:{TOKEN_RE.pattern}|{LEGACY_TOKEN_RE.pattern}|{BRACE_TOKEN.pattern})"
PART = re.compile(
    rf"(?P<format>{FORMAT_PATTERN})|[A-Za-z0-9]+(?:[._'-][A-Za-z0-9]+)*"
    r"|[…‥―—─－]{2,}|\.{2,}|.",
    re.S,
)
LAYOUT_TAG = re.compile(r"</?(?:COL(?: [^<>]+)?|PADM|KEYM|Say)>", re.I)


def pieces(text):
    """Yield indivisible pieces with their visible stand-in and width in half units."""
    for match in PART.finditer(text):
        part = match[0]
        if match.lastgroup == "format":
            # Substitutions can display a glyph or word. Its runtime width is unknown.
            yield part, "" if LAYOUT_TAG.fullmatch(part) else "\ufffc", 0
        else:
            width = sum(
                1 if ch.isascii() else 2 for ch in part
                if unicodedata.category(ch) not in {"Cc", "Cf"}
            )
            yield part, part.strip() if width else "", width


def line_width(text):
    return sum(width for _, _, width in pieces(text.rstrip()))


def max_line_width(text):
    return max(map(line_width, LINE_END.split(text)))


def starts_with_punctuation(text):
    first = next((visible[0] for _, visible, _ in pieces(text) if visible), "")
    return first in CLOSING


def aligned_breaks(source, target):
    """Find old breaks with matching text immediately on both sides."""
    source_indices = [index for index, ch in enumerate(source) if not ch.isspace()]
    target_indices = [index for index, ch in enumerate(target) if not ch.isspace()]
    source_compact = "".join(source[index] for index in source_indices)
    target_compact = "".join(target[index] for index in target_indices)
    matcher = SequenceMatcher(None, source_compact, target_compact, autojunk=False)
    old_breaks = [bisect_left(source_indices, match.start()) for match in LINE_END.finditer(source)]
    positions = {
        target_indices[block.b + cut - block.a]
        for block in matcher.get_matching_blocks()
        for cut in old_breaks
        if block.a < cut < block.a + block.size
    }
    return positions, matcher.ratio()


def structural_breaks(reference, target):
    def markers(text):
        found = defaultdict(list)
        for match in STRUCTURE.finditer(text):
            key = unicodedata.normalize("NFKC", match[0]).casefold()
            found["<col>" if key.startswith("<col ") else key].append(match)
        return found

    target_markers = markers(target)
    positions = set()
    for key, matches in markers(reference).items():
        if len(matches) != len(target_markers[key]):
            continue
        for old, new in zip(matches, target_markers[key]):
            if key == "</col>":
                if reference[old.end():].lstrip(" \t\u3000").startswith(("\n", "\r\n")):
                    next_text = target[new.end():]
                    positions.add(len(target) - len(next_text.lstrip(" \t\u3000")))
            else:
                line_start = reference.rfind("\n", 0, old.start()) + 1
                if line_start and not reference[line_start:old.start()].strip():
                    positions.add(new.start())
    return positions


def wrap_line(text, target, limit, structural, aligned, flattened_spaces):
    """Choose legal breaks using reference structure, punctuation and visual width."""
    spans = list(pieces(text))
    size = len(spans)
    offsets = [0]
    widths = [0]
    counts = [0]
    for part, visible, width in spans:
        offsets.append(offsets[-1] + len(part))
        widths.append(widths[-1] + width)
        counts.append(counts[-1] + len(visible))

    following = [""] * (size + 1)
    for i in range(size - 1, -1, -1):
        following[i] = (spans[i][1][:1] or following[i + 1])

    ends = {size: (len(text), line_width(text), 0)}
    preceding = ""
    for i in range(1, size):
        left, visible, _ = spans[i - 1]
        right = spans[i][0]
        preceding = visible[-1:] or preceding
        if (
            not preceding or preceding in OPENING or following[i] in CLOSING
            or not following[i] or right.isspace()
            or left.lower().startswith("<col ") or right.lower() == "</col>"
        ):
            continue
        pos = offsets[i]
        trim = (
            left == " " and pos >= 2 and not text[pos - 2].isspace()
            and pos in flattened_spaces
        )
        if preceding in SENTENCE_END:
            penalty = 19
        elif preceding in CLAUSE_END or left.isspace():
            penalty = 28
        else:
            penalty = 60
        if pos in aligned:
            penalty -= 41
        if pos in structural:
            penalty -= 54
        ends[i] = (pos - trim, widths[i] - int(left.isspace()), penalty)

    # A reference marker is cheaper to respect than to leave inside a line.
    anchors = [0]
    for i in range(1, size + 1):
        anchors.append(anchors[-1] + (i in ends and offsets[i] in structural))

    # Minimize cost from the end of the message back to its start. Existing
    # line breaks are handled by the caller, so these slices only add breaks.
    suffix = {size: (0, size)}
    boundaries = [0, *sorted(ends)]
    for index in range(len(boundaries) - 2, -1, -1):
        start = boundaries[index]
        best = (float("inf"), size)
        for next_index in range(index + 1, len(boundaries)):
            stop = boundaries[next_index]
            _, end_width, penalty = ends[stop]
            width = end_width - widths[start]
            if width > limit:
                break
            if (start == 0 and stop == size) or stop not in suffix:
                continue
            count = counts[stop] - counts[start]
            orphan = 300 if count < 3 else 0
            skipped = anchors[stop - 1] - anchors[start]
            balance = (width - target) ** 2 // (16 if stop == size else 10)
            balance += max(0, width - target) ** 2
            cost = suffix[stop][0] + penalty + orphan + 360 * skipped + balance
            best = min(best, (cost, stop))
        if best[0] < float("inf"):
            suffix[start] = best

    if 0 not in suffix:
        raise ValueError("no legal line breaks within the width limit")
    lines = []
    start = 0
    while start < size:
        stop = suffix[start][1]
        lines.append(text[offsets[start]:ends[stop][0]])
        start = stop
    return "\n".join(lines)


def restore_record(record):
    source, jp, old = (record.get(key, "") for key in ("source_text", "jp_text", "zh_text"))
    path = record["gmd_path"].replace("\\", "/")
    skill = bool(SKILL_INFO.search(path))
    jp_width = max_line_width(jp)
    limit = max(56, jp_width + 8)
    lost = "\n" in source and "\n" not in old
    if lost and line_width(old) < 32:
        return old, "short"
    if not lost and (not skill or max_line_width(old) <= limit):
        return old, ""

    # Skill descriptions may have a long colored level bonus below the main
    # description. Use the Japanese body to set the body wrapping width.
    jp_body = re.split(r"\n[ \t]*<COL ", jp, maxsplit=1, flags=re.I)[0] if skill else jp
    target = max(32, min(56, max_line_width(jp_body) or 44))
    aligned, similarity = aligned_breaks(source, old)
    source_markers = structural_breaks(source, old)
    structural = source_markers | structural_breaks(jp, old)
    flattened_spaces = aligned | source_markers
    if similarity < 0.86:
        aligned = set()
    elif skill or REFLOW.search(path):
        # These source files often split a word mid-line. Honor an aligned
        # clause ending, then rewrap the prose between those boundaries.
        structural.update(
            pos for pos in aligned
            if old[:pos].rstrip()[-1:] in SENTENCE_END | CLAUSE_END
        )
        aligned = set()

    offset = 0
    restored = []
    for i, part in enumerate(LINE_END.split(old)):
        if i % 2 == 0 and (lost or line_width(part) > limit):
            end = offset + len(part)
            try:
                part = wrap_line(
                    part, target, limit,
                    {pos - offset for pos in structural if offset < pos < end},
                    {pos - offset for pos in aligned if offset < pos < end},
                    {pos - offset for pos in flattened_spaces if offset < pos < end},
                )
            except ValueError as error:
                raise ValueError(f"{record['id']}: {error}") from error
            offset = end
        else:
            offset += len(part)
        restored.append(part)
    new = "".join(restored)
    for pattern in (TOKEN_RE, LEGACY_TOKEN_RE, BRACE_TOKEN):
        if pattern.findall(old) != pattern.findall(new):
            raise ValueError(f"{record['id']}: format tokens changed")
    return new, "restored" if lost else "overwide"


def write_batch(path, records):
    raw = path.read_bytes()
    encoding = "utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8"
    newline = "\r\n" if b"\r\n" in raw else "\n"
    with NamedTemporaryFile(dir=path.parent, mode="w", encoding=encoding,
                            newline=newline, delete=False) as handle:
        staged = Path(handle.name)
        try:
            json.dump(records, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        except BaseException:
            handle.close()
            staged.unlink(missing_ok=True)
            raise
    try:
        staged.replace(path)
    finally:
        staged.unlink(missing_ok=True)


def main():
    ensure_utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="report pending changes without writing")
    args = parser.parse_args()
    charset = set(load_json(DATA / "font_charset.json")["codepoints"])
    updates = {}
    leading_punctuation = []
    for batch in "dfg":
        path = DATA / BATCH_FILES[batch]
        records = load_json(path)
        counts = Counter()
        for record in records:
            old = record["zh_text"]
            new, reason = restore_record(record)
            counts[reason] += 1
            if new != old:
                record["zh_text"] = new
                if errors := validate_record(batch, record, charset):
                    raise ValueError("\n".join(errors))
                updates[path] = records
            leading_punctuation.extend(
                f"{record['id']}:{number}" for number, line in enumerate(new.split("\n"), 1)
                if starts_with_punctuation(line)
            )
        print(f"Batch {batch.upper()}: {counts['restored']} restored, "
              f"{counts['overwide']} overwide entries reflowed, {counts['short']} short entries")
    print(f"Leading punctuation lines: {len(leading_punctuation)}")
    if leading_punctuation:
        print(", ".join(leading_punctuation))
    if not args.check:
        for path, records in updates.items():
            write_batch(path, records)
    return int(args.check and bool(updates))


if __name__ == "__main__":
    raise SystemExit(main())
