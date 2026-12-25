# Reading checklist

The scripts cannot do these checks. The session does them itself, in this order, and notes each
candidate with its line. The rules are in `writing_conventions.md`, `terminology.md` and
`provenance/rules.md`, and this list names the section instead of repeating it. Judgment checks
that apply to the render are in `.claude/skills/manuscript-to-docx/references/checklist.md`.

## 1. Section by section

Read the draft from the Introduction to the last appendix. For each paragraph:

1. **Logic** (`writing_conventions.md` 1 and 4). The first sentence states the point. The
   paragraph has one idea. The order is observation, cause, conclusion. The conclusion answers
   the question of the paragraph, and the last sentence still fits the first.
2. **Causes** (`writing_conventions.md` 4, Causes of a trend). For each cause, ask which other
   factor changes along the same axis. `provenance/checks.md`, Correlated factors, holds the
   checks done. The wording matches the evidence, and the basis is visible to the reader or
   named.
3. **Scope.** "All", "always" and "no" hold for the tested set. A bound holds for the worst case,
   not the typical one.
4. **Repetition** (`writing_conventions.md` 8). A definition, a setting or a reason is given once.
   The S8 pointers list repeated word runs.
5. **Terms, symbols and tense.** The S7 hits, then the terms that a pattern cannot judge: one
   name for one quantity, a symbol after its definition, present tense for the model and the
   experiment.

## 2. Abstract as a cold read

Read the Abstract alone, as a reader who has not seen the paper (`writing_conventions.md` 7).

- Every term is common or explained at first use. No symbol, no abbreviation that is used once.
- Each number says what it measures and for which case. Two numbers in one phrase say which is
  which.
- The text stays within the limit of `TODO.md`, Length limits. A proposal that adds words also
  names the words to remove.

## 3. Consistency between sections

Compare the Abstract, the last paragraph of the Introduction, any discussion or summary section,
the Limitations and the Conclusions with the body.

- Each statement has a paragraph in the body that supports it, with the same strength of
  wording.
- A limit that the body gives is not dropped.
- The Introduction promises what the paper does, and the section list at its end is right.
- The summary section, the Conclusions and the Abstract agree with each other after the latest
  edit.

## 4. Figures

Open every image that the draft shows. A file of the wrong size or date is a finding of S9, not
of this step.

- The caption names every panel, line, marker, band and error bar, and describes only.
- Each panel reference in the text points to the panel that shows the statement.
- Axes have a quantity and a unit. The symbol on an axis is the symbol of the text.
- Labels are readable, and markers that overlap are still told apart.
- The text says what the figure shows before it interprets the figure. A trend in the text holds
  over the whole plotted range, or the text gives the range.
- The register rows of kind `reading` (listed by S1) are read again on the figure.

## 5. Methods, equations and parameter tables

Use `implementation_map.md`. Compare every statement that changed since the date in that file,
and every row whose result is not "agrees". Record a new result in the report. The author decides
whether the map or the draft changes.

**Missing formulas.** Read the methods, the definitions of the metrics and the appendices for
quantities that the text names but does not define.

1. List every force, source term, material property and reported metric. For each one, ask
   whether a reader can calculate it from the text, the equations, the tables and the cited
   source.
2. A symbol or a table value has its reference state, such as the temperature at which a property
   value holds.
3. An equation contains every term that the text describes. A step given in words after the
   equation, such as a subtraction, belongs in the equation.
4. A force between two bodies has its reaction. The text says on which body the reaction acts and
   how it is distributed.
5. A standard relation and an implementation rule stay out (`writing_conventions.md` 2, "An
   article"). `TODO.md`, Standing decisions, lists the quantities that stay in words.
6. Before a formula is proposed, confirm it in the code and in the cited source, with its sign and
   with the length, temperature or average that it uses. One short relation goes in the sentence,
   and a longer one goes in the appendix.

## 6. Citations

- Compare each sentence that cites a source with the claim in its entry of
  `references/citation_audit.md`.
- Open the PDF in `references/` only when the sentence goes beyond the entry. Give the page and, if
  needed, one short quote.
- A sentence that the PDF supports but the entry does not hold is a gap in the audit, not in the
  draft.
