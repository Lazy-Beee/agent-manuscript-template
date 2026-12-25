# Equations and method statements against the implementation

This map tells the reading pass where each equation and method statement of the draft stands in
the code, the input files or the experiment record. It saves the search, not the comparison. When
a sentence or an equation has changed since the last check, open the place that the map names and
compare again.

- **Code version of the runs in the text:** *(repository, tag and commit, as in `README.md`,
  Computational and data provenance. Read a file at that version with
  `git show <commit>:<path>`, and never check out a commit in a shared clone.)*
- **Input file of the reference case:** *(path)*
- **Last comparison:** *(date and draft commit)*

An implementation rule that the text leaves out is not a mismatch (`writing_conventions.md` 2, "An
article"). A finding is a statement that the implementation contradicts. A difference that the
author has accepted is in `known_inconsistencies.md`, and the row names its entry.

## Equations

Examples of the rows (shown as a list):

- `| Eqs. (2), (A.4) | src/pressure.cpp, computeAcceleration() | agrees |`
- `| Eq. (5) | src/viscosity.cpp, factor 10 for the mean viscosity of the pair | the code clips the viscosity at 1 Pa·s, known_inconsistencies.md 2 |`

| Draft | Implementation | Result |
|---|---|---|

## Statements

Example of a row (shown as a list):

- `| 2.1, constant inlet temperature | input file, key inletTemperature | agrees |`

| Draft | Implementation or input | Result |
|---|---|---|

## Parameter tables

*(For each table of the draft: whether it gives the values of the cited sources or those of the
input file, and which accepted differences there are.)*
