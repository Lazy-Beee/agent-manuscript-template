# Provenance of the manuscript's numbers

This folder ties each number in the draft's prose to the data it was read from and to the run
or measurement that made the data. The figures have their own register in
`figures/README.md`. Both registers end at the same run names, which `runs.md` lists.

## Layout

| File | Content |
|---|---|
| `rules.md` | What is registered, the kinds of source, the row format, the rounding rule and the values tables |
| `numbers.md` | The register: one row per number quoted in the prose, grouped by draft section, and the table of case labels |
| `runs.md` | One row per simulation run or experiment record that a registered number rests on, with its data set |
| `queries.py` | The functions that recompute the numbers of kind `data` and `derived` from the frozen data, and the root folders |
| `checks.md` | Results that support the text or answer a possible question, but are not stated in the text |
| `../tools/check_numbers.py` | The check of the draft against the register |

## The chain

A number in the draft points to a row of `numbers.md` through its anchor, a unique piece of its
sentence. The row names the source: frozen figure data, an analysis output, an input file, an
experiment record or a cited paper. The row's run names lead to `runs.md`, and each run leads
to its setup, code version and data folder. A figure follows the same chain from
`figures/README.md` through its script and frozen data.

## Use

```
python tools/check_numbers.py
python tools/check_numbers.py --section 4.2 --rows
python tools/check_numbers.py --uncovered
```

The check prints, for each section, how many numbers the prose holds and how many the register
covers. It recomputes every row that has a query and compares the result with the quoted number
under the rounding rule. It also reports anchors that no longer match the draft, sources that
are missing on this machine, and the rows per data set. It exits with 1 when a value, an anchor,
a source or a query fails, and with `--strict` also when a number is not covered.

A number gets its row in the edit that writes it into the draft. For a draft that existed
before the register, start with the results sections and use `--uncovered` as the list of open
rows.
