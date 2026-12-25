import importlib.util
import pathlib
import subprocess
import tempfile
import unittest


SCRIPT = pathlib.Path(__file__).parents[1] / "text_review.py"
SPEC = importlib.util.spec_from_file_location("text_review", SCRIPT)
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


class TrustedPointTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = pathlib.Path(self.tmp.name)
        self.saved = (MOD.REPO, MOD.DRAFT, MOD.EXTRA_POINTS)
        MOD.REPO, MOD.DRAFT = self.repo, "draft.md"
        self.git("init", "-q")

    def tearDown(self):
        MOD.REPO, MOD.DRAFT, MOD.EXTRA_POINTS = self.saved
        self.tmp.cleanup()

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org",
                        "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *args],
                       cwd=self.repo, check=True, capture_output=True)

    def commit(self, name, text, subject):
        (self.repo / name).write_text(text, encoding="utf-8")
        self.git("add", name)
        self.git("commit", "-q", "-m", subject)

    def test_no_point_in_an_empty_repository(self):
        self.assertEqual(MOD.trusted_points(), [])

    def test_points_and_the_draft_commits_since_the_last(self):
        self.commit("draft.md", "one\n", "text(feat): first")
        self.git("tag", "-a", "text-trusted-2026-01-05", "-m", "reviewed")
        self.git("tag", "-a", "v1.0", "-m", "version")
        self.commit("draft.md", "two\n", "text(fix): second")
        self.commit("other.md", "x\n", "docs: other file")
        self.assertEqual([p[0] for p in MOD.trusted_points()], ["text-trusted-2026-01-05"])
        log = MOD.draft_commits("text-trusted-2026-01-05")
        self.assertEqual(len(log), 1)
        self.assertTrue(log[0].endswith("text(fix): second"))

    def test_extra_point_counts(self):
        self.commit("draft.md", "one\n", "text(feat): first")
        self.git("tag", "-a", "submitted-journal-a", "-m", "submitted")
        self.assertEqual(MOD.trusted_points(), [])
        MOD.EXTRA_POINTS = ("submitted-journal-a",)
        self.assertEqual([p[0] for p in MOD.trusted_points()], ["submitted-journal-a"])


if __name__ == "__main__":
    unittest.main()
