"""Checks of the records around the draft. Read-only.

  S4   word, figure, table and reference counts against the table "Length limits" of TODO.md
  S11  state of the git working tree, and the draft commits since the last trusted point
  S12  figure numbers, reference numbers, file links and the render note of the records against the draft

    python check_records.py
"""
import re
import subprocess
import unicodedata

import common as c


def ascii_fold(s):
    s = s.replace("\u00f8", "o").replace("\u0142", "l")
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def line_of(text, needle):
    i = text.find(needle)
    return text.count("\n", 0, i) + 1 if i >= 0 else 0


def listed_references(draft):
    """{number: entry} of the reference list, written \\[N\\] or [N]."""
    tail = re.split(r"(?m)^#{1,6}\s+(?:References|Bibliography)\s*$", draft)
    return {int(n): t for n, t in re.findall(r"(?m)^\\?\[(\d+)\\?\] (.+)$", tail[-1])} if len(tail) > 1 else {}


def counts(draft):
    wc = c.tool("wordcount")
    nodes = wc.sections(wc.parse(draft))
    main_text, abstract = wc.summed(nodes, ("main",)), wc.summed(nodes, ("abstract",))
    captions = re.findall(rf"(?m)^(Figure|Table) ({c.NUMBER})\. ", draft)
    now = {
        "main text words": main_text["head"] + main_text["text"],
        "abstract words": abstract["text"],
        "references": len(listed_references(draft)),
        "figures": sum(k == "Figure" and n.isdigit() for k, n in captions),
        "tables": sum(k == "Table" and n.isdigit() for k, n in captions),
    }
    limits = {}
    for r in c.tables(c.REPO / "TODO.md").get("Length limits", []):
        item, value = r.get("Item", "").strip().lower(), re.search(r"\d[\d,]*", r.get("Limit", ""))
        if item not in now or not value:
            c.emit("LOOK", "TODO.md", f"S4 the row '{r.get('Item', '')}' of Length limits is not read. Items: {', '.join(now)}")
            continue
        limits[item] = int(value.group(0).replace(",", ""))
        if now[item] > limits[item]:
            c.emit("MUST", "draft", f"S4 {now[item]:,} {item}, above the limit of {limits[item]:,}")
    c.emit("OK", "draft", "S4 " + ", ".join(f"{v:,} {k}" + (f" (limit {limits[k]:,})" if k in limits else "")
                                            for k, v in now.items())
           + ("" if limits else ". TODO.md, Length limits, holds no limit"))


def working_tree():
    if not c.has_commits():
        c.emit("OK", "git", "S11 no commit yet")
        return
    branch = c.git("rev-parse", "--abbrev-ref", "HEAD").strip()
    status = c.git("status", "--porcelain", "-uall").splitlines()
    c.emit("OK", "git", f"S11 branch {branch}, HEAD {c.git('log', '-1', '--format=%h %ad', '--date=short').strip()}, "
                        f"{len(status)} changed or untracked files")
    for s in status[:30]:
        level = "LOOK" if c.DRAFT_NAME in s or "provenance/numbers.md" in s else "HINT"
        c.emit(level, "git", f"S11 not committed: {s}")
    if len(status) > 30:
        c.emit("HINT", "git", f"S11 {len(status) - 30} more files are not committed")
    bad = subprocess.run(["git", "--no-optional-locks", "diff", "HEAD", "--check"], cwd=c.REPO, capture_output=True)
    for s in bad.stdout.decode("utf-8", "replace").splitlines():
        if not s.startswith(("+", "-")):
            c.emit("MUST", "git", f"S11 git diff --check: {s}")
    review = c.tool("text_review")
    points = [p[0] for p in review.trusted_points()]
    if not points:
        c.emit("OK", "git", "S11 no trusted point yet (text_review.md)")
        return
    c.emit("OK", "git", f"S11 last trusted point {points[-1]}, {len(review.draft_commits(points[-1]))} draft commits since "
                        "that the author has not marked as read (tools/text_review.py --list)")
    trailers = c.git("log", "--format=%h", "-i", "--grep=^co-authored-by:", f"{points[-1]}..HEAD").split()
    if trailers:
        c.emit("LOOK", "git", f"S11 commits with a co-author trailer (AGENTS.md, Commits): {' '.join(trailers)}")


def figure_numbers(draft):
    captions = c.draft_figures(draft)
    table = {name: r["number"] for name, r in c.figure_rows().items()}
    for name in sorted(captions):
        if name in table and captions[name] != table[name]:
            c.emit("LOOK", "figures/README.md", f"S12 {name}: Figure {table[name] or 'none'} in the table, "
                                                 f"Figure {captions[name] or 'none'} in the draft")
    for name in sorted(set(table) - set(captions)):
        if table[name]:
            c.emit("LOOK", "figures/README.md", f"S12 {name}: Figure {table[name]} in the table, not in the draft")
    c.emit("OK", "figures/README.md", f"S12 {len(captions)} figures of the draft compared with the provenance table")


def recorded_sections(cell):
    """Section numbers of a cell "Cited in", such as "Sections 1, 2.4; Appendix A.2, Table 1" -> {1, 2.4, A.2}."""
    cell = re.sub(r"\([^)]*\)", " ", cell)
    cell = re.sub(rf"(?i)\b(tables?|figures?|eqs?\.) *\(?{c.NUMBER}\)?", " ", cell)
    return set(re.findall(r"(?<![\w.\[])((?:[A-Z]\.)?\d+(?:\.\d+)*)(?![\w\]])", cell))


def reference_numbers(draft):
    listed = listed_references(draft)
    if not listed:
        c.emit("OK", "references", "S12 no reference in the draft yet")
        return
    cited = {}
    for line in c.draft_lines(draft):
        for group in re.findall(r"\\?\[(\d[\d, –-]*)\\?\](?!\()", line.text):
            for part in re.split(r",", group):
                ends = [int(x) for x in re.findall(r"\d+", part)]
                for n in range(ends[0], ends[-1] + 1) if ends else ():
                    cited.setdefault(n, set()).add(line.section)
    rows = [r for t in c.tables(c.REPO / "references" / "README.md").values() for r in t
            if r.get("#", "").isdigit() and ".bib" in r]
    for r in rows:
        n, name = int(r["#"]), r[".bib"].strip("`")
        entry = ascii_fold(listed.get(n, ""))
        author = ascii_fold(re.split(r" et al| and | - |_|,", name)[0]).strip()
        year = re.search(r"(?<!\d)(19|20)\d\d(?!\d)", name)
        dated = re.search(r"(?<!\d)(19|20)\d\d(?!\d)", entry)       # an entry "in preparation" has no year
        if author not in entry or year and dated and year.group(0) not in entry:
            c.emit("LOOK", "references/README.md", f"S12 row {n} is {name[:60]}, the draft's [{n}] is "
                                                    f"{listed.get(n, 'absent')[:60]}")
        # The table may name the parent section, so 2 covers 2.4. Named sections such as the Abstract have no number.
        have = {s for s in cited.get(n, ()) if re.match(r"([A-Z]\.)?\d", s)}
        noted = recorded_sections(r.get("Cited in", ""))
        inside = lambda a, b: a == b or a.startswith(b + ".")
        missing = sorted(a for a in have if not any(inside(a, b) for b in noted))
        stale = sorted(b for b in noted if not any(inside(a, b) for a in have))
        if missing or stale:
            c.emit("LOOK", "references/README.md",
                   f"S12 [{n}]:" + (f" cited in {', '.join(missing)}, not in the table" if missing else "")
                   + (f"{';' if missing else ''} the table names {', '.join(stale)}, not cited there" if stale else ""))
    absent = sorted(set(listed) - {int(r["#"]) for r in rows})
    if absent:
        c.emit("LOOK", "references/README.md", f"S12 no row for {', '.join(f'[{n}]' for n in absent)}")
    audit = re.sub(r"<!--.*?-->", "", c.read(c.REPO / "references" / "citation_audit.md"), flags=re.S)
    heads = {int(n): name for n, name in re.findall(r"(?m)^(?:#{2,4} |- \*\*)\[(\d+)\] ([^\s,]+)", audit)}
    absent = sorted(set(listed) - set(heads))
    if absent:
        c.emit("LOOK", "references/citation_audit.md", f"S12 no entry for {', '.join(f'[{n}]' for n in absent)}")
    for n in sorted(set(listed) & set(heads)):
        if ascii_fold(heads[n]) not in ascii_fold(listed[n]):
            c.emit("LOOK", "references/citation_audit.md", f"S12 entry [{n}] is {heads[n]}, the draft's is {listed[n][:50]}")
    c.emit("OK", "references", f"S12 {len(rows)} inventory rows and {len(heads)} audit entries compared with "
                               f"{len(listed)} references")


def file_links():
    """Repository files that the records name but that do not exist where the record says. A name without a folder counts
    only when the repository holds or held that file, because the records also name files of the data folders."""
    records = ["README.md", "AGENTS.md", "TODO.md", "writing_conventions.md", "terminology.md", "notation.md",
               "text_review.md", "known_inconsistencies.md", "figures/README.md", "references/README.md",
               "provenance/README.md", "provenance/rules.md", "provenance/runs.md", "provenance/checks.md"]
    top = {p.name for p in c.REPO.iterdir()}
    log = c.git("log", "--format=", "--name-only", "--diff-filter=A") if c.has_commits() else ""
    held = {n.rsplit("/", 1)[-1] for n in log.splitlines()}
    scripts = c.REPO / "figures" / "scripts"
    folders = ["", "figures", "figures/scripts", "provenance", "tools", "references",
               ".claude/skills/manuscript-to-docx", ".claude/skills/manuscript-to-docx/scripts",
               *(p.relative_to(c.REPO).as_posix() for p in (scripts.iterdir() if scripts.is_dir() else ()) if p.is_dir())]
    seen = 0
    for name in records:
        path = c.REPO / name
        if not path.exists():
            c.emit("LOOK", name, "S12 this record is missing")
            continue
        text = c.read(path)
        for a, b in dict.fromkeys(re.findall(r"`(?:python |bash )?([^`\n*{<\u2026\s]+\.(?:md|py|sh|bib))`|\]\(([^)#:<*{]+)\)", text)):
            target = a or b
            if "\\" in target or re.match(r"[A-Z]:|\.\.\.", target):
                continue
            if "/" in target and target.split("/")[0] not in top | {"..", "."} or "/" not in target and target not in held:
                continue
            seen += 1
            if not any((base / target).exists() for base in [path.parent, *(c.REPO / f for f in folders)]):
                now = [p.relative_to(c.REPO).as_posix() for p in (c.REPO / "archive").glob(target.rsplit("/", 1)[-1])]
                c.emit("LOOK", f"{name}:{line_of(text, target)}", f"S12 names a file that is not there: {target}"
                                                                 + (f" (now {now[0]})" if now else ""))
    c.emit("OK", "records", f"S12 {seen} file names in {len(records)} records looked up")


def render_note():
    commit = c.rendered_commit()
    if commit is None:
        if c.DOCX.exists():
            c.emit("LOOK", "README.md", "S12 a rendered docx is there, but the line 'Current render' names no commit")
        return
    since = c.git("log", "--format=%h", f"{commit}..HEAD", "--", c.DRAFT_NAME, check=False).split()
    dirty = c.git("status", "--porcelain", "--", c.DRAFT_NAME).strip()
    if since or dirty:
        c.emit("LOOK", "README.md", f"S12 the render note names {commit}, and the draft changed since "
                                    f"({' '.join(since) or 'uncommitted'})")


def main():
    c.setup()
    draft = c.read(c.DRAFT)
    counts(draft)
    working_tree()
    figure_numbers(draft)
    reference_numbers(draft)
    file_links()
    render_note()


if __name__ == "__main__":
    main()
