# Rules of the number register

## What is registered

- Every number with a unit, and every percentage, in the prose of the Abstract, the main text,
  the captions and the appendices. A range counts as two numbers ("from 88 to 104 µm"). The
  units are listed in `tools/check_numbers.py` (`UNITS`).
- Not registered: numbers inside display equations, table rows (a table has its own source
  column or note), figure, section, equation and reference numbers, and years.
- Case labels are listed once, in the table "Labels" at the top of `numbers.md`. A case label is
  a parameter value that names a case, such as 250 W or 30 °C. A number that equals a label but
  states a result needs its own row.

## Kinds of source

| Kind | The number is | Source column | Checked by the script |
|---|---|---|---|
| `data` | read from frozen figure data or an analysis table | the file, under a root | recomputed by the query |
| `derived` | computed from other rows or from a stated constant | blank, or the constant's origin | recomputed by the query |
| `output` | read from an analysis output or a run log | the file and a locator (line or key) | the file exists, and the value when the file is a values table |
| `input` | a model or process input (an input file, a material curve, an experiment setting) | the file and key, or the record | the file exists |
| `experiment` | a measured value | the experiment file and a locator | the file exists |
| `literature` | a value from a cited paper | the reference number, page or table | not checked |
| `repeat` | the same number quoted again (Abstract, Discussion, Conclusions, captions) | the id of the first row | equal to that row's number |
| `reading` | read by eye from a figure, with no script | the figure and panel | not checked, counted |

A row of kind `data` or `derived` without a query is counted as unverified. A `reading` row is a
candidate for a query.

## Row format

The tables of `numbers.md` have the columns
`id | anchor | quote | kind | source | query | step | run | note`.

- `id`: the section and a running letter, such as `4.2-a`. An id is never reused or renumbered.
- `anchor`: a piece of the draft sentence, copied from the Markdown source with its LaTeX, that
  occurs once in the section and contains the quote. A pipe inside a cell is written `\|`.
- `quote`: the number as the draft writes it, with its unit ("0.29 ms"). The first number of a
  range has no unit ("88").
- `source`: a path as `ROOT:relative/path`, followed by ` @ ` and a locator (a key, a column or a
  line) when the file holds more than the number. The roots are defined in `queries.py`: `REPO`
  (this repository), `FIG` (its `figures/scripts`), and one root per data folder outside the
  repository. A source without a root is free text, such as a figure panel.
- `query`: a Python expression over the helpers of `queries.py`. The name `d` is the source read
  as a table, so `med("duration_ms")` is the median of that column.
- `step`: the rounding step of the quote when the text rounds coarser than its last digit, such
  as 10 for "460 K" read from 461.2 K. Blank means the last digit of the quote.
- `run`: the run names of `runs.md`, separated by commas.
- `note`: the population or filter when it matters, such as the number of samples.

## Rounding rule

The recomputed value passes when it lies within half a step of the quoted number. The step is
the `step` column, or else one unit of the quote's last digit. A median of 0.297 ms therefore
fails against "0.29 ms", because the text would write 0.30 ms.

## When a number changes

The draft sentence and its row change in the same commit. A change of data set changes the
source, the query or the run of the row, and the check then confirms the new number. When
sections are renumbered (`tools/renumber_sections.py`), the headings of `numbers.md` follow the
draft, and the ids stay.

## Values tables

A number that an analysis outside this repository computes is a row of kind `output` that names a
key in a values table. The table is a file `values.csv` with the columns key, value, unit, run,
script and note, and it holds the unrounded value.

- A key reads `<quantity>_<unit>.<case>`, for example `width_um.case_a`.
- A key keeps its name when its value changes, so a row of the register stays valid when the
  analysis is repeated.
- The source of such a row is written `DATA:values.csv @ width_um.case_a`. The check reads the
  value under the key, compares it with the quote under the rounding rule, and reports a run in
  the table that is not among the row's runs.

A number without a key is a row of kind `output` with the path of the analysis output and a
locator, and the check only confirms that the file exists.
