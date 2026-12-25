"""Look up whether a point was decided before. Read-only.

    python settled.py "reference case" "inlet temperature"
    python settled.py --also ~/notes "simplification"

For each phrase it prints the lines of the records that hold it, and the commits that added or removed it in the draft
(`git log -S`). The search in the records ignores case. The search in git is exact, so give the phrase as the draft writes
it, with its LaTeX, and try a shorter piece when nothing is found.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import common as c

RECORDS = ["TODO.md", "known_inconsistencies.md", "writing_conventions.md", "terminology.md", "notation.md",
           "text_review.md", "provenance/checks.md", "provenance/rules.md", "provenance/numbers.md",
           "figures/README.md", "references/README.md", "references/citation_audit.md"]
SHOWN = 6


def in_files(phrase, files):
    out = []
    for path in files:
        if not path.exists():
            continue
        name = path.relative_to(c.REPO).as_posix() if c.REPO in path.parents else path.as_posix()
        for i, line in enumerate(c.read(path).splitlines(), 1):
            at = line.lower().find(phrase.lower())
            if at >= 0:
                out.append(f"  {name}:{i}: {line[max(0, at - 120):at + 200].strip()}")
    return out


def in_history(phrase):
    rows = c.git("log", "--format=  %h %cs %s", f"-S{phrase}", "--", c.DRAFT_NAME, check=False).splitlines()
    return [r[:230] for r in rows]


def main():
    c.setup()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("phrase", nargs="+")
    ap.add_argument("--also", action="append", default=[], metavar="DIR",
                    help="also search the Markdown files of this folder, such as the agent's memory (repeatable)")
    args = ap.parse_args()
    files = [c.REPO / r for r in RECORDS] + [f for d in args.also for f in sorted(Path(d).expanduser().glob("*.md"))]
    with ThreadPoolExecutor(8) as pool:
        records = list(pool.map(lambda p: in_files(p, files), args.phrase))
        history = list(pool.map(in_history, args.phrase))
    for phrase, found, commits in zip(args.phrase, records, history):
        print(f"\n## {phrase}")
        for title, rows in (("records", found), ("commits of the draft, newest first", commits)):
            print(f"{title}: {len(rows) or 'none'}")
            print("\n".join(rows[:SHOWN]) + ("\n  ..." if len(rows) > SHOWN else "") if rows else "", end="\n" if rows else "")


if __name__ == "__main__":
    main()
