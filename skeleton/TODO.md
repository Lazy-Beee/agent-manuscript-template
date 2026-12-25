# {{NAME}} — TODO

Open items for `{{DRAFT}}.md`, and the standing decisions behind the text. This file states
what holds now. Finished items and replaced decisions are in the git history of this file. See
also the in-draft `*(...)*` notes. Run bookkeeping (launch, progress, archive of simulations)
does not belong here: it goes to a notes file in the run's data directory, with a one-line
pointer from the item that needs it. Checks that support the text but are not stated in it are
in `provenance/checks.md`.

**Data state ({{DATE}}) — READ THIS FIRST.** No case data are in the text yet. When data
land, state here which runs the text uses, where they are on disk, what is frozen into
`figures/scripts/figdata/`, and what is still pending. The source of each number is in
`provenance/numbers.md`.

<!--
Item format (delete this comment once the file has real items):

- [ ] **Short title stating the task.** Context, the data or files involved, and the
      options.

Remove an item once its result is committed. A decision that still binds the text moves to
"Standing decisions", under the section of the paper that it concerns.

A section handed to another session or person gets a heading that says so, with the date:
"## §6 <title> — handed to a separate session (YYYY-MM-DD)".
-->

## Writing

- [ ] **Abstract — defer until the body is complete.** Write it only after the results
      sections are final, so its scope, numbers and limitations match the manuscript.
- [ ] **§1 Introduction.** Plan the paragraphs (process and problem; what experiments
      cannot see; existing models; this model; contribution; roadmap) before drafting.
      Every citation is claim-checked against its source. Record the positioning against
      the closest prior work in `references/related_work_comparison.md` (for the rebuttal,
      not the draft).
- [ ] **§2 Methodology.** 2.1 Model (self-contained for the target journal's reader;
      credit the source of every imported concept), 2.2 Experiment design.
- [ ] **§3 Validation.**
- [ ] **§4 Results.** Plan the section split with the author (dividing sections by scale
      rather than by variable often reads better).
- [ ] **Limitations** (now §5; renumbered as results sections are added).
- [ ] **Conclusions — write last** (now §6), each conclusion traced to a result in the body.
- [ ] **End matter:** CRediT, Funding, Declaration of competing interest, Data availability,
      Declaration of generative AI (the authors' own wording; name the tool and its use),
      Acknowledgements.

## Figures

- [ ] Plan the figure set in `figures/README.md` (content names, draft numbers, scripts,
      data) before the first figure is drawn.

## Data-pending

*(Items that wait for simulation or experiment data, each with the data it needs.)*

## Sync with the origin manuscript

*(For a sequel: record each audit against the origin as "audit against <origin>
`<from>..<to>`", one ported item per commit, so the next audit starts after the last
recorded commit. Delete this section if the manuscript has no origin.)*

## Standing decisions

*(By section of the paper. Each entry states what holds now, the reason, and the source:
"(author, YYYY-MM-DD)", "(advisor meeting YYYY-MM-DD)", or a reviewer's comment ID such as
"R2 C7". An option that was considered and not chosen stays with its reason when the question
could come back. Example: "**Section 3.** The text gives the measured inlet temperature and not
the set value, because the two differ by 4 K (author, YYYY-MM-DD).")*

## Length limits

The limits of the target journal, which the `final-check` skill compares with the draft. Items
that it reads: main text words, abstract words, references, figures, tables. The figures and
tables of the appendices are not counted. Example of a row (shown as a list):

- `| abstract words | 250 | guide for authors, p. 10 |`

| Item | Limit | Source |
|---|---|---|

## Finalization (deferred)

- [ ] Reconcile `notation.md` after the last equation edit; resolve every open issue and
      verify all symbol meanings, units and equation locations.
- [ ] `python tools/renumber_sections.py --write` (dry run first); update the companion files
      that it lists.
- [ ] `python tools/renumber_appendices.py --write` (dry run first).
- [ ] `python tools/renumber_citations.py --write`; reconcile `references/README.md` and
      `references/citation_audit.md`; put the old-to-new map into the commit message.
- [ ] `python tools/renumber_figures_tables.py --write`; update the `figures/README.md`
      table and any script docstring that names a draft number.
- [ ] Citation audit complete for every entry (`references/citation_audit.md`, method in
      its header); each finding decided by the author.
- [ ] `python tools/check_numbers.py --uncovered`: no problem, and every number has a row or
      is accepted without one.
- [ ] Independent check of the trusted point before the submission, if the author asks for one
      (`independent_check/README.md`); each finding decided by the author.
- [ ] The `final-check` skill, scripts and reading pass: no "Must fix" is left.
- [ ] Preflight plus the judgment checks of the `manuscript-to-docx` skill; report, then
      fix on the author's word; render and verify the docx.

## References directory policy

Every cited reference lives in `references/` (one `.bib` per cited paper, text sidecars in
`extracted_text/`, PDFs gitignored). A reference reused from a sibling manuscript is copied
with its `.bib`, PDF and sidecar when its citation is actually written into the draft.
