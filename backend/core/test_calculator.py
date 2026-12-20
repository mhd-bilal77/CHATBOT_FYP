from django.test import SimpleTestCase

from core.services.calculator import (
    CalcError, safe_eval, format_number, render_markers, fix_plain_arithmetic,
)


class SafeEvalTests(SimpleTestCase):
    def test_basic_arithmetic(self):
        self.assertEqual(safe_eval("20/5"), 4)
        self.assertEqual(safe_eval("2 + 3 * 4"), 14)

    def test_powers_both_notations(self):
        self.assertEqual(safe_eval("2^3"), 8)
        self.assertEqual(safe_eval("2**3"), 8)

    def test_school_symbols(self):
        self.assertEqual(safe_eval("20 ÷ 5"), 4)
        self.assertEqual(safe_eval("3 × 4"), 12)
        self.assertEqual(safe_eval("10 − 4"), 6)

    def test_thousands_separator(self):
        self.assertEqual(safe_eval("1,200 / 4"), 300)

    def test_percent(self):
        self.assertEqual(safe_eval("20% * 50"), 10)

    def test_square_root_forms(self):
        self.assertAlmostEqual(safe_eval("sqrt(16)"), 4)
        self.assertAlmostEqual(safe_eval("√16"), 4)
        self.assertAlmostEqual(safe_eval("√(9+16)"), 5)

    def test_trig_in_degrees(self):
        self.assertAlmostEqual(safe_eval("sin(30)"), 0.5)

    def test_logs(self):
        self.assertAlmostEqual(safe_eval("log(1000)"), 3)
        self.assertAlmostEqual(safe_eval("ln(e)"), 1)

    def test_pi(self):
        self.assertAlmostEqual(safe_eval("2*pi"), 6.283185307, places=6)

    def test_rejects_non_maths(self):
        # (units after numbers, as in "20 m/s / 5 s", are allowed since 2026-12-20: see
        # test_phi4_eval_findings.UnitsInsideMarkersTests)
        for bad in ["twenty / 5", "1/0", "2**99999", "__import__('os')", "x+1", "", "()",
                    "(1).__class__", "[1,2]"]:
            with self.subTest(bad=bad), self.assertRaises(CalcError):
                safe_eval(bad)


class FormatNumberTests(SimpleTestCase):
    def test_formats(self):
        self.assertEqual(format_number(4.0), "4")
        self.assertEqual(format_number(24.5), "24.5")
        self.assertEqual(format_number(1 / 3), "0.3333")
        self.assertEqual(format_number(-2.0), "-2")
        self.assertEqual(format_number(6.02e23), "6.02e+23")


class RenderMarkersTests(SimpleTestCase):
    def test_marker_with_result_becomes_school_notation(self):
        self.assertEqual(render_markers("a = <<20/5>> = 4 m/s^2"), "a = 20 ÷ 5 = 4 m/s^2")
        self.assertEqual(render_markers("<<9.8*2>> = 19.6"), "9.8 × 2 = 19.6")

    def test_repeated_result_dropped(self):
        self.assertEqual(render_markers("<<20/5>> = 4 = 4"), "20 ÷ 5 = 4")

    def test_models_wrong_repeat_dropped(self):
        self.assertEqual(render_markers("<<20/5>> = 4 = 10 m/s"), "20 ÷ 5 = 4 m/s")

    def test_invalid_marker_just_unwrapped(self):
        self.assertEqual(render_markers("<<20 m/s / 5 s>> fails"), "20 m/s / 5 s fails")

    def test_unclosed_marker_dropped(self):
        self.assertEqual(render_markers("total <<20/5"), "total 20/5")


class FixPlainArithmeticTests(SimpleTestCase):
    def test_wrong_division_corrected(self):
        self.assertEqual(fix_plain_arithmetic("so 20/5 = 10 m/s^2"), "so 20/5 = 4 m/s^2")

    def test_wrong_product_at_sentence_end_corrected(self):
        self.assertEqual(fix_plain_arithmetic("3 × 4 = 13."), "3 × 4 = 12.")

    def test_leaves_non_arithmetic_and_correct_text_alone(self):
        for keep in ["10/3 = 3.33", "In 2023-24 the ratio was 1:2", "F = m a",
                     "1. 2 + 2 = 4", "20 ÷ 5 = 4"]:
            with self.subTest(keep=keep):
                self.assertEqual(fix_plain_arithmetic(keep), keep)
