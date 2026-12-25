# Writing conventions — {{NAME}} manuscript

Shared writing-style standard for the manuscript prose and figures, followed jointly by the
authors and by any AI agent editing the draft. This file covers paragraph structure,
language, sentences, results prose, equations, figures, the Abstract, shortening and the
source format. Word-level wording and punctuation live in `terminology.md`. The rules below
come with the manuscript template; edit them to the authors' taste, and give each new rule
its provenance (review comment, author decision, date) in the Provenance section.

## 1. Paragraph structure

- **One idea per paragraph, developed in as many steps as it needs.** If a paragraph splits
  into two points, break it into two paragraphs. Conversely, a paragraph of one or two
  sentences that only continues the previous paragraph's point is a fragment and is merged
  back.
- **Open with a topic sentence, close with a summarizing one,** so the internal logic reads
  top to bottom.
- **An opening sentence earns its place by what it introduces.** It may carry no new number.
  A paragraph that covers several items opens with the sentence that holds them together. A
  vague opening is replaced, not deleted. Two kinds of paragraph need no opening sentence: a
  list of parallel settings, and a paragraph that directly continues the figure before it.
- **A closing sentence does more than repeat the numbers before it.** The cause or the
  implication closes the paragraph.
- **Keep the flow tight:** every sentence advances the paragraph's single point.
- **Lead with the point, not the setup.** Do not open on background when the paragraph's
  point is a result ("Simulations were performed with ...", "Prior work found ..."). Put the
  result first; the setup follows it.
- **Split at the seam.** Three signs a paragraph holds two ideas: a semicolon or colon
  joining two complete claims, two subordinate clauses of the same kind in a row
  (", while ..., while ..."), and a shift in level, e.g. from a single-event quantity to a
  case-level one, or from a result to its implication.
- **Give a new paragraph a subject.** Never open one with a bare "It" or "They" whose
  referent sits in the previous paragraph.

## 2. Language

- **Plain over "elegant."** Write for an engineering reader: direct, concrete wording.
- **Consistent wording; repetition is fine.** One fixed term per concept, reused; do not
  vary a term to avoid repeating it. The terms are fixed in `terminology.md`.
- **No em-dashes in prose** (recast with a comma, colon, parentheses or a new sentence).
- **Keep the tense consistent across parallel sections.** What the model and the experiment
  do is written in the present tense.
- **Spell out every abbreviation at first use**, including ones borrowed from a neighboring
  field.
- **Prose benchmark:** once a section has been revised and approved by the senior author or
  advisor, record it here as the benchmark for style and logical presentation, and match it
  when revising the rest.
- **Use a linear engineering sequence:** scope or operating conditions, what the method or
  figure shows, the numerical result, the physical reason, any limitation or implication.
  Omit a step when it is not needed; do not compress several into one sentence.
- **Name the subject and use a plain verb:** "the method calculates," "Figure 8 shows," "the
  radius increases." Avoid abstract transitions, decorative synonyms and pronouns with
  distant referents.
- **An article, not a technical report.** Leave out implementation details that do not help
  the article, such as solver rules and thresholds, code-level procedures, random seeds, step
  settings and run records. Describe a mechanism by its physical behavior, and keep a
  constant only when an equation needs it. When the model changes, the methods text adds only
  the new physics and corrects any statement that the change makes wrong. The implementation
  facts stay in the analysis notes, and deliberate differences from the code are listed in
  `known_inconsistencies.md`.

## 3. Sentences

- **One function per sentence, but join a claim to its immediate consequence.** A sentence
  states an observation, reports a number, explains a mechanism, gives a caveat, or draws an
  implication; when it does several, split it and order the pieces as **conclusion,
  evidence, explanation, significance**. A claim and the consequence that follows directly
  from it may share one sentence, joined by a coordinating conjunction, a relative clause or
  a participle, never by a colon or a semicolon (the colon is reserved for equation leads
  and lists). **Do not follow a sentence with one that opens by repeating its object**
  ("... the heater raises the wall temperature. This temperature rise expands ..."): that
  pair is one sentence. Two results, or a result and its mechanism, stay apart.
- **Keep sentences under about 30 words.** Exceptions: an enumeration, a claim joined to its
  consequence, and a term defined in apposition at its first use. A join well past 30 words
  means the halves were not one point.
- **Use the conventional journal verb:** increase, decrease, remain, indicate, show,
  determine, govern, be attributed to; not "stands out", "exposes", "happens to reach".
- **Cutting words must not cut content.** Numbers, operating conditions, uncertainty
  statements and resolution caveats survive a compression pass unchanged.
- **Keep parallel results parallel:** the same slot order and phrasing for each quantity, so
  the reader can compare them across sentences. The panels of a figure and its caption follow
  the same order.

## 4. Results prose

- **A results paragraph runs from observation to cause to conclusion.** It treats one figure
  panel or one question. The conclusion comes after all of its evidence. A comparison with
  prior work follows the trend that it supports. A pointer to another section does not stand
  between two causes of the same trend.
- **No run or analysis bookkeeping in the text.** Re-runs, repeat runs, random-seed
  realizations and reproduction checks are not mentioned; data appear as data of the case.
  Where a second realization was the evidence, state the reason instead (e.g. a small
  sample count). Provenance goes to `provenance/`.
- **Every quoted number has a source** and a row in `provenance/numbers.md`, which
  `tools/check_numbers.py` compares with the draft (`provenance/rules.md`).

### Causes of a trend

- **Check the other factors before naming a cause.** A trend against one factor can come
  from another factor that varies with it. The section "Correlated factors" of
  `provenance/checks.md` gives the tests and lists the pairs that were checked. A new pair is
  checked there before the text names a cause.
- **Match the wording to the evidence.**

  | Evidence | Wording |
  |---|---|
  | A control case, or the trend remains with the other factors held fixed | is attributed mainly to |
  | The cause gives only part of the trend | contributes to |
  | The direction agrees, without a separate test | is consistent with |
  | Two factors cannot be separated | state that they cannot be separated |

- **State a cause qualitatively.** The text names the cause without the share of the effect
  that it accounts for, and it does not end on a remainder without a known cause ("the
  remaining difference is not explained by any condition examined here"). Numbers that
  describe the effect itself stay.
- **Give the basis of a cause that the reader cannot see.** When no figure, number or
  reference in the paper shows the cause, a short phrase names its source ("The simulated
  temperature field shows that ..."). A cause needs no such phrase when a figure, a given
  number, a control case or a general physical argument supports it. In a paragraph that
  compares simulation and experiment, a value that only the simulation gives is called
  simulated.
- **A conclusion answers the question of its paragraph,** not the question of the check behind
  it. Write "also contributes" when the paragraph adds a second cause. Write "only part" when
  the paragraph has first presented that cause as the full one.
- **A cause agrees with the rest of the paper.** If one section states that the wear rate
  levels off above 200 N, an increase from 220 to 310 N cannot explain a higher wear rate in
  another section.
- **"All cases" means all cases.** The scope of a statement is the set that was tested. When
  a check covers part of the cases, the text gives their number and what they include.

## 5. Equations and appendix blocks

- **One shape per block:** a lead sentence ending with a colon, the equation, then the
  parameter definitions opening with "Here, ...". Do not continue past the equation with
  "where ...".
- **Punctuate equations as parts of sentences:** a comma on an equation followed by another
  in the same sentence, a period on the last.
- **Reference equations as `Eq. (3)`**, and `Eq. (A.3)` in the appendix.
- **Maintain `notation.md` with the equations:** update a symbol's meaning, unit and
  location whenever an equation is added, removed, renamed or renumbered.

## 6. Figures

- **Explain the figure before using it:** walk the reader through what it shows, then draw
  the conclusions.
- **One lead sentence per figure, then the results.** Name what the figure plots, panel by
  panel, before any number is quoted from it.
- **Cite a figure once, where it is introduced.** Panel-level pointers carry the panel label
  in parentheses (Figure 4(c), Figures 4(e2) and 4(f2)).
- **One citation pattern for the results figures.** The opening paragraph names the whole
  figure once. Each paragraph then starts with the trend, and the first sentence that gives
  the values of a panel carries its label in parentheses. A panel with its own abscissa keeps
  a lead sentence.
- **Walk-through before the image, implications after the caption.**
- **Each figure must be self-guiding**, through in-figure annotation or the text.
- **Captions describe only;** interpretation and results go in the body.
- **A simplified phrase may be deliberate.** Captions and method sentences leave out detail
  that the reader does not need. Check the history of a phrase with
  `git log -S"<phrase>" -- "{{DRAFT}}.md"` and ask the author before correcting it.
- **Axis and colorbar units** go in brackets only when the quantity has one ("T [K]"); a
  dimensionless quantity carries no "[-]".

## 7. Abstract

- **Readable before the paper.** The Abstract is read first and often alone. A reader who has
  not read the paper must understand every sentence.
- **Name the system.** State the material, the process or the object of study in the first
  sentences.
- **Say what a metric measures before giving its value.** Describe it in plain words at its
  first use ("how far and how long each pulse changes the temperature"), then name it. A term
  that the Abstract would use only once is replaced by what it measures.
- **No labels from inside the paper.** Noun stacks and back-references that point to a
  section, a table or a distant sentence fail a first reading ("the reference depth", "both
  series"). Name what is compared ("the simulated coating thickness agrees with the
  experiment").
- **Every "therefore", "also" and "its" rests on the sentence before it.** A conclusion that is
  argued only in the body stays in the Conclusions.
- **Claim no more than the body.** The closing implication follows from a result stated in the
  Abstract. What the body only suggests does not become a statement in the Abstract.
- **Follow the order of the body.**
- **Check by a cold read.** Before a change of the Abstract is committed, read the Abstract
  alone, sentence by sentence, and mark every word that needs the body. Then compare the
  word count of `python tools/wordcount.py` with the journal's limit.

## 8. Shortening

- **Cut three kinds of sentence.** The first carries no information and opens nothing ("The
  same procedure is applied to all samples"). The second repeats what the paper gives
  elsewhere. The third explains something in a roundabout way, and a direct sentence replaces
  it.
- **Give each definition, setting and reason once.** A later section uses a defined metric
  without defining it again.
- **Point to an appendix once per section.** A pointer in the section lead covers the
  subsections. A later pointer stays only when it names a specific equation or a different
  appendix.
- **A method section describes the method.** What the simulation or the experiment then shows
  belongs to the results.
- **Some short statements stay.** The main text names each basic choice of the method even
  when the appendix gives the detail. It states what the model leaves out. It keeps the reason
  for a choice that would look arbitrary.
- **Read both neighbors after a cut.** A sentence shortened to an isolated fact is merged into
  a neighbor or deleted. An "also", a "therefore" or a "this" that lost its antecedent is
  corrected. A symbol that lost its definition is defined where it is next used, and
  `notation.md` follows.
- **Then ask what is missing.** After a section is shortened, read it once for facts that a
  reader needs and does not find.

## 9. Source format

- Display equations: `$$ ... \tag{N} $$` (appendix: `\tag{A.N}`); never the Word
  `\#\left( N \right)` form.
- Figures: an image paragraph `![](figures/<content_name>.png)` followed by a caption
  paragraph `Figure N. ...`; add an unquoted `{width=60%}` only for a figure meant to sit
  narrower than the column.
- Tables: a caption paragraph `Table N. ...` above a pipe table; a grouped first column
  carries the group label in its first row and blank cells below.
- Citations: `\[N\]`, groups `\[6, 7, 8\]`; the reference list under `# References` is
  hand-numbered `\[N\] Authors, Title, Journal Volume (Year) Pages. https://doi.org/...`.
- One paragraph per line, so a diff shows paragraph-level changes.
- Placeholders in the draft: `*(to be written)*` or `[to be filled]`; the preflight fails on
  the second form until it is filled.

## 10. Applying these in a revision

**Work section by section:** revise one section, get it approved, commit it alone; run the
mechanical checks (word count, sentence length, terminology, citations, figures, tables)
once at the end of the pass.

### Final language-and-consistency pass

- **Do not change the title** in a language pass.
- **Make the smallest sufficient edit.** Preserve technical meaning, causal relationships,
  scope, numerical values, operating conditions and qualifiers.
- **Defer logic changes and major rewrites** to a separate review; record them.
- **Apply `terminology.md` and `notation.md` exactly.**
- **Check sentence readability and paragraph flow.**
- **Check figures and tables:** introduced before interpretation, parenthesized panel
  labels, consistent terminology, units and ranges.
- **Check manuscript-wide consistency:** the Abstract, Introduction roadmap, section
  previews and Conclusions agree with the body.
- **Check citations and numerical style:** each citation supports its claim; approximate
  wording only for estimates; en dashes for numerical ranges.
- **Verify before committing:** the diff holds only the approved section; `git diff
  --check` and the full preflight pass.

Lessons from section-by-section sweeps:

- **A pass over prose is also a pass for stale claims.** A restructure leaves promises
  behind it in the roadmap, the contribution paragraph, the Abstract and the Conclusions.
- **Rewriting a sentence is when terminology drift shows**, most where prose describes a
  measurement or borrows a word from a neighboring method. Check it against
  `terminology.md`.
- **After a changed opening or transition sentence, read the paragraph to its end.** The last
  sentence was written for the old opening. Check that both point in the same direction.
- **Prefer the smallest structural change that fixes the reading:** merge a one-sentence
  lead into the paragraph below, or move an existing sentence to the front.
- **Check a changed equation or method statement against the implementation.** Read
  `known_inconsistencies.md` first, because some differences are deliberate. Then search the
  whole draft for the same statement.
- **Do not fold another open review item into the pass.** Note it and leave it.

## 11. Manuscript-specific notes

*(Rules that apply to this manuscript only, each with its date and source. Example: the
model section is self-contained for a reader who does not have the companion paper in hand;
an imported concept is stated, then credited.)*

## Provenance

*(Where each rule came from: a reviewer comment ID, an advisor meeting, an author decision,
with dates. The template's rules came from earlier manuscripts' review rounds and the
authors' working decisions.)*

## Related standards

- `terminology.md` — preferred terms, spelling, hedging, punctuation, verbatim exceptions.
- `notation.md` — symbol meanings, units, locations, open issues, accepted reuse.
- `known_inconsistencies.md` — deliberate text-versus-implementation differences; read it
  before flagging a mismatch.
- `provenance/` — the source of each quoted number, and the checks behind the text.
- `text_review.md` — how changes to the draft are reviewed, and the trusted points.
