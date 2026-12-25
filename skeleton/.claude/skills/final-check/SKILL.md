---
name: final-check
description: >-
  One pass over the manuscript with all of its checks: number register, preflight, numbering, word and
  reference counts, content that decisions keep out, terms, figure freshness, docx against draft,
  records, then a reading pass on paragraph logic, causes, consistency between sections, the Abstract,
  the figures, the methods against the implementation, missing formulas, and the citations. Every
  finding is checked against the recorded decisions first, so a settled point is not raised again.
  Reports in chat and changes nothing. Use it when the author asks for a final check, a full check, a
  check before finalizing, submitting or rendering, a check of one section, or asks whether the
  manuscript is ready. Not for rendering (manuscript-to-docx).
---

# Final check of the manuscript

The skill repeats the checks of the draft in one pass and reports what is left. It has a
scripted part of a few seconds and a reading part. The author decides on every finding.

## What the skill never does

- It does not edit the draft or any other file, commit, tag, push or render.
- It does not raise a settled point again. Step 3 is not optional.
- It does not run `tools/text_review.py` without `--list`, and it does not run a renumber tool
  with `--write`.
- It reads the code and the data behind the manuscript only. `archive/` is a record.

## Usage

| Call | What runs |
|---|---|
| `/final-check` | steps 1 to 4 |
| `/final-check scripts` | step 1, then steps 3 and 4 for its findings |
| `/final-check 4.2` | steps 1 to 4 for one section, with the figures, equations and citations of that section |

An agent without slash commands follows this file on the author's request.

## Step 1. Scripted part

```
python .claude/skills/final-check/scripts/final_check.py --hints
```

Run it from the repository root. For one section add `--section 4.2`. Without `--hints` it
leaves out the pointers for the reading pass. The script calls the tools of the repository and
the preflight of `manuscript-to-docx`, runs all parts in parallel, and compares the files before
and after. Its docstring lists the checks S1 to S12.

- A check that did not run to its end is itself a finding (S0). Do not replace it by a check by
  eye without saying so.
- Another session may edit the draft at the same time. Note the state that was checked (commit,
  and whether the draft has uncommitted changes), and run the script again before the report.
- The level of a script line is a first sort. The session decides the group of each finding in
  the report.
- Comments and tracked changes in the docx are the author's or a co-author's. List each one, and
  never render over them.

## Step 2. Reading part

Read `references/reading_checklist.md` and follow its six parts. Read these records first, since
they hold the rules and the decisions: `writing_conventions.md`, `TODO.md` (Standing decisions),
`known_inconsistencies.md`, `terminology.md`, `provenance/checks.md`.

- Use `references/implementation_map.md` for the methods, the equations and the parameter
  tables.
- Collect candidates with file, line and the exact words. Do not judge them as findings yet.
- Confirm a candidate at its source before it goes on: the figure, the data row, the line of
  code or the page of the PDF. A candidate that the source refutes is dropped.

## Step 3. Filter against the decisions

Do this for every candidate of steps 1 and 2.

1. `python .claude/skills/final-check/scripts/settled.py "<phrase>"` searches the records and
   runs `git log -S` on the draft. `--also DIR` adds a folder of notes, such as the agent's
   memory of the project. Search the phrase of the draft and the topic.
2. Read the entry or the commit that is found (`git show <hash>`). A decision covers a finding
   only when it is about the same point. A commit that only moved the sentence is not a decision.
3. Sort the finding:
   - A recorded decision covers it: one short line under "settled", with the decision and the
     commit.
   - The decision is only in the git history: also settled, and propose the file and the entry in
     which to record it.
   - The text was changed back and forth before: name the commits, and say what is new now.
     Without anything new it is settled.
   - The decision rests on a fact that has changed (new data, a new code version): report it as
     open and name the fact.
4. A simplified statement may be deliberate. Report it as "worth a look" with the difference from
   the source, not as an error.

## Step 4. Report in chat

Write the report in the language of the chat. Quote the draft and the proposed wording in the
manuscript's language. Lead with the number of findings per group and with what the author has
to decide.

- **Must fix:** wrong against the data, the figure, the source or a recorded rule, or it blocks
  the render.
- **Worth a look:** the author decides.
- **Settled, not reopened:** one line each, with the decision and the commit.

Each finding has the file and line, the reason in one or two sentences, and the proposed wording
when text would change. A proposal follows `writing_conventions.md`. A proposal for the Abstract
keeps the word limit.

End with the limits of the pass: what was not read, not opened or not confirmed. State the
commit that was checked. If the draft changed during the pass, say which part of the check
applies to the old text.

## What the scripts read

| Check | Record | Format |
|---|---|---|
| S1 | `provenance/numbers.md` | `provenance/rules.md`, Row format |
| S4 | `TODO.md`, "Length limits" | one row per limit of the target journal |
| S6, S7 | `references/phrases.md` of this skill | one row per pattern |
| S9, S12 | `figures/README.md`, "Provenance" | the columns File, Draft figure, Script and Data |
| S10, S12 | `README.md`, line "Current render" | rendered at the commit in backticks |
| S12 | `references/README.md` and `references/citation_audit.md` | the inventory table and the entry headings `### [N] Author` |

## Maintenance

- `references/phrases.md` holds the text patterns of S6 and S7 and the accepted messages of the
  tools. It is not a list of decisions. When the author decides on a phrase, the decision goes to
  the records, and a row here points to it.
- `references/implementation_map.md` holds the date and the code version of the last comparison.
- These files change only on the author's word, like the rest of the repository.
