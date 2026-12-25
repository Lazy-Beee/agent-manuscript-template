"""Checks of the draft text that the repository tools do not make. Read-only.

  S1b  numbers of the Abstract and the Conclusions that no body section gives
  S5   CJK characters and em-dashes
  S6   content that a decision keeps out of the text (references/phrases.md, first table)
  S7   terms and forms that the preflight does not check (references/phrases.md, second table)
  S8   pointers for the reading pass: sentence and paragraph length, joined claims, openings, repeated phrases

    python check_text.py [--section 4.2 ...]
"""
import argparse
import re

import common as c

PROSE = ("prose", "list")
LONG_SENTENCE, LONG_PARAGRAPH, SHORT_PARAGRAPH, REPEAT_WORDS = 30, 170, 40, 9


def wanted(line, sections):
    return not sections or any(line.section == s or line.section.startswith(s + ".") for s in sections)


def numbers_of_the_summary():
    """Every number with a unit in the Abstract and the Conclusions also stands in a body section, that is, a numbered
    section other than the Introduction and the Conclusions."""
    cn = c.tool("check_numbers")
    text, sections = cn.read_sections(c.DRAFT)
    ends = {w: re.search(rf"(?mi)^#\s+(\d+)\.?\s+(?:{w})", text) for w in ("Introduction", "Conclu|Summary and conclu")}
    first, last = (m.group(1) if m else None for m in ends.values())
    summary, body = ("Abstract", last), set()
    for sid, _, prose in sections:
        if re.match(r"\d", sid) and sid.split(".")[0] not in (first, last):
            body |= {o[3] for o in cn.occurrences(prose)}
    missing = total = 0
    for sid, start, prose in sections:
        if sid.split(".")[0] not in summary:
            continue
        for o in cn.occurrences(prose):
            total += 1
            if o[3] not in body:
                missing += 1
                line = text.count("\n", 0, start + o[0]) + 1
                c.emit("LOOK", f"draft:{line} ({sid})", f"S1 '{o[3]}' stands in no body section")
    c.emit("OK", "draft", f"S1 {total - missing} of {total} numbers of the Abstract and the Conclusions stand in the body")


def characters(lines):
    cjk = re.compile(r"[\u3000-\u303f\u3400-\u9fff\uff00-\uffef]")
    text = c.read(c.DRAFT).splitlines()
    hits = 0
    for i, line in enumerate(text, 1):
        for name, pattern in (("CJK character", cjk), ("em-dash", re.compile("\u2014"))):
            m = pattern.search(line)
            if m:
                hits += 1
                c.emit("MUST", f"draft:{i}", f"S5 {name}: ...{line[max(0, m.start() - 30):m.end() + 30]}...")
    place = "?"
    for line in (c.git("diff", "HEAD", "-U0") if c.has_commits() else "").splitlines():
        if line.startswith("+++ "):
            place = line[6:].strip().strip('"')
        elif line.startswith("+") and place != c.DRAFT_NAME and cjk.search(line):
            hits += 1
            c.emit("LOOK", place, f"S5 CJK character in an uncommitted line: {line[1:90]}")
    if not hits:
        c.emit("OK", "draft", "S5 no CJK character or em-dash in the draft, and no CJK character in the uncommitted lines")


def phrases(lines, table, tag, sections):
    rows = c.tables(c.PHRASES).get(table)
    if rows is None:
        c.emit("MUST", "references/phrases.md", f"{tag} table '{table}' not found")
        return
    hits = 0
    for r in rows:
        pattern = re.compile(r["pattern"])
        unless = re.compile(r["unless"]) if r.get("unless") else None
        where = [w.strip() for w in r.get("where", "").split(",") if w.strip()]
        for line in lines:
            if line.kind in ("math", "image", "note") or not wanted(line, sections):
                continue
            if where and not any(line.section == w or line.section.startswith(w + ".") for w in where):
                continue
            for sentence in c.sentences(c.plain(line.text)):
                m = pattern.search(sentence)
                if not m or (unless and unless.search(sentence)):
                    continue
                hits += 1
                context = sentence[max(0, m.start() - 45):m.end() + 45]
                record = f" [{r['record']}]" if r.get("record") else ""
                c.emit(r["level"].upper(), line.place, f"{tag} '{m.group(0)}' in ...{context}... | {r['rule']}{record}")
    c.emit("OK", "draft", f"{tag} {len(rows)} patterns searched, {hits} hits")


def reading_hints(lines, sections):
    seen = {}
    prev = None
    for i, x in enumerate(lines):
        if x.kind == "caption":
            prev = None
        if x.kind not in PROSE or x.section in ("Title",) or x.text.startswith("Keywords"):
            continue
        show = wanted(x, sections)
        parts = c.sentences(x.text)
        words = sum(c.word_count(s) for s in parts)
        nxt = lines[i + 1].kind if i + 1 < len(lines) else ""
        lead_in = nxt == "math" or x.text.strip().endswith(":")
        definition = x.text.startswith("Here,")
        if show:
            for s in parts:
                n = c.word_count(s)
                if n > LONG_SENTENCE:
                    c.emit("HINT", x.place, f"S8 sentence of {n} words: {s[:100]}...")
                bare = re.sub(r"\$[^$]*\$", "X", s)
                if ";" in bare:
                    c.emit("HINT", x.place, f"S8 semicolon in prose: ...{bare[max(0, bare.index(';') - 50):bare.index(';') + 40]}...")
                m = re.search(r"[a-z\]]:\s+(?=\S)", bare)
                if m and len(bare) - m.end() > 45 and x.kind == "prose":
                    c.emit("HINT", x.place, f"S8 colon inside a sentence (a list, or two claims?): ...{bare[max(0, m.start() - 40):m.end() + 50]}...")
            if words > LONG_PARAGRAPH:
                c.emit("HINT", x.place, f"S8 paragraph of {words} words")
            if words < SHORT_PARAGRAPH and x.kind == "prose" and not lead_in and not definition:
                c.emit("HINT", x.place, f"S8 paragraph of {words} words, merge with a neighbor?")
            if re.match(r"(It|They|This|These|Those|Such)\b(?!\s+(section|study|work|manuscript))", x.text.strip()):
                c.emit("HINT", x.place, f"S8 paragraph opens on a pronoun: {x.text.strip()[:70]}...")
            for a, b in zip(parts, parts[1:]):
                m = re.match(r"(This|These)\s+(\w+)\s+(\w+)", b)
                if m and any(re.search(rf"\b{re.escape(w[:6])}", a, re.I) for w in m.groups()[1:] if len(w) > 5):
                    c.emit("HINT", x.place, f"S8 sentence opens by repeating the object before it: {b[:80]}...")
        tokens = re.findall(r"[a-z0-9]+", re.sub(r"\$[^$]*\$|\\\[[\d, ]+\\\]", " ", x.text).lower())
        done = -1
        for k in range(len(tokens) - REPEAT_WORDS + 1):
            gram = tuple(tokens[k:k + REPEAT_WORDS])
            first = seen.setdefault(gram, x)
            if first is not x and k > done:
                done = k + REPEAT_WORDS
                if show or wanted(first, sections):
                    c.emit("HINT", x.place, f"S8 same {REPEAT_WORDS} words as draft:{first.number} ({first.section}): \"{' '.join(gram)}\"")


def main():
    c.setup()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--section", action="append", default=[], help="limit the hits to this section (repeatable)")
    args = ap.parse_args()
    lines = c.draft_lines()
    numbers_of_the_summary()
    characters(lines)
    phrases(lines, "Content that stays out", "S6", args.section)
    phrases(lines, "Terms and forms", "S7", args.section)
    reading_hints([x for x in lines if x.kind != "back"], args.section)


if __name__ == "__main__":
    main()
