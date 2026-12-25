# Independent check of the manuscript

An independent check compares the draft with its sources a second time. A session does it that
wrote neither the draft nor the data behind it. `tools/check_numbers.py` shows that the text
agrees with the register, but it cannot show that a row of the register names the right source,
population or time window. This check starts from the sources and does not rely on the register.

## When

The author asks for it, usually before a version goes to a journal. It is made on a trusted point
(`text_review.md`), so that every finding refers to a text that does not change.

## Layout

| Path | Content |
|---|---|
| `report_template.md` | The form of a report |
| `<trusted point>/report.md` | The report of one check, copied from the template |
| `<trusted point>/c1_<topic>.py`, ... | The scripts of that check, one per topic |
| `<trusted point>/out/` | Their output. Text files are tracked, and `*.csv` files are not |

## Rules for the checking session

1. **It is a new session.** It gets the trusted point, this folder and the locations of the data. It
   gets no list of suspected errors.
2. **It changes nothing outside its own folder.** It reads the repository and the data read-only. An
   archive is extracted to a scratch folder.
3. **It recomputes from the source.** The register may show where a source is. The value is then
   calculated by a script of this check, not by the query of the register. The rounding rule is
   that of `provenance/rules.md`.
4. **It reads the recorded points first** (`known_inconsistencies.md`, `provenance/checks.md`, the
   notes of the register and of `figures/README.md`). A recorded point is listed separately and is
   not counted as a finding.
5. **It says what it did not check** and what it took as given, such as the output of an analysis
   that it did not run again.
6. **It proposes no wording and changes no text.** The author decides on each finding. An open one
   goes to `TODO.md`, and the report stays as the record of the trusted point.

## What is compared

| Part | Compared with |
|---|---|
| Every number with a unit or a percent sign, in the Abstract, the sections, the captions, the tables and the appendices | The frozen data, the analysis output, the input files or the experiment record |
| The same quantity at different places | Each other, with the case, the population and the time window of each place |
| The frozen data of the figures | Their sources, by checksum |
| Every figure, opened as an image | Its caption and the text: panels, axes, cases, line styles, values read from it |
| Every caption: case, time window, counts, filters | `provenance/runs.md` and the figure script |
| Every number quoted from the literature | The PDF or its text sidecar in `references/` |

## Severity

| Severity | Meaning |
|---|---|
| wrong | The source gives another value or another trend |
| rounding | The value is right, and the quote fails the rounding rule |
| inconsistent | Two places give different values for the same quantity |
| untraceable | No record of the number or statement was found |
| note | The statement holds, but it leaves out a condition or can be misread |
