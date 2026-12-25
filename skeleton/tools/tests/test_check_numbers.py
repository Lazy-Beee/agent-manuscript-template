import importlib.util
import pathlib
import unittest

SCRIPT = pathlib.Path(__file__).parents[1] / "check_numbers.py"
SPEC = importlib.util.spec_from_file_location("check_numbers", SCRIPT)
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


def texts(body):
    return [o[2] for o in MOD.occurrences(body)]


class OccurrenceTest(unittest.TestCase):
    def test_unit_and_percent(self):
        self.assertEqual(texts("The radius is 90 μm and the share 3.9%."), ["90 μm", "3.9%"])

    def test_range_head_takes_the_unit_of_the_end(self):
        occ = MOD.occurrences("increases from 88 to 104 μm, and at 250–350 W")
        self.assertEqual([o[2] for o in occ], ["88", "104 μm", "250", "350 W"])
        self.assertEqual(occ[2][3], "250 W")

    def test_inline_math_before_unit(self):
        self.assertEqual(texts("with $p = 5000$ Pa and $T_{w} = 350$ K"), ["5000$ Pa", "350$ K"])

    def test_exponent_and_names_are_not_numbers(self):
        self.assertEqual(texts("$10^{-5}$ m²/s for sample AB-12 in Eq. (5)"), [])

    def test_thousands_separator_and_list(self):
        self.assertEqual(texts("350,000 cells at 150, 250, and 350 W"), ["350 W"])

    def test_longest_unit_wins(self):
        self.assertEqual(texts("at 2.0 m/s and 900 mm/min"), ["2.0 m/s", "900 mm/min"])


class NumberTest(unittest.TestCase):
    def test_value_and_decimals(self):
        self.assertEqual(MOD.number_of("0.29 ms"), (0.29, 2))
        self.assertEqual(MOD.number_of("−3.7 %"), (-3.7, 1))
        self.assertEqual(MOD.number_of("350,000"), (350000.0, 0))

    def test_normalize_folds_micro_and_math(self):
        self.assertEqual(MOD.normalize("90 μm"), MOD.normalize("90 µm"))
        self.assertEqual(MOD.normalize("350$ K"), "350 K")


QUERIES = pathlib.Path(__file__).parents[2] / "provenance" / "queries.py"
QSPEC = importlib.util.spec_from_file_location("provenance_queries", QUERIES)
Q = importlib.util.module_from_spec(QSPEC)
QSPEC.loader.exec_module(Q)


@unittest.skipUnless(importlib.util.find_spec("pandas"), "pandas is not installed")
class KeyedTest(unittest.TestCase):
    def test_value_and_run_of_a_key(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "values.csv"
            path.write_text("key,value,unit,run,script,note\n"
                            "width_um.case_a,500.25,um,run-a,a.py,x\n"
                            "depth_um.case_a,120.5,um,run-a,a.py,x\n", encoding="utf-8")
            self.assertEqual(Q.keyed(path, "depth_um.case_a"), (120.5, "run-a"))
            with self.assertRaises(KeyError):
                Q.keyed(path, "height_um.case_a")


if __name__ == "__main__":
    unittest.main()
