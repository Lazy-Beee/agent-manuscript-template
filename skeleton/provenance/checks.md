# Checks behind the text

Results of checks that support statements of the draft, or answer questions a reviewer may ask,
but are not stated in the text. Each entry has a heading that names the check and the sections
it concerns, and gives its basis, its source (a script or a data file) and what the text may
state. A check whose script was not kept says so.

## Correlated factors

The text relates a result to several factors. A trend against one factor can come from another
factor that varies with it. This section records which factors vary together and what the text
may state. The wording for each outcome is in `writing_conventions.md`, "Causes of a trend".

**Method.** Four tests are used.

- *Correlation.* The rank correlation coefficient between two factors over the samples of one
  case.
- *Joint regression.* A linear fit of the result on the ranks of both factors. A factor whose
  coefficient falls to zero beside the other adds no trend of its own.
- *Comparison at a fixed factor.* The change of the result with one factor between samples that
  share the other factor.
- *Matching.* The samples of each case are weighted so that one factor has the distribution of
  the reference case. A trend over the cases that disappears comes from that factor. A subset of
  the samples is weighted in the same way and compared with a control, because the subset can
  differ from the rest in another factor.

**Result.** One row per pair of factors. "Separated" is yes, in part or no.

| Section | Factors | Correlation | Separated | Statement in the text |
|---|---|---|---|---|
