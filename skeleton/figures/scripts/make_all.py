"""Redraw the data-driven figures, each script in its own process.

    python make_all.py                  # every fig_*.py of this folder and its subfolders
    python make_all.py duration pulses  # only the scripts whose name contains one of the words
    python make_all.py --trial          # trial mode of figstyle.py, the images go to figures/trial/
    python make_all.py --list           # name the scripts and draw nothing

A script runs without arguments, so one that draws several figures draws all of them. The run
goes on after a script that fails. The exit status is 1 when a script failed or a word matches
none. The script of a retired figure moves to figures/retire/ with its image and is not drawn.
"""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def scripts():
    return sorted(p for p in [*HERE.glob("fig_*.py"), *HERE.glob("*/fig_*.py")]
                  if not p.parent.name.startswith("figdata"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("words", nargs="*", help="draw only the scripts whose name contains one of these words")
    ap.add_argument("--trial", action="store_true", help="read figdata_trial/ and write to figures/trial/")
    ap.add_argument("--list", action="store_true", help="name the scripts and draw nothing")
    args = ap.parse_args(argv)
    found = scripts()
    unknown = [w for w in args.words if not any(w in p.stem for p in found)]
    chosen = [p for p in found if not args.words or any(w in p.stem for w in args.words)]
    env = {**os.environ, "FIG_TRIAL": "1"} if args.trial else None
    failed = []
    for p in chosen:
        print(p.relative_to(HERE).as_posix(), flush=True)
        if args.list:
            continue
        t = time.time()
        if subprocess.run([sys.executable, str(p)], cwd=p.parent, env=env).returncode:
            failed.append(p.name)
        print(f"  {time.time() - t:.1f} s", flush=True)
    for w in unknown:
        print(f"no fig_*.py has '{w}' in its name")
    if not args.list:
        print(f"{len(chosen) - len(failed)} of {len(chosen)} scripts ran" + (f", failed: {', '.join(failed)}" if failed else ""))
    return 1 if failed or unknown else 0


if __name__ == "__main__":
    sys.exit(main())
