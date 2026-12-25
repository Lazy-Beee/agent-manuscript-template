# Number register

One row per number in the draft's prose, under the draft's section number. The columns, the
kinds and the rounding rule are in `rules.md`. Check with `python tools/check_numbers.py`.

Each section of the draft gets a level-2 heading that holds its number only (`## 4.2`,
`## Abstract`, `## A.3`) and a table with the header of `rules.md`, "Row format". Examples of the
rows (shown as a list, so that the check ignores them):

- `| 4.2-a | the median duration is 0.29 ms | 0.29 ms | data | FIG:figdata/pulses/pulses.csv | med("duration_ms") | | series-1 | 214 pulses |`
- `| 4.2-b | increases by 12% | 12% | derived | | 100 * (ref("4.2-d") / ref("4.2-c") - 1) | | series-1 | |`
- `| Abstract-a | a median duration of 0.29 ms | 0.29 ms | repeat | 4.2-a | | | | |`

## Labels

| label | what |
|---|---|
