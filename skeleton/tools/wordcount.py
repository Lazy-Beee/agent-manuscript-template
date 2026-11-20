#!/usr/bin/env python3
r"""Word count of the manuscript draft by section, by Microsoft Word's rules.

The counts are the ones Microsoft Word gives the .docx that the manuscript-to-docx
route renders from the Markdown (render.ps1), worked out from the Markdown itself.
Each section is split into four parts:

  text  headings and paragraph text, list items included
  cap   figure and table captions: paragraphs that open "Figure 5.", "Table 1.",
        "Figure A1." or "Figure A.1." (the rule of the docx caption filter)
  tab   words in table cells
  eq    display equations as Word counts them: one word per equation and one
        for its number when it carries \tag{N}

How Word counts (checked on 2026-11-19 against Word's own count,
Range.ComputeStatistics, on pandoc-rendered test documents):
  - Words are separated by spaces, line breaks, the no-break space (U+00A0, "\ "
    in the Markdown), the en dash and the em dash: "0.1–0.5" and "3–5" are two
    words; "cross-section", "A/B" and "x−y" (minus sign) are one. Thin and
    narrow no-break spaces (U+2009, U+202F) do not separate words.
  - Every other run of characters is a word, symbols included: a lone "±", "=",
    "%", "&", "(", "·" or "*" is a word; a lone en or em dash is not.
  - An inline equation is one word and joins the text it touches:
    "$x_{\mathrm{in}} = 0.5$" is one word, "$T$-dependent" one, "($x$, $y$)" two.
  - A display equation is one word and its number "(N)" another. A display line
    that sets several formulas apart with \qquad can count as more (one such
    line counted three).
  - Citations count as written: "[12]" is one word, "[3, 4, 5]" three, "[3–5]" two.
  - Headings, captions, table cells and ordered-list numbers ("1.") count;
    bullets, images and image alt text do not.
Checked on 2026-11-19 against Word's count of a rendered draft of about 23,000
words: equal in every section and part, except the one \qquad line above (2 words).

Default total ("main text")
---------------------------
The text part of the numbered sections, Introduction to Conclusions: headings
and paragraphs, with inline equations and citations as Word counts them. Not in
it: the title block, abstract, keywords, captions, tables, display equations,
appendices, declarations and references. This is the body that the journal
guides which define their count leave in (Elsevier guides read 2026-11-19):
  - J. Mater. Process. Technol. (normally <= 10,000 words): "The abstract, the
    nomenclature, concise figure captions and references are additional".
  - Scripta Materialia (2500): excludes figures, tables, captions, abstract,
    title, author list, references and acknowledgements.
  - Additive Manufacturing Letters (5000 preferred): "without counting
    references or the abstract".
Guides that count otherwise:
  - Additive Manufacturing: 5,000-13,000 words "for the entire manuscript
    including references and figure captions", as Word or iThenticate reports
    it. That is the "whole document" line.
  - Acta Materialia: "normally fewer than 11,000 words and 12 figures in the
    main text"; what counts is not defined.
  - Int. J. Heat Mass Transfer: at most 40 pages at 1.5 spacing and 12 pt, each
    figure or table one page. Not a word limit.
  - Materials & Design: no length limit for original articles.
The Abstract row counts the abstract paragraphs only (no heading, no keywords
line), the text a 250-word abstract limit applies to.

Usage:
    python tools/wordcount.py                  # the repo draft
    python tools/wordcount.py path/to/file.md
    python tools/wordcount.py --depth 1        # top-level sections only (default 2)
    python tools/wordcount.py --abstract --captions   # a headline total with these parts

Flags that add parts to the headline main-text total (the summary always lists
the usual combinations):
    --abstract    the abstract paragraphs
    --captions    figure and table captions of the main sections
    --tables      table cells of the main sections
    --equations   display equations of the main sections, as Word counts them
    --appendix    the appendices, all parts
    --all         all five

Sections come from the ATX ("#") headings. Level-1 sections are sorted by title:
before "Abstract" = title block; "Abstract"; numbered ("1.", "2") = main text;
"Appendix ..." = appendix; "References" or "Bibliography" = references; CRediT,
funding, competing interests, data availability, AI use, acknowledgements and
nomenclature = other. An unnumbered heading after the abstract and before the
first appendix, declaration or references heading is main text.
"""
import argparse
import os
import re
import sys

DEFAULT_DRAFT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "{{DRAFT}}.md",
)

PARTS = ("head", "text", "cap", "tab", "eq", "kw")

# ------------------------------------------------------------------ Word's rule
WORD_SEP = re.compile("[ \t\n\r\f\v\u00a0\u2013\u2014]+")


def word_count(plain):
    """Words in plain text, split the way Word splits them (module docstring)."""
    return sum(1 for tok in WORD_SEP.split(plain) if tok)


# ------------------------------------------------------- Markdown to plain text
DISPLAY_MATH = re.compile(r"(?<!\\)\$\$(.+?)\$\$", re.S)
# pandoc tex_math_dollars: the opening $ has a non-space on its right, the closing
# $ a non-space on its left and no digit right after it; "\$" is a literal dollar.
# Applied within one paragraph or table row, so it never pairs across paragraphs.
INLINE_MATH = re.compile(r"(?<![\\$])\$(?=[^\s$])(?:\\.|[^$\\])*?(?<=[^\s\\])\$(?!\d)", re.S)
MATH_WORD = "M"  # an inline equation is one word that joins the text it touches

IMAGE = re.compile(r"(?<!\\)!\[(?:\\.|[^\]\\])*\]\([^)]*\)(?:\{[^}]*\})?")
LINK = re.compile(r"(?<![\\!])\[((?:\\.|[^\]\\])*)\](?:\([^)]*\)|\{[^}]*\})")
FOOTNOTE_REF = re.compile(r"(?<!\\)\[\^[^\]]*\]")
AUTOLINK = re.compile(r"<((?:https?|ftp|mailto):[^>\s]+|[^>\s@]+@[^>\s]+)>")
HTML_TAG = re.compile(r"</?[A-Za-z][^>\n]*>")
ATTRIBUTES = re.compile(r"\{[#.][^}]*\}")
ESCAPE = re.compile(r"\\([ \n!-/:-@\[-`{-~])")
SUPERSCRIPT = re.compile(r"\^([^\s^]+)\^")
STRIKEOUT = re.compile(r"~~(.+?)~~", re.S)
SUBSCRIPT = re.compile(r"~([^\s~]+)~")
EMPH_UNDERSCORE = re.compile(r"(?<![^\W_])_+|_+(?![^\W_])")
# escaped markup characters are hidden from the emphasis/superscript rules
_PROTECT = {"*": "\x01", "_": "\x02", "^": "\x03", "~": "\x04"}
_RESTORE = str.maketrans({v: k for k, v in _PROTECT.items()})


def _unescape(m):
    c = m.group(1)
    if c == " ":
        return "\u00a0"  # pandoc: backslash-space is a no-break space
    if c == "\n":
        return "\n"  # hard line break
    return _PROTECT.get(c, c)


def stringify(md):
    """Plain text that pandoc writes to the docx for a run of Markdown inlines
    (display math removed beforehand)."""
    s = INLINE_MATH.sub(MATH_WORD, md)
    s = IMAGE.sub("", s)
    s = LINK.sub(r"\1", s)
    s = FOOTNOTE_REF.sub("", s)
    s = AUTOLINK.sub(r"\1", s)
    s = HTML_TAG.sub("", s)
    s = ATTRIBUTES.sub("", s)
    # pandoc's smart punctuation: --- is an em dash, -- an en dash
    s = s.replace("---", "\u2014").replace("--", "\u2013")
    s = ESCAPE.sub(_unescape, s)
    s = SUPERSCRIPT.sub(r"\1", s)
    s = STRIKEOUT.sub(r"\1", s)
    s = SUBSCRIPT.sub(r"\1", s)
    s = s.replace("*", "")
    s = EMPH_UNDERSCORE.sub("", s)
    return s.translate(_RESTORE)


# ----------------------------------------------------------------- block parse
HEADING = re.compile(r"^(#{1,6})\s+(.*?)(?:\s+#+)?\s*$")
TABLE_LINE = re.compile(r"^\s*(\||\+[-=:+]*\+\s*$)")
TABLE_RULE = re.compile(r"[|+:=\-\s]+")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
HRULE = re.compile(r"^\s*([-*_])(\s*\1){2,}\s*$")
BULLET = re.compile(r"^\s{0,3}[-*+]\s+")
QUOTE = re.compile(r"^\s{0,3}>\s?")
# the docx caption filter (caption_style.lua): "Figure|Table", an optional
# capital letter and period, digits and a period; pandoc table captions too
CAPTION = re.compile(r"(?:(?:Figure|Table)\s+[A-Z]?\.?\d+\.|(?:Table)?:\s)")
KEYWORDS = re.compile(r"(?:Key\s*words?|Keywords?)\s*[:.\u2013\u2014-]", re.I)
TAG = re.compile(r"\\tag\s*\{[\w.\-]+\}")


def table_words(rows):
    """Words in the cells of a pipe or grid table (separator rows skipped)."""
    n = 0
    for row in rows:
        s = row.strip()
        if TABLE_RULE.fullmatch(s):
            continue
        s = INLINE_MATH.sub(MATH_WORD, s).strip("|")
        n += sum(word_count(stringify(cell)) for cell in re.split(r"(?<!\\)\|", s))
    return n


def paragraph_blocks(raw):
    """[(part, words)] for one paragraph: display equations, then its text."""
    out = []
    eqs = list(DISPLAY_MATH.finditer(raw))
    rest = DISPLAY_MATH.sub(" ", raw)
    alone = len(eqs) == 1 and not rest.strip()  # the eqnum filter's condition
    for m in eqs:
        out.append(("eq", 1 + (1 if alone and TAG.search(m.group(1)) else 0)))
    if not rest.strip():
        return out
    lines = [QUOTE.sub("", ln) for ln in rest.split("\n")]
    first = next((ln for ln in lines if ln.strip()), "")
    if BULLET.match(first):  # bullets are not words in Word; list numbers are
        lines = [BULLET.sub("", ln) for ln in lines]
    plain = stringify("\n".join(lines))
    lead = plain.lstrip()
    part = "cap" if CAPTION.match(lead) else "kw" if KEYWORDS.match(lead) else "text"
    out.append((part, word_count(plain)))
    return out


def parse(md):
    """Blocks of the document in order: (part, words, heading) with heading =
    (level, title) for heading blocks and None otherwise."""
    # HTML comments do not reach the docx
    md = re.sub(r"<!--.*?-->", " ", md, flags=re.S)
    lines = md.split("\n")
    n = len(lines)
    i = 0
    if lines and lines[0].strip() == "---":  # YAML metadata block: skipped
        for j in range(1, n):
            if lines[j].strip() in ("---", "..."):
                i = j + 1
                break
    blocks = []
    while i < n:
        ln = lines[i]
        if not ln.strip() or re.match(r"^\s*:::", ln) or HRULE.match(ln):
            i += 1
            continue
        fence = FENCE.match(ln)
        if fence:
            j = i + 1
            while j < n and not lines[j].strip().startswith(fence.group(1)):
                j += 1
            blocks.append(("text", word_count("\n".join(lines[i + 1:j])), None))
            i = j + 1
            continue
        m = HEADING.match(ln)
        if m:
            title = stringify(m.group(2)).strip()
            blocks.append(("head", word_count(title), (len(m.group(1)), title)))
            i += 1
            continue
        if TABLE_LINE.match(ln):
            j = i
            while j < n and lines[j].strip() and re.match(r"^\s*[|+]", lines[j]):
                j += 1
            blocks.append(("tab", table_words(lines[i:j]), None))
            i = j
            continue
        # a paragraph runs to the next blank line, heading or table; inside an
        # open $$ a line that starts with "|" or "#" is math, not a new block
        j = i
        buf = []
        while j < n and lines[j].strip():
            inside = len(re.findall(r"(?<!\\)\$\$", "\n".join(buf))) % 2 == 1
            if j > i and not inside and (HEADING.match(lines[j]) or TABLE_LINE.match(lines[j])):
                break
            buf.append(lines[j])
            j += 1
        for part, w in paragraph_blocks("\n".join(buf)):
            blocks.append((part, w, None))
        i = j
    return blocks


# -------------------------------------------------------------------- sections
BACK = re.compile(
    r"(credit|authors?\W*contributions?|funding|declaration|competing interests?|"
    r"conflicts? of interest|data (and code )?availability|code availability|"
    r"acknowledg|nomenclature|abbreviations|supplementary|ethics)", re.I)


def classify(title, seen_abstract, seen_end):
    t = title.strip().lower()
    if t.startswith("abstract"):
        return "abstract"
    if re.match(r"(highlights|graphical abstract)", t):
        return "front"
    if re.match(r"appendi(x|ces)\b", t):
        return "appendix"
    if re.match(r"(references|bibliography|literature cited|works cited)\b", t):
        return "references"
    if BACK.match(t):
        return "other"
    if re.match(r"\d", t):
        return "main"
    if not seen_abstract:
        return "front"
    return "other" if seen_end else "main"


def sections(blocks):
    """Section nodes in document order: dict(level, title, kind, own, total)."""
    nodes = [{"level": 1, "title": "", "kind": "front", "own": dict.fromkeys(PARTS, 0)}]
    seen_abstract = seen_end = False
    kind = "front"
    for part, w, head in blocks:
        if head:
            level, title = head
            if level == 1:
                kind = classify(title, seen_abstract, seen_end)
                seen_abstract |= kind == "abstract"
                seen_end |= kind in ("appendix", "references", "other")
            nodes.append({"level": level, "title": title, "kind": kind,
                          "own": dict.fromkeys(PARTS, 0)})
        nodes[-1]["own"][part] += w
    for k, node in enumerate(nodes):
        tot = dict(node["own"])
        for sub in nodes[k + 1:]:
            if sub["level"] <= node["level"]:
                break
            for p in PARTS:
                tot[p] += sub["own"][p]
        node["total"] = tot
    if not any(nodes[0]["own"].values()):
        nodes.pop(0)  # nothing before the first heading
    return nodes


def summed(nodes, kinds):
    out = dict.fromkeys(PARTS, 0)
    for nd in nodes:
        if nd["level"] == 1 and nd["kind"] in kinds:
            for p in PARTS:
                out[p] += nd["total"][p]
    return out


# ---------------------------------------------------------------------- report
WIDTH = 50


def row(label, text, cap=0, tab=0, eq=0):
    if len(label) > WIDTH + 2:
        label = label[:WIDTH - 1].rstrip() + "..."
    lead = " " + "." * (WIDTH + 1 - len(label)) + " " if len(label) < WIDTH else " " * (WIDTH + 3 - len(label))
    cols = "".join(f"{v:>6}" if v else " " * 6 for v in (cap, tab, eq))
    return f"{label}{lead}{text:>6}{cols}".rstrip()


def main(argv):
    ap = argparse.ArgumentParser(
        description="Word count of the manuscript by section, by Microsoft Word's rules.",
        epilog="Counting rules and the journal rules behind the totals: see the "
               "docstring at the top of tools/wordcount.py.")
    ap.add_argument("path", nargs="?", default=DEFAULT_DRAFT)
    ap.add_argument("--depth", type=int, default=2, help="heading levels listed (default 2)")
    for flag in ("abstract", "captions", "tables", "equations", "appendix", "all"):
        ap.add_argument(f"--{flag}", action="store_true")
    a = ap.parse_args(argv[1:])
    if a.all:
        a.abstract = a.captions = a.tables = a.equations = a.appendix = True
    try:
        sys.stdout.reconfigure(errors="replace")
    except AttributeError:
        pass

    with open(a.path, encoding="utf-8") as f:
        nodes = sections(parse(f.read().replace("\r\n", "\n")))

    print(f"file : {os.path.basename(a.path)}")
    print("Microsoft Word's count of the rendered draft, by section. text = headings and")
    print("paragraphs (inline math one word each, citations as written), cap = captions,")
    print("tab = table cells, eq = display equations (one word each, one per number).\n")
    print(f"{'':{WIDTH + 5}}{'text':>6}{'cap':>6}{'tab':>6}{'eq':>6}")
    for nd in nodes:
        if nd["level"] > a.depth:
            continue
        t = nd["total"]
        indent = "  " * (nd["level"] - 1)
        if nd["kind"] == "abstract" and nd["level"] == 1:
            print(row("Abstract (paragraphs only)", t["text"], t["cap"], t["tab"], t["eq"]))
            if t["kw"]:
                print(row("  Keywords line", t["kw"]))
            continue
        label = nd["title"]
        if nd["kind"] == "front" and nd["level"] == 1 and not re.match(
                r"(highlights|graphical abstract)", label, re.I):
            label = "Title block (title, authors, affiliations)"
        print(row(indent + label, t["head"] + t["text"] + t["kw"], t["cap"], t["tab"], t["eq"]))

    main_ = summed(nodes, ("main",))
    abst = summed(nodes, ("abstract",))
    app = summed(nodes, ("appendix",))
    whole = summed(nodes, ("front", "abstract", "main", "appendix", "other", "references"))
    nums = [re.match(r"(\d+)", nd["title"]).group(1) for nd in nodes
            if nd["level"] == 1 and nd["kind"] == "main" and re.match(r"\d", nd["title"])]
    name = f"Sections {nums[0]}-{nums[-1]}" if len(nums) > 1 else "main sections"

    base = main_["head"] + main_["text"]
    chain = [
        (f"main text, {name}, text only (default)", base),
        ("  + abstract", base + abst["text"]),
        ("  + figure and table captions", base + abst["text"] + main_["cap"]),
        ("  + tables and display equations", base + abst["text"] + main_["cap"]
         + main_["tab"] + main_["eq"]),
        ("  + appendices, all parts", base + abst["text"] + main_["cap"] + main_["tab"]
         + main_["eq"] + sum(app.values())),
    ]
    print("-" * (WIDTH + 30))
    for label, v in chain:
        print(row(label, v))
    print(row("whole document, title block to references", sum(whole.values())))

    picked = [f for f in ("abstract", "captions", "tables", "equations", "appendix")
              if getattr(a, f)]
    if picked:
        v = base
        v += abst["text"] if a.abstract else 0
        v += main_["cap"] if a.captions else 0
        v += main_["tab"] if a.tables else 0
        v += main_["eq"] if a.equations else 0
        v += sum(app.values()) if a.appendix else 0
        print(row("selected: main text + " + ", ".join(picked), v))


if __name__ == "__main__":
    main(sys.argv)
