# Phrases that the scripts search for

`scripts/check_text.py` reads the first two tables and `scripts/final_check.py` reads the third.
A pattern is a Python regular expression. It is searched sentence by sentence in the prose,
captions, lists, headings and tables of the draft, after the math signs `$` are removed and the
two micro signs are made one (U+03BC). Write a pipe inside a cell as `\|`.

- `level`: `must` for content that a decision excludes in every wording, `look` when the context
  decides, `hint` for a word that the reading pass checks.
- `where`: section numbers, separated by commas. Blank means the whole draft.
- `unless`: a second pattern. A sentence that matches it is not reported.
- `record`: where the decision or the rule is written.

A row is added when the author decides on a phrase, and removed when the decision changes. The
decisions themselves are in the records, not here. The rows below come from the rules of the
template. Examples of rows for a decision of the author (shown as a list):

- `| (?i)\bGPU\b\|\bworkstation\b | must | | | the hardware is not given | TODO.md, Section 3 |`
- `| \[(\d+, )*7(, \d+)*\] | must | 2.2 | | [7] is not cited in Section 2.2 | TODO.md, Section 2 |`

## Content that stays out

| pattern | level | where | unless | rule | record |
|---|---|---|---|---|---|
| `(?i)\b(re-?runs?\|re-?ran\|repeat(ed)? (run\|simulation)s?\|random seeds?\|run-to-run\|realizations?)\b` | look | | | run records stay out | writing_conventions.md 4 |
| `(?i)\b(wall[- ]?clock\|run ?time\|computing time)\b` | look | | | run settings stay out | writing_conventions.md 2, An article |
| `(?i)(explains?\|accounts? for\|contributes?\|responsible for)\D{0,25}\d+ ?%\|\d+ ?% of (the\|this) (\w+ )?(increase\|decrease\|rise\|trend\|change\|difference)\|(half\|third) of the (increase\|decrease)` | look | | | causes are given without shares of contribution | writing_conventions.md 4, Causes of a trend |
| `(?i)(cause\|reason)[^.]{0,30}(remains?\|is) (unclear\|unknown\|not (known\|determined))\|\bunexplained\b\|not explained by` | look | | | the text does not end on a cause that is not known | writing_conventions.md 4, Causes of a trend |

## Terms and forms

| pattern | level | where | unless | rule | record |
|---|---|---|---|---|---|
| `(?i)\b(about\|roughly\|circa\|around)\b(?= ?\d)\|~ ?\d` | look | | | a rounded result is written bare, and an estimate takes "approximately" | terminology.md, Numerical hedging |
| `\bFigures? (?:[A-Z]\.)?\d+[a-z]\b\|\bFigures? (?:[A-Z]\.)?\d+ \([a-z]\d?\)` | must | | | Figure 4(a) | terminology.md, Notation |
| `\b(Eqs?\. ?([A-Z]\.)?\d\|Equations? \(?\d\|Eqn)` | must | | | Eq. (3) | terminology.md, Punctuation |
| `(?<![\w.\-/])\d+(\.\d+)?-\d+(\.\d+)? ?(nm\|μm\|mm\|cm\|m\|μs\|ms\|s\|min\|h\|K\|°C\|W\|kW\|Pa\|kPa\|MPa\|GPa\|Hz\|kHz\|N\|kN\|g\|kg\|m/s\|%)(?!\w)` | must | | | en dash in a range | terminology.md, Punctuation |
| `\bx-ray` | must | | | X-ray | terminology.md, Spelling |
| `(?i)\b(leverag\w+\|utiliz\w+\|pivotal\|crucial\w*\|delv\w+\|underscor\w+\|stands? out\|imprint\w*\|happens? to\|interplay\|intricate\|notably\|seamless\w*\|shed\w* light)` | look | | | plain engineering wording | writing_conventions.md 2 and 3 |
| `(?i)\b(was\|were) (performed\|carried out\|simulated\|measured\|calculated\|conducted\|analy[sz]ed)\b` | look | | | present tense for the model and the experiment | writing_conventions.md 2 |
| `(?i)\ball (\w+ )?(cases\|samples\|experiments\|simulations)\b` | hint | | | "all" is the set that was tested | writing_conventions.md 4, Causes of a trend |

## Accepted check messages

`final_check.py` moves a message that matches one of these patterns to the settled points. The
pattern is searched in `<check> <place> <message>`, for example
`S2 draft:233 S2 BARE-TERMS: ...`. It names enough of the message that a new case still shows.

| pattern | rule | record |
|---|---|---|
