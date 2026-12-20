from django.test import SimpleTestCase

from core.services.calculator import render_markers
from core.services.llm_service import CALCULATOR_INSTRUCTIONS, run_with_calculator


def scripted(pieces):
    """A stand-in for the model: hands out text pieces, records what the calculator injects."""
    it = iter(pieces)
    injected = []
    return (lambda: next(it, None)), injected.append, injected


class RunWithCalculatorTests(SimpleTestCase):
    def test_marker_split_across_pieces_gets_exact_result(self):
        nxt, inject, injected = scripted(["Speed ", "<<20", "/5", ">", ">", " m/s."])
        raw = run_with_calculator(nxt, inject)
        self.assertEqual(injected, [" = 4"])
        self.assertEqual(raw, "Speed <<20/5>> = 4 m/s.")
        self.assertEqual(render_markers(raw), "Speed 20 ÷ 5 = 4 m/s.")

    def test_invalid_expression_injects_nothing(self):
        nxt, inject, injected = scripted(["<<twenty / five>>", " done"])
        self.assertEqual(run_with_calculator(nxt, inject), "<<twenty / five>> done")
        self.assertEqual(injected, [])

    def test_injections_are_capped(self):
        nxt, inject, injected = scripted(["<<1+1>>"] * 60)
        run_with_calculator(nxt, inject, max_injections=50)
        self.assertEqual(len(injected), 50)

    def test_unclosed_marker_injects_nothing(self):
        nxt, inject, injected = scripted(["a <<2", "+2"])
        self.assertEqual(run_with_calculator(nxt, inject), "a <<2+2")
        self.assertEqual(injected, [])

    def test_two_markers_each_computed_once(self):
        nxt, inject, injected = scripted(["<<2*3>>", " then <<", "10-4>>", "."])
        raw = run_with_calculator(nxt, inject)
        self.assertEqual(injected, [" = 6", " = 6"])
        self.assertEqual(raw, "<<2*3>> = 6 then <<10-4>> = 6.")


class CalculatorInstructionsTests(SimpleTestCase):
    def test_instructions_explain_markers(self):
        self.assertIn("<<", CALCULATOR_INSTRUCTIONS)
        self.assertIn(">>", CALCULATOR_INSTRUCTIONS)
