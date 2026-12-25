import importlib.util
import pathlib
import unittest

SCRIPT = (pathlib.Path(__file__).parents[2] / ".claude" / "skills" / "manuscript-to-docx"
          / "scripts" / "preflight_check.py")
SPEC = importlib.util.spec_from_file_location("preflight_check", SCRIPT)
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


def splits(text):
    issues, _summary = MOD.check_math_numbers([(1, text)])
    return len(issues)


class MathNumberTest(unittest.TestCase):
    def test_list_and_range_are_flagged(self):
        self.assertEqual(splits("The cases use $x = 0.1$, 0.3, and 0.5 in turn."), 1)
        self.assertEqual(splits("The fraction increases from $x = 0$ to 0.5 along the line."), 1)

    def test_each_value_in_its_own_span_passes(self):
        self.assertEqual(splits("The cases use $x = 0.1$, $0.3$, and $0.5$ in turn."), 0)

    def test_value_with_a_unit_is_another_quantity(self):
        for unit in ("mm", "kPa", "%", "μm", "g", "MPa", "kHz", "m/s", "min"):
            self.assertEqual(splits(f"At $x = 0.1$ and 20 {unit} the film is stable."), 0, unit)
        self.assertEqual(splits("At $x = 0.1$ and 20% the film is stable."), 0)


if __name__ == "__main__":
    unittest.main()
