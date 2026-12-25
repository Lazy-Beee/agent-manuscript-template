import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

try:
    import matplotlib  # noqa: F401
    from PIL import Image
except ImportError:
    Image = None


SCRIPTS = pathlib.Path(__file__).parents[2] / "figures" / "scripts"

FIGURE = """import figstyle as fs
import matplotlib.pyplot as plt


def part(width):
    fig, axs = plt.subplots(2, 1, figsize=(width, 2.0), layout="constrained")
    tags = [fs.panel_label(ax, tag, in_layout=tag == "a") for ax, tag in zip(axs, "ab")]
    assert [t.get_text() for t in tags] == ["a)", "b)"]
    return fig


fs.apply_style()
fs.DPI = 50
value = open(fs.data_path("value.txt")).read().strip()
fs.stack_images([fs.to_image(part(4.0)), fs.to_image(part(9.0))], "stacked_" + value, align=["left", "center"])
fs.save(part(3.0), "single")
"""


class FigureScriptsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.figures = pathlib.Path(self.tmp.name) / "figures"
        self.scripts = self.figures / "scripts"
        self.scripts.mkdir(parents=True)
        for name in ("figstyle.py", "make_all.py"):
            shutil.copy(SCRIPTS / name, self.scripts / name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        path = self.scripts / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_script(self, *args):
        env = {k: v for k, v in os.environ.items() if k != "FIG_TRIAL"}
        env.update(MPLBACKEND="Agg", PYTHONDONTWRITEBYTECODE="1")
        p = subprocess.run([sys.executable, *args], cwd=self.scripts, env=env, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT)
        return p.returncode, p.stdout.decode("utf-8", "replace")

    def test_make_all_selects_and_goes_on_after_a_failure(self):
        self.write("fig_one.py", "raise SystemExit(3)\n")
        self.write("fig_two.py", "import os\nprint('two', os.environ.get('FIG_TRIAL'))\n")
        self.write("group/fig_three.py", "print('three')\n")
        self.write("figdata/fig_data.py", "print('no figure')\n")
        code, out = self.run_script("make_all.py")
        self.assertEqual(code, 1)
        self.assertIn("2 of 3 scripts ran, failed: fig_one.py", out)
        self.assertNotIn("no figure", out)
        code, out = self.run_script("make_all.py", "two", "--trial")
        self.assertEqual(code, 0)
        self.assertIn("two 1", out)
        self.assertNotIn("three", out)
        self.assertEqual(self.run_script("make_all.py", "absent")[0], 1)
        code, out = self.run_script("make_all.py", "--list")
        self.assertEqual((code, out.split()), (0, ["fig_one.py", "fig_two.py", "group/fig_three.py"]))

    @unittest.skipIf(Image is None, "matplotlib and Pillow are not installed")
    def test_trial_mode_and_stacked_parts(self):
        self.write("fig_x.py", FIGURE)
        self.write("figdata/value.txt", "live")
        self.write("figdata_trial/value.txt", "trial")
        code, out = self.run_script("fig_x.py", "--trial")
        self.assertEqual(code, 0, out)
        self.assertEqual(sorted(p.name for p in (self.figures / "trial").iterdir()), ["single.png", "stacked_trial.png"])
        self.assertEqual(list(self.figures.glob("*.png")), [])
        code, out = self.run_script("fig_x.py")
        self.assertEqual(code, 0, out)
        self.assertEqual(sorted(p.name for p in self.figures.glob("*.png")), ["single.png", "stacked_live.png"])
        with Image.open(self.figures / "stacked_live.png") as im:
            self.assertEqual(im.width, 325)         # 6.5 in at 50 dpi, the wider part shrunk to it
            self.assertGreater(im.height, 100)


if __name__ == "__main__":
    unittest.main()
