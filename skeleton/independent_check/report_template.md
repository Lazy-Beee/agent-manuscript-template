# Independent check of {{NAME}} at *(trusted point)*

*(Draft commit, date, and who did the check. State that the session wrote neither the draft nor the
data. Copy this file to `<trusted point>/report.md`. The rules are in `README.md` of this folder.)*

## How far the findings are confirmed

- *(The number of findings of each severity.)*
- *(How the values were recomputed, and with which rounding rule.)*
- *(What was taken as given, so that an error there would not show here.)*

## Findings

"Line" is the line of the draft at the commit above. Example of a row (shown as a list):

- `| 1 | Section 4.2, line 210 | 0.29 ms | 0.31 ms, median of 214 pulses | FIG:figdata/pulses/pulses.csv, out/c2_recompute.txt | wrong | |`

| # | Location | In the text | Found | Source and script | Severity | Decision of the author |
|---|---|---|---|---|---|---|

## Already recorded elsewhere, not counted

*(The point and the record that holds it.)*

## What was checked

*(By part: numbers, repeated quantities, frozen data, figures, captions, literature values. Name the
script of each part and the number of values that passed.)*

## What could not be checked

*(The part and the reason, such as a record that is not on this machine.)*

## Files

*(The scripts, how to run them, and their output files.)*
