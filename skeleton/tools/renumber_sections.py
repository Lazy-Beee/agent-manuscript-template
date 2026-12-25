#!/usr/bin/env python3
"""Renumber a manuscript's numbered sections into document order and rewrite every reference.

Companion of ``renumber_figures_tables.py`` for the numbered sections (``# 1. Introduction``,
``## 2.1 Study design``, ``### 2.4.1 ...``). The appendices have ``renumber_appendices.py``.

To move a section, move its block with its old heading and run this tool. To insert one, give
its heading a number that no other heading has, such as ``## 3.99 New topic``. Each heading is
renumbered by its position: the first level-2 heading under ``# 3.`` becomes 3.1, the next one
3.2, and so on. Every in-text reference is rewritten through the same old-to-new map in one
pass, so a swap (3.6 and 3.7) cannot cascade.

Reference forms handled:
  Section 3.6                 plain
  Sections 3.5 and 3.7        join
  Sections 3.1, 3.4 and 3.7   list (the form that a search for "Section 3.7" misses)
  Sections 3.3 to 3.7         range, also with an en dash or a hyphen (kept as a range)
Left alone: an appendix section (Section A.1), a section of a cited work ("Section 3 of
\\[5\\]"), and a number without the word "Section". The forms "Sec. 3.6" and a section sign are
not rewritten either, and the tool warns about them.

Default is a DRY RUN: it prints the old-to-new map and every reference that it would change, and
writes nothing. Pass --write to apply in place. Idempotent (a no-op on an ordered file).

    python tools/renumber_sections.py                 # dry run on the draft
    python tools/renumber_sections.py --write         # apply
    python tools/renumber_sections.py other.md --write

Safety: refuses to --write when two headings carry the same number, when a heading skips a
level, when a reference names a section that has no heading, or when a range would no longer
cover the same sections. It lists the lines of the companion files that cite a renumbered
section (the number register, TODO, notation, the figure and reference records, the final-check
maps, the figure scripts). It never edits them.
"""
import argparse
import os
import re
import sys

HEAD_RE = re.compile(r"^(#{1,6})\s+(\d+(?:\.\d+)*)(\.?)(\s+.*)$")
ITEM = r"\d+(?:\.\d+)*"
CONN = r"(?:\s*,\s*and\s+|\s*,\s*|\s+and\s+|\s+to\s+|\s*[\u2013-]\s*)"
END = r"(?!\.?\d)"
LIST = ITEM + END + r"(?:" + CONN + ITEM + END + r")*"
# "Section" takes one number and "Sections" a list, so that "in Section 3, 5 mm plates" is one section.
REF_RE = re.compile(r"\b(Sections)(\s+)(" + LIST + r")|\b(Section)(\s+)(" + ITEM + END + r")")
RANGE_SEP = re.compile(r"^\s*(?:to|\u2013|-)\s*$")
EXTERNAL_RE = re.compile(r"^\s+(?:of|in)\s+(?:Refs?\.\s*)?\\?\[\d")
UNREAD_RE = re.compile(r"(?:\u00a7+\s*|\bSec(?:t|s|ts)?\.\s*)\d+(?:\.\d+)*")

COMPANIONS = ("README.md", "TODO.md", "notation.md", "terminology.md", "writing_conventions.md",
              "known_inconsistencies.md", "figures/README.md")
COMPANION_DIRS = ("provenance", "references", "figures/scripts", ".claude/skills/final-check/references")


def default_md(repo_root):
    cand = os.path.join(repo_root, "{{DRAFT}}.md")
    if os.path.isfile(cand):
        return cand
    mds = [f for f in os.listdir(repo_root) if f.endswith(".md")
           and f not in ("README.md", "TODO.md", "AGENTS.md", "CLAUDE.md", "METHOD.md",
                         "terminology.md", "notation.md", "writing_conventions.md",
                         "known_inconsistencies.md", "text_review.md")]
    if len(mds) == 1:
        return os.path.join(repo_root, mds[0])
    raise SystemExit("Could not auto-pick the manuscript .md; pass it explicitly.")


def key(number):
    return tuple(int(x) for x in number.split("."))


def headings(lines):
    """(line index, old number) of every numbered heading, in document order."""
    out, in_code = [], False
    for i, text in enumerate(lines):
        if text.startswith("```"):
            in_code = not in_code
        m = None if in_code else HEAD_RE.match(text)
        if m:
            out.append((i, m.group(2)))
    return out


def build_map(heads):
    """Old number -> new number by document order. ValueError on a duplicate or on a skipped level."""
    seen, counters, mapping = {}, [], {}
    for i, old in heads:
        if old in seen:
            raise ValueError("two headings carry the number %s (lines %d and %d)" % (old, seen[old] + 1, i + 1))
        seen[old] = i
        level = old.count(".") + 1
        if level > len(counters) + 1:
            raise ValueError("the heading %s (line %d) skips a level" % (old, i + 1))
        del counters[level:]
        if len(counters) < level:
            counters.append(0)
        counters[-1] += 1
        mapping[old] = ".".join(str(c) for c in counters)
    return mapping


def rewrite_list(body, mapping):
    """(new list, error or None) for the numbers of one reference. The list is unchanged on an error."""
    tokens = re.split("(" + CONN + ")", body)
    tail = ""
    # "Sections 3 and 4, 250 W": a last whole number without a heading is no section
    while len(tokens) > 3 and tokens[-1] not in mapping and "." not in tokens[-1]:
        tail = tokens[-2] + tokens[-1] + tail
        tokens = tokens[:-2]
    nums, seps = tokens[0::2], tokens[1::2]
    for n in nums:
        if n not in mapping:
            return body, "Section %s has no heading" % n
    for a, sep, b in zip(nums, seps, nums[1:]):
        if RANGE_SEP.match(sep):
            # The range was written against the old numbers. The new range has to cover the same sections.
            def span(numbers, first, last):
                level = first.count(".")
                return {s for s in numbers if s.count(".") == level and key(first) <= key(s) <= key(last)}
            covered = {mapping[s] for s in span(mapping, a, b)}
            if span(mapping.values(), mapping[a], mapping[b]) != covered:
                return body, "the range %s%s%s would no longer cover the same sections" % (a, sep, b)
    out = mapping[nums[0]]
    for sep, n in zip(seps, nums[1:]):
        out += sep + mapping[n]
    return out + tail, None


def renumber(text):
    """(new text, {old: new} of the changed numbers, [(line, old, new)] of the references, errors, warnings)."""
    lines = text.split("\n")
    heads = headings(lines)
    mapping = build_map(heads)
    head_lines = {i for i, _ in heads}
    changes, errors, warnings, out = [], [], [], []
    for i, line in enumerate(lines):
        if i in head_lines:
            m = HEAD_RE.match(line)
            out.append(m.group(1) + " " + mapping[m.group(2)] + m.group(3) + m.group(4))
            continue

        def sub(m, i=i, line=line):
            word, space, body = [g for g in m.groups() if g is not None]
            if EXTERNAL_RE.match(line[m.end():]):
                return m.group(0)
            new, error = rewrite_list(body, mapping)
            if error:
                errors.append("L%d: %s" % (i + 1, error))
                return m.group(0)
            new = word + space + new
            if new != m.group(0):
                changes.append((i + 1, m.group(0), new))
                numbers = [key(n) for n in re.split(CONN, new[len(word) + len(space):])]
                if numbers != sorted(numbers):
                    warnings.append("L%d: the list is out of order now: %s" % (i + 1, new))
            more = re.match(CONN + r"(\d+\.\d[\d.]*)", line[m.end():])
            if word == "Section" and more and more.group(1).rstrip(".") in mapping:
                warnings.append("L%d: not rewritten after '%s': %s. Write 'Sections' before a list"
                                % (i + 1, m.group(0), more.group(1).rstrip(".")))
            return new
        out.append(REF_RE.sub(sub, line))
        for m in UNREAD_RE.finditer(line):
            warnings.append("L%d: not rewritten: '%s'. Write 'Section'" % (i + 1, m.group(0)))
    return "\n".join(out), {o: n for o, n in mapping.items() if o != n}, changes, errors, warnings


def companion_hits(repo_root, changed, draft):
    """Lines of the companion files that cite a renumbered section."""
    cite = re.compile(r"(?:\bSections?\s+|\u00a7+\s*)(" + LIST + r")")
    register = re.compile(r"^##\s+(" + ITEM + r")\s*$")            # headings of provenance/numbers.md
    cell = re.compile(r"\|\s*(" + LIST + r")\s*(?=[|,;])")         # table cells of the final-check maps
    files = [os.path.join(repo_root, f) for f in COMPANIONS]
    for d in COMPANION_DIRS:
        for root, dirs, names in os.walk(os.path.join(repo_root, d)):
            dirs[:] = [x for x in dirs if x not in ("figdata", "figdata_trial", "audit_work", "extracted_text", "__pycache__")]
            files += [os.path.join(root, n) for n in sorted(names) if n.endswith((".md", ".py"))]
    hits = []
    for path in files:
        if not os.path.isfile(path) or os.path.samefile(path, draft):
            continue
        rel = os.path.relpath(path, repo_root).replace(os.sep, "/")
        patterns = [cite] + ([register] if rel == "provenance/numbers.md" else [])
        patterns += [cell] if "final-check" in rel else []
        with open(path, encoding="utf-8", errors="replace") as f:
            for k, line in enumerate(f, 1):
                for m in (m for p in patterns for m in p.finditer(line)):
                    if any(n in changed for n in re.split(CONN, m.group(1))):
                        hits.append("%s:%d: %s" % (rel, k, m.group(0).strip("| ").strip()))
    return hits


def main(argv=None):
    ap = argparse.ArgumentParser(description="Renumber sections to document order.")
    ap.add_argument("mdfile", nargs="?", help="manuscript .md (default: the draft in the repo root)")
    ap.add_argument("--write", action="store_true", help="apply changes in place (default: dry run)")
    args = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    md = args.mdfile or default_md(repo_root)
    with open(md, encoding="utf-8", newline="") as f:
        text = f.read()
    crlf = "\r\n" in text
    print("manuscript: %s" % md)
    try:
        new, changed, changes, errors, warnings = renumber(text.replace("\r\n", "\n"))
    except ValueError as exc:
        print("  ERROR: %s" % exc)
        return 1

    if changed:
        print("  renumbering %d section(s):" % len(changed))
        for old in sorted(changed, key=key):
            print("    Section %s -> %s" % (old, changed[old]))
        print("  references: %d" % len(changes))
        for line, old, now in changes:
            print("    L%d: %s -> %s" % (line, old, now))
    else:
        print("  already in document order (no change).")
    for w in warnings:
        print("  WARNING: " + w)
    for e in errors:
        print("  ERROR: " + e)
    hits = companion_hits(repo_root, changed, md) if changed else []
    if hits:
        print("  companion files that cite a renumbered section, to update by hand:")
        for h in hits:
            print("    " + h)

    if not args.write:
        print("\n(dry run -- pass --write to apply)")
        return 1 if errors else 0
    if errors:
        print("\nRefusing to write: resolve the ERROR(s) above first.")
        return 1
    if not changed:
        print("\nNothing to write.")
        return 0
    with open(md, "w", encoding="utf-8", newline="") as f:
        f.write(new.replace("\n", "\r\n") if crlf else new)
    print("\nWrote renumbered sections to %s" % md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
