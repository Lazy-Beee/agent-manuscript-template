"""Shared helpers of the final-check scripts. Nothing here writes a file.

Every check prints one finding per line, `LEVEL<tab>place<tab>message`:
  MUST     has to be fixed before the manuscript is finalized
  LOOK     a person decides in context
  SETTLED  the check fires, but a recorded decision covers it
  HINT     a pointer for the reading pass, not a finding
  OK       what was checked and passed, with its numbers
"""
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
DRAFT_NAME = "{{DRAFT}}.md"
DRAFT = REPO / DRAFT_NAME
DOCX = REPO / "{{DRAFT}}.docx"
PHRASES = Path(__file__).resolve().parents[1] / "references" / "phrases.md"

# First words of the headings after which the text is no longer part of the paper's argument.
BACK_MATTER = ("CRediT", "Funding", "Declaration", "Data", "Acknowledgements", "Acknowledgments", "References")
# Number of a figure or table: 4, A.4 or A4.
NUMBER = r"(?:[A-Z]\.?)?\d+"


def setup():
    sys.dont_write_bytecode = True
    sys.stdout.reconfigure(encoding="utf-8")


def emit(level, place, message):
    print(f"{level}\t{place}\t{message}")


def git(*args, check=True):
    """Output of a git command. --no-optional-locks keeps git from refreshing the index file."""
    out = subprocess.run(["git", "--no-optional-locks", *args], cwd=REPO, capture_output=True)
    if check and out.returncode:
        raise RuntimeError(out.stderr.decode("utf-8", "replace").strip())
    return out.stdout.decode("utf-8", "replace")


def has_commits():
    """False in a new repository before its first commit."""
    return bool(git("rev-parse", "--verify", "-q", "HEAD", check=False).strip())


def read(path):
    return Path(path).read_text(encoding="utf-8")


def tool(name):
    """A script of tools/ as a module, so that the checks count and parse as the tools do."""
    spec = importlib.util.spec_from_file_location(name, REPO / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def plain(text):
    """Prose form of a Markdown line: no math delimiters, one micro sign, one kind of space."""
    text = text.replace("\\[", "[").replace("\\]", "]").replace("$", "")
    text = text.replace("\u00b5", "\u03bc").replace("\u2212", "-")
    text = re.sub(r"\\[,;:]", " ", text)
    text = re.sub(r"[\u00a0\u2009\u202f]", " ", text)
    return re.sub(r" {2,}", " ", text)


class Line:
    """One Markdown line of the draft, which is one paragraph of prose, a heading or a block row."""

    def __init__(self, number, text, section, kind):
        self.number, self.text, self.section, self.kind = number, text, section, kind

    @property
    def place(self):
        return f"draft:{self.number} ({self.section})"


def draft_lines(text=None):
    """The draft up to the reference list. kind: heading, prose, caption, list, table, image, math, note, back.
    A note is a placeholder of the template, *(to be written)*."""
    lines, section, math, back = [], "Title", False, False
    for i, raw in enumerate((read(DRAFT) if text is None else text).splitlines(), 1):
        s = raw.strip()
        head = re.match(r"^#{1,6}\s+(.*)$", s)
        if head:
            token = head.group(1).split()[0].rstrip(".")
            if i > 1:
                section = token
            if token == "References":
                break
            back = token in BACK_MATTER
            kind = "heading"
        elif s == "$$" or math:
            math = not math if s.startswith("$$") else math
            kind = "math"
        elif not s:
            continue
        elif s.startswith("$$"):
            kind = "math"
        elif s.startswith("|"):
            kind = "table"
        elif s.startswith("!["):
            kind = "image"
        elif s.startswith("*(") and s.endswith(")*"):
            kind = "note"
        elif re.match(rf"(Figure|Table)\s+{NUMBER}\.\s", s):
            kind = "caption"
        elif re.match(r"(-|\d+\.)\s", s):
            kind = "list"
        else:
            kind = "back" if back else "prose"
        lines.append(Line(i, raw, section, kind))
    return lines


_ABBREV = re.compile(r"\b(et al|Eq|Eqs|Fig|Figs|vs|e\.g|i\.e|cf|approx|No|Ref|Refs)\.$")


def sentences(text):
    """Split a paragraph into sentences. Abbreviations and decimal points do not end one."""
    out, start = [], 0
    for m in re.finditer(r"[.!?](?:\*\*)?(?=\s+[\"“(\\$A-Z\d])", text):
        if _ABBREV.search(text[start:m.end()]):
            continue
        out.append(text[start:m.end()].strip())
        start = m.end()
    out.append(text[start:].strip())
    return [s for s in out if s]


def word_count(sentence):
    """Words of a sentence. An inline formula counts as one word and a citation mark as none."""
    s = re.sub(r"\\\[[\d,\s]+\\\]", " ", sentence)
    s = re.sub(r"\$[^$]*\$", " X ", s)
    return sum(1 for t in s.split() if re.search(r"[A-Za-z0-9]", t))


def tables(path):
    """{heading: [row dict, ...]} of the pipe tables of a Markdown file, without its HTML comments. A table without
    rows gives an empty list. `\\|` is a literal pipe."""
    out, heading, header = {}, "", None
    for line in re.sub(r"<!--.*?-->", "", read(path), flags=re.S).splitlines():
        m = re.match(r"^#{1,6}\s+(.*)$", line)
        if m:
            heading, header = m.group(1).strip(), None
        elif not line.startswith("|"):
            header = None
        else:
            cells = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line)[1:-1]]
            cells = [c[1:-1] if c.count("`") == 2 and c[0] == c[-1] == "`" else c for c in cells]
            if header is None:
                header = cells
                out.setdefault(heading, [])
            elif not all(set(c) <= set("-: ") for c in cells):
                out[heading].append(dict(zip(header, cells)))
    return out


def figure_rows():
    """{file name: row} of the provenance table in figures/README.md, with the columns File, Draft figure, Script and
    Data. row: number ('4', 'A.4' or None), script (path as written, or None), entry (the word after the script name,
    which names a function in a script that draws several figures) and data (the cell)."""
    out = {}
    for rows in tables(REPO / "figures" / "README.md").values():
        for r in rows:
            name = re.search(r"([\w.\-]+\.(?:png|jpe?g|tiff?|svg))\b", r.get("File", ""))
            if not name or "Script" not in r:
                continue
            number = re.search(rf"^(?:Figures? )?({NUMBER})\b", r.get("Draft figure", "").strip())
            script = re.search(r"([\w./\-]+\.py)\b(?:\s+(\w+))?", r["Script"].replace("`", ""))
            out[name.group(1)] = {
                "number": number.group(1) if number else None,
                "script": script.group(1) if script else None,
                "entry": script.group(2) if script else None,
                "data": r.get("Data", ""),
            }
    return out


def draft_figures(draft):
    """{file name: figure number} from each image of figures/ and the caption after it."""
    out, image = {}, None
    for line in draft.splitlines():
        m = re.match(r"!\[[^\]]*\]\(figures/([^)\s]+)\)", line.strip())
        if m:
            image = m.group(1)
            out[image] = None
        m = re.match(rf"Figure ({NUMBER})\. ", line)
        if m and image:
            out[image] = m.group(1)
            image = None
    return out


def rendered_commit():
    """Commit that the line "Current render" of README.md names, or None."""
    m = re.search(r"\*\*Current render:\*\*(?:(?!\n\n).)*?rendered\s+at\s+`([0-9a-f]{7,40})`", read(REPO / "README.md"), re.S)
    return m.group(1) if m else None
