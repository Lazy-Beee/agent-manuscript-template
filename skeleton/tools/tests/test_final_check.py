import contextlib
import importlib.util
import io
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest


SCRIPTS = pathlib.Path(__file__).parents[2] / ".claude" / "skills" / "final-check" / "scripts"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod         # the other scripts import common by its name
    spec.loader.exec_module(mod)
    return mod


C = load("common")
TEXT = load("check_text")
FIGURES = load("check_figures")
RECORDS = load("check_records")
FINAL = load("final_check")


def printed(function, *args):
    out = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
    with contextlib.redirect_stdout(out):
        function(*args)
    out.flush()
    return [tuple(line.split("\t", 2)) for line in out.buffer.getvalue().decode("utf-8").splitlines()]


class CommonTest(unittest.TestCase):
    def test_kinds_and_sections(self):
        text = ("# A title\n\n# Abstract\n\nOne.\n\n# 1. Introduction\n\n*(to be written)*\n\n## 1.1 Part\n\nTwo.\n\n"
                "$$\nx\n$$\n\nFigure 1. Caption.\n\n# Funding\n\nThree.\n\n# References\n\n\\[1\\] A.\n")
        lines = C.draft_lines(text)
        self.assertEqual([(x.section, x.kind) for x in lines if x.kind != "heading"],
                         [("Abstract", "prose"), ("1", "note"), ("1.1", "prose"), ("1.1", "math"), ("1.1", "math"),
                          ("1.1", "math"), ("1.1", "caption"), ("Funding", "back")])

    def test_sentences_keep_abbreviations_and_decimals(self):
        self.assertEqual(C.sentences("Smith et al. show 3.5 mm. Eq. (2) holds. It ends."),
                         ["Smith et al. show 3.5 mm.", "Eq. (2) holds.", "It ends."])

    def test_tables(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "t.md"
            path.write_text("# Empty\n\n| a | b |\n|---|---|\n\n# Full\n\n<!--\n| a | no |\n-->\n"
                            "- `| x | an example |`\n\n| a | b |\n|---|---|\n| `p\\|q` | 2 |\n", encoding="utf-8")
            self.assertEqual(C.tables(path), {"Empty": [], "Full": [{"a": "p|q", "b": "2"}]})


class PhrasesTest(unittest.TestCase):
    """The default patterns find the form that a rule excludes and leave the house form alone."""

    HIT = {
        "a rounded result": ["about 5%", "~ 3 mm"],
        "Figure 4(a)": ["Figure 4a shows", "Figure 4 (a) shows"],
        "Eq. (3)": ["Equation (3)", "Eq. 3", "Eqs. 3 and 4"],
        "en dash in a range": ["from 5-10 mm", "0.2-0.4 m/s"],
        "causes are given without shares": ["This explains 40% of the increase", "half of the increase"],
        "the text does not end on a cause": ["The cause of this remains unclear.", "an unexplained offset"],
        "run records stay out": ["a repeat run gives", "with other random seeds"],
        "present tense": ["The samples were measured"],
    }
    CLEAN = ("Figure 4(a) shows 5 mm at 0.2\u20130.4 m/s. Eqs. (3) and (4) hold, and Eq. (A.2) gives approximately 5%. "
             "Figure 4 shows a decrease of 5% about the axis. The value is 10-fold larger in the X-ray image.")

    def setUp(self):
        t = C.tables(C.PHRASES)
        self.rows = t["Content that stays out"] + t["Terms and forms"]

    def test_patterns(self):
        for rule, texts in self.HIT.items():
            rows = [r for r in self.rows if r["rule"].startswith(rule)]
            self.assertEqual(len(rows), 1, rule)
            for text in texts:
                self.assertRegex(text, rows[0]["pattern"])
        for r in self.rows:
            self.assertIn(r["level"], ("must", "look", "hint"))
            self.assertIsNone(re.search(r["pattern"], self.CLEAN), r["rule"])


class RecordsTest(unittest.TestCase):
    def test_sections_of_a_cell(self):
        self.assertEqual(RECORDS.recorded_sections("Sections 1, 2.4.1; Appendix A.2, Table 3 (with [5])"),
                         {"1", "2.4.1", "A.2"})
        self.assertEqual(RECORDS.recorded_sections("\u00a71, \u00a72.3"), {"1", "2.3"})

    def test_reference_list(self):
        self.assertEqual(RECORDS.listed_references("[1] text\n\n# References\n\n\\[1\\] A.\n\n[2] B.\n"),
                         {1: "A.", 2: "B."})


class RenumberMessagesTest(unittest.TestCase):
    def test_levels(self):
        parse = FINAL.from_renumber("appendices")
        self.assertEqual(parse(1, "  ERROR: no '# Appendix ...' heading found")[0][0], "OK")
        self.assertEqual(parse(1, "  ERROR: no '## A.n ...' appendix sections found")[0][0], "OK")
        self.assertEqual(parse(1, "  ERROR: other")[0][0], "MUST")
        parse = FINAL.from_renumber("sections")
        clean = "  already in document order (no change).\n"
        self.assertEqual([r[0] for r in parse(0, clean)], ["OK"])
        self.assertEqual([r[0] for r in parse(0, clean + "  WARNING: L3: not rewritten")], ["LOOK", "OK"])
        self.assertEqual([r[0] for r in parse(0, "  renumbering 1 section(s):")], ["MUST"])


class RepositoryTest(unittest.TestCase):
    """Figure check on a small repository: two figures share a script, and only one of them is out of date."""

    SCRIPT = "from style import SIZE\nDATA = 'one.csv'\n\ndef first():\n    return DATA, SIZE\n\ndef second():\n    return {}\n"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = pathlib.Path(self.tmp.name).resolve()
        self.saved = [(m, k, getattr(m, k)) for m, k in ((C, "REPO"), (C, "DRAFT"), (FIGURES, "FIGURES"),
                                                         (FIGURES, "SCRIPTS"))]
        C.REPO, C.DRAFT = self.repo, self.repo / "draft.md"
        FIGURES.FIGURES, FIGURES.SCRIPTS = self.repo / "figures", self.repo / "figures" / "scripts"
        self.argv, sys.argv = sys.argv, ["check_figures.py"]
        self.write("draft.md", "![a](figures/a.png)\n\nFigure 1. A.\n\n![b](figures/b.png)\n\nFigure 2. B.\n")
        self.write("figures/README.md", "| File | Draft figure | Script | Data |\n|---|---|---|---|\n"
                                        "| `a.png` | Figure 1 | `scripts/fig.py first` | `scripts/figdata/one.csv` |\n"
                                        "| `b.png` | Figure 2 | `fig.py second` | none |\n")
        self.write("figures/scripts/style.py", "SIZE = 1\n")
        self.write("figures/scripts/fig.py", self.SCRIPT.format("2"))
        self.write("figures/scripts/figdata/one.csv", "1\n", 1000)
        self.git("init", "-q")
        self.commit(2000)
        self.write("figures/a.png", "", 3000)
        self.write("figures/b.png", "", 3000)

    def tearDown(self):
        for m, k, v in self.saved:
            setattr(m, k, v)
        sys.argv = self.argv
        self.tmp.cleanup()

    def write(self, name, text, t=None):
        p = self.repo / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        if t:
            os.utime(p, (t, t))

    def git(self, *args, t=0):
        date = f"@{t} +0000"
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false", *args],
                       cwd=self.repo, check=True, capture_output=True,
                       env={**os.environ, "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date})

    def commit(self, t):
        self.git("add", "draft.md", "figures/README.md", "figures/scripts/style.py", "figures/scripts/fig.py")
        self.git("commit", "-q", "-m", "state", t=t)

    def looks(self):
        for f in (FIGURES.histories, FIGURES.source, FIGURES.locate, FIGURES.module):
            f.cache_clear()
        return [(place, message) for level, place, message in printed(FIGURES.main) if level != "OK"]

    def test_all_agree(self):
        self.assertEqual(self.looks(), [])

    def test_changed_function_flags_its_figure_only(self):
        self.write("figures/scripts/fig.py", self.SCRIPT.format("3"))
        found = self.looks()
        self.assertEqual([p for p, _ in found], ["figures/b.png"])
        self.assertIn("second", found[0][1])

    def test_first_commit_after_the_image_can_hold_its_script(self):
        self.write("figures/scripts/fig.py", self.SCRIPT.format("3"))
        self.commit(4000)
        self.assertEqual(self.looks(), [])
        self.write("figures/scripts/fig.py", self.SCRIPT.format("4"))
        self.commit(5000)
        self.assertEqual([p for p, _ in self.looks()], ["figures/b.png"])

    def test_uncommitted_script_older_than_the_image(self):
        self.write("figures/scripts/fig.py", self.SCRIPT.format("3"), 2500)
        self.assertEqual(self.looks(), [])

    def test_changed_module_and_data_flag_the_other(self):
        self.write("figures/scripts/style.py", "SIZE = 5\n")
        self.write("figures/scripts/figdata/one.csv", "2\n", 5000)
        found = self.looks()
        self.assertEqual({p for p, _ in found}, {"figures/a.png"})
        self.assertEqual(len(found), 2)

    def test_comment_is_no_change(self):
        self.write("figures/scripts/fig.py", "# a comment\n" + self.SCRIPT.format("2"))
        self.assertEqual(self.looks(), [])

    def test_figure_without_a_row(self):
        self.write("figures/README.md", "| File | Draft figure | Script | Data |\n|---|---|---|---|\n"
                                        "| a.png | Figure 2 | - (drawn by hand) | - |\n")
        self.assertEqual([p for p, _ in self.looks()], ["figures/b.png"])
        numbers = [m for level, _, m in printed(RECORDS.figure_numbers, C.read(C.DRAFT)) if level == "LOOK"]
        self.assertEqual(len(numbers), 1)
        self.assertIn("Figure 2 in the table, Figure 1 in the draft", numbers[0])


if __name__ == "__main__":
    unittest.main()
