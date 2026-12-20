"""Regression tests for the problems the final review found (see the reviewer's cases)."""
import time

from django.test import SimpleTestCase

from core.eval.grading import grade
from core.services.calculator import CalcError, finish_answer, render_markers, safe_eval
from core.services.llm_service import run_with_calculator


def scripted(pieces):
    it = iter(pieces)
    injected = []
    return (lambda: next(it, None)), injected.append, injected


class CalculatorResultsAreNeverChangedTests(SimpleTestCase):
    """The safety net used to 'correct' the calculator's own exact results into wrong ones."""

    def test_calculator_results_survive_finishing(self):
        for raw, shown_result in [
            ("KE = <<(1/2)*2*9>> = 9 J", "= 9 J"),
            ("<<2^2*5>> = 20", "= 20"),
            ("<<9.8*2^2/2>> = 19.6", "= 19.6"),
            ("<<1,200/4>> = 300", "= 300"),
            ("<<√16+2>> = 6", "= 6"),
            ("<<1,250*3.4>> = 4250", "= 4250"),
        ]:
            with self.subTest(raw=raw):
                self.assertTrue(finish_answer(raw).endswith(shown_result), finish_answer(raw))


class SafetyNetLeavesLongerExpressionsAloneTests(SimpleTestCase):
    """A sum that is only the tail of a longer expression must not be 'corrected'."""

    def test_correct_text_is_unchanged(self):
        for text in [
            "A = π × 7 × 7 = 153.94",
            "KE = ½ × 2 × 9 = 9 J",
            "v^2 = 0^2 + 2 × 5 × 10 = 100",
            "3 × 10^8 × 2 = 6 × 10^8",
            "x/2 + 3 = 8",
            "F = m × 2 + 3 = 23",
            "The class runs 10:30 - 2 = 8:30",
            "Read pages 10-20 = 11 pages",
            "(1 ÷ 2) × 2 × 9 = 9",
            "F = 1,250 × 3.4 = 4,250 N",
            "2,480 × 0.175 = 434",
        ]:
            with self.subTest(text=text):
                self.assertEqual(finish_answer(text), text)

    def test_whole_wrong_sums_are_still_corrected(self):
        self.assertEqual(finish_answer("a = 20/5 = 10 m/s^2"), "a = 20/5 = 4 m/s^2")
        self.assertEqual(finish_answer("Step 2: 20 ÷ 5 = 10"), "Step 2: 20 ÷ 5 = 4")
        self.assertEqual(finish_answer("20/5 = 10"), "20/5 = 4")
        self.assertEqual(finish_answer("Working:\n12 × 2.5 = 25"), "Working:\n12 × 2.5 = 30")
        self.assertEqual(finish_answer("F = 1,250 × 3.4 = 4,000 N"), "F = 1,250 × 3.4 = 4250 N")


class SafeEvalCannotCrashOrHangTests(SimpleTestCase):
    def test_huge_results_are_refused_not_crashed(self):
        for expr in ["(10**100)**4", "10**100*10**100*10**100*10**100", "2**100*2**100*2**100*2**100*2**100*2**100*2**100*2**100*2**100*2**100*2**100"]:
            with self.subTest(expr=expr), self.assertRaises(CalcError):
                safe_eval(expr)

    def test_nested_powers_and_round_finish_quickly(self):
        for expr in ["(((9**100)**100)**100)**100", "round(5, -10000000)", "round(2.5, 1000)"]:
            start = time.time()
            with self.subTest(expr=expr), self.assertRaises(CalcError):
                safe_eval(expr)
            self.assertLess(time.time() - start, 1.0, expr)

    def test_round_still_works(self):
        self.assertEqual(safe_eval("round(2.456, 2)"), 2.46)
        self.assertEqual(safe_eval("round(7.6)"), 8)

    def test_whole_number_results_unchanged(self):
        self.assertEqual(safe_eval("2^10"), 1024)


class ModelAndStudentSeeTheSameResultTests(SimpleTestCase):
    """When a piece holds '>>' plus more text, the result goes after the piece for the model;
    the raw text must match that, and the student still sees a tidy line."""

    def test_punctuation_in_the_closing_piece(self):
        nxt, inject, injected = scripted(["a = <<20/5", ">>.", " So"])
        raw = run_with_calculator(nxt, inject)
        self.assertEqual(injected, [" = 4"])
        self.assertEqual(raw, "a = <<20/5>>. = 4 So")
        self.assertEqual(finish_answer(raw), "a = 20 ÷ 5 = 4. So")

    def test_newline_in_the_closing_piece(self):
        nxt, inject, injected = scripted(["<<20/5", ">>\n", "Next"])
        raw = run_with_calculator(nxt, inject)
        self.assertEqual(raw, "<<20/5>>\n = 4Next")
        self.assertEqual(finish_answer(raw), "20 ÷ 5 = 4\nNext")


class ProgrammingTextKeepsItsAngleBracketsTests(SimpleTestCase):
    def test_cpp_stream_operators_survive(self):
        code = 'cout << "Sum = " << a + b << endl;\ncin >> x;'
        self.assertEqual(render_markers(code), code)
        self.assertEqual(finish_answer(code), code)

    def test_calculator_leftovers_are_still_cleaned(self):
        self.assertEqual(render_markers("<<20 m/s / 5 s>> is the speed"), "20 m/s / 5 s is the speed")
        self.assertEqual(render_markers("cut off at <<2+2"), "cut off at 2+2")


class GraderBracketedWorkingTests(SimpleTestCase):
    def test_working_in_brackets_after_the_result_is_ignored(self):
        item = {"question": "How many moles are there in 36 g of water (H2O)? Use H = 1 and O = 16.",
                "expect_number": 2}
        self.assertTrue(grade("Final answer: 2 moles of H2O (36 g ÷ 18 g/mol)", item))

    def test_answer_on_the_line_after_final_answer(self):
        item = {"question": "...", "expect_number": 4}
        self.assertTrue(grade("Final answer:\nThe acceleration is 4 m/s^2.", item))
        self.assertTrue(grade("**Final answer:**\n4 m/s^2", item))

    def test_final_answer_mentioned_in_prose_is_not_the_answer_line(self):
        item = {"question": "...", "expect_number": 4}
        answer = "Let us check the final answer: is 10 m/s^2 sensible? No.\nFinal answer: 4 m/s^2"
        self.assertTrue(grade(answer, item))
