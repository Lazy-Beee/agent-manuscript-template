"""S9: is each figure of the draft drawn with the present script and data? Read-only.

The provenance table of figures/README.md names the script and the data of each figure. A file time alone is no test
for the script, because several figures can share one. The check therefore collects, for each figure, the functions and
constants that its entry function reaches, also through the local modules it imports, and compares them with the
versions in git around the time of the image. Comments and docstrings do not count. The first commit after the image
can hold the script that drew it, so a change is reported only when it differs from that version too. The data files
are those that the table and the reached code name, and they are compared by file time, since git does not hold them.

The entry function is the word after the script name in the table (`scripts/fig_all.py thermal_map`) when the script
defines a function of that name, else main(), else the whole script.

    python check_figures.py [--verbose]
"""
import argparse
import ast
import datetime as dt
import re
import subprocess
import warnings
from functools import lru_cache
from pathlib import Path

import common as c

FIGURES = c.REPO / "figures"
SCRIPTS = FIGURES / "scripts"
SLACK = 60          # s, file times closer than this count as the same save


def rel(path):
    return path.relative_to(c.REPO).as_posix()


def when(t):
    return dt.datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M")


def subfolders():
    return [p for p in sorted(SCRIPTS.iterdir()) if p.is_dir()] if SCRIPTS.is_dir() else []


def data_roots():
    return [p for p in [SCRIPTS / "figdata", *(d / "figdata" for d in subfolders())] if p.is_dir()]


@lru_cache(None)
def histories():
    """{script path: [(commit time, hash, subject), ...]}, oldest first, from one call of git log."""
    out, commit = {}, None
    if not c.has_commits():
        return out
    for row in c.git("log", "--format=@%ct\t%h\t%s", "--name-only", "--", "figures").splitlines():
        if row.startswith("@"):
            t, h, s = row[1:].split("\t", 2)
            commit = (int(t), h, s)
        elif row.endswith(".py"):
            out.setdefault(row, []).insert(0, commit)
    return out


def history(path):
    return histories().get(path, [])


class Blobs:
    """File versions through one running `git cat-file --batch`, which is much faster than one git call per file."""

    def __init__(self):
        self.p = subprocess.Popen(["git", "--no-optional-locks", "cat-file", "--batch"], cwd=c.REPO,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def get(self, commit, path):
        self.p.stdin.write(f"{commit}:{path}\n".encode())
        self.p.stdin.flush()
        head = self.p.stdout.readline().split()
        if head[-1] == b"missing":
            return ""
        return self.p.stdout.read(int(head[2]) + 1)[:-1].decode("utf-8")

    def close(self):
        self.p.stdin.close()
        self.p.stdout.close()
        self.p.wait()


BLOBS = None


@lru_cache(None)
def source(path, commit):
    """Text of a repository file in the working tree (commit None) or at a commit, '' when it is absent there."""
    if commit is None:
        p = c.REPO / path
        return p.read_text(encoding="utf-8") if p.exists() else ""
    return BLOBS.get(commit, path)


class Module:
    """Module-level definitions of one version of a script, without comments and docstrings."""

    def __init__(self, path, text):
        self.path, self.defs, self.alias, self.names, self.loose = path, {}, {}, {}, []
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            tree = ast.parse(text)
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                self._imports(node)
            body = getattr(node, "body", None)
            if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.Module)) and body and isinstance(body[0], ast.Expr) \
                    and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
                node.body = body[1:] or [ast.Pass()]
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                self.defs[node.name] = [node]
            elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                names = [n.id for t in targets for n in ast.walk(t) if isinstance(n, ast.Name)]
                for name in names:
                    self.defs.setdefault(name, []).append(node)
                if not names:
                    self.loose.append(node)
            elif not isinstance(node, (ast.Import, ast.ImportFrom, ast.If, ast.Pass)):
                self.loose.append(node)     # code that runs on import, such as a change of rcParams

    def _imports(self, node):
        if isinstance(node, ast.Import):
            for a in node.names:
                target = locate(a.name, self.path)
                if target:
                    self.alias[a.asname or a.name] = target
        elif node.module:
            target = locate(node.module, self.path)
            if target:
                for a in node.names:
                    self.names[a.asname or a.name] = (target, a.name)


@lru_cache(None)
def locate(name, importer):
    """Repository path of a local module, looked up in the importer's folder first."""
    for folder in [(c.REPO / importer).parent, SCRIPTS, *subfolders()]:
        p = folder / f"{name}.py"
        if p.exists():
            return rel(p)
    return None


@lru_cache(None)
def module(path, commit):
    text = source(path, commit)
    try:
        return Module(path, text) if text else None
    except SyntaxError:
        return None


def script_path(written):
    """Repository path of a script as the provenance table writes it, or None."""
    for base in (FIGURES, SCRIPTS, c.REPO):
        p = base / written
        if p.is_file():
            return rel(p)
    return None


def reach(path, entry):
    """{(path, name): None} of everything that the entry reaches in the working tree, and its strings."""
    mod = module(path, None)
    if mod is None:
        return {}, set()
    start = [entry] if entry in mod.defs else ["main"] if "main" in mod.defs else list(mod.defs)
    seen, strings, todo = {}, set(), [(path, name) for name in start]

    def walk(p, mod, nodes):
        for node in nodes:
            for n in ast.walk(node):
                if isinstance(n, ast.Constant) and isinstance(n.value, str):
                    strings.add(n.value)
                elif isinstance(n, ast.Name):
                    todo.append((p, n.id))
                elif isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in mod.alias:
                    todo.append((mod.alias[n.value.id], n.attr))

    if start != [entry] and start != ["main"]:
        walk(path, mod, mod.loose)
    while todo:
        p, name = todo.pop()
        if (p, name) in seen:
            continue
        mod = module(p, None)
        if mod is None:
            continue
        if name not in mod.defs:
            if name in mod.names:
                todo.append(mod.names[name])
            continue
        seen[(p, name)] = None
        walk(p, mod, mod.defs[name])
    if start == [entry]:            # the arguments of its call in main() can name the data
        for node in module(path, None).defs.get("main") or []:
            for n in ast.walk(node):
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == entry:
                    strings |= {a.value for a in ast.walk(n) if isinstance(a, ast.Constant) and isinstance(a.value, str)}
    return seen or {(path, None): None}, strings


def dump(path, name, commit):
    mod = module(path, commit)
    if mod is None:
        return None
    nodes = mod.loose if name is None else mod.defs.get(name)
    return None if nodes is None else [ast.dump(n) for n in nodes]


def drawn_versions(path, t):
    """Commits that can hold the script as it was at time t: the last one before t, and the first one after t."""
    h = history(path)
    before = [x for x in h if x[0] <= t + SLACK]
    after = [x for x in h if x[0] > t + SLACK]
    return [x[1] for x in before[-1:]] + [x[1] for x in after[:1]]


def files_of(path):
    return {path} if path.is_file() else {f for f in path.rglob("*") if f.is_file()} if path.is_dir() else set()


def data_files(strings, cell):
    """Files of the repository that the code names as a file or folder of figdata/, or that the table names. A name
    without a folder in the table is also looked up beside the file before it."""
    files = set()
    for s in strings:
        if re.fullmatch(r"\w[\w.\-]*", s.strip()):
            for root in data_roots():
                files |= files_of(root / s.strip())
    last = None
    for name in re.findall(r"[\w./\-]+", cell):
        if not re.search(r"/|\.(csv|npz|npy|json|txt|dat|h5|parquet|xlsx|png|jpe?g|tiff?)$", name) or name.strip("./-") == "":
            continue
        for base in [SCRIPTS, FIGURES, c.REPO, *([last] if last else []), *data_roots()]:
            p = base / name
            if p.exists() and c.REPO in p.resolve().parents:
                files |= files_of(p)
                last = p.parent if p.is_file() else p
                break
    return files


def main():
    global BLOBS
    c.setup()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--verbose", action="store_true", help="also list the data files and definitions of each figure")
    args = ap.parse_args()
    if c.has_commits():
        BLOBS = Blobs()
    table = c.figure_rows()
    good = by_hand = 0
    used = list(c.draft_figures(c.read(c.DRAFT)))
    for name in used:
        place = f"figures/{name}"
        image = FIGURES / name
        row = table.get(name)
        if not image.exists():
            c.emit("MUST", place, "S9 the image is missing")
            continue
        if row is None:
            c.emit("LOOK", place, "S9 no row in the provenance table of figures/README.md")
            continue
        if row["script"] is None:
            by_hand += 1
            continue
        path = script_path(row["script"])
        seen, strings = reach(path, row["entry"]) if path else ({}, set())
        if not seen:
            c.emit("LOOK", place, f"S9 the script {row['script']} is not found or has a syntax error")
            continue
        t = image.stat().st_mtime
        changed = {}
        checks = list(seen) + [(p, None) for p in sorted({p for p, _ in seen})]
        for p, d in dict.fromkeys(checks):
            if (c.REPO / p).stat().st_mtime <= t + SLACK:       # the file is older than the image
                continue
            now = dump(p, d, None)
            versions = drawn_versions(p, t)
            if versions and all(dump(p, d, v) != now for v in versions):
                changed.setdefault(p, []).append(d or "code run on import")
        no_git = [p for p in sorted({p for p, _ in seen}) if not history(p) and (c.REPO / p).stat().st_mtime > t + SLACK]
        data = data_files(strings, row["data"]) - {image}
        newer = sorted(f for f in data if f.stat().st_mtime > t + SLACK)
        for p, names in changed.items():
            subjects = [f"{h} {s[:70]}" for ct, h, s in history(p) if ct > t + SLACK]
            c.emit("LOOK", place, f"S9 drawn {when(t)}, and {Path(p).name} changed since in {', '.join(sorted(names)[:6])}"
                                  f" (commits: {' | '.join(subjects[-3:]) or 'not committed'})")
        for p in no_git:
            c.emit("LOOK", place, f"S9 drawn {when(t)}, {p} is newer and not in git, so its change is not known")
        for f in newer[:5]:
            c.emit("LOOK", place, f"S9 drawn {when(t)}, data file {rel(f)} is newer ({when(f.stat().st_mtime)})")
        if len(newer) > 5:
            c.emit("LOOK", place, f"S9 {len(newer) - 5} more data files are newer")
        if not data and not re.match(r"\W*(none|-|$)", row["data"], re.I):
            c.emit("LOOK", place, "S9 no data file of the repository found, so the data time is not checked")
        good += not (changed or no_git or newer)
        if args.verbose:
            c.emit("OK", place, f"S9 {len(seen)} definitions, {len(data)} data files: "
                                f"{', '.join(sorted(f.name for f in data)[:12])}")
    if BLOBS:
        BLOBS.close()
    c.emit("OK", "figures", f"S9 {good} of {len(used)} figures agree with their scripts and data (by function in git, data "
                            f"by file time), {by_hand} have no script")


if __name__ == "__main__":
    main()
