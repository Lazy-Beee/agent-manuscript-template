"""Recompute the numbers of the register (provenance/numbers.md) from frozen data.

A register row of kind data or derived carries a query: a Python expression evaluated with the
names that namespace() returns. The name d is the row's source read as a table. The check
(tools/check_numbers.py) compares the result with the number quoted in the draft.

Add a root to ROOTS for each folder outside the repository that a number comes from, and a
helper to namespace() when several rows need the same calculation.
"""
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOTS = {
    "REPO": REPO,
    "FIG": REPO / "figures" / "scripts",
    # "DATA": Path("/path/to/the/data/folder"),
}

_tables = {}


def resolve(source):
    """Path of a source written as ROOT:relative/path, or None for a blank source."""
    source = (source or "").strip()
    if not source or ":" not in source:
        return None
    root, rel = source.split(":", 1)
    if root not in ROOTS:
        raise KeyError(f"unknown root {root!r} (known: {', '.join(ROOTS)})")
    return ROOTS[root] / rel


def table(path):
    """The source file as a DataFrame, read once per run."""
    import pandas as pd             # only a register with table sources needs it
    key = str(path)
    if key not in _tables:
        _tables[key] = pd.read_csv(path)
    return _tables[key]


def keyed(path, key):
    """(value, run) of one key in a values table (columns key, value, unit, run, script, note)."""
    t = table(path)
    rows = t[t["key"] == key]
    if len(rows) != 1:
        raise KeyError(f"key {key!r} found {len(rows)} times in {path}")
    return float(rows["value"].iloc[0]), str(rows["run"].iloc[0])


def namespace(d, ref):
    """Names available to a query. d is the row's source table (or None), ref(id) the value of
    another row."""

    def _rows(where):
        return d if where is None else d.query(where)

    def med(col, where=None):
        """Median of a column, optionally on the rows a pandas query string selects."""
        return float(_rows(where)[col].median())

    def mean(col, where=None):
        return float(_rows(where)[col].mean())

    def medians(col, by, where=None):
        """Median of col per value of by, as a Series in increasing order of by."""
        rows = _rows(where)
        return rows.groupby(by)[col].median().sort_index().astype(float)

    def n(where=None):
        """Number of rows."""
        return float(len(_rows(where)))

    return {
        "d": d, "ref": ref, "med": med, "mean": mean, "medians": medians, "n": n,
        "min": min, "max": max, "abs": abs, "round": round,
    }
