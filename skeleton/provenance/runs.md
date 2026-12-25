# Runs behind the registered numbers

Each register row of `numbers.md` names its runs in the column `run`. This file gives each run
its data set, its code version or instrument, and the place of its record. A group entry stands
for several runs that are analysed together. Launch commands, progress and archiving stay in a
notes file next to the data.

## Data sets

A data set is a group of runs that the text may combine, for example all runs of one model
version. `tools/check_numbers.py` counts the register rows per data set, so a number that still
rests on a superseded set shows up there.

| Set | What it is | Code version or instrument |
|---|---|---|

## Runs

Example of a row (shown as a list): `| series-1 | accepted | tag v2.1 | DATA:series-1/README.md | reference case |`

| run | set | build | record | note |
|---|---|---|---|---|
