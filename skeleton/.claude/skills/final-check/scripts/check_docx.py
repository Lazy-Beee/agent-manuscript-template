"""S10: does the rendered docx hold the present draft, and does it hold comments or edits of its own? Read-only.

    python check_docx.py
"""
import datetime as dt
import html
import re
import zipfile

import common as c

MIN_LETTERS = 12        # shorter pieces of a sentence are not compared
SHOWN = 15              # differences listed one by one, a third of them when the commit of the render is not known


def letters(s):
    return re.sub(r"[^0-9a-z\u0370-\u03ff]", "", s.replace("\u00b5", "\u03bc").lower())


def runs(xml):
    return html.unescape("".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", xml)))


def key_text(text):
    """Letters of a draft version, with and without its inline formulas, as one string to search in."""
    text = re.sub(r"\$\$.*?\$\$", " ", text, flags=re.S)
    return letters(text) + "|" + letters(re.sub(r"\$[^$]*\$", "", text))


def rendered_text():
    """(commit, draft text) of the render that README.md names, or (None, None)."""
    commit = c.rendered_commit()
    text = c.git("show", f"{commit}:{c.DRAFT_NAME}", check=False) if commit else ""
    return (commit, text) if text else (None, None)


def draft_pieces():
    """(line number, text) of the prose between the formulas, sentence by sentence."""
    text = c.read(c.DRAFT)
    text = re.sub(r"\$\$.*?\$\$", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    for i, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("![") or set(s) <= set("|-: "):
            continue
        s = re.sub(r"\*\*|\^(?=[a-z\\])|\^", "", s).replace("\\", "")
        for cell in (s.strip("|").split("|") if s.startswith("|") else [s]):
            for piece in re.split(r"\$[^$]*\$", cell):
                for sentence in re.split(r"(?<=[.!?])\s", piece):
                    if len(letters(sentence)) >= MIN_LETTERS:
                        yield i, sentence.strip()


def main():
    c.setup()
    if not c.DOCX.exists():
        c.emit("HINT", c.DOCX.name, "S10 no rendered docx")
        return
    place = c.DOCX.name
    z = zipfile.ZipFile(c.DOCX)
    names = z.namelist()
    d = z.read("word/document.xml").decode("utf-8")
    t_docx, t_md = c.DOCX.stat().st_mtime, c.DRAFT.stat().st_mtime
    stamp = lambda t: dt.datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M")

    notes = [m for n in names if re.fullmatch(r"word/comments\d*\.xml", n)
             for m in re.findall(r"<w:comment ([^>]*)>(.*?)</w:comment>", z.read(n).decode("utf-8"), re.S)]
    comments = len(notes)
    tracked = len(re.findall(r"<w:(?:ins|del|moveFrom|moveTo) ", d))
    if comments or tracked:
        c.emit("MUST", place, f"S10 {comments} comments and {tracked} tracked changes are in the docx. "
                              "Take them up before a new render overwrites them")
        for attributes, xml in notes:
            cid = re.search(r'w:id="(\d+)"', attributes).group(1)
            m = re.search(rf'<w:commentRangeStart w:id="{cid}"/>(.*?)<w:commentRangeEnd w:id="{cid}"/>', d, re.S)
            c.emit("LOOK", place, f"S10 comment on \"{runs(m.group(1))[:80] if m else '?'}\": {runs(xml)[:200]}")
        for kind, end, xml in re.findall(r"<w:(ins|del) [^>]*?(?:(/)>|>(.*?)</w:\1>)", d, re.S):
            what = "insertion" if kind == "ins" else "deletion"
            text = html.unescape("".join(re.findall(r"<w:(?:t|delText)(?: [^>]*)?>([^<]*)<", xml)))
            c.emit("LOOK", place, f"S10 tracked {what} of a paragraph mark" if end else f"S10 tracked {what}: \"{text[:200]}\"")
    else:
        c.emit("OK", place, "S10 no comments and no tracked changes")

    paragraphs = re.findall(r"<w:p[ >].*?</w:p>", d, re.S)
    body = letters("".join(runs(p) for p in paragraphs))
    commit, base = rendered_text()
    before = key_text(base) if base else ""
    now = key_text(c.read(c.DRAFT))
    pieces = list(draft_pieces())
    missing = [(i, s) for i, s in pieces if letters(s) not in body]
    later = [(i, s) for i, s in missing if base and letters(s) not in before]      # written after the render
    lost = [(i, s) for i, s in missing if (i, s) not in later]                      # rendered, then changed in Word
    extra = []
    for p in paragraphs:
        for piece in re.split(r"<(\w+):oMath[ >].*?</\1:oMath>", p, flags=re.S)[::2]:
            for s in re.split(r"(?<=[.!?])\s", runs(piece)):
                if len(letters(s)) >= MIN_LETTERS and letters(s) not in now and "compressed JPEG image" not in s:
                    extra.append(s.strip())
    typed = [s for s in extra if not base or letters(s) not in before]
    origin = (f"rendered at {commit}). {len(later)} are newer than the render, {len(lost)} were changed in Word" if base else
              "README.md does not name the commit of the render, so later edits of the draft and edits made in Word are not "
              "told apart)")
    c.emit("LOOK" if missing else "OK", place,
           f"S10 {len(pieces) - len(missing)} of {len(pieces)} text pieces of the draft are in the docx (docx {stamp(t_docx)}, "
           f"draft {stamp(t_md)}, {origin}. Formulas are not compared")
    shown = SHOWN if base else SHOWN // 3
    for i, s in lost[:shown]:
        c.emit("LOOK" if tracked or not base else "MUST", f"draft:{i}",
               f"S10 {'rendered, but not in the docx now' if base else 'in the draft only'}: {s[:140]}")
    for s in typed[:shown]:
        c.emit("LOOK", place, f"S10 in the docx only{', typed there' if base else ''}: {s[:200]}")
    for what, rest in (("draft", lost[shown:]), ("docx", typed[shown:])):
        if rest:
            c.emit("LOOK", place, f"S10 {len(rest)} more pieces are in the {what} only")
    for i, s in later[:SHOWN]:
        c.emit("HINT", f"draft:{i}", f"S10 newer than the render: {s[:110]}")

    raw = c.read(c.DRAFT)
    counts = {
        "figures": (len([n for n in names if n.startswith("word/media/")]), len(re.findall(r"!\[[^\]]*\]\(figures/", raw))),
        "display equations": (len(re.findall(r"<\w+:oMathPara[ >]", d)), len(re.findall(r"\$\$.*?\$\$", raw, re.S))),
        "references": (len([1 for p in paragraphs if re.match(r"\[\d+\] ", runs(p))]),
                       len(re.findall(r"(?m)^\\?\[\d+\\?\] ", raw))),
        "data tables": (len(re.findall(r"<w:pStyle w:val=\"TableCaption\"", d)), len(re.findall(rf"(?m)^Table {c.NUMBER}\. ", raw))),
    }
    for what, (have, want) in counts.items():
        if have != want:
            c.emit("LOOK", place, f"S10 {have} {what} in the docx, {want} in the draft")
    c.emit("OK", place, "S10 counts (docx/draft): " + ", ".join(f"{k} {a}/{b}" for k, (a, b) in counts.items()))
    literal = len(re.findall(r"#\(", "".join(runs(p) for p in paragraphs)))
    if literal:
        c.emit("MUST", place, f"S10 {literal} equation numbers print a literal '#'")
    newer = [m for m in re.findall(r"\((figures/[^)\s]+)\)", raw)
             if (c.REPO / m).exists() and (c.REPO / m).stat().st_mtime > t_docx]
    if newer:
        c.emit("MUST", place, f"S10 {len(newer)} figures are newer than the docx: {', '.join(dict.fromkeys(newer))}")
    if (c.REPO / ("~$" + c.DOCX.name[2:])).exists():
        c.emit("HINT", place, "S10 the docx is open in Word, so it cannot be rendered now")


if __name__ == "__main__":
    main()
