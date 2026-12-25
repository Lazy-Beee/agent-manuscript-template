# Text review and trusted points

The draft `{{DRAFT}}.md` changes under review control. A trusted point is a commit whose draft
the author has read and accepted. Each review reads only the change since the last trusted
point, and its end makes the next trusted point.

## Trusted points

- A trusted point is an annotated tag `text-trusted-YYYY-MM-DD` on the commit that holds the
  reviewed draft. A second review on the same day adds `-2`, `-3`.
- The first trusted point is made when the author has read the first complete draft. Before
  it, the draft is still being written, and the author reviews each uncommitted diff.
- A trusted point is made only on the author's word. It is never moved or deleted.
- A tag of another name, such as the version submitted to a journal, counts as a trusted
  point when it is listed in `EXTRA_POINTS` of `tools/text_review.py`.
- `python tools/text_review.py --list` lists the trusted points and the draft commits since
  the last one.

## Versions

A version is an annotated tag `vN.M` that the author asks for, set on a trusted point. The
first number increases when the draft is ready for a new submission, and the second when it
changes after that. A version tag is never moved or deleted.

The tag pins the whole repository at that commit, so the figure scripts and the number
register are fixed with the text. `git diff --stat <point> -- figures/ provenance/` shows the
changes to them since a trusted point.

## Between trusted points

- The draft changes only on the author's word for that change.
- Each change to the draft is one commit with a `text(...)` or `notation(...)` subject. It
  holds one change to the draft and the companion files that the change touches, such as the
  rows of `provenance/numbers.md` for the changed numbers. The draft commits since a point are
  then the review list.
- A change that the author has not yet read stays listed until the next trusted point. No
  session marks a change as reviewed.

## Review

1. `python tools/text_review.py` lists the draft commits since the last trusted point and
   opens VS Code with the trusted draft on the left and the working draft on the right. The
   left file is a read-only temporary copy. The right file is the draft itself, so an edit
   saved there changes the draft. `--words FILE` also writes a word-level diff.
2. The author reads the diff and edits on the right, or asks the session for edits.
3. The session runs the checks on the result: `git diff --check`, the preflight,
   `python tools/check_numbers.py` and `python tools/wordcount.py`.
4. The session commits the draft on the author's word.
5. On the author's word that the review is complete, the session tags that commit:
   `git tag -a text-trusted-YYYY-MM-DD -m "Draft reviewed by the author from <previous point> to here"`.
