"""All scripted checks of the skill final-check, in parallel. Read-only.

  S1   number register (tools/check_numbers.py), and the numbers of the Abstract and the Conclusions in the body
  S2   preflight of the skill manuscript-to-docx
  S3   order of sections, citations, figures and tables, and appendices (dry runs of tools/renumber_*.py)
  S4   word, figure, table and reference counts against the limits in TODO.md
  S5   CJK characters and em-dashes
  S6   content that a decision keeps out of the text (references/phrases.md)
  S7   terms and forms that the preflight does not check (references/phrases.md)
  S8   pointers for the reading pass
  S9   figures older than their scripts or data (provenance table of figures/README.md)
  S10  the rendered docx against the draft, its comments and tracked changes
  S11  git working tree and trusted points
  S12  records against the draft (figure and reference numbers, file links, render note)

    python final_check.py                 # everything
    python final_check.py --hints         # also the S8 pointers
    python final_check.py --section 4.2   # text checks and pointers of one section (repeatable)

Exit status 1 when a check fails to run or a MUST remains, else 0. The script compares the repository before and after
and reports any file that changed while it ran.
"""
import argparse
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import common as c

HERE = os.path.dirname(os.path.abspath(__file__))
PREFLIGHT = ".claude/skills/manuscript-to-docx/scripts/preflight_check.py"
TIMEOUT = 180


def snapshot():
    """Size and time of every file of the repository, without .git."""
    out = {}
    for root, dirs, files in os.walk(c.REPO):
        dirs[:] = [d for d in dirs if d != ".git"]
        for f in files:
            p = os.path.join(root, f)
            try:
                st = os.stat(p)
            except OSError:
                continue
            out[os.path.relpath(p, c.REPO)] = (st.st_size, st.st_mtime_ns)
    return out


def run(args):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1", "PYTHONWARNINGS": "ignore",
           "GIT_OPTIONAL_LOCKS": "0"}
    t = time.time()
    p = subprocess.run([sys.executable, *args], cwd=c.REPO, capture_output=True, env=env, timeout=TIMEOUT)
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace"), time.time() - t


def rows(text):
    return [tuple(r.split("\t", 2)) for r in text.splitlines() if r.count("\t") >= 2]


def from_register(code, text):
    out = []
    summary = re.search(r"^Register rows: (.*)$", text, re.M)
    total = re.search(r"^total\s+(\d+)\s+(\d+)", text, re.M)
    if not summary or not total:
        return [("MUST", "tools/check_numbers.py", "S1 no summary printed")]
    for p in re.findall(r"^  (\S+: .*)$", text.split("Problems:")[1], re.M) if "Problems:" in text else []:
        out.append(("MUST", "provenance/numbers.md", f"S1 {p}"))
    reading = [r.split()[0] for r in text.splitlines() if re.match(r"\S+\s+unverified\b", r)]
    out.append(("OK", "provenance/numbers.md", f"S1 register rows: {summary.group(1)}. {total.group(2)} of {total.group(1)} "
                                               "numbers have a row or are a case label"))
    if reading:
        out.append(("HINT", "provenance/numbers.md", f"S1 rows to check by eye on the figure: {', '.join(reading)}"))
    return out


def from_preflight(code, text):
    draft = c.read(c.DRAFT).splitlines()
    out, title, last = [], "", None
    for line in text.splitlines():
        m = re.match(r"^\[([A-Z-]+)\]", line)
        title = m.group(1) if m else title
        m = re.match(r"^\s+(FAIL|WARN|INFO)\s+(L\d+|x\d+|-)\s+(.*)$", line)
        if m:
            sev, loc, msg = m.groups()
            level = {"FAIL": "MUST", "WARN": "LOOK", "INFO": "HINT"}[sev]
            n = int(loc[1:]) if loc[0] == "L" else 0
            place = f"draft:{n}" if n else "draft"
            start = f" | {draft[n - 1][:40]}" if 0 < n <= len(draft) else ""
            last = (level, place, f"S2 {title}: {msg}{start}")
            out.append(last)
        elif last and re.match(r"^\s+L\d+(,|$)", line):
            out[-1] = (last[0], last[1], f"{last[2]} ({line.strip()})")
    m = re.search(r"^summary: (.*)$", text, re.M)
    out.append(("OK" if m else "MUST", "preflight", f"S2 {m.group(1) if m else 'no summary printed'}"))
    return out


def from_renumber(name):
    def parse(code, text):
        if name == "appendices" and re.search(r"no '#+ (Appendix|A\.n) \.\.\.' ", text):
            return [("OK", "draft", "S3 no appendix section")]
        clean = len(re.findall(r"already", text))
        want = {"sections": 1, "citations": 1, "figures_tables": 2, "appendices": 2}[name]
        # the preflight reports what the other tools warn about
        notes = re.findall(r"WARNING: (.*)", text) if name == "sections" else []
        notes = [("LOOK", "draft", f"S3 section reference {n}") for n in notes]
        if code == 0 and clean == want and "ERROR" not in text:
            return notes + [("OK", "draft", f"S3 {name.replace('_', ' and ')} are in order")]
        shown = " / ".join(x.strip() for x in text.splitlines() if x.strip() and not x.startswith("manuscript"))
        return notes + [("MUST", "draft", f"S3 {name.replace('_', ' and ')} are not in order: {shown[:300]}")]
    return parse


def own(code, text):
    return rows(text)


def main():
    c.setup()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--section", action="append", default=[], help="limit the text checks to this section (repeatable)")
    ap.add_argument("--hints", action="store_true", help="print the pointers for the reading pass")
    args = ap.parse_args()
    only = [x for s in args.section for x in ("--section", s)]
    jobs = {
        "number register": (["tools/check_numbers.py", "--rows"], from_register),
        "preflight": ([PREFLIGHT, c.DRAFT_NAME, "--terminology", "terminology.md", "--notation", "notation.md"], from_preflight),
        "section order": (["tools/renumber_sections.py"], from_renumber("sections")),
        "citation order": (["tools/renumber_citations.py"], from_renumber("citations")),
        "figure order": (["tools/renumber_figures_tables.py"], from_renumber("figures_tables")),
        "appendix order": (["tools/renumber_appendices.py"], from_renumber("appendices")),
        "text": ([os.path.join(HERE, "check_text.py"), *only], own),
        "figures": ([os.path.join(HERE, "check_figures.py")], own),
        "docx": ([os.path.join(HERE, "check_docx.py")], own),
        "records": ([os.path.join(HERE, "check_records.py")], own),
    }
    before, t0 = snapshot(), time.time()
    with ThreadPoolExecutor(len(jobs)) as pool:
        futures = {k: pool.submit(run, a) for k, (a, _) in jobs.items()}
    found, times = [], []
    for name, future in futures.items():
        try:
            code, out, err, sec = future.result()
            parsed = jobs[name][1](code, out)
        except Exception as exc:
            code, parsed, err, sec = 1, [], f"{type(exc).__name__}: {exc}", 0
        times.append(f"{name} {sec:.1f}")
        if err.strip() or not parsed:
            found.append(("MUST", name, f"S0 the check did not run to its end: {err.strip()[-400:] or 'no output'}"))
        found += parsed
    after = snapshot()
    accepted = c.tables(c.PHRASES).get("Accepted check messages", [])
    final = []
    for level, place, message in found:
        hit = next((a for a in accepted if level in ("MUST", "LOOK") and
                    re.search(a["pattern"], f"{message.split()[0]} {place} {message}")), None)
        final.append(("SETTLED", place, f"{message} | {hit['rule']} [{hit['record']}]") if hit else (level, place, message))
    changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    key = lambda r: (int(re.match(r"S(\d+)", r[2]).group(1)), int((re.search(r":(\d+)", r[1]) or [0, 0])[1]))
    titles = [("MUST", "Must fix"), ("LOOK", "Worth a look"), ("SETTLED", "Settled, not reopened"), ("OK", "Passed")]
    if args.hints:
        titles.insert(3, ("HINT", "Pointers for the reading pass"))
    for level, title in titles:
        chosen = sorted([r for r in final if r[0] == level], key=key)
        print(f"\n## {title} ({len(chosen)})")
        for _, place, message in chosen:
            print(f"- {message.split(' ', 1)[0]} {place}: {message.split(' ', 1)[1]}")
    hints = sum(r[0] == "HINT" for r in final)
    print(f"\n{sum(r[0] == 'MUST' for r in final)} must fix, {sum(r[0] == 'LOOK' for r in final)} worth a look, "
          f"{sum(r[0] == 'SETTLED' for r in final)} settled, {hints} pointers{'' if args.hints else ' (--hints)'}")
    print(f"run time {time.time() - t0:.1f} s ({', '.join(times)})")
    if changed:
        print(f"files that changed in the repository during the run, by another program or by a check: {', '.join(changed[:10])}")
    else:
        print("no file of the repository changed during the run")
    return 1 if any(r[0] == "MUST" for r in final) else 0


if __name__ == "__main__":
    sys.exit(main())
