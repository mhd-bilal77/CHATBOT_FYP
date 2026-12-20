"""Problems seen in Phi-4-mini's real eval answers (2026-12-20), each pinned by a test."""
from django.test import SimpleTestCase

from core.eval.grading import grade
from core.services.calculator import CalcError, finish_answer, render_markers, safe_eval
from core.services.llm_service import CALCULATOR_INSTRUCTIONS, _with_calculator


class GraderToleranceTests(SimpleTestCase):
    """1% let wrong arithmetic pass: 106616 for 107016, 73.225 for 72.9."""

    def test_near_misses_fail(self):
        self.assertFalse(grade("Final answer: 106616 J", {"question": "...", "expect_number": 107016}))
        self.assertFalse(grade("Final answer: 73.225 J", {"question": "...", "expect_number": 72.9}))

    def test_ordinary_rounding_still_passes(self):
        self.assertTrue(grade("Final answer: 73 J", {"question": "...", "expect_number": 72.9}))
        self.assertTrue(grade("Final answer: 153.94 cm^2", {"question": "...", "expect_number": 153.94}))


class ModelExtendsTheCalculatorResultTests(SimpleTestCase):
    """The calculator gave ' = 107016' and the model typed '.8' straight after it."""

    def test_digits_glued_to_the_result_are_dropped_and_repeats_corrected(self):
        raw = ("q = 0.4 × 4200 × 63.7\n\nFinal answer: <<0.4 × 4200 × 63.7>> = 107016.8 J\n\n"
               "Final answer: The heat absorbed is 107016.8 joules.")
        self.assertEqual(finish_answer(raw),
                         "q = 0.4 × 4200 × 63.7\n\nFinal answer: 0.4 × 4200 × 63.7 = 107016 J\n\n"
                         "Final answer: The heat absorbed is 107016 joules.")

    def test_a_real_next_number_is_not_glued(self):
        self.assertEqual(finish_answer("<<20/5>> = 4, 5 and 6"), "20 ÷ 5 = 4, 5 and 6")


class SumAndResultOnSeparateLinesTests(SimpleTestCase):
    """'KE = 0.225 * 324' then 'KE = 73.38' on the next line was not checked."""

    def test_next_line_result_is_corrected_and_its_repeats_too(self):
        text = ("KE = 0.225 * 324\nKE = 73.38 Joules\n\n"
                "Final answer: The kinetic energy of the ball is 73.38 Joules.")
        self.assertEqual(finish_answer(text),
                         "KE = 0.225 * 324\nKE = 72.9 Joules\n\n"
                         "Final answer: The kinetic energy of the ball is 72.9 Joules.")

    def test_blank_line_between_is_allowed(self):
        self.assertEqual(finish_answer("q = 0.4 × 4200 × 63.7\n\nq = 106616 J"),
                         "q = 0.4 × 4200 × 63.7\n\nq = 107016 J")

    def test_powers_and_brackets_in_the_sum_line(self):
        # eval v3, circle-area: the model skipped the calculator for 3.1416 × 7^2
        text = ("Area = 3.1416 × 7^2\nArea = 155.0444 cm^2\n\n"
                "Final answer: The area of the circle is 155.0444 cm^2.")
        self.assertEqual(finish_answer(text),
                         "Area = 3.1416 × 7^2\nArea = 153.9384 cm^2\n\n"
                         "Final answer: The area of the circle is 153.9384 cm^2.")
        self.assertEqual(finish_answer("KE = 1/2 * 0.45 * (18)^2\nKE = 73.8 J"),
                         "KE = 1/2 * 0.45 * (18)^2\nKE = 72.9 J")

    def test_correct_and_unrelated_lines_are_left_alone(self):
        for text in ["x = 2 + 3\nx = 5", "KE = 0.225 * 324\nv = 73.38 m/s",
                     "KE = 1/2 * 0.45 * (18)^2\nKE = 72.9 J"]:
            with self.subTest(text=text):
                self.assertEqual(finish_answer(text), text)

    def test_units_in_the_sum_and_a_label_line_between(self):
        # eval 2026-12-20, circle-area: 3.1416 × (7 cm)^2 worked out in the head as 155.936, with a
        # label line between the sum and its result
        text = ("Area = 3.1416 × (7 cm)^2\n\nCalculate the area:\nArea = 155.936 cm^2\n\n"
                "Final answer: The area of the circle is 155.936 cm^2.")
        self.assertEqual(finish_answer(text),
                         "Area = 3.1416 × (7 cm)^2\n\nCalculate the area:\nArea = 153.9384 cm^2\n\n"
                         "Final answer: The area of the circle is 153.9384 cm^2.")

    def test_a_sentence_between_stops_the_check(self):
        # the later result may be about something else: only blank or short label lines are skipped
        text = "Area = 3.1416 × 7^2\nIf the radius doubles, the area grows four times\nArea = 615.75 cm^2"
        self.assertEqual(finish_answer(text), text)

    def test_short_wrong_numbers_are_not_replaced_elsewhere(self):
        # '10' is too common to replace everywhere; only the sum's own line is fixed
        self.assertEqual(finish_answer("a = 20/5\na = 10 m/s^2\nIt took 10 s."),
                         "a = 20/5\na = 4 m/s^2\nIt took 10 s.")


class UnitsInsideMarkersTests(SimpleTestCase):
    """With a worked example Phi-4 uses the markers, but in notes mode writes units inside them:
    <<1,250 kg * 18 m/s>>. Units after a number don't change the value, so they are ignored."""

    def test_units_after_numbers_are_ignored(self):
        self.assertEqual(safe_eval("1,250 kg * 18 m/s"), 22500)
        self.assertEqual(safe_eval("20 m/s / 5 s"), 4)
        self.assertAlmostEqual(safe_eval("9.8 m/s^2 * 2 kg"), 19.6)
        self.assertAlmostEqual(safe_eval("0.4 kg * 4200 J/(kg °C) * 63.7 °C"), 107016)

    def test_functions_constants_and_exponents_still_work(self):
        self.assertEqual(safe_eval("sqrt(16) + 2"), 6)
        self.assertAlmostEqual(safe_eval("2*pi"), 6.283185307, places=6)
        self.assertEqual(safe_eval("3e2 + 1"), 301)

    def test_words_alone_are_still_refused(self):
        for bad in ["twenty / 5", "x + 1", "speed * 2"]:
            with self.subTest(bad=bad), self.assertRaises(CalcError):
                safe_eval(bad)

    def test_units_keep_their_slash_when_shown(self):
        self.assertEqual(render_markers("p = <<1,250 kg * 18 m/s>> = 22500 kg m/s"),
                         "p = 1,250 kg × 18 m/s = 22500 kg m/s")
        self.assertEqual(render_markers("<<20 m/s / 5 s>> = 4"), "20 m/s ÷ 5 s = 4")


class WorkedExampleTests(SimpleTestCase):
    """Phi-4 used the markers far more often after seeing one worked example."""

    def test_example_exchange_comes_before_the_question(self):
        msgs = _with_calculator([{'role': 'system', 'content': 'S'}, {'role': 'user', 'content': 'Q'}])
        self.assertEqual([m['role'] for m in msgs], ['system', 'user', 'assistant', 'user'])
        self.assertIn('<<', msgs[2]['content'])
        self.assertIn('>> = ', msgs[2]['content'])
        self.assertEqual(msgs[-1]['content'], 'Q')
        self.assertIn(CALCULATOR_INSTRUCTIONS, msgs[0]['content'])


class CalculatorInstructionsTests(SimpleTestCase):
    def test_every_worked_number_uses_the_markers(self):
        text = CALCULATOR_INSTRUCTIONS.lower()
        self.assertIn("every", text)
        self.assertIn("ke = <<", text)          # a worked example with a variable, like real answers
