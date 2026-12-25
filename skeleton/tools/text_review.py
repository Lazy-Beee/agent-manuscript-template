#!/usr/bin/env python3
"""Review the draft against its last trusted point (rules in `text_review.md`).

A trusted point is a commit whose draft the author has read and accepted. It is an annotated
tag `text-trusted-YYYY-MM-DD` (with `-2`, `-3` for a second review on the same day), or a tag
listed in EXTRA_POINTS below, such as the version submitted to a journal.

The script lists the trusted points, names the last one, lists the commits that changed the
draft since then and says whether the working draft holds uncommitted edits. It then exports
the draft of the trusted point to a read-only temporary file and opens VS Code with that file
on the left and the working draft on the right. Edits on the right are edits of the draft
itself.

Usage (from the repository root):
    python tools/text_review.py                 # list, then open the VS Code diff
    python tools/text_review.py --list          # list only
    python tools/text_review.py --base TAG      # compare against another trusted point
    python tools/text_review.py --words FILE    # also write a word-level diff
"""
import argparse
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DRAFT = "{{DRAFT}}.md"
TAG_PREFIX = "text-trusted-"
# Tags of another name that count as trusted points, e.g. ("submitted-journal-a",)
EXTRA_POINTS = ()


def git_bytes(*args):
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, check=True).stdout


def git(*args):
    return git_bytes(*args).decode("utf-8")


def trusted_points():
    """Trusted tags, oldest first, as (tag, date, commit)."""
    rows = git("for-each-ref", "--sort=creatordate",
               "--format=%(refname:short)|%(creatordate:short)", "refs/tags").splitlines()
    points = []
    for row in rows:
        tag, date = row.rsplit("|", 1)
        if tag in EXTRA_POINTS or tag.startswith(TAG_PREFIX):
            points.append((tag, date, git("rev-parse", "--short", f"{tag}^{{commit}}").strip()))
    return points


def draft_commits(base):
    """Commits that changed the draft since a trusted point, newest first."""
    return git("log", "--format=%h %ad %s", "--date=short", f"{base}..HEAD", "--",
               DRAFT).splitlines()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--list", action="store_true", help="list only, do not open VS Code")
    ap.add_argument("--base", help="trusted point to compare against (default: the last one)")
    ap.add_argument("--words", help="write a word-level diff to this file")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    points = trusted_points()
    if not points:
        print(f"No trusted point yet (tags {TAG_PREFIX}YYYY-MM-DD). The first one is made when the")
        print("author has read the first complete draft, see text_review.md.")
        return 0
    print("Trusted points (oldest first):")
    for tag, date, sha in points:
        print(f"  {tag:32s} {date}  {sha}")
    names = [p[0] for p in points]
    base = args.base or names[-1]
    if base not in names:
        sys.exit(f"{base} is not a trusted point")

    log = draft_commits(base)
    print(f"\nCommits that changed the draft since {base}: {len(log)}")
    for line in log:
        print("  " + (line if len(line) <= 150 else line[:147] + "..."))
    dirty = git("status", "--porcelain", "--", DRAFT).strip()
    print("\nWorking draft: " + ("uncommitted edits present" if dirty else "same as HEAD"))
    changed = git("diff", "--shortstat", base, "--", DRAFT).strip()
    print(f"Lines changed against {base} (working draft): {changed or 'none'}")

    if args.words:
        Path(args.words).write_bytes(git_bytes("diff", "--no-color", "--word-diff=plain", "-U0",
                                               base, "--", DRAFT))
        print(f"Word diff written to {args.words}")

    if args.list:
        return 0

    old = Path(tempfile.gettempdir()) / "text_review" / f"{Path(DRAFT).stem} ({base}).md"
    old.parent.mkdir(parents=True, exist_ok=True)
    if old.exists():
        os.chmod(old, stat.S_IWRITE | stat.S_IREAD)
    old.write_bytes(git_bytes("show", f"{base}:{DRAFT}"))
    os.chmod(old, stat.S_IREAD)
    code = shutil.which("code")
    if not code:
        sys.exit(f"VS Code's 'code' command is not on PATH. Trusted draft exported to {old}")
    subprocess.Popen([code, "--diff", str(old), str(REPO / DRAFT)])
    print(f"\nVS Code diff opened: left {old} (read-only), right {REPO / DRAFT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
