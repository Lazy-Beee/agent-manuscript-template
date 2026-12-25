#!/usr/bin/env python3
"""Check the numbers in the draft's prose against the register in provenance/numbers.md.

For each section the check finds every number with a unit or a percent sign (and the first
number of a range), and reports how many of them a register row or a case label covers. It
recomputes every row that has a query (provenance/queries.py) and compares the result with the
quoted number under the rounding rule of provenance/rules.md. It also reports anchors that no
longer match the draft, sources missing on this machine and rows whose runs are not in
provenance/runs.md, and it counts the rows per data set.

Usage:
    python tools/check_numbers.py                  # summary and problems
    python tools/check_numbers.py --rows           # one line per register row
    python tools/check_numbers.py --uncovered      # numbers that no row or label covers
    python tools/check_numbers.py --section 5.2    # limit to a section (repeatable)
    python tools/check_numbers.py --strict         # exit 1 also when a number is not covered

Exit status: 1 when a value, an anchor, a source or a query fails (or, with --strict, a number
is not covered), else 0.
"""
import argparse
import importlib.util
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DRAFT = REPO / "{{DRAFT}}.md"
REGISTER = REPO / "provenance" / "numbers.md"
RUNS = REPO / "provenance" / "runs.md"
QUERIES = REPO / "provenance" / "queries.py"

# Sections after the appendices hold no results. The first word of the heading names them.
STOP_SECTIONS = {"CRediT", "Funding", "Declaration", "Data", "Acknowledgements", "References"}

# Units that make a number a registered one. Add the units of the manuscript. Both micro signs
# (U+00B5 and U+03BC) occur in drafts, so the units with a micro sign are listed in both forms.
UNITS = [
    "kg/m³", "kg/m3", "g/cm³", "W/(m²·K)", "W/(m2·K)", "W/(m·K)", "J/(kg·K)", "m²/s", "m2/s",
    "kJ/kg", "J/kg", "J/m²", "N/m", "W/m²", "mm/min", "mm/s", "cm/s", "m/s", "K/s", "g/min", "g/s",
    "mg/s", "L/min", "K/µm", "K/μm", "µm²", "μm²", "mm²", "cm²", "m²", "µm", "μm", "um", "nm", "mm",
    "cm", "km", "m", "ns", "µs", "μs", "ms", "s", "min", "h", "mPa·s", "Pa·s", "Pa", "kPa", "MPa",
    "GPa", "mW", "W", "kW", "MW", "mJ", "J", "kJ", "MJ", "mN", "N", "kN", "mV", "V", "kV", "mA", "A",
    "eV", "keV", "Hz", "kHz", "MHz", "GHz", "rpm", "mK", "K", "°C", "°", "µg", "μg", "mg", "g", "kg",
    "µL", "μL", "mL", "L", "mol", "%", "px", "dB",
]
# The longest unit wins, so that "2 m/s" is not read as "2 m".
_UNIT_RE = "|".join(re.escape(u) for u in sorted(UNITS, key=len, reverse=True))
_NUM = r"(?<![\w.^{}_\\])[+\-−]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
NUM_UNIT = re.compile(rf"({_NUM})\$?[ \u00a0\u2009\u202f]?(?:{_UNIT_RE})(?![A-Za-z0-9²³])")
RANGE_HEAD = re.compile(rf"({_NUM})\$?\s*(?:to|and|–|-)\s*$")
NUMBER = re.compile(r"[+\-−]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?")


def normalize(s):
    s = s.replace("μ", "µ").replace("−", "-").replace("$", "")
    s = re.sub(r"[\u00a0\u2009\u202f]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def number_of(quote):
    """(value, decimals) of the first number in a quote."""
    m = NUMBER.search(normalize(quote))
    if not m:
        raise ValueError(f"no number in quote {quote!r}")
    return float(m.group(0).replace(",", "")), len(m.group(1) or "")


def blank(text, pattern, flags=0):
    """Replace each match by spaces of the same length, so that offsets stay valid."""
    return re.sub(pattern, lambda m: re.sub(r"[^\n]", " ", m.group(0)), text, flags=flags)


def read_sections(path):
    """List of (section id, start offset, prose text) in draft order. Display equations,
    tables, images and HTML comments are blanked out of the prose."""
    text = path.read_text(encoding="utf-8")
    heads = [(m.start(), m.end(), m.group(2)) for m in re.finditer(r"(?m)^(#{1,6})\s+(.*)$", text)]
    sections = []
    for i, (start, end, title) in enumerate(heads):
        token = title.split()[0].rstrip(".") if title.split() else ""
        if i == 0:
            token = "Title"
        if token in STOP_SECTIONS:
            break
        stop = heads[i + 1][0] if i + 1 < len(heads) else len(text)
        body = text[end:stop]
        body = blank(body, r"\$\$.*?\$\$", re.S)
        body = blank(body, r"<!--.*?-->", re.S)
        body = blank(body, r"(?m)^\s*(\||!\[).*$")
        sections.append((token, end, body))
    return text, sections


def fold(s):
    """Same-length folding for anchor search: the two micro signs and the two minus signs."""
    return s.replace("μ", "µ").replace("−", "-")


def occurrences(body):
    """Number occurrences in a section's prose: list of (start, end, text, label key). The label
    key is the number with its unit, also for the first number of a range, which takes the unit
    of the range's end."""
    found = []
    for m in NUM_UNIT.finditer(body):
        num = m.group(1)
        unit = normalize(m.group(0)[len(num):])
        found.append((m.start(), m.end(), m.group(0), normalize(f"{num} {unit}")))
        s = max(0, m.start() - 40)
        head = RANGE_HEAD.search(body[s:m.start()])
        if head:
            found.append((s + head.start(1), s + head.end(1), head.group(1),
                          normalize(f"{head.group(1)} {unit}")))
    found.sort()
    out, last = [], -1
    for o in found:
        if o[0] >= last:
            out.append(o)
            last = o[1]
    return out


def read_tables(path):
    """{heading: [row dict, ...]} for the pipe tables under each level-2 heading."""
    tables, heading, header = {}, None, None
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^##\s+(.*)$", line)
        if m:
            heading, header = m.group(1).strip(), None
            continue
        if heading is None or not line.startswith("|"):
            if not line.startswith("|"):
                header = None
            continue
        cells = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line)[1:-1]]
        cells = [c[1:-1] if len(c) > 1 and c.startswith("`") and c.endswith("`") else c for c in cells]
        if header is None:
            header = cells
        elif all(set(c) <= set("-: ") for c in cells):
            continue
        else:
            tables.setdefault(heading, []).append(dict(zip(header, cells)))
    return tables


def load_queries():
    spec = importlib.util.spec_from_file_location("provenance_queries", QUERIES)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--section", action="append", help="limit to this section id (repeatable)")
    ap.add_argument("--rows", action="store_true", help="print one line per register row")
    ap.add_argument("--uncovered", action="store_true", help="list the numbers no row or label covers")
    ap.add_argument("--strict", action="store_true", help="exit 1 also when a number is not covered")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    text, sections = read_sections(DRAFT)
    tables = read_tables(REGISTER)
    runs = {r.get("run", ""): r for r in read_tables(RUNS).get("Runs", [])}
    labels = {normalize(r["label"]) for r in tables.get("Labels", []) if r.get("label")}
    q = load_queries()

    rows = {}
    row_section = {}
    for sec, items in tables.items():
        if sec == "Labels":
            continue
        for r in items:
            rows[r["id"]] = r
            row_section[r["id"]] = sec

    def line_of(offset):
        return text.count("\n", 0, offset) + 1

    cache = {}

    def value(rid, stack=()):
        """Recomputed value of a row, its quoted value if it has no query, or an exception."""
        if rid in cache:
            return cache[rid]
        if rid in stack:
            raise ValueError(f"circular ref through {rid}")
        r = rows[rid]
        if not r.get("query"):
            cache[rid] = number_of(r["quote"])[0]
            return cache[rid]
        path = q.resolve(r.get("source", "").split(" @ ")[0]) if r.get("kind") == "data" else None
        d = q.table(path) if path is not None and path.suffix == ".csv" else None
        ns = q.namespace(d, lambda other: value(other, stack + (rid,)))
        cache[rid] = float(eval(r["query"], {"__builtins__": {}}, ns))
        return cache[rid]

    wanted = set(args.section or [])
    problems, results, per_section = [], [], []
    by_set, unverified = {}, 0
    covered_spans = {}

    sec_body = {sid: (start, body) for sid, start, body in sections}
    for rid, r in rows.items():
        sec = row_section[rid]
        if wanted and sec not in wanted:
            continue
        status, shown = "ok", ""
        if sec not in sec_body:
            problems.append(f"{rid}: section {sec} not in the draft")
            continue
        start, body = sec_body[sec]
        hits = [m.start() for m in re.finditer(re.escape(fold(r["anchor"])), fold(body))]
        if len(hits) != 1:
            problems.append(f"{rid}: anchor found {len(hits)} times in {sec}: {r['anchor'][:70]!r}")
            results.append((rid, "ANCHOR", r["quote"], ""))
            continue
        a0, a1 = hits[0], hits[0] + len(r["anchor"])
        inside = [o for o in occurrences(body) if a0 <= o[0] and o[1] <= a1
                  and normalize(o[2]) == normalize(r["quote"])]
        if len(inside) != 1:
            problems.append(f"{rid}: quote {r['quote']!r} found {len(inside)} times in its anchor")
            results.append((rid, "ANCHOR", r["quote"], ""))
            continue
        covered_spans.setdefault(sec, set()).add(inside[0][0])

        quoted, decimals = number_of(r["quote"])
        step = float(r["step"]) if r.get("step") else 10.0 ** -decimals
        kind = r.get("kind", "")
        src = r.get("source", "")
        src_path = src.split(" @ ")[0].strip()
        try:
            if kind == "repeat":
                other = number_of(rows[src_path]["quote"])[0]
                status = "ok" if abs(other - quoted) <= step / 2 + 1e-9 else "VALUE"
                shown = f"{rid} = {src_path}: {other:g}"
            elif kind in ("data", "derived") and r.get("query"):
                path = q.resolve(src_path) if kind == "data" else None
                if path is not None and not path.exists():
                    status, shown = "SOURCE", f"missing {path}"
                else:
                    got = value(rid)
                    status = "ok" if abs(got - quoted) <= step / 2 + 1e-9 else "VALUE"
                    shown = f"{got:.6g}"
            elif kind in ("data", "derived", "reading"):
                status, shown = "unverified", ""
                unverified += 1
            elif kind in ("output", "input", "experiment") and ":" in src_path:
                path = q.resolve(src_path)
                locator = src.split(" @ ", 1)[1].strip() if " @ " in src else ""
                if not path.exists():
                    status, shown = "SOURCE", f"missing {path}"
                elif path.name == "values.csv" and locator:
                    got, values_run = q.keyed(path, locator)
                    status = "ok" if abs(got - quoted) <= step / 2 + 1e-9 else "VALUE"
                    shown = f"{got:.6g}"
                    row_runs = [x.strip() for x in r.get("run", "").split(",") if x.strip()]
                    if row_runs and values_run not in row_runs:
                        problems.append(f"{rid}: run {values_run!r} of key {locator!r} is not in the row's runs")
        except Exception as exc:  # report and go on
            status, shown = "QUERY", f"{type(exc).__name__}: {exc}"
        if status in ("VALUE", "SOURCE", "QUERY"):
            problems.append(f"{rid}: {status} quoted {r['quote']!r}, got {shown}")
        results.append((rid, status, r["quote"], shown))

        row_sets = set()
        for run in [x.strip() for x in r.get("run", "").split(",") if x.strip()]:
            if run not in runs:
                problems.append(f"{rid}: run {run!r} not in runs.md")
            else:
                row_sets.add(runs[run].get("set", "?"))
        for key in row_sets:
            by_set[key] = by_set.get(key, 0) + 1
        if not r.get("run", "").strip() and kind not in ("literature", "repeat"):
            by_set["(no run)"] = by_set.get("(no run)", 0) + 1

    total_n = total_c = 0
    uncovered = []
    for sid, start, body in sections:
        if wanted and sid not in wanted:
            continue
        occ = occurrences(body)
        if not occ:
            continue
        cov = 0
        for o in occ:
            if o[0] in covered_spans.get(sid, set()) or o[3] in labels:
                cov += 1
            else:
                ctx = re.sub(r"\s+", " ", body[max(0, o[0] - 50):o[1] + 10])
                uncovered.append(f"{sid} L{line_of(start + o[0])}: {o[2]!r} in ...{ctx}...")
        per_section.append((sid, len(occ), cov))
        total_n += len(occ)
        total_c += cov

    print("Numbers in the prose and register coverage")
    print(f"{'section':<10}{'numbers':>9}{'covered':>9}")
    for sid, n_occ, cov in per_section:
        print(f"{sid:<10}{n_occ:>9}{cov:>9}")
    print(f"{'total':<10}{total_n:>9}{total_c:>9}")
    print()
    counts = {}
    for _, status, _, _ in results:
        counts[status] = counts.get(status, 0) + 1
    print("Register rows: " + (", ".join(f"{k} {v}" for k, v in sorted(counts.items())) or "none"))
    print("Rows per data set: " + (", ".join(f"{k} {v}" for k, v in sorted(by_set.items())) or "none"))

    if args.rows:
        print()
        for rid, status, quote, shown in results:
            print(f"{rid:<14}{status:<12}{quote:<14}{shown}")
    if args.uncovered:
        print()
        print("Not covered:")
        for u in uncovered:
            print("  " + u)
    if problems:
        print()
        print("Problems:")
        for p in problems:
            print("  " + p)

    failed = any(s in ("VALUE", "SOURCE", "QUERY", "ANCHOR") for _, s, _, _ in results) or any(
        "not in" in p for p in problems)
    if args.strict and total_c < total_n:
        failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
