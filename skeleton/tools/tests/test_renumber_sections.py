import contextlib
import importlib.util
import io
import pathlib
import tempfile
import unittest


SCRIPT = pathlib.Path(__file__).parents[1] / "renumber_sections.py"
SPEC = importlib.util.spec_from_file_location("renumber_sections", SCRIPT)
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


# Section 3.3 was moved in front of 3.1, and 3.99 is new between 3.1 and 3.2, so the map must be
# {3.3: 3.1, 3.1: 3.2, 3.99: 3.3, 3.2: 3.4}.
SAMPLE = """# 1. Introduction

Sections 2 and 3 follow. Section 3.3 closes, as Section 3 of \\[5\\] does.

# 2. Methods

# 3. Results

## 3.3 Moved

See Sections 3.1, 3.2 and 3.3, and Section A.1.

## 3.1 First

Section 3.2. In Section 3.1, 5 mm plates are used.

## 3.99 New

## 3.2 Second

Sections 3.1 to 3.2 agree.
"""


class RenumberSectionsTest(unittest.TestCase):
    def test_move_and_insertion(self):
        new, changed, changes, errors, warnings = MOD.renumber(SAMPLE.replace("Sections 3.1 to 3.2 agree.", ""))
        self.assertEqual(changed, {"3.3": "3.1", "3.1": "3.2", "3.99": "3.3", "3.2": "3.4"})
        self.assertEqual(errors, [])
        self.assertIn("Sections 2 and 3 follow. Section 3.1 closes, as Section 3 of \\[5\\] does.", new)
        self.assertIn("See Sections 3.2, 3.4 and 3.1, and Section A.1.", new)
        self.assertIn("Section 3.4. In Section 3.2, 5 mm plates are used.", new)
        self.assertEqual(len(warnings), 1)              # the list 3.2, 3.4 and 3.1 is out of order
        self.assertEqual(MOD.renumber(new)[1], {})      # idempotent

    def test_range_that_gains_a_section_is_refused(self):
        errors = MOD.renumber(SAMPLE)[3]
        self.assertEqual(len(errors), 1)
        self.assertIn("range", errors[0])

    def test_range_that_moves_as_a_block(self):
        text = "# 2. B\n\n## 2.1 x\n\n## 2.2 y\n\n# 1. A\n\nSections 2.1\u20132.2 and Sections 2.1 to 2.2.\n"
        new, changed, _, errors, _ = MOD.renumber(text)
        self.assertEqual(errors, [])
        self.assertEqual(changed, {"2": "1", "2.1": "1.1", "2.2": "1.2", "1": "2"})
        self.assertIn("Sections 1.1\u20131.2 and Sections 1.1 to 1.2.", new)

    def test_errors(self):
        self.assertIn("Section 4 has no heading", MOD.renumber("# 1. A\n\nSection 4.\n")[3][0])
        with self.assertRaisesRegex(ValueError, "two headings"):
            MOD.renumber("# 1. A\n\n# 1. B\n")
        with self.assertRaisesRegex(ValueError, "skips a level"):
            MOD.renumber("# 1. A\n\n### 1.1.1 B\n")

    def test_number_after_the_list_is_no_section(self):
        new, _, _, errors, _ = MOD.renumber("# 2. A\n\n# 1. B\n\nIn Sections 1 and 2, 250 W is used.\n")
        self.assertEqual(errors, [])
        self.assertIn("In Sections 2 and 1, 250 W is used.", new)

    def test_forms_that_are_not_rewritten_are_reported(self):
        text = "# 1. A\n\n## 1.1 x\n\n## 1.2 y\n\nSection 1.1 and 1.2, Sec. 1.2, \u00a71.1.\n"
        self.assertEqual(len(MOD.renumber(text)[4]), 3)

    def test_code_block_is_no_heading(self):
        self.assertEqual(MOD.renumber("```\n# 7. comment\n```\n\n# 1. A\n")[1], {})

    def test_companions_and_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = pathlib.Path(tmp)
            (repo / "provenance").mkdir()
            draft = repo / "draft.md"
            draft.write_bytes(b"# 2. A\n\n# 1. B\n\nSection 2.\n")
            (repo / "TODO.md").write_text("Sections 1 and 3\nSection 4\n\u00a72\n", encoding="utf-8")
            (repo / "provenance" / "numbers.md").write_text("## 1\n\n## Labels\n", encoding="utf-8")
            hits = MOD.companion_hits(str(repo), {"1": "2", "2": "1"}, str(draft))
            self.assertEqual(hits, ["TODO.md:1: Sections 1 and 3", "TODO.md:3: \u00a72", "provenance/numbers.md:1: ## 1"])
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(MOD.main([str(draft)]), 0)
                self.assertEqual(draft.read_bytes(), b"# 2. A\n\n# 1. B\n\nSection 2.\n")
                self.assertEqual(MOD.main([str(draft), "--write"]), 0)
            self.assertEqual(draft.read_bytes(), b"# 1. A\n\n# 2. B\n\nSection 1.\n")


if __name__ == "__main__":
    unittest.main()
